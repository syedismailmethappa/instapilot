from django.contrib import admin

from .models import AIGeneration, AISettings

admin.site.register(AISettings)
admin.site.register(AIGeneration)
