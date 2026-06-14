"""
Ride booking models.
"""

from django.conf import settings
from django.db import models


class Ride(models.Model):
    """A taxi ride from pickup to drop location."""

    class Status(models.TextChoices):
        REQUESTED = 'requested', 'Requested'
        ACCEPTED = 'accepted', 'Accepted'
        IN_PROGRESS = 'in_progress', 'In Progress'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    rider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='rides_as_rider',
    )
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rides_as_driver',
    )
    pickup_address = models.CharField(max_length=500)
    drop_address = models.CharField(max_length=500)
    pickup_lat = models.DecimalField(max_digits=9, decimal_places=6)
    pickup_lng = models.DecimalField(max_digits=9, decimal_places=6)
    drop_lat = models.DecimalField(max_digits=9, decimal_places=6)
    drop_lng = models.DecimalField(max_digits=9, decimal_places=6)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.REQUESTED,
    )
    fare_amount = models.DecimalField(max_digits=10, decimal_places=2)
    distance_km = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        help_text='Trip distance used for fare calculation.',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Ride #{self.pk} — {self.rider.username} ({self.status})'

    @property
    def is_cancellable(self):
        """Rider may cancel before the trip starts."""
        return self.status in (self.Status.REQUESTED, self.Status.ACCEPTED)

    @property
    def is_active(self):
        return self.status in (
            self.Status.REQUESTED,
            self.Status.ACCEPTED,
            self.Status.IN_PROGRESS,
        )
