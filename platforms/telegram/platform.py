import json
import re
from typing import Optional

from platforms.base import BasePlatform
from .worker import TelegramWorker


class TelegramPlatform(BasePlatform):

    @property
    def name(self) -> str:
        return "telegram"

    @property
    def display_name(self) -> str:
        return "تلگرام"

    def validate_link(self, link: str) -> bool:
        link = link.strip()
        patterns = [
            r"^@[\w]{4,}$",
            r"^[\w]{5,}$",
            r"^https?://t\.me/[\w/+\-]+$",
            r"^t\.me/[\w/+\-]+$",
        ]
        return any(re.match(p, link) for p in patterns)

    async def start_auth(self, phone_number: str) -> dict:
        return await TelegramWorker().send_code(phone_number)

    async def verify_code(self, phone_number: str, code: str, auth_data: dict) -> dict:
        return await TelegramWorker().verify_code(
            phone_number=phone_number,
            code=code,
            phone_code_hash=auth_data["phone_code_hash"],
        )

    async def join_target(self, session_data: dict, target_link: str) -> dict:
        if isinstance(session_data, str):
            session_data = json.loads(session_data)
        return await TelegramWorker().join(session_data["session"], target_link)

    async def check_membership(self, session_data: dict, target_link: str) -> bool:
        # بررسی ماندگاری عضویت در آینده پیاده‌سازی می‌شود.
        return False

    async def get_target_info(self, session_data: dict, target_link: str) -> Optional[dict]:
        if isinstance(session_data, str):
            session_data = json.loads(session_data)
        return await TelegramWorker().get_info(session_data["session"], target_link)
