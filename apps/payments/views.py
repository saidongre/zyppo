"""
Payment views — initiate pay, verify Razorpay, receipt, refund.
"""

import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from apps.rides.models import Ride

from .models import Payment
from .services import (
    create_razorpay_order,
    ensure_payment_for_ride,
    get_fare_breakdown,
    mark_cash_paid,
    process_refund_for_ride,
    razorpay_configured,
    verify_and_complete_razorpay_payment,
)


def _get_ride_for_rider(request, ride_id):
    """Fetch ride ensuring the logged-in user is the rider (or admin)."""
    ride = get_object_or_404(Ride, pk=ride_id)
    if ride.rider_id != request.user.id and not request.user.is_admin_user:
        messages.error(request, 'You can only pay for your own rides.')
        return None
    return ride


@login_required
@require_GET
def pay_view(request, ride_id):
    """GET /payments/pay/<ride_id>/ — payment page with cash and Razorpay options."""
    ride = _get_ride_for_rider(request, ride_id)
    if not ride:
        return redirect('rides:history')

    payment = ensure_payment_for_ride(ride)

    if payment.is_paid:
        messages.info(request, 'This ride is already paid.')
        return redirect('payments:receipt', ride_id=ride.pk)

    return render(request, 'payments/pay.html', {
        'ride': ride,
        'payment': payment,
        'breakdown': get_fare_breakdown(ride),
        'razorpay_enabled': razorpay_configured(),
        'razorpay_key_id': settings.RAZORPAY_KEY_ID,
    })


@login_required
@require_POST
def pay_initiate_view(request, ride_id):
    """
    POST /payments/pay/<ride_id>/ — initiate cash or online payment.
    For online: returns JSON with Razorpay order details (AJAX).
    """
    ride = _get_ride_for_rider(request, ride_id)
    if not ride:
        return redirect('rides:history')

    payment = ensure_payment_for_ride(ride)
    method = request.POST.get('method', '')

    if payment.is_paid:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Already paid'}, status=400)
        messages.info(request, 'Already paid.')
        return redirect('payments:receipt', ride_id=ride.pk)

    if method == 'cash':
        mark_cash_paid(payment)
        messages.success(request, f'Cash payment of ₹{payment.amount} recorded for Ride #{ride.pk}.')
        return redirect('payments:receipt', ride_id=ride.pk)

    if method == 'online':
        if not razorpay_configured():
            msg = 'Online payment is not configured. Add RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET to .env.'
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': msg}, status=400)
            messages.error(request, msg)
            return redirect('payments:pay', ride_id=ride.pk)

        try:
            order = create_razorpay_order(payment)
            return JsonResponse({
                'order_id': order['id'],
                'amount': order['amount'],
                'currency': order['currency'],
                'key_id': settings.RAZORPAY_KEY_ID,
                'ride_id': ride.pk,
            })
        except Exception as exc:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': str(exc)}, status=500)
            messages.error(request, f'Could not create payment order: {exc}')
            return redirect('payments:pay', ride_id=ride.pk)

    messages.error(request, 'Invalid payment method.')
    return redirect('payments:pay', ride_id=ride.pk)


@login_required
@require_POST
def verify_payment_view(request, ride_id):
    """POST /payments/verify/<ride_id>/ — verify Razorpay signature after checkout."""
    ride = _get_ride_for_rider(request, ride_id)
    if not ride:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    payment = get_object_or_404(Payment, ride=ride)

    try:
        if request.content_type == 'application/json':
            data = json.loads(request.body)
        else:
            data = request.POST

        verify_and_complete_razorpay_payment(
            payment,
            data['razorpay_payment_id'],
            data['razorpay_order_id'],
            data['razorpay_signature'],
        )
        return JsonResponse({
            'success': True,
            'redirect': f'/payments/receipt/{ride.pk}/',
        })
    except Exception as exc:
        return JsonResponse({'error': str(exc)}, status=400)


@login_required
@require_GET
def receipt_view(request, ride_id):
    """GET /payments/receipt/<ride_id>/ — printable payment receipt."""
    ride = get_object_or_404(Ride, pk=ride_id)
    if ride.rider_id != request.user.id and not request.user.is_admin_user:
        messages.error(request, 'Access denied.')
        return redirect('home')

    payment = ensure_payment_for_ride(ride)
    breakdown = get_fare_breakdown(ride)

    return render(request, 'payments/receipt.html', {
        'ride': ride,
        'payment': payment,
        'breakdown': breakdown,
    })


@login_required
@require_POST
def refund_view(request, ride_id):
    """POST /payments/refund/<ride_id>/ — process refund for a ride."""
    ride = get_object_or_404(Ride, pk=ride_id)

    if ride.rider_id != request.user.id and not request.user.is_admin_user:
        messages.error(request, 'Access denied.')
        return redirect('rides:history')

    payment = process_refund_for_ride(ride)
    if payment:
        messages.success(request, f'Refund processed for Ride #{ride.pk}.')
    else:
        messages.info(request, 'No payment found for this ride.')
    return redirect('rides:history')
