import re
import json
from typing import Optional

from platforms.base import BasePlatform
from .worker import RubikaWorker


class RubikaPlatform(BasePlatform):

    @property
    def name(self) -> str:
        return "rubika"

    @property
    def display_name(self) -> str:
        return "روبیکا"

    def validate_link(self, link: str) -> bool:
        link = link.strip()
        patterns = [
            r"^@[\w]+$",
            r"^https?://rubika\.ir/joing/[\w]+$",
            r"^https?://rubika\.ir/joinc/[\w]+$",
            r"^https?://rubika\.ir/[\w]+$",
            r"^rubika\.ir/[\w/]+$",
            r"^[\w]+$",
        ]
        return any(re.match(p, link) for p in patterns)

    async def start_auth(self, phone_number: str) -> dict:
        worker = RubikaWorker()
        return worker.send_code(phone_number)

    async def verify_code(self, phone_number: str, code: str, auth_data: dict) -> dict:
        worker = RubikaWorker()
        return worker.verify_code(
            phone_number=phone_number,
            code=code,
            phone_code_hash=auth_data["phone_code_hash"]
        )

    async def join_target(self, session_data: dict, target_link: str) -> dict:
        if isinstance(session_data, str):
            session_data = json.loads(session_data)

        worker = RubikaWorker()
        return worker.join(session_data, target_link)

    async def check_membership(self, session_data: dict, target_link: str) -> bool:
        return False

    async def get_target_info(self, session_data: dict, target_link: str) -> Optional[dict]:
        if isinstance(session_data, str):
            session_data = json.loads(session_data)

        worker = RubikaWorker()
        return worker.get_info(session_data, target_link)