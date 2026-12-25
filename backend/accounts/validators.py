import re


def clean_text(value):
    return re.sub(r'\s+', ' ', str(value or '').strip())


def to_username_key(full_name):
    return clean_text(full_name).lower()


def validate_mobile_number(raw_mobile):
    """
    Normalizes and validates an Indian 10-digit mobile number.
    Accepts optional spaces, dashes, leading 0, or +91/91 prefix.
    Returns (is_valid, normalized_or_error).
    """
    if not isinstance(raw_mobile, str):
        return False, 'Please enter your mobile number.'

    digits = re.sub(r'[\s\-()]', '', raw_mobile)
    if digits.startswith('+91'):
        digits = digits[3:]
    elif len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith('0'):
        digits = digits[1:]

    if not re.match(r'^[6-9]\d{9}$', digits):
        return False, 'Enter a valid 10-digit mobile number starting with 6, 7, 8, or 9.'

    return True, digits
