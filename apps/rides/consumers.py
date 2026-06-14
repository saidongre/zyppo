"""
Django Channels WebSocket consumer for live ride tracking.

Drivers send GPS coordinates → broadcast to all clients in ride_<id> room.
"""

import json
from decimal import Decimal

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser


class RideConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for real-time driver location on a ride."""

    async def connect(self):
        self.ride_id = self.scope['url_route']['kwargs']['ride_id']
        self.room_group_name = f'ride_{self.ride_id}'
        user = self.scope.get('user')

        if isinstance(user, AnonymousUser) or not user.is_authenticated:
            await self.close()
            return

        allowed = await self.user_can_join(user)
        if not allowed:
            await self.close()
            return

        self.user = user
        self.is_driver = await self.user_is_assigned_driver(user)

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        await self.send(text_data=json.dumps({
            'type': 'connection_established',
            'ride_id': int(self.ride_id),
            'role': 'driver' if self.is_driver else 'rider',
        }))

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        """Receive driver GPS coords and broadcast to the ride room."""
        user = self.scope.get('user')
        if not await self.user_is_assigned_driver(user):
            return  # Only the assigned driver may send location updates

        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return

        if data.get('type') != 'driver_location':
            return

        lat = data.get('lat')
        lng = data.get('lng')
        if lat is None or lng is None:
            return

        # Persist driver location to DB for map markers and matching
        await self.save_driver_location(user, lat, lng)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'driver_location_update',
                'lat': float(lat),
                'lng': float(lng),
                'driver': user.username,
            },
        )

    async def driver_location_update(self, event):
        """Broadcast driver coordinates to WebSocket clients (rider tracking page)."""
        await self.send(text_data=json.dumps({
            'type': 'driver_location',
            'lat': event['lat'],
            'lng': event['lng'],
            'driver': event.get('driver'),
        }))

    async def ride_status_update(self, event):
        """Broadcast status update to WebSocket clients."""
        await self.send(text_data=json.dumps({
            'type': 'status_update',
            'status': event['status'],
            'status_display': event['status_display'],
        }))

    @database_sync_to_async
    def user_can_join(self, user):
        from apps.rides.models import Ride
        try:
            ride = Ride.objects.get(pk=self.ride_id)
        except Ride.DoesNotExist:
            return False
        if user.is_superuser or getattr(user, 'is_admin_user', False):
            return True
        if ride.rider_id == user.id or ride.driver_id == user.id:
            return True
        return False

    @database_sync_to_async
    def user_is_assigned_driver(self, user):
        from apps.rides.models import Ride
        try:
            ride = Ride.objects.get(pk=self.ride_id)
        except Ride.DoesNotExist:
            return False
        return ride.driver_id == user.id

    @database_sync_to_async
    def save_driver_location(self, user, lat, lng):
        from apps.accounts.models import DriverProfile
        try:
            profile = DriverProfile.objects.get(user=user)
            profile.current_lat = Decimal(str(lat))
            profile.current_lng = Decimal(str(lng))
            profile.save(update_fields=['current_lat', 'current_lng', 'updated_at'])
        except DriverProfile.DoesNotExist:
            pass
