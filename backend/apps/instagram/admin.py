from django.contrib import admin

from .models import InstagramAccount


@admin.register(InstagramAccount)
class InstagramAccountAdmin(admin.ModelAdmin):
    list_display = ("username", "ig_user_id", "organization", "status", "webhook_subscribed")
    readonly_fields = ("encrypted_access_token",)
