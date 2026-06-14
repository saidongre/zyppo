"""URL routes for the payments app."""

from django.urls import path

from . import views

app_name = 'payments'

urlpatterns = [
    path('pay/<int:ride_id>/', views.pay_view, name='pay'),
    path('pay/<int:ride_id>/initiate/', views.pay_initiate_view, name='pay_initiate'),
    path('verify/<int:ride_id>/', views.verify_payment_view, name='verify'),
    path('receipt/<int:ride_id>/', views.receipt_view, name='receipt'),
    path('refund/<int:ride_id>/', views.refund_view, name='refund'),
]
