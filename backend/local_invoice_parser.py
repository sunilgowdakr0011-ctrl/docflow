import re
from typing import Optional


def clean(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None

    value = re.sub(r"\s+", " ", value).strip()

    return value or None


def normalize_date(value: Optional[str]) -> Optional[str]:
    if not value:
        return None

    value = value.strip()

    match = re.search(
        r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})",
        value,
    )

    if not match:
        return value

    day, month, year = match.groups()

    return f"{int(day):02d}/{int(month):02d}/{year}"


def get_section(
    text: str,
    start_marker: str,
    end_marker: str,
) -> str:

    pattern = (
        re.escape(start_marker)
        + r"(.*?)"
        + re.escape(end_marker)
    )

    match = re.search(
        pattern,
        text,
        flags=re.I | re.S,
    )

    if not match:
        return ""

    return match.group(1).strip()


def first_line(block: str) -> Optional[str]:

    for line in block.splitlines():

        line = line.strip()

        if line:
            return line

    return None


def extract_email(block: str) -> Optional[str]:

    match = re.search(
        r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",
        block,
        flags=re.I,
    )

    return match.group(0) if match else None


def extract_phone(block: str) -> Optional[str]:

    match = re.search(
        r"\+\d[\d\s-]{6,}\d",
        block,
    )

    if not match:
        return None

    return re.sub(
        r"\s+",
        " ",
        match.group(0),
    ).strip()


def extract_contact(block: str) -> Optional[str]:

    match = re.search(
        r"Contact\s+person\s*:?\s*(.+)",
        block,
        flags=re.I,
    )

    if not match:
        return None

    contact = match.group(1).strip()

    lines = block.splitlines()

    for index, line in enumerate(lines):

        if re.search(
            r"Contact\s+person",
            line,
            flags=re.I,
        ):

            current = re.sub(
                r"^.*?Contact\s+person\s*:?\s*",
                "",
                line,
                flags=re.I,
            ).strip()

            parts = []

            if current:
                parts.append(current)

            next_index = index + 1

            while next_index < len(lines):

                next_line = lines[next_index].strip()

                if not next_line:
                    break

                if "@" in next_line:
                    break

                if re.match(
                    r"^(tel\s*:|\+?\d)",
                    next_line,
                    flags=re.I,
                ):
                    break

                if re.match(
                    r"^(Pickup address|Address)",
                    next_line,
                    flags=re.I,
                ):
                    break

                parts.append(next_line)

                next_index += 1

            if parts:
                return clean(
                    " ".join(parts)
                )

    return clean(contact)


def extract_address(block: str) -> Optional[str]:

    lines = [
        line.strip()
        for line in block.splitlines()
        if line.strip()
    ]

    address_lines = []

    collecting = False

    for line in lines:

        if re.match(
            r"^Address\s*:?",
            line,
            flags=re.I,
        ):

            collecting = True

            first_address_line = re.sub(
                r"^Address\s*:?\s*",
                "",
                line,
                flags=re.I,
            )

            if first_address_line:
                address_lines.append(
                    first_address_line
                )

            continue

        if collecting:

            if re.match(
                r"^(Contact\s+person|Contact\s+Person|"
                r"Pickup\s+address|tel\s*:)",
                line,
                flags=re.I,
            ):
                break

            if "@" in line:
                break

            if re.match(
                r"^\+\d",
                line,
            ):
                break

            address_lines.append(line)

    return clean(
        ", ".join(address_lines)
    )


def extract_country(
    address: Optional[str],
) -> Optional[str]:

    if not address:
        return None

    known_countries = [
        "United States",
        "Singapore",
        "India",
        "Germany",
        "United Kingdom",
        "France",
        "Italy",
        "Canada",
        "Mexico",
        "Australia",
        "China",
        "Japan",
    ]

    lowered = address.lower()

    for country in known_countries:

        if country.lower() in lowered:
            return country

    return None


def parse_party(
    block: str,
) -> dict:

    name = first_line(block)

    address = extract_address(block)

    return {
        "name": name,
        "contact": extract_contact(block),
        "address": address,
        "raw_section": block.strip() or None,
        "email": extract_email(block),
        "phone": extract_phone(block),
        "country": extract_country(address),
    }


def deduplicate_description(
    description: str,
) -> Optional[str]:

    if not description:
        return None

    parts = [
        part.strip()
        for part in description.split(",")
        if part.strip()
    ]

    result = []
    seen = set()

    for part in parts:

        key = part.lower()

        if key in seen:
            continue

        seen.add(key)

        result.append(part)

    return ", ".join(result) or None


