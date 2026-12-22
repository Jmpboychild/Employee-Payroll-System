import re
from datetime import datetime


class ValidationError(Exception):
    """Custom exception for invalid user input."""
    pass


def validate_non_empty(value: str, field_name: str) -> str:
    if not value or not str(value).strip():
        raise ValidationError(f"{field_name} cannot be empty.")
    return str(value).strip()


def validate_email(email: str) -> str:
    email = validate_non_empty(email, "Email address")
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        raise ValidationError("Invalid email address format.")
    return email


def validate_phone(phone: str) -> str:
    phone = validate_non_empty(phone, "Telephone number")
    cleaned = re.sub(r"[\s\-\(\)]", "", phone)
    if not re.match(r"^\+?[0-9]{7,15}$", cleaned):
        raise ValidationError("Telephone number must contain 7 to 15 digits (optional leading +).")
    return phone


def validate_date(date_str: str, field_name: str) -> str:
    date_str = validate_non_empty(date_str, field_name)
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        raise ValidationError(f"{field_name} must be in YYYY-MM-DD format.")


def validate_positive_float(value, field_name: str, allow_zero: bool = True) -> float:
    try:
        num = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{field_name} must be a valid number.")
    if allow_zero and num < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    if not allow_zero and num <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")
    return round(num, 2)


def validate_pay_month(pay_month: str) -> str:
    pay_month = validate_non_empty(pay_month, "Pay month")
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", pay_month):
        raise ValidationError("Pay month must be in YYYY-MM format (e.g., 2026-12).")
    return pay_month
