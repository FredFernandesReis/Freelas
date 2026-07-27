import json

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils import timezone


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        if not self.user.is_authenticated:
            await self.close()
            return
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.room_group = f"chat_{self.conversation_id}"

        allowed = await self._user_in_conversation()
        if not allowed:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()
        await self._set_presence(True)

    async def disconnect(self, close_code):
        if hasattr(self, "room_group"):
            await self.channel_layer.group_discard(self.room_group, self.channel_name)
        if getattr(self, "user", None) and self.user.is_authenticated:
            await self._set_presence(False)

    async def receive(self, text_data=None, bytes_data=None):
        data = json.loads(text_data or "{}")
        event = data.get("type", "message")

        if event == "typing":
            await self.channel_layer.group_send(
                self.room_group,
                {
                    "type": "chat.typing",
                    "user_id": self.user.id,
                    "user_name": self.user.first_name or self.user.email,
                },
            )
            return

        if event == "read":
            await self._mark_read()
            await self.channel_layer.group_send(
                self.room_group,
                {"type": "chat.read", "user_id": self.user.id},
            )
            return

        content = (data.get("content") or "").strip()
        if not content:
            return

        message = await self._save_message(content)
        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "chat.message",
                "message": {
                    "id": message["id"],
                    "content": message["content"],
                    "sender_id": message["sender_id"],
                    "sender_name": message["sender_name"],
                    "created_at": message["created_at"],
                    "is_read": False,
                },
            },
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({"type": "message", **event["message"]}))

    async def chat_typing(self, event):
        if event["user_id"] != self.user.id:
            await self.send(
                text_data=json.dumps(
                    {"type": "typing", "user_id": event["user_id"], "user_name": event["user_name"]}
                )
            )

    async def chat_read(self, event):
        await self.send(text_data=json.dumps({"type": "read", "user_id": event["user_id"]}))

    @sync_to_async
    def _user_in_conversation(self):
        from .models import Conversation

        return Conversation.objects.filter(pk=self.conversation_id, participants=self.user).exists()

    @sync_to_async
    def _save_message(self, content):
        from notifications.services import notify_user

        from .models import Conversation, Message

        conv = Conversation.objects.get(pk=self.conversation_id)
        msg = Message.objects.create(
            conversation=conv,
            sender=self.user,
            content=content,
        )
        conv.updated_at = timezone.now()
        conv.save(update_fields=["updated_at"])
        other = conv.other_participant(self.user)
        if other:
            notify_user(
                other,
                title="Nova mensagem",
                message=f"{self.user.first_name or self.user.email}: {content[:80]}",
                ntype="message",
                link=f"/chat/{conv.pk}/",
            )
        return {
            "id": msg.pk,
            "content": msg.content,
            "sender_id": self.user.id,
            "sender_name": self.user.first_name or self.user.email,
            "created_at": msg.created_at.strftime("%d/%m %H:%M"),
        }

    @sync_to_async
    def _mark_read(self):
        from .models import Message

        Message.objects.filter(conversation_id=self.conversation_id).exclude(sender=self.user).filter(
            is_read=False
        ).update(is_read=True)

    @sync_to_async
    def _set_presence(self, online):
        from .models import UserPresence

        presence, _ = UserPresence.objects.get_or_create(user=self.user)
        presence.is_online = online
        presence.save()
