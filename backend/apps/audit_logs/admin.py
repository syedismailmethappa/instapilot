from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "user", "organization", "created_at")
    readonly_fields = ("action", "user", "organization", "ip_address", "metadata", "created_at", "updated_at")
