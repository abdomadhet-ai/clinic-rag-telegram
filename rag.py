"""RAG building blocks: chunking, embeddings, and vector search in Supabase."""

from openai import OpenAI
from supabase import Client, create_client

import config

# Clients are created lazily so modules can be imported without credentials
_openai_client = None
_supabase_client = None


def get_openai() -> OpenAI:
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
    return _openai_client


def get_supabase() -> Client:
    global _supabase_client
    if _supabase_client is None:
        _supabase_client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
    return _supabase_client


def smart_chunk(text: str, max_chunk: int = config.MAX_CHUNK, overlap: int = config.CHUNK_OVERLAP) -> list[str]:
    """Split text into paragraphs; split long paragraphs by characters with overlap."""
    chunks = []

    for paragraph in text.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        if len(paragraph) <= max_chunk:
            chunks.append(paragraph)
            continue

        step = max_chunk - overlap
        for start in range(0, len(paragraph), step):
            piece = paragraph[start:start + max_chunk].strip()
            if piece:
                chunks.append(piece)
            if start + max_chunk >= len(paragraph):
                break

    return chunks


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts in a single API call."""
    response = get_openai().embeddings.create(model=config.EMBED_MODEL, input=texts)
    return [item.embedding for item in response.data]


def embed_query(question: str) -> list[float]:
    return embed_documents([question])[0]


def search(question: str, match_count: int = config.MATCH_COUNT) -> list[dict]:
    """Return the closest chunks for this business, sorted by similarity."""
    response = get_supabase().rpc(
        "match_documents",
        {
            "query_embedding": embed_query(question),
            "filter_business_id": config.BUSINESS_ID,
            "match_count": match_count,
        },
    ).execute()

    return response.data or []
