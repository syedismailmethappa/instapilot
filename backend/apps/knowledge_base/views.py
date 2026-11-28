from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.billing.entitlements import feature_allowed
from apps.common.permissions import OwnerAdminPermission

from .models import KnowledgeItem
from .processing import extract_text
from .retrieval import index_item


class KnowledgeListView(APIView):
    permission_classes = [OwnerAdminPermission]

    def get(self, request):
        qs = KnowledgeItem.objects.filter(organization=request.user.active_organization)
        return Response([_item(i) for i in qs])

    def post(self, request):
        org = request.user.active_organization
        if not feature_allowed(org, "knowledge_base"):
            return Response({"detail": "Knowledge base is not included in the current plan"}, status=403)
        item = KnowledgeItem.objects.create(
            organization=org,
            kind=request.data.get("kind") or KnowledgeItem.Kind.FAQ,
            title=request.data.get("title") or "Untitled",
            body=request.data.get("body") or "",
            ai_enabled=bool(request.data.get("ai_enabled", True)),
        )
        index_item(item)
        return Response(_item(item), status=status.HTTP_201_CREATED)


class KnowledgeDetailView(APIView):
    permission_classes = [OwnerAdminPermission]

    def patch(self, request, item_id):
        item = KnowledgeItem.objects.filter(id=item_id, organization=request.user.active_organization).first()
        if not item:
            return Response({"detail": "Not found"}, status=404)
        for field in ("kind", "title", "body", "is_active", "ai_enabled"):
            if field in request.data:
                setattr(item, field, request.data[field])
        item.save()
        index_item(item)
        return Response(_item(item))

    def delete(self, request, item_id):
        deleted, _ = KnowledgeItem.objects.filter(id=item_id, organization=request.user.active_organization).delete()
        if not deleted:
            return Response({"detail": "Not found"}, status=404)
        return Response(status=204)


class KnowledgeUploadView(APIView):
    permission_classes = [OwnerAdminPermission]

    def post(self, request):
        org = request.user.active_organization
        if not feature_allowed(org, "knowledge_base"):
            return Response({"detail": "Knowledge base is not included in the current plan"}, status=403)
        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response({"detail": "file required"}, status=400)
        try:
            text = extract_text(uploaded)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        item = KnowledgeItem.objects.create(
            organization=org,
            kind=KnowledgeItem.Kind.DOCUMENT,
            title=uploaded.name,
            body=text,
        )
        index_item(item)
        return Response(_item(item), status=201)


def _item(item: KnowledgeItem) -> dict:
    return {
        "id": str(item.id),
        "kind": item.kind,
        "title": item.title,
        "body": item.body,
        "is_active": item.is_active,
        "ai_enabled": item.ai_enabled,
    }
