"""Deterministic, local-only recovery for readable invoice PDFs.

The legacy parser remains authoritative for its verified, complete layouts.
This module recognizes labelled fields and whitespace-aligned tables. Unmapped
or ambiguous values stay null; it never invents a part number or a price.
"""
import re
from decimal import Decimal, InvalidOperation
from copy import deepcopy
from local_invoice_parser import (parse_invoice_locally, local_result_is_complete,
    _docflow_normalize_document, _docflow_flexible_products, parse_party,
    normalize_material, normalize_date, clean)

FIELDS = {
    'position': r'pos(?:ition)?\.?|(?:line|item|sr\.?|s\.?\s*no\.?)\s*(?:no\.?|#|number)?|#',
    'description': r'(?:goods|product|item|article)\s+(?:description|details|name)|description(?:\s+of\s+goods)?|product|goods|item name',
    'part_number': r'part\s*(?:no\.?|number|#)|p/n|sku|product\s+code|item\s+code',
    'material': r'material(?:\s+(?:grade|type|specification))?',
    'quantity': r'q[- ]?ty\.?|quantity|units|pcs|pieces',
    'unit_price': r'unit\s+(?:price|cost|rate|value)|price\s*/\s*unit|rate',
    'position_price': r'(?:position|line|extended)\s+(?:price|amount|total|value)|(?:net\s+)?amount|total(?:\s+(?:price|value|amount))?|extended price',
    'net_weight_kg': r'net\s+weight(?:\s*[,(/]?\s*kg\)?)?|net\s+wt\.?\s*(?:\(?kg\)?)?',
    'hs_code': r'hs\s*(?:code|number)|hts(?:\s+code)?|tariff\s+code|customs\s+code',
    'india_hsn': r'(?:india(?:n)?\s+)?hsn(?:\s+code)?',
    'country_of_origin': r'country\s+of\s+origin|origin\s+country|coo|origin',
}
LABELS = {
    'number': r'(?:commercial\s+)?invoice\s*(?:number|no\.?|#|id|ref(?:erence)?)',
    'date': r'invoice\s+(?:issue\s+|issued\s+)?date|date\s+of\s+invoice',
    'po_number': r'purchase\s+order(?:\s+(?:number|no\.?|#|ref))?|p\.?\s*o\.?\s*(?:number|no\.?|#|ref(?:erence)?)',
    'order_date': r'(?:purchase\s+)?order\s+date|po\s+date',
}
PARTIES = {'exporter': r'shipper\s*/\s*exporter\s+of\s+record|exporter(?:\s+of\s+record)?|shipper|seller|supplier',
           'importer': r'importer(?:\s+of\s+record)?', 'consignee': r'ship\s+to\s*/\s*consignee|consignee|ship\s+to|delivery\s+address',
           'sold_to': r'sold\s+to|buyer|bill\s+to|billed\s+to'}
FOOT = re.compile(r'^\s*(?:grand\s+total|sub\s*total|totals?|total\s+(?:amount|value|quantity|weight|due)|packaging|packing\s+details|payment\s+terms|terms\s+(?:of|and)|bank\s+details|exporter\s+bank\s+details|declaration|authorized\s+signatory|signature|page\s+\d+|commercial\s+invoice|for\s+customs\s+use\s+only|tax\s+(?:amount|total)|vat\s+(?:amount|total)|freight|discount)(?:\b|:)',re.I)
NON_INVOICE = re.compile(r'(?im)^\s*(?:Tech Details\s*/|XOMETRY REFERENCE TAG|EXPRESS WORLDWIDE|\*WAYBILL DOC\*|Exporter Bank details)')
MONEY = re.compile(r'(?P<pre>US\s*\$|USD|EUR|GBP|INR|SGD|AUD|CAD|JPY|CHF|[$€£₹¥])?\s*(?P<num>[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*(?P<post>USD|EUR|GBP|INR|SGD|AUD|CAD|JPY|CHF)?',re.I)
SYMBOLS = {'USD':'$','EUR':'€','GBP':'£','INR':'₹','SGD':'SGD','AUD':'AUD','CAD':'CAD','JPY':'JPY','CHF':'CHF','US$':'$'}

