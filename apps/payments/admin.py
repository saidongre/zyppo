"""Django admin for payments."""

from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'ride', 'amount', 'method', 'status',
        'transaction_id', 'paid_at', 'created_at',
    )
    list_filter = ('status', 'method', 'created_at')
    search_fields = ('ride__id', 'transaction_id', 'razorpay_payment_id')
    readonly_fields = ('created_at', 'updated_at', 'paid_at')
    raw_id_fields = ('ride',)
