import re
import bleach


def sanitize_input(text: str) -> str:
    if not text:
        return ""
    return bleach.clean(text.strip())


def is_valid_bale_link(link: str) -> bool:
    patterns = [
        r"^@[\w]+$",
        r"^https?://ble\.ir/[\w/]+$",
        r"^ble\.ir/[\w/]+$",
        r"^\d+$",
        r"^\d+\|\d+$",
    ]
    link = link.strip()
    return any(re.match(p, link) for p in patterns)


def format_coins(amount: int) -> str:
    return f"{amount:,}"