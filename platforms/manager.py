from typing import Dict, Optional, List

from platforms.base import BasePlatform


class PlatformManager:
    """مدیریت مرکزی پلتفرم‌ها"""

    def __init__(self):
        self._platforms: Dict[str, BasePlatform] = {}

    def register(self, platform: BasePlatform):
        self._platforms[platform.name] = platform

    def get(self, name: str) -> Optional[BasePlatform]:
        return self._platforms.get(name)

    def all(self) -> List[BasePlatform]:
        return list(self._platforms.values())

    def names(self) -> List[str]:
        return list(self._platforms.keys())

    def choices(self):
        """برای فرم‌های SelectField"""
        return [(p.name, p.display_name) for p in self._platforms.values()]