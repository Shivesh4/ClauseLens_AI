from sqlalchemy import text
from sqlalchemy.orm import Session
from packages.core.embeddings import generate_embedding


def retrieve_similar_chunks(
    db: Session,
    document_id: int,
    query: str,
    top_k: int = 5
):
    query_embedding = generate_embedding(query)

    sql = text("""
        SELECT
            c.id AS chunk_id,
            c.chunk_index,
            c.chunk_text,
            ce.embedding <=> CAST(:query_embedding AS vector) AS distance
        FROM chunks c
        JOIN chunk_embeddings ce ON c.id = ce.chunk_id
        WHERE c.document_id = :document_id
        ORDER BY ce.embedding <=> CAST(:query_embedding AS vector)
        LIMIT :top_k
    """)

    result = db.execute(
        sql,
        {
            "query_embedding": str(query_embedding),
            "document_id": document_id,
            "top_k": top_k
        }
    )

    rows = result.fetchall()

    return [
        {
            "chunk_id": row.chunk_id,
            "chunk_index": row.chunk_index,
            "chunk_text": row.chunk_text,
            "distance": float(row.distance)
        }
        for row in rows
    ]