def normalize_material(
    material: Optional[str],
) -> Optional[str]:

    if not material:
        return None

    material = re.sub(
        r"\s+",
        " ",
        material,
    ).strip()

    # Repairs PDF line wrapping such as:
    #
    # 3.3
    # 211
    #
    # becoming:
    #
    # 3.3211
    material = re.sub(
        r"(\d\.\d)\s+(\d{3})\b",
        r"\1\2",
        material,
    )

    return material


def parse_products(
    text: str,
) -> list[dict]:

    match = re.search(
        r"Pos\.\s*Goods\s+description(.*?)Totals:",
        text,
        flags=re.I | re.S,
    )

    if not match:
        return []

    product_text = match.group(1)

    product_text = re.sub(
        r"\s+",
        " ",
        product_text,
    )

    # Repair wrapped material grade numbers.
    product_text = re.sub(
        r"(\d\.\d)\s+(\d{3})\b",
        r"\1\2",
        product_text,
    )

    pattern = re.compile(
        r"Part\s*#\s*"
        r"(?P<part_number>[^,\s]+)"
        r"\s*,\s*"
        r"(?P<description>.*?)"
        r"\s+Material:\s*"
        r"(?P<material>.*?)"
        r"\s+"
        r"(?P<net_weight>\d+(?:\.\d+)?)"
        r"\s+"
        r"(?P<hs_code>\d{6,12})"
        r"\s+"
        r"(?P<country>[A-Za-z][A-Za-z ]*?)"
        r"\s+"
        r"(?P<quantity>\d+)"
        r"\s+(?:US|USD)?\s*\$"
        r"(?P<unit_price>\d[\d,]*(?:\.\d+)?)"
        r"\s+(?:US|USD)?\s*\$"
        r"(?P<position_price>\d[\d,]*(?:\.\d+)?)",
        flags=re.I,
    )

    products = []

    for product_match in pattern.finditer(
        product_text
    ):

        description = (
            product_match
            .group("description")
            .strip()
        )

        material = (
            product_match
            .group("material")
            .strip()
        )

        products.append(
            {
                "part_number":
                    product_match.group(
                        "part_number"
                    ),

                "description":
                    deduplicate_description(
                        description
                    ),

                "material":
                    normalize_material(
                        material
                    ),

                "net_weight_kg":
                    float(
                        product_match.group(
                            "net_weight"
                        )
                    ),

                "hs_code":
                    product_match.group(
                        "hs_code"
                    ),

                "india_hsn": None,

                "india_hsn_code": None,

                "country_of_origin":
                    clean(
                        product_match.group(
                            "country"
                        )
                    ),

                "quantity":
                    int(
                        product_match.group(
                            "quantity"
                        )
                    ),

                "currency_symbol": "$",

                "unit_price":
                    float(
                        product_match.group(
                            "unit_price"
                        ).replace(
                            ",",
                            "",
                        )
                    ),

                "position_price":
                    float(
                        product_match.group(
                            "position_price"
                        ).replace(
                            ",",
                            "",
                        )
                    ),
            }
        )

    return products


def parse_shipment(
    text: str,
) -> dict:

    dimensions = None
    package_weight = None
    total_quantity = None
    total_amount = None

    totals_match = re.search(
        r"Totals:\s*"
        r"\d+\s+positions?"
        r"\s+Packaging:\s*"
        r"([^,]+)"
        r",\s*"
        r"(\d+(?:\.\d+)?)\s*kg"
        r"\s+Q-ty:\s*"
        r"(\d+)"
        r"\s+(?:US|USD)?\s*\$"
        r"(\d[\d,]*(?:\.\d+)?)",
        text,
        flags=re.I | re.S,
    )

    if totals_match:

        dimensions = clean(
            totals_match.group(1)
        )

        package_weight = float(
            totals_match.group(2)
        )

        total_quantity = int(
            totals_match.group(3)
        )

        total_amount = float(
            totals_match.group(4).replace(
                ",",
                "",
            )
        )

    return {
        "package_dimensions":
            dimensions,

        "package_weight_kg":
            package_weight,

        "net_weight_kg":
            None,

        "total_quantity":
            total_quantity,

        "total_amount":
            total_amount,

        # Dollar symbol is present, but the source
        # does not explicitly print USD here.
        "currency":
            None,

        "exchange_rate":
            None,

        "awb_number":
            None,

        "shipping_bill_number":
            None,

        "shipping_bill_date":
            None,

        "rodtep_yes_no":
            None,

        "rodtep_total_line_items":
            None,

        "rodtep_claimed_line_items":
            None,

        "freight":
            None,

        "insurance":
            None,

        "commission":
            None,

        "discount":
            None,

        "packing_charges":
            None,

        "package_count":
            None,

        "state_origin":
            None,

        "district_origin":
            None,
    }


