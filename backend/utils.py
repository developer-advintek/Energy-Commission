"""
ST Energy Commission - Utility Functions
"""
import uuid
import qrcode
import io
import base64
from datetime import datetime, timezone
from typing import Optional


def generate_uuid() -> str:
    """Generate a unique identifier"""
    return str(uuid.uuid4())


def generate_application_number(prefix: str = "APP") -> str:
    """Generate a unique application number"""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    unique_id = str(uuid.uuid4())[:8].upper()
    return f"{prefix}-{timestamp}-{unique_id}"


def generate_docket_number() -> str:
    """Generate a unique docket number for exam booking"""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    unique_id = str(uuid.uuid4())[:6].upper()
    return f"DOC-{timestamp}-{unique_id}"


def generate_certificate_number(cert_type: str = "COMP") -> str:
    """Generate a unique certificate number"""
    year = datetime.now(timezone.utc).strftime("%Y")
    unique_id = str(uuid.uuid4())[:8].upper()
    return f"ST-{cert_type}-{year}-{unique_id}"


def generate_qr_code(data: str) -> str:
    """Generate a QR code and return as base64 string"""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def format_currency(amount: float, currency: str = "RM") -> str:
    """Format amount as currency string"""
    return f"{currency} {amount:,.2f}"


def calculate_expiry_date(issue_date: datetime, validity_months: int = 12) -> datetime:
    """Calculate certificate expiry date"""
    year = issue_date.year + (issue_date.month + validity_months - 1) // 12
    month = (issue_date.month + validity_months - 1) % 12 + 1
    day = min(issue_date.day, [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return datetime(year, month, day, tzinfo=timezone.utc)


def is_certificate_valid(expiry_date: datetime) -> bool:
    """Check if a certificate is still valid"""
    return datetime.now(timezone.utc) < expiry_date


def can_renew_certificate(expiry_date: datetime, renewal_window_days: int = 60) -> bool:
    """Check if certificate is within renewal window"""
    now = datetime.now(timezone.utc)
    renewal_start = expiry_date - timedelta(days=renewal_window_days)
    return now >= renewal_start


def serialize_datetime(dt: Optional[datetime]) -> Optional[str]:
    """Serialize datetime to ISO format string"""
    if dt is None:
        return None
    return dt.isoformat()


def deserialize_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    """Deserialize ISO format string to datetime"""
    if dt_str is None:
        return None
    return datetime.fromisoformat(dt_str)


from datetime import timedelta


# Exam fee structure based on Gas Supply Regulations 1997
EXAM_FEES = {
    "gas_engineer": {"exam": 150.0, "registration": 150.0},
    "gas_engineer_supervisor": {"exam": 100.0, "registration": 100.0},
    "gas_fitter_i": {"exam": 50.0, "registration": 50.0},
    "gas_fitter_ii": {"exam": 50.0, "registration": 50.0},
    "gas_fitter_iii": {"exam": 50.0, "registration": 50.0},
}


def get_exam_fee(competency_class: str) -> dict:
    """Get exam and registration fees for a competency class"""
    return EXAM_FEES.get(competency_class, {"exam": 0.0, "registration": 0.0})
