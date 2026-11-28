from django.core.management.base import BaseCommand

from apps.billing.models import EntitlementDefaults, Plan


class Command(BaseCommand):
    help = "Seed configurable subscription plans (example INR prices)."

    def handle(self, *args, **options):
        specs = [
            ("starter-monthly", "Starter", 49900, Plan.Interval.MONTHLY, EntitlementDefaults.STARTER, 10),
            ("starter-annual", "Starter", 49900 * 10, Plan.Interval.ANNUAL, EntitlementDefaults.STARTER, 11),
            ("professional-monthly", "Professional", 149900, Plan.Interval.MONTHLY, EntitlementDefaults.PROFESSIONAL, 20),
            ("professional-annual", "Professional", 149900 * 10, Plan.Interval.ANNUAL, EntitlementDefaults.PROFESSIONAL, 21),
            ("business-monthly", "Business", 399900, Plan.Interval.MONTHLY, EntitlementDefaults.BUSINESS, 30),
            ("business-annual", "Business", 399900 * 10, Plan.Interval.ANNUAL, EntitlementDefaults.BUSINESS, 31),
        ]
        for slug, name, amount, interval, ents, order in specs:
            Plan.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": f"{name} plan ({interval})",
                    "amount_subunit": amount,
                    "currency": "INR",
                    "interval": interval,
                    "entitlements": ents,
                    "is_active": True,
                    "is_public": True,
                    "sort_order": order,
                },
            )
        self.stdout.write(self.style.SUCCESS("Plans seeded. Edit amounts and Razorpay plan IDs in admin."))