def parse_invoice_locally(
    text: str,
) -> dict:

    exporter_block = get_section(
        text,
        "Shipper / Exporter of record:",
        "Importer of record:",
    )

    importer_block = get_section(
        text,
        "Importer of record:",
        "Ship to / Consignee:",
    )

    consignee_block = get_section(
        text,
        "Ship to / Consignee:",
        "Sold to:",
    )

    sold_to_block = get_section(
        text,
        "Sold to:",
        "Invoice details:",
    )

    invoice_number = None
    invoice_date = None
    po_number = None

    match = re.search(
        r"Invoice\s+Number\s*:\s*(.+)",
        text,
        flags=re.I,
    )

    if match:
        invoice_number = clean(
            match.group(1)
        )

    match = re.search(
        r"Invoice\s+Issue\s+Date\s*:\s*(.+)",
        text,
        flags=re.I,
    )

    if match:
        invoice_date = normalize_date(
            match.group(1)
        )

    match = re.search(
        r"Purchase\s+Order\s*:\s*(.+)",
        text,
        flags=re.I,
    )

    if match:
        po_number = clean(
            match.group(1)
        )

    products = parse_products(text)

    shipment = parse_shipment(text)

    data = {
        "invoice": {
            "number":
                invoice_number,

            "date":
                invoice_date,

            "order_date":
                None,

            "po_number":
                po_number,
        },

        "exporter":
            parse_party(
                exporter_block
            ),

        "importer":
            parse_party(
                importer_block
            ),

        "consignee":
            parse_party(
                consignee_block
            ),

        "sold_to":
            parse_party(
                sold_to_block
            ),

        "product": {
            "line_items":
                products
        },

        "shipment":
            shipment,

        "company": {
            "iec": None,
            "gstin": None,
        },

        "bank": {
            "code": None,
            "account_number": None,
            "ifsc": None,
            "swift_code": None,
        },
    }

    return data if products else _parse_single_position(text, data)


def local_result_is_complete(
    data: dict,
) -> bool:

    invoice = data.get(
        "invoice",
        {}
    )

    product = data.get(
        "product",
        {}
    )

    shipment = data.get(
        "shipment",
        {}
    )

    line_items = product.get(
        "line_items",
        []
    )

    if not invoice.get("number"):
        return False

    if not invoice.get("date"):
        return False

    if not invoice.get("po_number"):
        return False

    if not line_items:
        return False

    if not shipment.get(
        "package_dimensions"
    ):
        return False

    if shipment.get(
        "total_amount"
    ) is None:
        return False

    return True

