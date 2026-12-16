import asyncio
import hashlib
import hmac
import io
import os
import sys
import time
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pypdf import PdfReader
from starlette.background import BackgroundTask


# ============================================================
# PROJECT PATHS
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"

load_dotenv(ROOT_DIR / ".env.local")

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# Existing approved DocPort Excel system.
from excel_generator import generate_excel

# New deterministic local invoice parser.
from local_invoice_parser import (
    parse_invoice_locally,
    local_result_is_complete,
)
from local_layout_parser import recover_invoice, known_complete


# ============================================================
# FASTAPI
# ============================================================

app = FastAPI(
    title="DocPort API",
    version="3.0.0",
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# ============================================================
# DOCLENS_SERVER_AUTH_V1
# ============================================================

AUTH_COOKIE_NAME = "doclens_session"

AUTH_MAX_AGE_SECONDS = (
    60 * 60 * 24 * 7
)

PASSWORD_HASH_ITERATIONS = 200_000


class DocLensLoginRequest(BaseModel):
    email: str
    password: str


def _get_auth_config():
    email = (
        os.getenv(
            "DOCLENS_LOGIN_EMAIL",
            "",
        )
        .strip()
        .lower()
    )

    password_hash = (
        os.getenv(
            "DOCLENS_LOGIN_PASSWORD_HASH",
            "",
        )
        .strip()
    )

    session_secret = (
        os.getenv(
            "DOCLENS_SESSION_SECRET",
            "",
        )
        .strip()
    )

    if (
        not email
        or not password_hash
        or not session_secret
    ):
        raise HTTPException(
            status_code=503,
            detail=(
                "DocLens login is not configured."
            ),
        )

    return (
        email,
        password_hash,
        session_secret,
    )


def _verify_password(
    password: str,
    encoded_hash: str,
):
    try:
        salt_hex, digest_hex = (
            encoded_hash.split(
                "$",
                1,
            )
        )

        salt = bytes.fromhex(
            salt_hex
        )

        expected = bytes.fromhex(
            digest_hex
        )
    except (
        ValueError,
        TypeError,
    ):
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(
            "utf-8"
        ),
        salt,
        PASSWORD_HASH_ITERATIONS,
    )

    return hmac.compare_digest(
        actual,
        expected,
    )


def _create_session_token(
    email: str,
    secret: str,
):
    timestamp = str(
        int(
            time.time()
        )
    )

    payload = (
        f"{email}:{timestamp}"
    )

    signature = hmac.new(
        secret.encode(
            "utf-8"
        ),
        payload.encode(
            "utf-8"
        ),
        hashlib.sha256,
    ).hexdigest()

    return (
        f"{timestamp}.{signature}"
    )


def _session_is_valid(
    token: str | None,
):
    if not token:
        return False

    try:
        (
            expected_email,
            _,
            session_secret,
        ) = _get_auth_config()

        (
            timestamp_text,
            signature,
        ) = token.split(
            ".",
            1,
        )

        timestamp = int(
            timestamp_text
        )

        now = int(
            time.time()
        )

        age = (
            now - timestamp
        )

        if (
            age < 0
            or
            age >
            AUTH_MAX_AGE_SECONDS
        ):
            return False

        payload = (
            f"{expected_email}:"
            f"{timestamp}"
        )

        expected_signature = (
            hmac.new(
                session_secret.encode(
                    "utf-8"
                ),
                payload.encode(
                    "utf-8"
                ),
                hashlib.sha256,
            )
            .hexdigest()
        )

        return hmac.compare_digest(
            signature,
            expected_signature,
        )

    except Exception:
        return False


def require_auth(
    request: Request,
):
    token = request.cookies.get(
        AUTH_COOKIE_NAME
    )

    if not _session_is_valid(
        token
    ):
        raise HTTPException(
            status_code=401,
            detail=(
                "Authentication required."
            ),
        )

    return True


@app.post(
    "/api/auth/login"
)
def doclens_login(
    payload: DocLensLoginRequest,
    response: Response,
):
    (
        expected_email,
        password_hash,
        session_secret,
    ) = _get_auth_config()

    supplied_email = (
        payload.email
        .strip()
        .lower()
    )

    valid_email = (
        hmac.compare_digest(
            supplied_email,
            expected_email,
        )
    )

    valid_password = (
        _verify_password(
            payload.password,
            password_hash,
        )
    )

    if not (
        valid_email
        and
        valid_password
    ):
        raise HTTPException(
            status_code=401,
            detail=(
                "Invalid email or password."
            ),
        )

    session_token = (
        _create_session_token(
            expected_email,
            session_secret,
        )
    )

    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=session_token,
        max_age=(
            AUTH_MAX_AGE_SECONDS
        ),
        httponly=True,
        secure=bool(
            os.getenv(
                "VERCEL"
            )
        ),
        samesite="lax",
        path="/",
    )

    return {
        "ok": True,
    }


