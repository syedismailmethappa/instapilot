from django.urls import path

from .views import (
    CancelSubscriptionView,
    CheckoutVerifyView,
    CheckoutView,
    InvoiceListView,
    PaymentListView,
    PlanListView,
    SubscriptionView,
    razorpay_webhook,
)

urlpatterns = [
    path("plans/", PlanListView.as_view(), name="billing_plans"),
    path("subscription/", SubscriptionView.as_view(), name="billing_subscription"),
    path("checkout/", CheckoutView.as_view(), name="billing_checkout"),
    path("checkout/verify/", CheckoutVerifyView.as_view(), name="billing_checkout_verify"),
    path("cancel/", CancelSubscriptionView.as_view(), name="billing_cancel"),
    path("payments/", PaymentListView.as_view(), name="billing_payments"),
    path("invoices/", InvoiceListView.as_view(), name="billing_invoices"),
    path("webhooks/razorpay/", razorpay_webhook, name="billing_razorpay_webhook"),
]
