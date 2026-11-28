from abc import ABC, abstractmethod


class BillingProvider(ABC):
    name = "base"

    @abstractmethod
    def create_subscription_checkout(self, *, plan, organization, customer_email: str) -> dict:
        """Return provider subscription/checkout payload. Must not activate local subscription."""

    @abstractmethod
    def cancel_subscription(self, provider_subscription_id: str) -> dict:
        pass

    @abstractmethod
    def verify_checkout_signature(self, payment_id: str, subscription_id: str, signature: str) -> bool:
        pass

    @abstractmethod
    def verify_webhook_signature(self, raw_body: bytes, signature: str) -> bool:
        pass
