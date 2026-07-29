"""ورکر اجرایی تلگرام بر پایه‌ی Telethon (MTProto)."""
import os
import re

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.functions.messages import ImportChatInviteRequest


class TelegramWorker:
    """همه‌ی عملیات تلگرام؛ کلید API فقط از محیط/تنظیمات خوانده می‌شود."""

    INVITE_RE = re.compile(
        r"(?:https?://)?(?:t\.me|telegram\.me)/(?:joinchat/|\+)([A-Za-z0-9_-]+)"
    )

    @staticmethod
    def _credentials():
        try:
            from flask import current_app
            return (
                current_app.config["TELEGRAM_API_ID"],
                current_app.config["TELEGRAM_API_HASH"],
            )
        except (RuntimeError, KeyError):
            return (
                int(os.environ.get("TELEGRAM_API_ID", 0)),
                os.environ.get("TELEGRAM_API_HASH", ""),
            )

    @staticmethod
    def _normalize_phone(phone_number: str) -> str:
        phone_number = phone_number.strip().replace(" ", "").replace("-", "")
        if phone_number.startswith("00"):
            phone_number = "+" + phone_number[2:]
        elif phone_number.startswith("0"):
            phone_number = "+98" + phone_number[1:]
        elif not phone_number.startswith("+"):
            phone_number = "+" + phone_number
        return phone_number

    def _client(self, session: str = "") -> TelegramClient:
        api_id, api_hash = self._credentials()
        if not api_id or not api_hash:
            raise ValueError("کلید API تلگرام تنظیم نشده است (TELEGRAM_API_ID / TELEGRAM_API_HASH).")
        return TelegramClient(StringSession(session), api_id, api_hash)

    async def send_code(self, phone_number: str) -> dict:
        phone_number = self._normalize_phone(phone_number)
        client = self._client()
        await client.connect()
        try:
            result = await client.send_code_request(phone_number)
            return {
                "phone_code_hash": result.phone_code_hash,
                "phone_number": phone_number,
            }
        finally:
            await client.disconnect()

    async def verify_code(self, phone_number: str, code: str, phone_code_hash: str) -> dict:
        client = self._client()
        await client.connect()
        try:
            await client.sign_in(phone_number, code, phone_code_hash=phone_code_hash)
            session_str = client.session.save()
            me = await client.get_me()
            return {
                "session": session_str,
                "user_id": str(me.id),
                "name": f"{me.first_name or ''} {me.last_name or ''}".strip(),
            }
        finally:
            await client.disconnect()

    async def join(self, session_str: str, target: str) -> dict:
        target = target.strip()
        client = self._client(session_str)
        await client.connect()
        try:
            if not await client.is_user_authorized():
                return {"success": False, "error": "سشن نامعتبر است؛ دوباره متصل شوید."}

            # لینک دعوت خصوصی
            m = self.INVITE_RE.search(target)
            if m:
                await client(ImportChatInviteRequest(m.group(1)))
                return {"success": True, "title": "عضویت انجام شد"}

            # کانال/گروه عمومی با یوزرنیم
            entity = await client.get_entity(target)
            await client(JoinChannelRequest(entity))
            return {"success": True, "title": getattr(entity, "title", target)}

        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            await client.disconnect()

    async def get_info(self, session_str: str, target: str):
        client = self._client(session_str)
        await client.connect()
        try:
            entity = await client.get_entity(target.strip())
            return {
                "title": getattr(entity, "title", target),
                "members_count": getattr(entity, "participants_count", 0),
            }
        except Exception:
            return None
        finally:
            await client.disconnect()
