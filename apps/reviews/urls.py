from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    # Submit a review for a ride
    path('submit/<int:ride_id>/', views.submit_review_view, name='submit'),
    # View reviews for a driver
    path('drivers/<int:driver_id>/', views.driver_reviews_view, name='driver_reviews'),
]
