from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from apps.accounts.decorators import role_required
from apps.accounts.models import DriverProfile

@login_required
@role_required('driver')
@require_POST
def toggle_availability_view(request):
    """Toggle driver availability status (online/offline)."""
    profile = getattr(request.user, 'driver_profile', None)
    if not profile:
        return JsonResponse({'error': 'Driver profile not found.'}, status=400)
    
    profile.is_available = not profile.is_available
    profile.save(update_fields=['is_available', 'updated_at'])
    
    return JsonResponse({
        'success': True,
        'is_available': profile.is_available,
        'message': f"Driver is now {'online' if profile.is_available else 'offline'}."
    })
