from django.urls import path
from apps.reviews import views as review_views
from . import views

app_name = 'drivers'

urlpatterns = [
    path('<int:driver_id>/reviews/', review_views.driver_reviews_view, name='reviews'),
    path('toggle-availability/', views.toggle_availability_view, name='toggle_availability'),
]
