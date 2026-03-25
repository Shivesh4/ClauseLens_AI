from fastapi import FastAPI, UploadFile, File, Form, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
import os
import uuid
import json

from .db import get_db
from packages.core.extract_text import extract_text_from_pdf
from packages.core.chunk_text import chunk_text
from packages.core.embeddings import generate_embedding
from packages.core.retrieval import retrieve_similar_chunks

app = FastAPI(title="ClauseLens AI")

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.get("/")
def root():
    return {"message": "ClauseLens AI API running"}


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "healthy", "database": "connected"}


@app.post("/docs/upload")
async def upload_doc(
    file: UploadFile = File(...),
    doc_type: str = Form(...),
    db: Session = Depends(get_db)
):
    file_ext = os.path.splitext(file.filename)[1].lower()
    stored_name = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, stored_name)

    with open(file_path, "wb") as f:
        f.write(await file.read())

    extracted_text = ""
    if file_ext == ".pdf":
        extracted_text = extract_text_from_pdf(file_path)

    result = db.execute(
        text("""
        INSERT INTO documents (filename, doc_type, storage_path, extracted_text, status)
        VALUES (:filename, :doc_type, :storage_path, :extracted_text, 'uploaded')
        RETURNING id
        """),
        {
            "filename": file.filename,
            "doc_type": doc_type,
            "storage_path": file_path,
            "extracted_text": extracted_text
        }
    )

    document_id = result.fetchone()[0]

    chunks = chunk_text(extracted_text, max_chars=900, overlap_chars=120)

    for idx, chunk in enumerate(chunks):
        chunk_result = db.execute(
            text("""
            INSERT INTO chunks (document_id, chunk_index, chunk_text, source_meta)
            VALUES (:document_id, :chunk_index, :chunk_text, CAST(:source_meta AS JSONB))
            RETURNING id
            """),
            {
                "document_id": document_id,
                "chunk_index": idx,
                "chunk_text": chunk,
                "source_meta": json.dumps({})
            }
        )

        chunk_id = chunk_result.fetchone()[0]

        vector = generate_embedding(chunk)

        db.execute(
            text("""
            INSERT INTO chunk_embeddings (chunk_id, embedding)
            VALUES (:chunk_id, :embedding)
            """),
            {
                "chunk_id": chunk_id,
                "embedding": vector
            }
        )

    db.commit()

    return {
        "document_id": document_id,
        "message": "File uploaded successfully",
        "text_length": len(extracted_text),
        "chunks_created": len(chunks),
        "embeddings_created": len(chunks)
    }

@app.get("/docs/{document_id}/search")
def search_document(
    document_id: int,
    query: str,
    db: Session = Depends(get_db)
):
    results = retrieve_similar_chunks(db, document_id, query, top_k=5)

    return {
        "document_id": document_id,
        "query": query,
        "results": results
    }