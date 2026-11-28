from django.db.models import Q

from .models import KnowledgeChunk, KnowledgeItem


def index_item(item: KnowledgeItem):
    KnowledgeChunk.objects.filter(item=item).delete()
    from .processing import chunk_text

    for i, chunk in enumerate(chunk_text(f"{item.title}\n{item.body}")):
        KnowledgeChunk.objects.create(
            organization=item.organization, item=item, content=chunk, position=i
        )


def retrieve_knowledge(organization, query: str, limit: int = 5) -> str:
    if not query:
        items = KnowledgeItem.objects.filter(organization=organization, is_active=True, ai_enabled=True)[:5]
        return "\n---\n".join(f"{i.title}: {i.body[:400]}" for i in items)
    terms = [t for t in query.split() if len(t) > 2][:6]
    q = Q()
    for term in terms:
        q |= Q(content__icontains=term)
    chunks = (
        KnowledgeChunk.objects.filter(organization=organization, item__is_active=True, item__ai_enabled=True)
        .filter(q if terms else Q())
        .select_related("item")[:limit]
    )
    if not chunks:
        items = KnowledgeItem.objects.filter(organization=organization, is_active=True, ai_enabled=True)[:3]
        return "\n---\n".join(f"{i.title}: {i.body[:400]}" for i in items)
    return "\n---\n".join(c.content for c in chunks)