@app.get(
    "/api/auth/session"
)
def doclens_session(
    request: Request,
):
    token = request.cookies.get(
        AUTH_COOKIE_NAME
    )

    return {
        "authenticated":
            _session_is_valid(
                token
            ),
    }


@app.post(
    "/api/auth/logout"
)
def doclens_logout(
    response: Response,
):
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
    )

    return {
        "ok": True,
    }


# ============================================================
# STRUCTURED DATA MODELS
# ============================================================


class InvoiceData(BaseModel):
    number: Optional[str] = None
    date: Optional[str] = None
    order_date: Optional[str] = None
    po_number: Optional[str] = None


class PartyData(BaseModel):
    name: Optional[str] = None

    contact: Optional[str] = None

    address: Optional[str] = None

    raw_section: Optional[str] = None

    email: Optional[str] = None

    phone: Optional[str] = None

    country: Optional[str] = None


class LineItem(BaseModel):
    part_number: Optional[str] = None

    description: Optional[str] = None

    material: Optional[str] = None

    net_weight_kg: Optional[float] = None

    hs_code: Optional[str] = None

    india_hsn: Optional[str] = None

    india_hsn_code: Optional[str] = None

    country_of_origin: Optional[str] = None

    quantity: Optional[int] = None

    currency_symbol: Optional[str] = None

    unit_price: Optional[float] = None

    position_price: Optional[float] = None


class ProductData(BaseModel):
    line_items: list[LineItem] = Field(
        default_factory=list
    )


class ShipmentData(BaseModel):
    package_dimensions: Optional[str] = None

    package_weight_kg: Optional[float] = None

    net_weight_kg: Optional[float] = None

    total_quantity: Optional[int] = None

    total_amount: Optional[float] = None

    currency: Optional[str] = None

    exchange_rate: Optional[float] = None

    awb_number: Optional[str] = None

    shipping_bill_number: Optional[str] = None

    shipping_bill_date: Optional[str] = None

    rodtep_yes_no: Optional[str] = None

    rodtep_total_line_items: Optional[int] = None

    rodtep_claimed_line_items: Optional[int] = None

    freight: Optional[float] = None

    insurance: Optional[float] = None

    commission: Optional[float] = None

    discount: Optional[float] = None

    packing_charges: Optional[float] = None

    package_count: Optional[int] = None

    state_origin: Optional[str] = None

    district_origin: Optional[str] = None


class CompanyData(BaseModel):
    iec: Optional[str] = None
    gstin: Optional[str] = None


class BankData(BaseModel):
    code: Optional[str] = Field(
        default=None,
        description=(
            "Bank AD Code only. "
            "Do not put SWIFT/BIC here."
        ),
    )

    account_number: Optional[str] = None

    ifsc: Optional[str] = None

    swift_code: Optional[str] = None


class ExtractedData(BaseModel):
    invoice: InvoiceData = Field(
        default_factory=InvoiceData
    )

    exporter: PartyData = Field(
        default_factory=PartyData
    )

    importer: PartyData = Field(
        default_factory=PartyData
    )

    consignee: PartyData = Field(
        default_factory=PartyData
    )

    sold_to: PartyData = Field(
        default_factory=PartyData
    )

    product: ProductData = Field(
        default_factory=ProductData
    )

    shipment: ShipmentData = Field(
        default_factory=ShipmentData
    )

    company: CompanyData = Field(
        default_factory=CompanyData
    )

    bank: BankData = Field(
        default_factory=BankData
    )


# ============================================================
# LOCAL PDF TEXT EXTRACTION
#
# ZERO GEMINI TOKENS
# ============================================================


def extract_pdf_text_locally(
    pdf_bytes: bytes,
) -> str:

    try:

        reader = PdfReader(
            io.BytesIO(pdf_bytes)
        )

        pages = []

        for page_number, page in enumerate(
            reader.pages,
            start=1,
        ):

            try:

                page_text = (
                    page.extract_text()
                    or ""
                )

            except Exception:

                page_text = ""

            page_text = page_text.strip()

            if page_text:

                pages.append(
                    (
                        f"\n--- PAGE {page_number} ---\n"
                        f"{page_text}"
                    )
                )

        return "\n".join(
            pages
        ).strip()

    except Exception as exc:

        print(
            f"Local PDF reading failed: {exc}"
        )

        return ""


