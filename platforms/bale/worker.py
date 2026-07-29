import re
import json
import asyncio
import os
import uuid
from typing import Optional

from balethon.network.http2connection import HTTP2Connection
from balethon.network.wsconnection import WSConnection
from balethon.proto import request_pb2, struct_pb2, response_pb2


class BaleWorker:
    """ورکر اجرایی بله - مستقیم با پروتوباف کار می‌کند"""

    GROUP_TYPE_TO_PEER_TYPE = {
        0: 2,   # group
        1: 3,   # channel
        2: 5,   # supergroup
    }

    @staticmethod
    def _credentials():
        """کلید API بله فقط از محیط/تنظیمات خوانده می‌شود، نه از کد."""
        try:
            from flask import current_app
            return current_app.config["BALE_APP_ID"], current_app.config["BALE_API_KEY"]
        except (RuntimeError, KeyError):
            return int(os.environ.get("BALE_APP_ID", 4)), os.environ.get("BALE_API_KEY", "")

    async def send_code(self, phone_number: str) -> dict:
        phone_number = phone_number.replace("+", "").replace(" ", "")
        if phone_number.startswith("0"):
            phone_number = "98" + phone_number[1:]

        device_hash = str(uuid.uuid4())
        app_id, api_key = self._credentials()
        if not api_key:
            raise ValueError("کلید API بله تنظیم نشده است (BALE_API_KEY).")

        start_phone = request_pb2.StartPhoneAuth(
            phone_number=int(phone_number),
            app_id=app_id,
            api_key=api_key,
            device_hash=device_hash,
            device_title="Chrome_137.0.0.0, Windows",
            send_code_type=1
        )

        conn = HTTP2Connection()
        response = await conn.request(
            "POST",
            service="bale.auth.v1.Auth/StartPhoneAuth",
            content=start_phone.SerializeToString()
        )

        result = response_pb2.StartPhoneAuth()
        result.ParseFromString(response)

        return {
            "transaction_hash": result.transaction_hash,
            "is_registered": result.is_registered,
            "phone_number": phone_number,
            "device_hash": device_hash
        }

    async def verify_code(self, transaction_hash: str, code: str) -> dict:
        validate = request_pb2.ValidateCode(
            transaction_hash=transaction_hash,
            code=code,
            is_jwt=struct_pb2.BoolValue(value=True)
        )

        conn = HTTP2Connection()
        response = await conn.request(
            "POST",
            service="bale.auth.v1.Auth/ValidateCode",
            content=validate.SerializeToString()
        )

        result = response_pb2.Auth()
        result.ParseFromString(response)

        return {
            "user_id": result.user.id,
            "jwt": result.jwt.value,
            "name": result.user.name
        }

    def _create_ws(self, jwt_token: str) -> WSConnection:
        return WSConnection(access_token=jwt_token, timeout=30)

    @staticmethod
    def _extract_join_token(text: str) -> Optional[str]:
        text = str(text).strip()
        m = re.search(r"(?:https?://)?ble\.ir/join/([^/?#\s]+)", text)
        return m.group(1) if m else None

    @staticmethod
    def _normalize_public_target(text: str) -> str:
        text = str(text).strip()
        text = re.sub(r"^https?://", "", text)
        if text.startswith("ble.ir/"):
            text = text[7:]
        if text.startswith("@"):
            text = text[1:]
        return text.strip("/")

    async def join(self, jwt_token: str, user_id: int, target: str) -> dict:
        ws = self._create_ws(jwt_token)
        await ws.start()

        try:
            target = str(target).strip()

            # لینک دعوت خصوصی
            token = self._extract_join_token(target)
            if token:
                result = await ws.request(
                    service_name="bale.groups.v1.Groups",
                    method="JoinGroup",
                    payload=request_pb2.JoinGroup(token=token)
                )
                parsed = response_pb2.JoinGroup()
                parsed.ParseFromString(result)
                return {
                    "success": True,
                    "title": parsed.group.title if parsed.group else "نامشخص",
                    "group_id": parsed.group.id if parsed.group else 0
                }

            # فرمت id|type
            if "|" in target:
                peer_id, peer_type = map(int, target.split("|", 1))
                result = await ws.request(
                    service_name="bale.groups.v1.Groups",
                    method="JoinPublicGroup",
                    payload=request_pb2.JoinPublicGroup(
                        peer=struct_pb2.Peer(type=peer_type, id=peer_id)
                    )
                )
                parsed = response_pb2.JoinPublicGroup()
                parsed.ParseFromString(result)
                return {
                    "success": True,
                    "title": parsed.group.title if parsed.group else "نامشخص",
                    "group_id": parsed.group.id if parsed.group else 0
                }

            # جستجو عمومی
            query = self._normalize_public_target(target)
            search_result = await ws.request(
                service_name="bale.users.v1.Users",
                method="SearchContacts",
                payload=request_pb2.SearchContacts(request=query)
            )
            search = response_pb2.SearchContacts()
            search.ParseFromString(search_result)

            if not search.group_peers:
                return {"success": False, "error": "گروه/کانال پیدا نشد"}

            group_id = int(search.group_peers[0].group_id)

            # دریافت اطلاعات کامل
            full_result = await ws.request(
                service_name="bale.groups.v1.Groups",
                method="GetFullGroup",
                payload=request_pb2.GetFullGroup(
                    peer=struct_pb2.GroupOutPeer(group_id=group_id, access_hash=1)
                )
            )
            full = response_pb2.GetFullGroup()
            full.ParseFromString(full_result)

            group_type = int(full.full_group.group_type)
            peer_type = self.GROUP_TYPE_TO_PEER_TYPE.get(group_type, 2)

            # عضویت
            join_result = await ws.request(
                service_name="bale.groups.v1.Groups",
                method="JoinPublicGroup",
                payload=request_pb2.JoinPublicGroup(
                    peer=struct_pb2.Peer(type=peer_type, id=group_id)
                )
            )
            parsed = response_pb2.JoinPublicGroup()
            parsed.ParseFromString(join_result)

            return {
                "success": True,
                "title": parsed.group.title if parsed.group else full.full_group.title,
                "group_id": parsed.group.id if parsed.group else group_id
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

        finally:
            try:
                await ws.stop()
            except Exception:
                pass

    async def get_info(self, jwt_token: str, user_id: int, target: str) -> Optional[dict]:
        ws = self._create_ws(jwt_token)
        await ws.start()

        try:
            query = self._normalize_public_target(target)
            search_result = await ws.request(
                service_name="bale.users.v1.Users",
                method="SearchContacts",
                payload=request_pb2.SearchContacts(request=query)
            )
            search = response_pb2.SearchContacts()
            search.ParseFromString(search_result)

            if search.group_peers:
                group_id = int(search.group_peers[0].group_id)
                full_result = await ws.request(
                    service_name="bale.groups.v1.Groups",
                    method="GetFullGroup",
                    payload=request_pb2.GetFullGroup(
                        peer=struct_pb2.GroupOutPeer(group_id=group_id, access_hash=1)
                    )
                )
                full = response_pb2.GetFullGroup()
                full.ParseFromString(full_result)

                return {
                    "title": full.full_group.title,
                    "group_id": full.full_group.id,
                    "members_count": full.full_group.members_count.value if full.full_group.members_count else 0
                }
            return None

        except Exception:
            return None

        finally:
            try:
                await ws.stop()
            except Exception:
                pass