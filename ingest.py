"""Load policies.txt into Supabase: chunk, embed, and replace the previous version."""

import config
from rag import embed_documents, get_supabase, smart_chunk


def run_ingest() -> int:
    """Re-ingest the policies file and return the number of stored chunks."""
    text = config.POLICIES_FILE.read_text(encoding="utf-8")
    chunks = smart_chunk(text)
    if not chunks:
        print("Policies file is empty, nothing to ingest.")
        return 0

    embeddings = embed_documents(chunks)
    supabase = get_supabase()

    # Replace old chunks from the same source so re-runs don't duplicate data
    supabase.table("documents").delete() \
        .eq("business_id", config.BUSINESS_ID) \
        .eq("source", config.SOURCE_NAME) \
        .execute()

    rows = [
        {
            "business_id": config.BUSINESS_ID,
            "source": config.SOURCE_NAME,
            "content": chunk,
            "embedding": embedding,
        }
        for chunk, embedding in zip(chunks, embeddings)
    ]
    supabase.table("documents").insert(rows).execute()

    return len(rows)


if __name__ == "__main__":
    count = run_ingest()
    print(f"Stored {count} chunks for business {config.BUSINESS_ID}")
