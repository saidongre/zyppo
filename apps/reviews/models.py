from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings
from apps.rides.models import Ride

class Review(models.Model):
    """Model to store ratings and comments for a ride."""
    # Using ForeignKey instead of OneToOneField to support both rider reviewing driver
    # and driver reviewing rider for the same ride.
    ride = models.ForeignKey(Ride, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='given_reviews')
    reviewee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_reviews')
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Enforce that a reviewer can only review a ride once
        unique_together = ('ride', 'reviewer')

    def __str__(self):
        return f"Review for Ride #{self.ride.id} by {self.reviewer.username} ({self.rating}/5)"
