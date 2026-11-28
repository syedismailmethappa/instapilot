from .base import BillingProvider
from .razorpay_provider import RazorpayProvider


def get_provider(name: str | None = None) -> BillingProvider:
    from django.conf import settings

    name = name or settings.DEFAULT_BILLING_PROVIDER
    if name == "razorpay":
        return RazorpayProvider()
    raise ValueError(f"Unknown billing provider: {name}")
