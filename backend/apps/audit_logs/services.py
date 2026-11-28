from .models import AuditLog


def log_event(*, action: str, user=None, organization=None, ip_address=None, metadata=None):
    return AuditLog.objects.create(
        action=action,
        user=user,
        organization=organization,
        ip_address=ip_address,
        metadata=metadata or {},
    )
