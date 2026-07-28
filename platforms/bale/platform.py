import re
import json
from typing import Optional

from platforms.base import BasePlatform
from .worker import BaleWorker


class BalePlatform(BasePlatform):

    @property
    def name(self) -> str:
        return "bale"

    @property
    def display_name(self) -> str:
        return "بله"

    def validate_link(self, link: str) -> bool:
        link = link.strip()
        patterns = [
            r"^@[\w]+$",
            r"^https?://ble\.ir/join/[\w]+$",
            r"^ble\.ir/join/[\w]+$",
            r"^https?://ble\.ir/[\w]+$",
            r"^ble\.ir/[\w]+$",
            r"^\d+$",
            r"^\d+\|\d+$",
        ]
        return any(re.match(p, link) for p in patterns)

    async def start_auth(self, phone_number: str) -> dict:
        worker = BaleWorker()
        result = await worker.send_code(phone_number)
        return result

    async def verify_code(self, phone_number: str, code: str, auth_data: dict) -> dict:
        worker = BaleWorker()
        result = await worker.verify_code(
            transaction_hash=auth_data["transaction_hash"],
            code=code
        )
        return result

    async def join_target(self, session_data: dict, target_link: str) -> dict:
        if isinstance(session_data, str):
            session_data = json.loads(session_data)

        worker = BaleWorker()
        result = await worker.join(
            jwt_token=session_data["jwt"],
            user_id=session_data["user_id"],
            target=target_link
        )
        return result

    async def check_membership(self, session_data: dict, target_link: str) -> bool:
        # در آینده پیاده‌سازی دقیق‌تر
        return False

    async def get_target_info(self, session_data: dict, target_link: str) -> Optional[dict]:
        if isinstance(session_data, str):
            session_data = json.loads(session_data)

        worker = BaleWorker()
        return await worker.get_info(
            jwt_token=session_data["jwt"],
            user_id=session_data["user_id"],
            target=target_link
        )