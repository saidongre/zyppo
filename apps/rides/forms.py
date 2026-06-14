"""Forms for ride booking."""

from django import forms

from .models import Ride


class RideBookingForm(forms.ModelForm):
    """Validates pickup/drop data submitted from the booking map page."""

    class Meta:
        model = Ride
        fields = (
            'pickup_address', 'drop_address',
            'pickup_lat', 'pickup_lng',
            'drop_lat', 'drop_lng',
        )
        widgets = {
            'pickup_address': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'drop_address': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
        }

    def clean(self):
        cleaned = super().clean()
        required = [
            'pickup_address', 'drop_address',
            'pickup_lat', 'pickup_lng', 'drop_lat', 'drop_lng',
        ]
        for field in required:
            if not cleaned.get(field):
                raise forms.ValidationError(
                    'Please set both pickup and drop locations on the map.'
                )
        return cleaned
