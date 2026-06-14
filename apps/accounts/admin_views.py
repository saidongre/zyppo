from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import role_required
from apps.accounts.models import DriverProfile
from apps.rides.models import Ride
from apps.payments.models import Payment

@login_required
@role_required('admin')
def admin_drivers_view(request):
    """List all drivers and manage approval statuses."""
    drivers = DriverProfile.objects.select_related('user').order_by('-created_at')
    return render(request, 'admin_panel/drivers.html', {
        'drivers': drivers,
    })

@login_required
@role_required('admin')
@require_POST
def admin_toggle_driver_approval(request, profile_id):
    """Approve or reject a driver registration."""
    profile = get_object_or_404(DriverProfile, pk=profile_id)
    profile.is_approved = not profile.is_approved
    
    # If the driver is disapproved, also take them offline
    if not profile.is_approved:
        profile.is_available = False
        
    profile.save(update_fields=['is_approved', 'is_available', 'updated_at'])
    status = "approved" if profile.is_approved else "disapproved"
    messages.success(request, f"Driver {profile.user.username}'s registration has been {status}.")
    return redirect('admin_panel:drivers')

@login_required
@role_required('admin')
def admin_live_rides_view(request):
    """Show all in-progress rides on a Leaflet map with polylines."""
    active_rides = Ride.objects.filter(status=Ride.Status.IN_PROGRESS).select_related('rider', 'driver')
    
    # Format coordinates and text info for Javascript rendering
    rides_data = [
        {
            'id': ride.pk,
            'rider': ride.rider.username,
            'driver': ride.driver.username if ride.driver else 'None',
            'pickup': {'lat': float(ride.pickup_lat), 'lng': float(ride.pickup_lng), 'address': ride.pickup_address},
            'drop': {'lat': float(ride.drop_lat), 'lng': float(ride.drop_lng), 'address': ride.drop_address},
        }
        for ride in active_rides
    ]
    
    return render(request, 'admin_panel/live_rides.html', {
        'rides_data': rides_data,
        'active_count': len(rides_data),
    })

@login_required
@role_required('admin')
def admin_revenue_view(request):
    """Generate financial revenue tables and sum paid amounts within date boundaries."""
    from_date = request.GET.get('from_date', '')
    to_date = request.GET.get('to_date', '')
    
    # Filter paid payments
    payments = Payment.objects.filter(status=Payment.Status.PAID).select_related('ride', 'ride__rider', 'ride__driver').order_by('-paid_at')
    
    if from_date:
        payments = payments.filter(paid_at__date__gte=from_date)
    if to_date:
        payments = payments.filter(paid_at__date__lte=to_date)
        
    # Aggregate payment sum
    grand_total = payments.aggregate(total=Sum('amount'))['total'] or 0
    
    return render(request, 'admin_panel/revenue.html', {
        'payments': payments,
        'grand_total': grand_total,
        'from_date': from_date,
        'to_date': to_date,
    })