def _money(value):
    m = MONEY.fullmatch((value or '').strip())
    if not m: return None, None, None
    try: number = Decimal(m['num'].replace(',',''))
    except InvalidOperation: return None,None,None
    if not number.is_finite() or number < 0 or number > Decimal('1e15'): return None,None,None
    marker = re.sub(r'\s+','',m['pre'] or m['post'] or '').upper()
    currency = 'USD' if marker == 'US$' else marker if marker in SYMBOLS else {'€':'EUR','£':'GBP','₹':'INR'}.get(marker)
    return float(number), SYMBOLS.get(marker,marker) or None, currency

def _header_name(s):
    s = clean(s) or ''
    return next((key for key, pat in FIELDS.items() if re.fullmatch(pat,s,re.I)), None)

def _cells(line):
    return [(m.start(),m.end(),m.group().strip()) for m in re.finditer(r'\S+(?:[ \t]\S+)*',line) if m.group().strip()]

def _header(line):
    cells = _cells(line)
    result = [(a,b,_header_name(v)) for a,b,v in cells]
    keys = [k for _,_,k in result if k]
    if 'description' not in keys or not any(k in keys for k in ('quantity','unit_price','position_price','part_number','hs_code','net_weight_kg','position')): return None
    if len(keys)!=len(set(keys)): return None
    return result

def _column(cells, a,b,value):
    # A value starting within a description/part/material header's span belongs
    # to that column. Otherwise match the nearest aligned header (right/left).
    def score(col):
        x,y,k=col
        return min(abs(a-x),abs(b-y),abs((a+b-x-y)/2))
    return min(cells,key=score)[2]

def _item(values):
    item = {k: None for k in ('part_number','description','material','net_weight_kg','hs_code','india_hsn','india_hsn_code','country_of_origin','quantity','currency_symbol','unit_price','position_price')}
    desc = clean(values.get('description'))
    if not desc: return None,None
    # Explicit labels only. A technical ID or unlabelled row number is not a part number.
    part = re.match(r'(?i)^(?:part\s*(?:no\.?|number|#)|p/n)\s*[:#]?\s*([^,\s]+)\s*,?\s*',desc)
    if part and part.end()<len(desc):
        item['part_number']=part[1]; desc=desc[part.end():]
    if values.get('part_number') and clean(values['part_number']).lower() not in ('-','n/a','none','unknown'):
        item['part_number']=clean(values['part_number'])
    material = re.search(r'(?i)\bMaterial(?:\s+(?:grade|type|specification))?\s*:\s*(.+)$',desc)
    if material:
        item['material']=normalize_material(material[1]); desc=desc[:material.start()].rstrip(' ,;')
    if values.get('material'): item['material']=normalize_material(values['material'])
    item['description']=clean(desc)
    if not item['description']: return None,None
    for key in ('hs_code','india_hsn'):
        v=clean(values.get(key))
        if v and re.fullmatch(r'[\d.]{4,16}',v) and 4<=len(v.replace('.',''))<=12: item[key]=v
    if values.get('country_of_origin') and re.fullmatch(r'[A-Za-z][A-Za-z .()\-]{1,60}',values['country_of_origin']): item['country_of_origin']=clean(values['country_of_origin'])
    q=clean(values.get('quantity'))
    if q and re.fullmatch(r'\d+(?:[,.]\d{3})*',q):
        # Only integer quantities, matching the existing response schema.
        if '.' not in q: item['quantity']=int(q.replace(',',''))
    w=clean(values.get('net_weight_kg'))
    if w and re.fullmatch(r'\d+(?:\.\d+)?(?:\s*kg)?',w,re.I): item['net_weight_kg']=float(re.sub(r'\s*kg$','',w,flags=re.I))
    currencies=set(); symbols=set()
    for key in ('unit_price','position_price'):
        amount,symbol,currency=_money(values.get(key)); item[key]=amount
        if symbol: symbols.add(symbol)
        if currency: currencies.add(currency)
    if len(symbols)==1: item['currency_symbol']=next(iter(symbols))
    return item,next(iter(currencies)) if len(currencies)==1 else None

