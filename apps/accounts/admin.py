"""
Django admin configuration for users and driver profiles.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser, DriverProfile


class DriverProfileInline(admin.StackedInline):
    model = DriverProfile
    can_delete = False
    extra = 0
    fk_name = 'user'


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'role', 'phone_number', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_active')
    search_fields = ('username', 'email', 'phone_number')
    ordering = ('-date_joined',)

    fieldsets = UserAdmin.fieldsets + (
        ('Taxi Booking', {'fields': ('role', 'phone_number', 'profile_picture')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Taxi Booking', {'fields': ('role', 'phone_number')}),
    )

    inlines = [DriverProfileInline]


@admin.register(DriverProfile)
class DriverProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'vehicle_type', 'vehicle_plate',
        'is_available', 'is_approved', 'current_lat', 'current_lng', 'updated_at',
    )
    list_filter = ('is_available', 'is_approved', 'vehicle_type')
    search_fields = ('user__username', 'license_number', 'vehicle_plate')
    readonly_fields = ('created_at', 'updated_at')
