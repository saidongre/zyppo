"""URL routes for the rides app."""

from django.urls import path

from . import views

app_name = 'rides'

urlpatterns = [
    path('book/', views.booking_view, name='book'),
    path('history/', views.ride_history_view, name='history'),
    path('<int:ride_id>/track/', views.track_ride_view, name='track'),
    path('<int:ride_id>/cancel/', views.cancel_ride_view, name='cancel'),
    path('<int:ride_id>/accept/', views.accept_ride_view, name='accept'),
    path('<int:ride_id>/reject/', views.reject_ride_view, name='reject'),
    path('<int:ride_id>/api/status/', views.ride_status_api, name='api_status'),
    path('api/drivers/', views.available_drivers_api, name='api_drivers'),
]
