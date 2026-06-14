"""Django admin for rides."""

from django.contrib import admin

from .models import Ride


@admin.register(Ride)
class RideAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'rider', 'driver', 'status', 'fare_amount',
        'distance_km', 'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = (
        'rider__username', 'driver__username',
        'pickup_address', 'drop_address',
    )
    readonly_fields = ('created_at', 'updated_at')
    raw_id_fields = ('rider', 'driver')
