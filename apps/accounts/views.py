"""
Authentication, registration, profile, and role-based dashboard views.
"""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import (
    CustomLoginForm,
    DriverProfileForm,
    DriverRegistrationForm,
    RiderRegistrationForm,
    UserProfileForm,
)
from .models import CustomUser


class CustomLoginView(LoginView):
    """Login page using Django auth with Bootstrap-styled form."""

    template_name = 'accounts/login.html'
    authentication_form = CustomLoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('accounts:dashboard')


def logout_view(request):
    """Log out and redirect to home."""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')


def register_view(request):
    """
    Role-based registration: ?role=rider (default) or ?role=driver.
    Creates CustomUser and DriverProfile when role is driver.
    """
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    role = request.GET.get('role', 'rider')
    if role not in ('rider', 'driver'):
        role = 'rider'

    form_class = DriverRegistrationForm if role == 'driver' else RiderRegistrationForm

    if request.method == 'POST':
        form = form_class(request.POST)
        if form.is_valid():
            user = form.save()
            # Specify backend explicitly — required when multiple AUTHENTICATION_BACKENDS
            # are configured (ModelBackend + allauth's AuthenticationBackend)
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, f'Welcome, {user.username}! Your account is ready.')
            return redirect('accounts:dashboard')
    else:
        form = form_class()

    return render(request, 'accounts/register.html', {'form': form, 'role': role})


@login_required
def dashboard_view(request):
    """Route users to the correct dashboard based on their role."""
    user = request.user

    if user.is_admin_user:
        return render(request, 'accounts/dashboard_admin.html', {'user': user})

    if user.is_driver:
        profile = getattr(user, 'driver_profile', None)
        if profile is None:
            messages.warning(request, 'Driver profile not found. Please contact support.')
            return redirect('accounts:profile')

        from apps.rides.models import Ride
        active_ride = Ride.objects.filter(
            driver=user,
            status__in=[Ride.Status.ACCEPTED, Ride.Status.IN_PROGRESS],
        ).select_related('rider').first()

        incoming_rides = Ride.objects.filter(
            driver=user,
            status=Ride.Status.REQUESTED,
        ).select_related('rider')

        return render(request, 'accounts/dashboard_driver.html', {
            'user': user,
            'profile': profile,
            'active_ride': active_ride,
            'incoming_rides': incoming_rides,
        })

    # Default: rider dashboard
    from apps.rides.models import Ride
    from apps.reviews.models import Review

    active_ride = Ride.objects.filter(
        rider=user,
        status__in=[Ride.Status.REQUESTED, Ride.Status.ACCEPTED, Ride.Status.IN_PROGRESS]
    ).select_related('driver').first()

    past_rides = Ride.objects.filter(
        rider=user,
        status__in=[Ride.Status.COMPLETED, Ride.Status.CANCELLED]
    ).select_related('driver', 'payment')[:5]

    # Annotate reviewed status
    reviewed_ride_ids = set(
        Review.objects.filter(reviewer=user, ride__in=past_rides)
        .values_list('ride_id', flat=True)
    )
    for ride in past_rides:
        ride.is_reviewed = ride.id in reviewed_ride_ids

    return render(request, 'accounts/dashboard_rider.html', {
        'user': user,
        'active_ride': active_ride,
        'past_rides': past_rides,
    })


@login_required
def profile_update_view(request):
    """Update user profile; drivers can also edit vehicle details."""
    user = request.user
    user_form = UserProfileForm(request.POST or None, request.FILES or None, instance=user)
    driver_form = None

    if user.is_driver and hasattr(user, 'driver_profile'):
        driver_form = DriverProfileForm(
            request.POST or None,
            instance=user.driver_profile,
        )

    if request.method == 'POST':
        user_valid = user_form.is_valid()
        driver_valid = driver_form.is_valid() if driver_form else True

        if user_valid and driver_valid:
            user_form.save()
            if driver_form:
                driver_form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:profile')

    return render(request, 'accounts/profile.html', {
        'user_form': user_form,
        'driver_form': driver_form,
    })
