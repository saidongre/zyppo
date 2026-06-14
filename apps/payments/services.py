"""
Payment and Razorpay integration services.

Fare formula: fare = base_fare + (distance_km × per_km_rate)
"""

import logging
from decimal import Decimal

import razorpay
from django.conf import settings
from django.utils import timezone

from .models import Payment

logger = logging.getLogger(__name__)


def get_razorpay_client():
    """Return a configured Razorpay client (sandbox or live keys from .env)."""
    return razorpay.Client(
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
    )


def razorpay_configured():
    """True when both Razorpay sandbox keys are set in the environment."""
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def ensure_payment_for_ride(ride):
    """
    Create a pending Payment record when a ride is booked.
    Amount mirrors ride.fare_amount calculated at booking time.
    """
    payment, created = Payment.objects.get_or_create(
        ride=ride,
        defaults={
            'amount': ride.fare_amount,
            'status': Payment.Status.PENDING,
        },
    )
    # Keep amount in sync if ride fare was recalculated before payment
    if not created and payment.status == Payment.Status.PENDING:
        payment.amount = ride.fare_amount
        payment.save(update_fields=['amount', 'updated_at'])
    return payment


def get_fare_breakdown(ride):
    """Return base fare, distance charge, and total for display on payment/receipt pages."""
    distance = Decimal(str(ride.distance_km))
    base = Decimal(settings.BASE_FARE)
    per_km = Decimal(settings.PER_KM_RATE)
    distance_charge = (distance * per_km).quantize(Decimal('0.01'))
    total = (base + distance_charge).quantize(Decimal('0.01'))
    return {
        'base_fare': base,
        'per_km_rate': per_km,
        'distance_km': distance,
        'distance_charge': distance_charge,
        'total': total,
    }


def mark_cash_paid(payment):
    """Record a successful cash payment."""
    payment.method = Payment.Method.CASH
    payment.status = Payment.Status.PAID
    payment.paid_at = timezone.now()
    payment.save(update_fields=['method', 'status', 'paid_at', 'updated_at'])
    return payment


def create_razorpay_order(payment):
    """
    Create a Razorpay order for online payment.
    Amount is sent in paise (INR × 100).
    """
    if not razorpay_configured():
        raise ValueError('Razorpay keys are not configured. Add them to your .env file.')

    client = get_razorpay_client()
    amount_paise = int(payment.amount * 100)

    order = client.order.create({
        'amount': amount_paise,
        'currency': 'INR',
        'receipt': f'ride_{payment.ride_id}',
        'notes': {
            'ride_id': str(payment.ride_id),
            'rider': payment.ride.rider.username,
        },
    })

    payment.method = Payment.Method.ONLINE
    payment.razorpay_order_id = order['id']
    payment.transaction_id = order['id']
    payment.save(update_fields=['method', 'razorpay_order_id', 'transaction_id', 'updated_at'])

    return order


def verify_and_complete_razorpay_payment(payment, razorpay_payment_id, razorpay_order_id, razorpay_signature):
    """
    Verify Razorpay payment signature and mark payment as paid.
    Raises razorpay.errors.SignatureVerificationError on failure.
    """
    client = get_razorpay_client()
    client.utility.verify_payment_signature({
        'razorpay_order_id': razorpay_order_id,
        'razorpay_payment_id': razorpay_payment_id,
        'razorpay_signature': razorpay_signature,
    })

    payment.method = Payment.Method.ONLINE
    payment.status = Payment.Status.PAID
    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_order_id = razorpay_order_id
    payment.razorpay_signature = razorpay_signature
    payment.transaction_id = razorpay_payment_id
    payment.paid_at = timezone.now()
    payment.save()
    return payment


def process_refund_for_ride(ride):
    """
    Refund payment when a ride is cancelled.
    Called from apps.rides.services.process_ride_cancellation.
    """
    try:
        payment = ride.payment
    except Payment.DoesNotExist:
        return None

    if payment.status != Payment.Status.PAID:
        payment.status = Payment.Status.REFUNDED
        payment.save(update_fields=['status', 'updated_at'])
        return payment

    # Online Razorpay refund
    if payment.method == Payment.Method.ONLINE and payment.razorpay_payment_id:
        if razorpay_configured():
            try:
                client = get_razorpay_client()
                amount_paise = int(payment.amount * 100)
                client.payment.refund(payment.razorpay_payment_id, {'amount': amount_paise})
                logger.info('Razorpay refund issued for ride #%s', ride.pk)
            except Exception as exc:
                logger.error('Razorpay refund failed for ride #%s: %s', ride.pk, exc)
        else:
            logger.warning('Razorpay not configured — marking payment refunded locally for ride #%s', ride.pk)

    payment.status = Payment.Status.REFUNDED
    payment.save(update_fields=['status', 'updated_at'])
    return payment