# DOCFLOW_XOMETRY_SINGLE_POSITION_V1
# Additional format only: never replace an existing successful parse.
def _parse_single_position(text, data):
    from decimal import Decimal
    pages = re.split(r'(?m)^--- PAGE \d+ ---\s*$', text)
    invoice_pages = [p for p in pages if re.search(r'Invoice\s+details:', p, re.I) and re.search(r'Pos\.\s*Goods\s+description', p, re.I)]
    if len(invoice_pages) != 1:
        return data
    page = invoice_pages[0]
    table = re.search(
        r'Pos\.\s*Goods\s+description\s+Net\s+Weight,\s*kg\s+HS\s+Code\s+Country\s+of\s+origin\s+Q-ty\s+Unit\s+price\s+Position\s+price\s+(.*?)\s*Totals:\s*1\s+positions?\b',
        page, re.I | re.S)
    if not table or re.search(r'Part\s*#', table[1], re.I):
        return data
    row = re.fullmatch(
        r'\s*\d+\s*\n\s*(?P<desc>[^\n]+?)\s*\n\s*Material:\s*(?P<material>.*?)\s*\n\s*(?P<weight>\d+(?:\.\d+)?)\s+(?P<hs>\d{6,12})\s+(?P<country>[A-Za-z][A-Za-z ]*?)\s+(?P<qty>\d+)\s+US\s*\$\s*(?P<unit>\d[\d,]*\.\d{2})\s+US\s*\$\s*(?P<total>\d[\d,]*\.\d{2})\s*',
        table[1], re.I | re.S)
    if not row:
        return data
    desc = row['desc'].strip().rstrip(',')
    material = row['material']
    # This variant has a prototype note and primary HTS separate from the grade.
    parts = re.fullmatch(r'(.*?)\s*\n\s*(Prototype for testing.*?)\s*\n\s*Primary HTS:\s*([\d.]+)\s*', material, re.I | re.S)
    if not parts or not row['hs'].startswith(parts[3].replace('.', '')):
        return data
    grade = normalize_material(parts[1])
    if not grade:
        return data
    grade = re.sub(r'\b(T\d+)\s+([xX])(?=\s*/)', r'\1\2', grade)
    note = clean(parts[2])
    if not grade or not desc or not note or re.search(r'(?m)^\s*\d+\s*$', material):
        return data
    shipment = parse_shipment(page)
    qty = int(row['qty'])
    unit = Decimal(row['unit'].replace(',', ''))
    total = Decimal(row['total'].replace(',', ''))
    if (qty <= 0 or unit * qty != total or shipment['total_quantity'] != qty
        or shipment['total_amount'] is None or Decimal(str(shipment['total_amount'])) != total
        or not shipment['package_dimensions'] or shipment['package_weight_kg'] is None
        or float(row['weight']) > shipment['package_weight_kg']):
        return data
    inv = data['invoice']
    if not all(inv.get(k) for k in ('number', 'date', 'po_number')):
        return data
    if not all(data[k].get('name') and data[k].get('address') for k in ('exporter','importer','consignee','sold_to')):
        return data
    # Link only one exact technical record to the same invoice, purpose and HS code.
    tech = [p for p in pages if re.search(r'(?m)^Tech Details\s*/\s*' + re.escape(inv['number']) + r'\s*$', p, re.I)]
    if len(tech) != 1:
        return data
    ids = re.findall(r'(?m)^ID:\s*(\d+)\s*$', tech[0], re.I)
    purposes = re.findall(r'(?m)^Purpose:\s*([^\n]+)', tech[0], re.I)
    grades = re.findall(r'(?m)^Material:\s*([^\n]+)', tech[0], re.I)
    hs = re.findall(r'(?m)^HS Code:\s*(\d+)\s*$', tech[0], re.I)
    if (len(ids) != 1 or len(purposes) != 1 or clean(purposes[0]).casefold() != desc.casefold()
        or len(hs) != 1 or hs[0] != row['hs'] or not grades
        or normalize_material(grades[0]).casefold() != grade.casefold()
        or not re.search(r'(?m)^Part name:\s*' + re.escape(inv['number']) + r'-Part' + re.escape(ids[0]) + r'-Qnt' + str(qty) + r'-[^\n]+', tech[0], re.I)):
        return data
    awbs = set(re.sub(r'\s+', '', n) for n in re.findall(r'(?m)^WAYBILL\s+([\d ]+)\s*$', text, re.I))
    tracking = set(re.findall(r'(?m)^Track Number:\s*(\d+)\s*$', text, re.I))
    if len(awbs | tracking) > 1:
        return data
    # Extract exporter bank details only; never use the buyer's bank page.
    bank = dict(data['bank'])
    bank_pages = [p for p in pages if re.search(r'(?m)^Exporter Bank details\s*$', p, re.I)]
    if len(bank_pages) > 1:
        return data
    if bank_pages:
        b = bank_pages[0]
        owner = re.search(r'(?m)^Exporter Bank details[^\S\n]*\n([^\n]+)', b, re.I)
        if not owner or clean(owner[1]).casefold() != data['exporter']['name'].casefold():
            return data
        account = re.search(r'(?m)^Account\s*#\s*:\s*(\d+)\s*$', b, re.I)
        code = re.search(r'(?m)^Bank code:\s*([A-Z]{4}IN[A-Z0-9]{2}(?:[A-Z0-9]{3})?)\s*$', b)
        if account:
            bank['account_number'] = account[1]
        if code:
            bank['swift_code'] = code[1]
    shipment.update(currency='USD', net_weight_kg=float(row['weight']), awb_number=next(iter(awbs | tracking), None))
    counts = {int(m[1]) for pg in pages if re.search(r'(?m)^WAYBILL\s+[\d ]+\s*$', pg, re.I) for m in re.finditer(r'(?m)^\s*\d+(?:\.\d+)?\s+kg\s+1/(\d+)\s*$', pg, re.I)}
    if len(counts) == 1:
        shipment['package_count'] = next(iter(counts))
    data['product']['line_items'] = [{
        'part_number': None, 'description': desc + ', ' + note,
        'material': grade, 'net_weight_kg': float(row['weight']),
        'hs_code': row['hs'], 'india_hsn': None, 'india_hsn_code': None,
        'country_of_origin': clean(row['country']), 'quantity': qty,
        'currency_symbol': '$', 'unit_price': float(unit), 'position_price': float(total)
    }]
    data['shipment'] = shipment
    data['bank'] = bank
    return data


