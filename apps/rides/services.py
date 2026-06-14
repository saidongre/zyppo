"""
Ride matching and cancellation business logic.
"""

from django.contrib import messages

from apps.accounts.models import CustomUser, DriverProfile

from .models import Ride
from .utils import haversine_km


def find_nearest_available_driver(pickup_lat, pickup_lng, exclude_driver_ids=None):
    """
    Match the nearest available driver to a pickup location.

    Algorithm:
    1. Query DriverProfile where is_available=True and GPS is set
    2. Exclude drivers already assigned to an active ride
    3. Sort by Haversine distance from pickup
    4. Return the nearest DriverProfile or None
    """
    busy_driver_ids = Ride.objects.filter(
        status__in=[
            Ride.Status.REQUESTED,
            Ride.Status.ACCEPTED,
            Ride.Status.IN_PROGRESS,
        ],
        driver__isnull=False,
    ).values_list('driver_id', flat=True)

    busy_driver_ids = list(busy_driver_ids)
    if exclude_driver_ids:
        busy_driver_ids.extend(exclude_driver_ids)

    candidates = DriverProfile.objects.filter(
        is_available=True,
        is_approved=True,  # Driver must be approved by admin (Module 8)
        current_lat__isnull=False,
        current_lng__isnull=False,
        user__role=CustomUser.Role.DRIVER,
    ).exclude(
        user_id__in=busy_driver_ids,
    ).select_related('user')

    if not candidates.exists():
        return None

    # Sort by distance and return nearest
    nearest = min(
        candidates,
        key=lambda d: haversine_km(
            pickup_lat, pickup_lng,
            d.current_lat, d.current_lng,
        ),
    )
    return nearest


def assign_driver_to_ride(ride):
    """
    Attempt to assign the nearest driver to a new ride request.
    Returns (assigned: bool, driver_profile|None).
    """
    profile = find_nearest_available_driver(ride.pickup_lat, ride.pickup_lng)
    if profile:
        ride.driver = profile.user
        ride.status = Ride.Status.REQUESTED  # Retain requested status for driver acceptance
        ride.save(update_fields=['driver', 'status', 'updated_at'])
        # Mark driver as busy/assigned until ride completes/rejects
        profile.is_available = False
        profile.save(update_fields=['is_available', 'updated_at'])
        return True, profile
    return False, None


def notify_ride_assignment(request, ride, assigned, profile=None):
    """Send Django messages notification about driver matching result."""
    if assigned and profile:
        messages.success(
            request,
            f'Ride #{ride.pk} confirmed! Driver {profile.user.username} '
            f'({profile.vehicle_plate}) is on the way.',
        )
    else:
        messages.warning(
            request,
            f'Ride #{ride.pk} requested. No drivers available right now — '
            'we will assign one as soon as possible.',
        )


def process_ride_cancellation(ride):
    """
    Cancel a ride and trigger refund logic if payment exists.
    Full Razorpay refund is implemented in Module 5 (payments app).
    """
    ride.status = Ride.Status.CANCELLED
    ride.save(update_fields=['status', 'updated_at'])

    # Release driver back to available pool if they were assigned
    if ride.driver and hasattr(ride.driver, 'driver_profile'):
        profile = ride.driver.driver_profile
        profile.is_available = True
        profile.save(update_fields=['is_available', 'updated_at'])

    # Trigger Razorpay refund if applicable (Module 5)
    from apps.payments.services import process_refund_for_ride
    process_refund_for_ride(ride)