def layout_items(pages):
    items=[]; currencies=set(); columns=None; pending=None
    def flush():
        nonlocal pending
        if pending:
            item,currency=_item(pending)
            if item: items.append(item)
            if currency: currencies.add(currency)
        pending=None
    for page in pages:
        if NON_INVOICE.search(page) and not re.search(r'(?im)\b(?:commercial invoice|invoice (?:number|no\.?|date))\b',page): continue
        for line in page.splitlines():
            if not line.strip(): continue
            header=_header(line)
            if header:
                flush(); columns=header; continue
            if FOOT.match(line):
                flush(); columns=None; continue
            if not columns: continue
            values={}
            for a,b,v in _cells(line):
                k=_column(columns,a,b,v)
                if k: values[k]=(values.get(k,'')+' '+v).strip()
            d=values.get('description'); pos=values.get('position','')
            # A description and a row identity or commercial value constitute
            # evidence of a product. A text-only line can continue a product.
            evidence=bool(re.fullmatch(r'\d+',pos) or values.get('part_number') or any(_money(values.get(k))[0] is not None for k in ('quantity','unit_price','position_price')))
            if d and evidence:
                flush(); pending=values
            elif pending and values and set(values)<= {'description','material'}:
                for k,v in values.items(): pending[k]=(pending.get(k,'')+' '+v).strip()
            elif pending and not d and not evidence:
                # Unknown footer or separator: do not invent a row.
                continue
        # Allow repeated headers on subsequent pages and headerless continuation.
    flush()
    return items,currencies

def labelled_items(text):
    """Recover explicitly labelled item blocks, not general document prose."""
    commercial='\n'.join(p for p in re.split(r'(?m)^--- PAGE \d+ ---\s*$',text) if not NON_INVOICE.search(p))
    starts=list(re.finditer(r'(?im)^[ \t]*(?:item|product|position|line)\s*(?:no\.?|#)?\s+\d+[ \t]*:?[ \t]*$',commercial))
    rows=[]
    for i,m in enumerate(starts):
        block=commercial[m.end():starts[i+1].start() if i+1<len(starts) else len(commercial)]
        values={}
        for line in block.splitlines():
            if FOOT.match(line): break
            match=re.match(r'^[ \t]*([^:]+):[ \t]*(.+)$',line)
            if match:
                key=_header_name(match[1])
                if key and key!='position': values[key]=match[2]
        item,_=_item(values)
        if item: rows.append(item)
    return rows

def _unique(pattern,text):
    values={clean(m[1]) for m in re.finditer(pattern,text,re.I|re.M) if clean(m[1])}
    return next(iter(values)) if len(values)==1 else None