def _docflow_normalize_labels(text):
    aliases = [
        (r"(?:Invoice\s+(?:No\.?|#|ID))", "Invoice Number"),
        (r"(?:Invoice\s+Date|Date\s+of\s+Invoice|Invoice\s+Issued\s+Date)", "Invoice Issue Date"),
        (r"(?:Purchase\s+Order\s+(?:No\.?|Number|#)|PO\s*(?:No\.?|Number|#))", "Purchase Order"),
        (r"(?:Exporter|Shipper)(?:\s+of\s+record)?", "Shipper / Exporter of record"),
        (r"Importer", "Importer of record"),
        (r"(?:Consignee|Ship\s+to)", "Ship to / Consignee"),
        (r"(?:Buyer|Bill\s+to)", "Sold to"),
        (r"Invoice\s+Information", "Invoice details"),
        (r"(?:Total|Grand\s+Total)", "Totals"),
        (r"(?:Qty\.?|Quantity)", "Q-ty"),
        (r"(?:Packing|Package\s+details)", "Packaging"),
        (r"(?:Material\s+(?:Type|Grade|Specification))", "Material"),
    ]
    for pattern, label in aliases:
        text = re.sub(r"(?im)(^|(?<=\s))" + pattern + r"[ \t]*:", lambda m: m.group(1) + label + ":", text)
    text = re.sub(r"(?i)\b(?:Pos\.?|Position|Item\s+No\.?)\s+(?:Goods\s+description|Product\s+description|Item\s+description|Description\s+of\s+goods|Description)", "Pos. Goods description", text)
    text = re.sub(r"(?i)\bPart\s*(?:No\.?|Number)\s*[:#]?\s*", "Part #", text)
    return text


def _docflow_flexible_products(text):
    # Preserve line boundaries to distinguish position numbers from descriptions.
    header = re.search(r"Pos\.\s*Goods\s+description", text, re.I)
    if not header:
        return []
    body = text[header.end():]
    body = re.split(r"(?im)^\s*Totals\s*:", body, maxsplit=1)[0]
    body = re.sub(r"(?im)^\s*(?:--- PAGE \d+ ---|Commercial InvoiceFOR CUSTOMS USE ONLY)\s*$", "", body)
    row = re.compile(
        r"(?m)^[ \t]*(?P<position>\d+)(?:[^\S\n]*\n[ \t]*|[ \t]+(?=\S))"
        r"(?P<description>(?:(?!\n\s*\d+\s*\n|Material\s*:).)+?)"
        r"\s+Material\s*:\s*(?P<material>.*?)"
        r"\s+(?P<weight>\d+(?:\.\d+)?)\s+(?P<hs>\d{6,12})"
        r"\s+(?P<country>[A-Za-z][A-Za-z ]*?)\s+(?P<qty>\d+)"
        r"\s+(?:US\s*\$|USD\s*\$?|\$)\s*(?P<unit>\d[\d,]*(?:\.\d+)?)"
        r"\s+(?:US\s*\$|USD\s*\$?|\$)\s*(?P<total>\d[\d,]*(?:\.\d+)?)",
        re.I | re.S,
    )
    items = []
    for m in row.finditer(body):
        desc = clean(m['description'])
        part = re.match(r"Part\s*#\s*([^,\s]+)\s*,?\s*", desc or '', re.I)
        if part:
            desc = desc[part.end():]
        material = clean(m['material'])
        # Customs notes are not material grades; retain them in description.
        split = re.split(r"(?i)\s+(?=Prototype for testing|Primary HTS:)", material or '', maxsplit=1)
        material = normalize_material(split[0])
        if len(split) > 1:
            desc = (desc or '').rstrip(', ') + ', ' + split[1]
        items.append(dict(part_number=part.group(1) if part else None,
            description=deduplicate_description(desc), material=material,
            net_weight_kg=float(m['weight']), hs_code=m['hs'], india_hsn=None,
            india_hsn_code=None, country_of_origin=clean(m['country']),
            quantity=int(m['qty']), currency_symbol='$',
            unit_price=float(m['unit'].replace(',', '')),
            position_price=float(m['total'].replace(',', ''))))
    return items

