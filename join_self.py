import asyncio
import re

from balethon.client import Client
from balethon.proto import request_pb2, struct_pb2


def extract_join_token(text: str):
    text = str(text).strip()
    m = re.search(r"(?:https?://)?ble\.ir/join/([^/?#\s]+)", text)
    if m:
        return m.group(1)
    return None


def normalize_public_target(text: str):
    text = str(text).strip()
    text = re.sub(r"^https?://", "", text)

    if text.startswith("ble.ir/"):
        text = text[7:]

    if text.startswith("@"):
        text = text[1:]

    return text.strip("/")


async def join_target(client: Client, target: str):
    target = str(target).strip()

    # لینک دعوت خصوصی
    token = extract_join_token(target)
    if token:
        return await client.invoke(
            service_name="bale.groups.v1.Groups",
            method="JoinGroup",
            payload=request_pb2.JoinGroup(
                token=token
            )
        )

    # اگر id|type بود
    if "|" in target:
        peer_id, peer_type = target.split("|", 1)
        peer_id = int(peer_id)
        peer_type = int(peer_type)

        return await client.invoke(
            service_name="bale.groups.v1.Groups",
            method="JoinPublicGroup",
            payload=request_pb2.JoinPublicGroup(
                peer=struct_pb2.Peer(
                    type=peer_type,
                    id=peer_id
                )
            )
        )

    # جستجوی گروه/کانال عمومی
    query = normalize_public_target(target)

    search = await client.invoke(
        service_name="bale.users.v1.Users",
        method="SearchContacts",
        payload=request_pb2.SearchContacts(
            request=query
        )
    )

    if not search.group_peers:
        raise ValueError("گروه/کانال عمومی پیدا نشد")

    group_id = int(search.group_peers[0].group_id)

    full_group = await client.invoke(
        service_name="bale.groups.v1.Groups",
        method="GetFullGroup",
        payload=request_pb2.GetFullGroup(
            peer=struct_pb2.GroupOutPeer(
                group_id=group_id,
                access_hash=1
            )
        )
    )

    group_type = int(full_group.full_group.group_type)

    type_map = {
        0: 2,  # group
        1: 3,  # channel
        2: 5,  # supergroup
    }

    peer_type = type_map.get(group_type)
    if peer_type is None:
        raise ValueError(f"نوع چت نامعتبر است: {group_type}")

    return await client.invoke(
        service_name="bale.groups.v1.Groups",
        method="JoinPublicGroup",
        payload=request_pb2.JoinPublicGroup(
            peer=struct_pb2.Peer(
                type=peer_type,
                id=group_id
            )
        )
    )


async def main():
    phone = input("شماره موبایل: ").strip()
    target = input("لینک/یوزرنیم/آیدی گروه یا کانال: ").strip()

    client = Client(phone)

    try:
        await client.connect()
        print("ورود با موفقیت انجام شد.")

        result = await join_target(client, target)

        group = getattr(result, "group", None)
        if group:
            print("عضویت با موفقیت انجام شد.")
            print("عنوان:", getattr(group, "title", "بدون عنوان"))
            print("آیدی:", getattr(group, "id", "نامشخص"))
        else:
            print("عملیات انجام شد.")
            print(result)

    except Exception as e:
        import traceback
        traceback.print_exc()

    finally:
        try:
            await client.disconnect()
        except Exception:
            pass


if __name__ == "__main__":
    asyncio.run(main())