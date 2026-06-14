from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from apps.accounts.models import CustomUser
from apps.rides.models import Ride
from .models import Review

@login_required
@require_http_methods(["GET", "POST"])
def submit_review_view(request, ride_id):
    """
    GET: Render review submission form.
    POST: Process submission of a review for a completed ride.
    """
    ride = get_object_or_404(Ride, pk=ride_id)

    # Review is only allowed if the ride is completed
    if ride.status != Ride.Status.COMPLETED:
        messages.error(request, "You can only review completed rides.")
        return redirect('rides:history')

    # Determine reviewer and reviewee roles
    if request.user == ride.rider:
        reviewer = ride.rider
        reviewee = ride.driver
        role = "rider"
    elif request.user == ride.driver:
        reviewer = ride.driver
        reviewee = ride.rider
        role = "driver"
    else:
        messages.error(request, "You are not authorized to review this ride.")
        return redirect('rides:history')

    if not reviewee:
        messages.error(request, "No driver or rider found to review on this ride.")
        return redirect('rides:history')

    # Check if this user has already reviewed the ride
    existing_review = Review.objects.filter(ride=ride, reviewer=reviewer).first()
    if existing_review:
        messages.info(request, "You have already reviewed this ride.")
        return redirect('rides:history')

    if request.method == 'POST':
        rating_val = request.POST.get('rating')
        comment_val = request.POST.get('comment', '').strip()

        if not rating_val:
            messages.error(request, "Please provide a rating (1 to 5).")
            return render(request, 'reviews/submit_review.html', {
                'ride': ride,
                'reviewee': reviewee,
                'role': role
            })

        try:
            rating_val = int(rating_val)
            if rating_val < 1 or rating_val > 5:
                raise ValueError
        except ValueError:
            messages.error(request, "Rating must be between 1 and 5.")
            return render(request, 'reviews/submit_review.html', {
                'ride': ride,
                'reviewee': reviewee,
                'role': role
            })

        # Save review details
        Review.objects.create(
            ride=ride,
            reviewer=reviewer,
            reviewee=reviewee,
            rating=rating_val,
            comment=comment_val
        )
        messages.success(request, f"Review for {reviewee.username} submitted successfully!")
        
        # Riders go to history, drivers go to dashboard
        if request.user.is_driver:
            return redirect('accounts:dashboard')
        return redirect('rides:history')

    return render(request, 'reviews/submit_review.html', {
        'ride': ride,
        'reviewee': reviewee,
        'role': role
    })


@login_required
def driver_reviews_view(request, driver_id):
    """
    GET: Display a driver's public profile containing reviews and average rating.
    """
    driver = get_object_or_404(CustomUser, pk=driver_id, role=CustomUser.Role.DRIVER)
    profile = getattr(driver, 'driver_profile', None)
    
    # Retrieve all reviews received by the driver
    reviews = Review.objects.filter(reviewee=driver).select_related('reviewer').order_by('-created_at')
    
    # Calculate average rating
    avg_rating_data = reviews.aggregate(Avg('rating'))
    avg_rating = avg_rating_data['rating__avg']
    if avg_rating is not None:
        avg_rating = round(avg_rating, 1)

    return render(request, 'reviews/driver_profile.html', {
        'driver': driver,
        'profile': profile,
        'reviews': reviews,
        'avg_rating': avg_rating
    })
