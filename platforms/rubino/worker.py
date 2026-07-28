import asyncio
from typing import Optional, Tuple

from rubinobot import Client as RubinoClient


class RubinoWorker:
    """ورکر روبینو - متدها دقیقاً مطابق کد تست‌شده"""

    @staticmethod
    def _run_async(coro):
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    return pool.submit(asyncio.run, coro).result()
            else:
                return loop.run_until_complete(coro)
        except RuntimeError:
            return asyncio.run(coro)

    def resolve_profile(self, auth: str, target: str) -> Tuple[Optional[str], Optional[dict], Optional[str]]:
        """
        یوزرنیم یا profile_id بگیر، اطلاعات کامل برگردون.
        خروجی: (profile_id, profile_info_dict, error_message)
        """
        target = target.strip()
        if target.startswith("@"):
            target = target[1:]
        if "/" in target:
            target = target.rstrip("/").split("/")[-1]

        client = RubinoClient(auth=auth, timeout=20)

        # اگه profile_id مستقیم باشه
        if len(target) > 20:
            try:
                raw = self._run_async(client.get_profile_info(target_profile_id=target))
                profile = raw.get("data", {}).get("profile")
                if profile:
                    info = self._build_profile_info(profile, raw)
                    return profile["id"], info, None
            except Exception as e:
                return None, None, f"خطا: {str(e)}"

        # یوزرنیم
        try:
            raw = self._run_async(client.is_exist_username(username=target))
        except Exception as e:
            return None, None, f"خطای اتصال: {str(e)}"

        data = raw.get("data", {})
        if not data.get("exist", False):
            return None, None, f"یوزرنیم @{target} در روبینو پیدا نشد!"

        profile = data.get("profile", {})
        profile_id = profile.get("id")
        if not profile_id:
            return None, None, "profile_id استخراج نشد!"

        # اطلاعات کامل‌تر
        try:
            detail_raw = self._run_async(client.get_profile_info(target_profile_id=profile_id))
            detail_data = detail_raw.get("data", {})
            detail_profile = detail_data.get("profile", profile)
            info = self._build_profile_info(detail_profile, detail_raw)
            return profile_id, info, None
        except:
            info = self._build_profile_info(profile, raw)
            return profile_id, info, None

    @staticmethod
    def _build_profile_info(profile: dict, raw: dict = None) -> dict:
        data = raw.get("data", {}) if raw else {}
        return {
            "id": profile.get("id"),
            "name": profile.get("name", "نامشخص"),
            "username": profile.get("username", ""),
            "bio": profile.get("bio", ""),
            "followers": profile.get("follower_count", 0),
            "followings": profile.get("following_count", 0),
            "posts": profile.get("post_count", 0),
            "is_followed": data.get("in_following_list", False),
            "photo": profile.get("full_thumbnail_url", ""),
        }

    def get_my_profile_id(self, auth: str) -> Optional[str]:
        client = RubinoClient(auth=auth, timeout=20)
        raw = self._run_async(client.get_me())
        return raw.get("data", {}).get("profile", {}).get("id")

    def follow(self, auth: str, target: str) -> dict:
        profile_id, info, err = self.resolve_profile(auth, target)

        if err:
            return {"success": False, "error": err}
        if not profile_id:
            return {"success": False, "error": "پروفایل پیدا نشد!"}

        my_pid = self.get_my_profile_id(auth)

        client = RubinoClient(auth=auth, timeout=20)
        raw = self._run_async(client.follow(followee_id=profile_id, profile_id=my_pid))

        if raw.get("status") == "OK":
            return {
                "success": True,
                "title": info.get("name", "نامشخص") if info else "نامشخص",
                "profile_info": info
            }

        status_det = raw.get("status_det", "نامشخص")
        if "ALREADY" in str(status_det).upper():
            return {
                "success": True,
                "title": info.get("name", "نامشخص") if info else "نامشخص",
                "profile_info": info
            }

        return {"success": False, "error": f"خطا: {status_det}"}

    def unfollow(self, auth: str, target: str) -> dict:
        profile_id, info, err = self.resolve_profile(auth, target)

        if err:
            return {"success": False, "error": err}
        if not profile_id:
            return {"success": False, "error": "پروفایل پیدا نشد!"}

        my_pid = self.get_my_profile_id(auth)

        client = RubinoClient(auth=auth, timeout=20)
        raw = self._run_async(client.un_follow(followee_id=profile_id, profile_id=my_pid))

        if raw.get("status") == "OK":
            return {"success": True, "title": info.get("name", "نامشخص") if info else "نامشخص"}

        return {"success": False, "error": f"خطا: {raw.get('status_det', 'نامشخص')}"}