from abc import ABC, abstractmethod
from typing import Optional


class BasePlatform(ABC):
    """کلاس پایه برای همه پلتفرم‌ها - هر پلتفرم جدید باید این را پیاده‌سازی کند"""

    @property
    @abstractmethod
    def name(self) -> str:
        """نام یکتای پلتفرم مثل 'bale', 'telegram'"""
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """نام نمایشی فارسی"""
        pass

    @abstractmethod
    async def start_auth(self, phone_number: str) -> dict:
        """شروع احراز هویت - ارسال کد"""
        pass

    @abstractmethod
    async def verify_code(self, phone_number: str, code: str, auth_data: dict) -> dict:
        """تایید کد و دریافت سشن"""
        pass

    @abstractmethod
    async def join_target(self, session_data: dict, target_link: str) -> dict:
        """عضویت در گروه/کانال"""
        pass

    @abstractmethod
    async def check_membership(self, session_data: dict, target_link: str) -> bool:
        """بررسی عضویت"""
        pass

    @abstractmethod
    def validate_link(self, link: str) -> bool:
        """اعتبارسنجی لینک"""
        pass

    @abstractmethod
    async def get_target_info(self, session_data: dict, target_link: str) -> Optional[dict]:
        """دریافت اطلاعات گروه/کانال"""
        pass