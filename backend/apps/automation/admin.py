from django.contrib import admin

from .models import AutomationLog, AutomationRule

admin.site.register(AutomationRule)
admin.site.register(AutomationLog)
