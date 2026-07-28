import re
import json
from typing import Optional

from platforms.base import BasePlatform
from .worker import RubinoWorker


class RubinoPlatform(BasePlatform):

    @property
    def name(self) -> str:
        return "rubino"

    @property
    def display_name(self) -> str:
        return "روبینو"

    def validate_link(self, link: str) -> bool:
        link = link.strip()
        patterns = [
            r"^@[\w]+$",
            r"^[\w]+$",
        ]
        return any(re.match(p, link) for p in patterns)

    async def start_auth(self, phone_number: str) -> dict:
        """روبینو auth ندارد - از روبیکا استفاده می‌کند"""
        raise NotImplementedError("روبینو احراز هویت جداگانه ندارد. از روبیکا استفاده کنید.")

    async def verify_code(self, phone_number: str, code: str, auth_data: dict) -> dict:
        raise NotImplementedError("روبینو احراز هویت جداگانه ندارد.")

    async def join_target(self, session_data: dict, target_link: str) -> dict:
        """فالو کردن پروفایل روبینو"""
        if isinstance(session_data, str):
            session_data = json.loads(session_data)

        worker = RubinoWorker()
        return worker.follow(
            auth=session_data["auth"],
            target=target_link
        )

    async def check_membership(self, session_data: dict, target_link: str) -> bool:
        return False

    async def get_target_info(self, session_data: dict, target_link: str) -> Optional[dict]:
        if isinstance(session_data, str):
            session_data = json.loads(session_data)

        worker = RubinoWorker()
        _, info, _ = worker.resolve_profile(
            auth=session_data["auth"],
            target=target_link
        )
        return info