# ============================================================
# CHECK IF PDF CONTAINS USABLE TEXT
# ============================================================


def has_usable_invoice_text(
    text: str,
) -> bool:

    if not text:

        return False

    if len(text) < 200:

        return False

    lowered = text.lower()

    invoice_signals = [
        "invoice",
        "shipper",
        "exporter",
        "consignee",
        "ship to",
        "purchase order",
        "goods description",
        "unit price",
        "position price",
        "packaging",
        "total",
    ]

    matches = sum(
        1
        for signal in invoice_signals
        if signal in lowered
    )

    return matches >= 2


# ============================================================
# DOCFLOW LOCAL-ONLY EXTRACTION V2
# ============================================================


def extract_pdf_layout_locally(pdf_bytes: bytes) -> list[str]:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text(extraction_mode="layout") or "")
        except Exception:
            pages.append("")
    return pages


def _extract_invoice_local_only(pdf_bytes: bytes):
    invoice_text = extract_pdf_text_locally(pdf_bytes)
    if not invoice_text.strip():
        raise HTTPException(status_code=422, detail="No readable text found in the PDF. Please upload a text-based commercial invoice.")
    # Keep the fast path and its original output unchanged.
    original = parse_invoice_locally(invoice_text)
    if known_complete(invoice_text, original):
        data = original
    else:
        data = recover_invoice(invoice_text, extract_pdf_layout_locally(pdf_bytes), base=original)
    candidate = ExtractedData.model_validate(data)
    if not candidate.product.line_items:
        raise HTTPException(status_code=422, detail="No reliable product rows could be extracted locally. Check that the PDF is a readable commercial invoice with identifiable product descriptions.")
    mode = "local_parser" if known_complete(invoice_text, original) and data == original else "local_parser_partial"
    print("DOCFLOW LOCAL EXTRACTION:", mode, "products:", len(candidate.product.line_items))
    return candidate, invoice_text, mode


async def smart_extract_invoice(pdf_bytes: bytes):
    return await asyncio.to_thread(_extract_invoice_local_only, pdf_bytes)


# ============================================================
# MISSING FIELD HELPERS
# ============================================================


def is_missing(
    value,
):

    if value is None:

        return True

    if isinstance(
        value,
        str,
    ):

        return value.strip() == ""

    return False


def build_missing_fields(
    data: ExtractedData,
):

    missing = []

    important_fields = [
        (
            "invoice.number",
            data.invoice.number,
        ),
        (
            "invoice.date",
            data.invoice.date,
        ),
        (
            "invoice.po_number",
            data.invoice.po_number,
        ),
        (
            "consignee.name",
            data.consignee.name,
        ),
        (
            "consignee.raw_section",
            (
                data.consignee.raw_section
                or data.consignee.address
            ),
        ),
        (
            "shipment.package_dimensions",
            data.shipment.package_dimensions,
        ),
        (
            "shipment.package_weight_kg",
            data.shipment.package_weight_kg,
        ),
        (
            "shipment.exchange_rate",
            data.shipment.exchange_rate,
        ),
        (
            "shipment.awb_number",
            data.shipment.awb_number,
        ),
        (
            "shipment.shipping_bill_number",
            data.shipment.shipping_bill_number,
        ),
    ]

    for field_name, value in important_fields:

        if is_missing(
            value
        ):

            missing.append(
                field_name
            )

    for index, item in enumerate(
        data.product.line_items
    ):

        fields = [
            (
                "part_number",
                item.part_number,
            ),
            (
                "description",
                item.description,
            ),
            (
                "material",
                item.material,
            ),
            (
                "net_weight_kg",
                item.net_weight_kg,
            ),
            (
                "hs_code",
                item.hs_code,
            ),
            (
                "country_of_origin",
                item.country_of_origin,
            ),
            (
                "quantity",
                item.quantity,
            ),
            (
                "unit_price",
                item.unit_price,
            ),
            (
                "position_price",
                item.position_price,
            ),
        ]

        for field_name, value in fields:

            if is_missing(
                value
            ):

                missing.append(
                    (
                        f"product.line_items"
                        f"[{index}]."
                        f"{field_name}"
                    )
                )

    return missing


# ============================================================
# API STATUS
# ============================================================


@app.get("/api")
def api_home():

    return {
        "service": "DocPort",
        "status": "online",
        "version": "3.0.0",

        "gemini_configured": False,
        "gemini_model": None,

        "primary_extraction": (
            "local_parser"
        ),

        "fallback_extraction": (
            "local_layout_parser"
        ),
    }


