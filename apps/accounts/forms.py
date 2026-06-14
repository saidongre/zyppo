"""
Registration and profile forms for riders and drivers.
"""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import CustomUser, DriverProfile


class RiderRegistrationForm(UserCreationForm):
    """Sign-up form for passengers (riders)."""

    email = forms.EmailField(required=True)
    phone_number = forms.CharField(
        max_length=15,
        required=True,
        widget=forms.TextInput(attrs={'placeholder': '+91 9876543210'}),
    )

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'phone_number', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.phone_number = self.cleaned_data['phone_number']
        user.role = CustomUser.Role.RIDER
        if commit:
            user.save()
        return user


class DriverRegistrationForm(UserCreationForm):
    """Sign-up form for drivers — creates CustomUser + DriverProfile."""

    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)
    license_number = forms.CharField(max_length=50, required=True)
    vehicle_type = forms.ChoiceField(choices=DriverProfile.VehicleType.choices)
    vehicle_plate = forms.CharField(max_length=20, required=True)

    class Meta:
        model = CustomUser
        fields = (
            'username', 'email', 'phone_number',
            'license_number', 'vehicle_type', 'vehicle_plate',
            'password1', 'password2',
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.phone_number = self.cleaned_data['phone_number']
        user.role = CustomUser.Role.DRIVER
        if commit:
            user.save()
            DriverProfile.objects.create(
                user=user,
                license_number=self.cleaned_data['license_number'],
                vehicle_type=self.cleaned_data['vehicle_type'],
                vehicle_plate=self.cleaned_data['vehicle_plate'],
            )
        return user


class UserProfileForm(forms.ModelForm):
    """Update basic user info and profile picture."""

    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone_number', 'profile_picture')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'}),
        }


class DriverProfileForm(forms.ModelForm):
    """Update driver vehicle details."""

    class Meta:
        model = DriverProfile
        fields = ('license_number', 'vehicle_type', 'vehicle_plate')
        widgets = {
            'license_number': forms.TextInput(attrs={'class': 'form-control'}),
            'vehicle_type': forms.Select(attrs={'class': 'form-select'}),
            'vehicle_plate': forms.TextInput(attrs={'class': 'form-control'}),
        }


class CustomLoginForm(AuthenticationForm):
    """Styled login form with Bootstrap classes."""

    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'}),
    )