# DOCFLOW_FLEXIBLE_TEXT_PARSER_V1
# Keep the approved local parser first; this is an additional fallback only.
_docflow_original_parse = parse_invoice_locally


def _docflow_normalize_document(text):
    pages = re.split(r'(?m)(^--- PAGE \d+ ---[^\S\n]*$)', text)
    if len(pages) == 1:
        return _docflow_normalize_labels(text)
    for i in range(2, len(pages), 2):
        page = pages[i]
        # Carrier labels and technical pages are not commercial invoice labels.
        if not re.search(r'(?im)^\s*(?:XOMETRY REFERENCE TAG|EXPRESS WORLDWIDE|\*WAYBILL DOC\*|Tech Details\s*/|Exporter Bank details)', page):
            pages[i] = _docflow_normalize_labels(page)
    return ''.join(pages)


def _docflow_valid_flexible_items(items, shipment, expected):
    from decimal import Decimal, InvalidOperation
    if not items or (expected is not None and len(items) != expected):
        return False
    try:
        qty = 0
        value = Decimal('0')
        for item in items:
            count = int(item['quantity'])
            unit = Decimal(str(item['unit_price']))
            amount = Decimal(str(item['position_price']))
            if (count <= 0 or not unit.is_finite() or not amount.is_finite()
                or unit < 0 or amount < 0 or abs(count * unit - amount) > Decimal('0.01')
                or not item.get('description') or not item.get('material')
                or not re.fullmatch(r'\d{6,12}', str(item.get('hs_code') or ''))
                or not item.get('country_of_origin')):
                return False
            qty += count
            value += amount
        return (shipment.get('total_quantity') is not None
                and qty == int(shipment['total_quantity'])
                and shipment.get('total_amount') is not None
                and abs(value - Decimal(str(shipment['total_amount']))) <= Decimal('0.01'))
    except (KeyError, TypeError, ValueError, ArithmeticError, InvalidOperation):
        return False


def parse_invoice_locally(text):
    from copy import deepcopy
    original = _docflow_original_parse(text)
    if local_result_is_complete(original):
        return original
    normalized = _docflow_normalize_document(text)
    candidate = _docflow_original_parse(normalized)
    result = deepcopy(original)
    for section in ('invoice', 'exporter', 'importer', 'consignee', 'sold_to', 'shipment', 'company', 'bank'):
        for key, value in candidate.get(section, {}).items():
            if result.setdefault(section, {}).get(key) in (None, '') and value not in (None, ''):
                result[section][key] = value
    total_match = re.search(r'(?i)Totals:\s*(\d+)\s+(?:positions?|items?|lines?)', normalized)
    expected = int(total_match[1]) if total_match else None
    shipment = result['shipment']
    for items in (candidate['product']['line_items'], _docflow_flexible_products(normalized)):
        if _docflow_valid_flexible_items(items, shipment, expected):
            result['product']['line_items'] = items
            break
    else:
        return original
    # Preserve AWB extraction for the additional text layouts, without guessing.
    awbs = {re.sub(r'\s+', '', n) for n in re.findall(r'(?im)^\s*WAYBILL\s+([\d \t]+)[ \t]*$', text)}
    awbs.update(re.findall(r'(?im)^\s*Track Number:[ \t]*(\d+)[ \t]*$', text))
    awbs = {n for n in awbs if re.fullmatch(r'\d{10}', n)}
    if shipment.get('awb_number'):
        awbs.add(str(shipment['awb_number']).replace(' ', ''))
    if len(awbs) > 1:
        return original
    if awbs:
        shipment['awb_number'] = next(iter(awbs))
    if not all(result.get(section, {}).get('name') and result[section].get('address') for section in ('exporter', 'importer', 'consignee', 'sold_to')):
        return original
    if not local_result_is_complete(result):
        return original
    return result