def _text_metadata(text,data):
    pages=re.split(r'(?m)^--- PAGE \d+ ---\s*$',text)
    commercial='\n'.join(p for p in pages if not NON_INVOICE.search(p) or re.search(r'(?im)\b(?:commercial invoice|invoice (?:number|no\.?|date))\b',p))
    label_union='|'.join(LABELS.values())+r'|carrier|currency|payment\s+terms'
    for key,pat in LABELS.items():
        v=_unique(r'^[ \t]*(?:'+pat+r')[ \t]*[:#]?[ \t]+([^\n]+?)(?=[ \t]+(?:'+label_union+r')[ \t]*:|$)',commercial)
        if v and not data['invoice'].get(key): data['invoice'][key]=normalize_date(v) if key.endswith('date') else v
    # Separate party blocks by any known heading, not by a fixed order.
    headings=re.compile(r'(?im)^[ \t]*('+'|'.join('(?:'+v+')' for v in PARTIES.values())+r')[ \t]*:[ \t]*')
    matches=list(headings.finditer(commercial))
    for i,m in enumerate(matches):
        role=next(k for k,v in PARTIES.items() if re.fullmatch(v,m[1],re.I))
        block=commercial[m.end():matches[i+1].start() if i+1<len(matches) else len(commercial)]
        block=re.split(r'(?im)^[ \t]*(?:invoice\s+details|invoice\s+information|'+label_union+r'|pos\.|description|item\s+description|goods\s+description|product\s+details|totals?)(?:\b|:)',block,maxsplit=1)[0].strip()
        if block:
            for k,v in parse_party(block).items():
                if v and not data[role].get(k): data[role][k]=v
    shipment=data['shipment']
    dims=_unique(r'^[ \t]*(?:package\s+dimensions|packing\s+dimensions|dimensions|packaging)\s*:\s*(\d+(?:\.\d+)?\s*[x×]\s*\d+(?:\.\d+)?\s*[x×]\s*\d+(?:\.\d+)?\s*(?:cm|mm|m))',commercial)
    if dims and not shipment.get('package_dimensions'): shipment['package_dimensions']=dims
    for key,pat in [('package_weight_kg',r'gross\s+weight|package\s+weight|shipment\s+weight'),('net_weight_kg',r'total\s+net\s+weight|net\s+weight'),('total_quantity',r'total\s+(?:quantity|qty|q-ty)'),('total_amount',r'grand\s+total|invoice\s+total|total\s+(?:amount|due|value)')]:
        v=_unique(r'^[ \t]*(?:'+pat+r')[ \t]*:[ \t]*([^\n]+)',commercial)
        if v is None or shipment.get(key) is not None: continue
        value,_,currency=_money(re.sub(r'\s*kg$','',v,flags=re.I) if key.endswith('_kg') else v)
        if value is not None and (key!='total_quantity' or value.is_integer()): shipment[key]=int(value) if key=='total_quantity' else value
        if currency and key=='total_amount' and not shipment.get('currency'): shipment['currency']=currency
    currency=_unique(r'^[ \t]*(?:invoice\s+)?currency\s*:\s*([A-Z]{3})\s*$',commercial)
    if currency and not shipment.get('currency'): shipment['currency']=currency.upper()
    awb=_unique(r'^[ \t]*(?:AWB(?:\s+(?:number|no\.?))?|Track Number|Air Waybill(?:\s+No\.?)?)\s*:\s*([A-Z0-9-]+)\s*$',text)
    if awb and not shipment.get('awb_number'): shipment['awb_number']=awb
    return data

def recover_invoice(text, layout_pages=(), base=None):
    """Preserve verified legacy output, otherwise return evidence-backed partial data."""
    if base is None: base=parse_invoice_locally(text)
    expected_match=re.search(r'(?i)Totals:\s*(\d+)\s+(?:positions?|items?|lines?)',text)
    expected=int(expected_match[1]) if expected_match else None
    old=base['product']['line_items']
    if known_complete(text,base): return base
    result=_text_metadata(text,deepcopy(base))
    candidates=[old]
    # The existing row parser can recover items even if a packaging or party
    # field was missing; its old completeness gate used to discard them.
    flexible=_docflow_flexible_products(_docflow_normalize_document(text))
    candidates.append(flexible)
    laid,currencies=layout_items(layout_pages)
    candidates.append(laid)
    candidates.append(labelled_items(text))
    def quality(rows):
        if not rows: return (-1,-1,-1,-1)
        if expected is not None and len(rows)>expected: return (-1,-1,-1,-1)
        total=result['shipment'].get('total_amount')
        quantities=result['shipment'].get('total_quantity')
        amounts=[row.get('position_price') for row in rows]
        qty=[row.get('quantity') for row in rows]
        consistent=int(total is not None and all(v is not None for v in amounts) and abs(sum(amounts)-total)<=0.01)+int(quantities is not None and all(v is not None for v in qty) and sum(qty)==quantities)
        return (int(expected is not None and len(rows)==expected),len(rows),consistent,sum(sum(v is not None and v!='' for v in row.values()) for row in rows))
    eligible=[rows for rows in candidates if quality(rows)[0]>=0]
    result['product']['line_items']=max(eligible,key=quality) if eligible else []
    if result['product']['line_items'] is laid and len(currencies)==1 and not result['shipment'].get('currency'):
        result['shipment']['currency']=next(iter(currencies))
    return result


def known_complete(text, data):
    expected=re.search(r'(?i)Totals:\s*(\d+)\s+(?:positions?|items?|lines?)',text)
    return local_result_is_complete(data) and (not expected or len(data['product']['line_items'])==int(expected[1]))
