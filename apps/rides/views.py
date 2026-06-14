"""
Ride booking, tracking, cancellation, and history views.
"""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from apps.accounts.decorators import role_required

from .forms import RideBookingForm
from .models import Ride
from .services import assign_driver_to_ride, notify_ride_assignment, process_ride_cancellation
from .utils import calculate_fare, haversine_km

DEFAULT_MAP_CENTER = {'lat': 28.6139, 'lng': 77.2090}


def _user_can_view_ride(user, ride):
    """Rider, assigned driver, or admin may view a ride."""
    if user.is_admin_user:
        return True
    if ride.rider_id == user.id:
        return True
    if ride.driver_id == user.id:
        return True
    return False


@login_required
@role_required('rider')
def booking_view(request):
    """
    GET  — booking page with Leaflet map (Module 3).
    POST — create ride request, match nearest driver, redirect to tracking.
    """
    if request.method == 'POST':
        form = RideBookingForm(request.POST)
        if form.is_valid():
            ride = form.save(commit=False)
            ride.rider = request.user

            distance = haversine_km(
                ride.pickup_lat, ride.pickup_lng,
                ride.drop_lat, ride.drop_lng,
            )
            ride.distance_km = distance
            ride.fare_amount = calculate_fare(distance)
            ride.status = Ride.Status.REQUESTED
            ride.save()

            assigned, profile = assign_driver_to_ride(ride)
            notify_ride_assignment(request, ride, assigned, profile)

            # Create pending payment record (Module 5)
            from apps.payments.services import ensure_payment_for_ride
            ensure_payment_for_ride(ride)

            return redirect('rides:track', ride_id=ride.pk)
        messages.error(request, 'Invalid booking data. Please set locations on the map.')
    else:
        form = RideBookingForm()

    return render(request, 'rides/booking.html', {
        'form': form,
        'default_lat': DEFAULT_MAP_CENTER['lat'],
        'default_lng': DEFAULT_MAP_CENTER['lng'],
        'base_fare': settings.BASE_FARE,
        'per_km_rate': settings.PER_KM_RATE,
    })


@login_required
def track_ride_view(request, ride_id):
    """Live tracking page with Leaflet map — WebSocket updates added in Module 6."""
    ride = get_object_or_404(Ride, pk=ride_id)
    if not _user_can_view_ride(request.user, ride):
        messages.error(request, 'You do not have permission to view this ride.')
        return redirect('home')

    driver_profile = None
    if ride.driver and hasattr(ride.driver, 'driver_profile'):
        driver_profile = ride.driver.driver_profile

    from apps.payments.services import ensure_payment_for_ride
    payment = ensure_payment_for_ride(ride)

    return render(request, 'rides/tracking.html', {
        'ride': ride,
        'driver_profile': driver_profile,
        'payment': payment,
        'default_lat': float(ride.pickup_lat),
        'default_lng': float(ride.pickup_lng),
    })


@login_required
@require_POST
def cancel_ride_view(request, ride_id):
    """Cancel a ride and trigger refund logic (Module 5)."""
    ride = get_object_or_404(Ride, pk=ride_id)

    if ride.rider_id != request.user.id and not request.user.is_admin_user:
        messages.error(request, 'Only the rider can cancel this ride.')
        return redirect('rides:history')

    if not ride.is_cancellable:
        messages.error(request, f'Ride #{ride.pk} cannot be cancelled (status: {ride.get_status_display()}).')
        return redirect('rides:track', ride_id=ride.pk)

    process_ride_cancellation(ride)
    messages.success(request, f'Ride #{ride.pk} has been cancelled.')
    return redirect('rides:history')


@login_required
@role_required('rider')
def ride_history_view(request):
    """List all past and active rides for the logged-in rider."""
    rides = Ride.objects.filter(rider=request.user).select_related('driver', 'payment')
    
    # Check which rides have already been reviewed by this rider (Module 7)
    from apps.reviews.models import Review
    reviewed_ride_ids = set(
        Review.objects.filter(reviewer=request.user, ride__in=rides)
        .values_list('ride_id', flat=True)
    )
    for ride in rides:
        ride.is_reviewed = ride.id in reviewed_ride_ids

    return render(request, 'rides/history.html', {'rides': rides})


@require_GET
def available_drivers_api(request):
    """JSON endpoint for available driver markers on the booking map."""
    from apps.accounts.models import DriverProfile

    drivers = DriverProfile.objects.filter(
        is_available=True,
        current_lat__isnull=False,
        current_lng__isnull=False,
    ).select_related('user')

    data = [
        {
            'id': profile.id,
            'username': profile.user.username,
            'lat': float(profile.current_lat),
            'lng': float(profile.current_lng),
            'vehicle_type': profile.vehicle_type,
            'vehicle_plate': profile.vehicle_plate,
        }
        for profile in drivers
    ]
    return JsonResponse({'drivers': data, 'count': len(data)})


