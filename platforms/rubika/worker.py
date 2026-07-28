from typing import Optional, Tuple
from pyrubi.methods import Methods as RubikaMethod
from pyrubi.crypto import Cryption


class RubikaWorker:
    """ورکر روبیکا - متدها دقیقاً مطابق کد تست‌شده"""

    @staticmethod
    def _get_tmp_methods():
        return RubikaMethod(
            sessionData={}, platform="web", apiVersion=6,
            proxy=None, timeOut=10, showProgressBar=False
        )

    @staticmethod
    def _get_methods(session_data: dict):
        return RubikaMethod(
            sessionData=session_data, platform="web", apiVersion=6,
            proxy=None, timeOut=10, showProgressBar=False
        )

    @staticmethod
    def _extract_info(response: dict) -> Optional[dict]:
        if "channel" in response:
            c = response["channel"]
            return {
                "guid": c["channel_guid"],
                "title": c.get("channel_title", c.get("title", "نامشخص")),
                "type": "کانال",
                "members": c.get("count_members", "?")
            }
        elif "group" in response:
            g = response["group"]
            return {
                "guid": g["group_guid"],
                "title": g.get("group_title", g.get("title", "نامشخص")),
                "type": "گروه",
                "members": g.get("count_members", "?")
            }
        elif "user" in response:
            return {
                "guid": None,
                "title": response["user"].get("first_name", ""),
                "type": "کاربر",
                "members": None
            }
        return None

    @staticmethod
    def _check_result(result: dict) -> Tuple[str, bool]:
        if not isinstance(result, dict):
            return "خطای نامشخص", False

        if "chat_update" in result:
            title = result.get("chat_update", {}).get("chat", {}).get("abs_object", {}).get("title", "")
            return f"عضو «{title}» شدی!", True

        if "channel" in result or "group" in result:
            return "عضو شدی!", True

        sd = result.get("status_det", "")
        if sd:
            if "ALREADY" in sd:
                return "قبلاً عضو هستی!", True
            elif "TOO" in sd:
                return "درخواست زیاد! کمی صبر کن.", False
            else:
                return f"خطا: {sd}", False

        return "نتیجه نامشخص", False

    def send_code(self, phone_number: str) -> dict:
        phone_number = phone_number.replace("+", "").replace(" ", "")
        if phone_number.startswith("98"):
            phone_number = "0" + phone_number[2:]

        tmp = self._get_tmp_methods()
        result = tmp.sendCode(phoneNumber=phone_number)
        pch = result.get("phone_code_hash")

        if not pch:
            if result.get("status") == "SendPassKey":
                raise ValueError("این شماره رمز دوم دارد. فعلاً پشتیبانی نمی‌شود.")
            raise ValueError(f"خطا در ارسال کد: {result}")

        return {
            "phone_code_hash": pch,
            "phone_number": phone_number
        }

    def verify_code(self, phone_number: str, code: str, phone_code_hash: str) -> dict:
        tmp = self._get_tmp_methods()
        sr = tmp.signIn(
            phoneNumber=phone_number,
            phoneCodeHash=phone_code_hash,
            phoneCode=code
        )

        if sr.get("status") != "OK":
            raise ValueError("کد تایید اشتباه است!")

        auth = Cryption.decryptRsaOaep(sr["private_key"], sr["auth"])

        # ثبت دستگاه
        try:
            session_data = {
                "auth": auth,
                "private_key": sr["private_key"],
                "user": sr.get("user", {})
            }
            methods = self._get_methods(session_data)
            methods.registerDevice(deviceModel="pyrubi-platform")
        except:
            pass

        user = sr.get("user", {})

        return {
            "auth": auth,
            "private_key": sr["private_key"],
            "user_id": user.get("user_guid", ""),
            "name": user.get("first_name", "") + " " + user.get("last_name", ""),
            "username": user.get("username", ""),
            "user": user
        }

    def join(self, session_data: dict, target: str) -> dict:
        methods = self._get_methods(session_data)
        target = target.strip()
        chat_info = None

        try:
            # لینک دعوت
            if "joing" in target or "joinc" in target:
                try:
                    preview = methods.chatPreviewByJoinLink(target)
                    chat_info = self._extract_info(preview)
                except:
                    pass

                result = methods.joinChat(guidOrLink=target)
                msg, ok = self._check_result(result)
                return {
                    "success": ok,
                    "title": chat_info["title"] if chat_info else "نامشخص",
                    "error": None if ok else msg
                }

            # یوزرنیم با @
            if target.startswith("@"):
                target_clean = target[1:].strip()
            elif "rubika.ir/" in target and "join" not in target:
                target_clean = target.rstrip("/").split("/")[-1].strip()
            else:
                target_clean = None

            if target_clean:
                info_response = methods.getChatInfoByUsername(username=target_clean)
                info = self._extract_info(info_response)

                if not info:
                    return {"success": False, "error": "پیدا نشد!"}
                if info["type"] == "کاربر":
                    return {"success": False, "error": f"«{info['title']}» کاربر است، نه گروه/کانال!"}

                chat_info = info
                result = methods.joinChat(guidOrLink=info["guid"])
                msg, ok = self._check_result(result)
                return {
                    "success": ok,
                    "title": chat_info["title"],
                    "error": None if ok else msg
                }

            # بدون @ - اول یوزرنیم چک کن بعد guid
            try:
                info_response = methods.getChatInfoByUsername(username=target)
                info = self._extract_info(info_response)
                if info and info["type"] != "کاربر" and info["guid"]:
                    result = methods.joinChat(guidOrLink=info["guid"])
                    msg, ok = self._check_result(result)
                    return {
                        "success": ok,
                        "title": info["title"],
                        "error": None if ok else msg
                    }
            except:
                pass

            result = methods.joinChat(guidOrLink=target)
            msg, ok = self._check_result(result)
            return {
                "success": ok,
                "title": "نامشخص",
                "error": None if ok else msg
            }

        except Exception as e:
            err = str(e)
            if "ALREADY" in err.upper():
                return {"success": True, "title": "نامشخص", "error": None}
            return {"success": False, "error": err}

    def get_info(self, session_data: dict, target: str) -> Optional[dict]:
        methods = self._get_methods(session_data)
        target = target.strip()

        try:
            if target.startswith("@"):
                target_clean = target[1:]
            elif "rubika.ir/" in target and "join" not in target:
                target_clean = target.rstrip("/").split("/")[-1]
            else:
                target_clean = target

            info_response = methods.getChatInfoByUsername(username=target_clean)
            info = self._extract_info(info_response)
            return info
        except:
            return None