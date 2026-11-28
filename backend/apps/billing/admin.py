from django.contrib import admin

from .models import BillingEvent, Invoice, Payment, Plan, Subscription, UsagePeriod


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "amount_subunit", "interval", "is_active", "provider_plan_id")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("organization", "status", "plan", "trial_ends_at", "provider_subscription_id")


admin.site.register(Payment)
admin.site.register(Invoice)
admin.site.register(BillingEvent)
admin.site.register(UsagePeriod)