@login_required
@require_GET
def ride_status_api(request, ride_id):
    """
    JSON endpoint polled by the tracking page for ride status and driver GPS.
    Replaced by WebSocket in Module 6 for true real-time updates.
    """
    ride = get_object_or_404(Ride, pk=ride_id)
    if not _user_can_view_ride(request.user, ride):
        return JsonResponse({'error': 'Forbidden'}, status=403)

    driver_lat, driver_lng = None, None
    driver_name = None
    if ride.driver and hasattr(ride.driver, 'driver_profile'):
        profile = ride.driver.driver_profile
        if profile.current_lat and profile.current_lng:
            driver_lat = float(profile.current_lat)
            driver_lng = float(profile.current_lng)
        driver_name = ride.driver.username

    return JsonResponse({
        'ride_id': ride.pk,
        'status': ride.status,
        'status_display': ride.get_status_display(),
        'driver': driver_name,
        'driver_lat': driver_lat,
        'driver_lng': driver_lng,
        'pickup_lat': float(ride.pickup_lat),
        'pickup_lng': float(ride.pickup_lng),
        'drop_lat': float(ride.drop_lat),
        'drop_lng': float(ride.drop_lng),
        'fare_amount': str(ride.fare_amount),
        'is_active': ride.is_active,
    })


@login_required
@role_required('driver')
@require_POST
def accept_ride_view(request, ride_id):
    """Accept an incoming ride request."""
    ride = get_object_or_404(Ride, pk=ride_id)

    # Ensure this ride is assigned to the current driver and is requested
    if ride.driver != request.user or ride.status != Ride.Status.REQUESTED:
        messages.error(request, "This ride request is no longer valid or not assigned to you.")
        return redirect('accounts:dashboard')

    ride.status = Ride.Status.ACCEPTED
    ride.save(update_fields=['status', 'updated_at'])

    # Make driver unavailable since they are now on a ride
    if hasattr(request.user, 'driver_profile'):
        profile = request.user.driver_profile
        profile.is_available = False
        profile.save(update_fields=['is_available', 'updated_at'])

    # Notify rider via WebSocket channels group
    from asgiref.sync import async_to_sync
    from channels.layers import get_channel_layer
    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'ride_{ride.pk}',
        {
            'type': 'ride_status_update',
            'status': ride.status,
            'status_display': ride.get_status_display(),
        }
    )

    messages.success(request, f"You have accepted Ride #{ride.pk}.")
    return redirect('accounts:dashboard')


@login_required
@role_required('driver')
@require_POST
def reject_ride_view(request, ride_id):
    """Reject an incoming ride request and find the next nearest driver."""
    ride = get_object_or_404(Ride, pk=ride_id)

    # Ensure this ride is assigned to the current driver and is requested
    if ride.driver != request.user or ride.status != Ride.Status.REQUESTED:
        messages.error(request, "This ride request is no longer valid or not assigned to you.")
        return redirect('accounts:dashboard')

    # Free the rejecting driver back to the available pool
    if hasattr(request.user, 'driver_profile'):
        profile = request.user.driver_profile
        profile.is_available = True
        profile.save(update_fields=['is_available', 'updated_at'])

    # Re-run matching algorithm to find next nearest driver excluding this driver
    from apps.rides.services import find_nearest_available_driver
    next_profile = find_nearest_available_driver(
        ride.pickup_lat, ride.pickup_lng,
        exclude_driver_ids=[request.user.id]
    )

    from asgiref.sync import async_to_sync
    from channels.layers import get_channel_layer
    channel_layer = get_channel_layer()

    if next_profile:
        ride.driver = next_profile.user
        ride.status = Ride.Status.REQUESTED
        ride.save(update_fields=['driver', 'status', 'updated_at'])

        # Mark next driver as busy
        next_profile.is_available = False
        next_profile.save(update_fields=['is_available', 'updated_at'])

        # Notify rider via WebSocket that a new driver has been assigned
        async_to_sync(channel_layer.group_send)(
            f'ride_{ride.pk}',
            {
                'type': 'ride_status_update',
                'status': ride.status,
                'status_display': 'Re-assigning driver...',
            }
        )
        messages.info(request, f"You rejected Ride #{ride.pk}. It has been reassigned to another driver.")
    else:
        # No other drivers available
        ride.driver = None
        # Keep status as requested (so any driver who goes online can pick it up)
        ride.save(update_fields=['driver', 'status', 'updated_at'])

        async_to_sync(channel_layer.group_send)(
            f'ride_{ride.pk}',
            {
                'type': 'ride_status_update',
                'status': ride.status,
                'status_display': 'Searching for available drivers...',
            }
        )
        messages.warning(request, f"You rejected Ride #{ride.pk}. No other drivers are currently available.")

    return redirect('accounts:dashboard')
