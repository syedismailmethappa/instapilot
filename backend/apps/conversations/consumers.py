import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from apps.organizations.models import Membership


class InboxConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        user = self.scope.get("user")
        if not user or user.is_anonymous:
            await self.close()
            return
        org_id = str(getattr(user, "active_organization_id", "") or "")
        if not org_id or not await self._is_member(user.id, org_id):
            await self.close()
            return
        self.group_name = f"org.{org_id}.inbox"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def inbox_event(self, event):
        await self.send_json(event["payload"])

    @database_sync_to_async
    def _is_member(self, user_id, org_id):
        return Membership.objects.filter(user_id=user_id, organization_id=org_id, is_active=True).exists()