@app.get("/api/health")
def api_health():

    return {
        "ok": True,
        "service": "DocPort",
        "version": "3.0.0",
    }


# ============================================================
# PDF EXTRACTION ENDPOINT
# ============================================================


@app.post(
    "/api/invoices/extract",
    dependencies=[Depends(require_auth)],
)
async def extract_invoice(
    file: UploadFile = File(...),
):

    filename = (
        file.filename
        or "invoice.pdf"
    )

    is_pdf = (
        file.content_type
        == "application/pdf"
        or filename.lower().endswith(
            ".pdf"
        )
    )

    if not is_pdf:

        raise HTTPException(
            status_code=400,
            detail=(
                "Only PDF commercial invoices "
                "are supported."
            ),
        )

    pdf_bytes = await file.read()

    if not pdf_bytes:

        raise HTTPException(
            status_code=400,
            detail=(
                "The uploaded PDF is empty."
            ),
        )

    if len(pdf_bytes) > (
        50 * 1024 * 1024
    ):

        raise HTTPException(
            status_code=413,
            detail=(
                "The PDF must be "
                "50 MB or smaller."
            ),
        )

    try:

        (
            extracted,
            local_text,
            extraction_mode,
        ) = await smart_extract_invoice(
            pdf_bytes
        )

        product_count = len(
            extracted.product.line_items
        )

        if product_count == 0:

            raise HTTPException(
                status_code=422,
                detail=(
                    "No product line items "
                    "were detected."
                ),
            )

        print(
            (
                "Extraction completed: "
                f"{filename}"
            )
        )

        print(
            (
                "Extraction mode: "
                f"{extraction_mode}"
            )
        )

        return {
            "filename":
                filename,

            "extracted":
                extracted.model_dump(),

            "missing_fields":
                build_missing_fields(
                    extracted
                ),

            # Keep existing DocPort compatibility.
            "raw_text":
                local_text,

            # Extra debugging/info field.
            "extraction_mode":
                extraction_mode,
        }

    except HTTPException:

        raise

    except Exception as exc:

        print(
            (
                "DocPort extraction failed: "
                f"{exc}"
            )
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Invoice extraction failed: "
                f"{exc}"
            ),
        )


# ============================================================
# EXISTING EXCEL GENERATION
#
# IMPORTANT:
#
# Nothing here changes your Excel layout.
#
# Existing:
#
# backend/field_mapping.py
# backend/excel_generator.py
# backend/templates/ExportFlow_Master_Template.xlsx
#
# remain responsible for your six-sheet workbook.
# ============================================================


@app.post(
    "/api/documents/generate",
    dependencies=[Depends(require_auth)],
)
async def generate_document(
    payload: dict,
):

    try:

        output_path = Path(
            generate_excel(
                payload
            )
        )

        if not output_path.exists():

            raise FileNotFoundError(
                (
                    "Excel workbook "
                    "was not generated."
                )
            )

        return FileResponse(
            path=str(
                output_path
            ),

            media_type=(
                "application/"
                "vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),

            filename=(
                output_path.name
            ),

            background=BackgroundTask(
                lambda:
                output_path.unlink(
                    missing_ok=True
                )
            ),
        )

    except Exception as exc:

        print(
            (
                "DocPort Excel generation failed: "
                f"{exc}"
            )
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Excel generation failed: "
                f"{exc}"
            ),
        )

@app.post("/api/documents/generate-pdf", dependencies=[Depends(require_auth)])
def generate_pdf_document(payload: dict):
    from pdf_export import workbook_to_pdf
    from tempfile import TemporaryDirectory
    from urllib.parse import quote
    try:
        with TemporaryDirectory(prefix="docflow-pdf-") as temp_dir:
            output_path = Path(generate_excel(payload, output_dir=temp_dir))
            if not output_path.is_file():
                raise FileNotFoundError("Generated workbook missing")
            pdf = workbook_to_pdf(output_path)
            if not pdf.startswith(b"%PDF-"):
                raise ValueError("Invalid PDF output")
            return Response(content=pdf, media_type="application/pdf", headers={
                "Content-Disposition": "attachment; filename*=UTF-8''" + quote(output_path.with_suffix('.pdf').name, safe=''),
                "Cache-Control": "no-store",
            })
    except Exception:
        import logging
        logging.getLogger(__name__).exception("PDF export failed")
        raise HTTPException(status_code=500, detail="PDF generation failed.")
