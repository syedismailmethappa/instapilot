from django.urls import path

from .views import KnowledgeDetailView, KnowledgeListView, KnowledgeUploadView

urlpatterns = [
    path("", KnowledgeListView.as_view(), name="knowledge_list"),
    path("upload/", KnowledgeUploadView.as_view(), name="knowledge_upload"),
    path("<uuid:item_id>/", KnowledgeDetailView.as_view(), name="knowledge_detail"),
]
