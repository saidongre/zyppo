"""
User and driver account models.

CustomUser extends AbstractUser with role-based access (rider, driver, admin).
DriverProfile stores vehicle and live-location data for drivers.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """Extended user model with role and contact fields."""

    class Role(models.TextChoices):
        RIDER = 'rider', 'Rider'
        DRIVER = 'driver', 'Driver'
        ADMIN = 'admin', 'Admin'

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.RIDER,
        help_text='Determines dashboard access and permissions.',
    )
    phone_number = models.CharField(max_length=15, blank=True)
    profile_picture = models.ImageField(
        upload_to='profiles/',
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return f'{self.username} ({self.get_role_display()})'

    @property
    def is_rider(self):
        return self.role == self.Role.RIDER

    @property
    def is_driver(self):
        return self.role == self.Role.DRIVER

    @property
    def is_admin_user(self):
        return self.role == self.Role.ADMIN or self.is_superuser


class DriverProfile(models.Model):
    """One-to-one profile for drivers — vehicle info and GPS location."""

    class VehicleType(models.TextChoices):
        SEDAN = 'sedan', 'Sedan'
        SUV = 'suv', 'SUV'
        HATCHBACK = 'hatchback', 'Hatchback'
        AUTO = 'auto', 'Auto Rickshaw'
        BIKE = 'bike', 'Bike'

    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='driver_profile',
        limit_choices_to={'role': CustomUser.Role.DRIVER},
    )
    license_number = models.CharField(max_length=50, unique=True)
    vehicle_type = models.CharField(max_length=20, choices=VehicleType.choices)
    vehicle_plate = models.CharField(max_length=20, unique=True)
    is_available = models.BooleanField(
        default=False,
        help_text='Whether the driver is accepting ride requests.',
    )
    is_approved = models.BooleanField(
        default=False,
        help_text='Whether the driver registration is approved by the admin.',
    )
    # Decimal fields suit GPS coordinates (up to 6 decimal places ≈ 11 cm accuracy)
    current_lat = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    current_lng = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Driver Profile'
        verbose_name_plural = 'Driver Profiles'

    def __str__(self):
        return f'{self.user.username} — {self.vehicle_plate}'
