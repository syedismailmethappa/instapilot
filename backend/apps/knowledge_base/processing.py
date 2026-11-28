ALLOWED_TYPES = {"text/plain", "text/markdown", "application/json"}
MAX_BYTES = 1_000_000


def extract_text(uploaded) -> str:
    content_type = getattr(uploaded, "content_type", "") or "text/plain"
    if content_type not in ALLOWED_TYPES and not uploaded.name.endswith((".txt", ".md")):
        raise ValueError("Unsupported file type. Upload .txt or .md files.")
    data = uploaded.read()
    if len(data) > MAX_BYTES:
        raise ValueError("File too large")
    return data.decode("utf-8", errors="ignore")


def chunk_text(text: str, size: int = 800) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    return [text[i : i + size] for i in range(0, len(text), size)]
