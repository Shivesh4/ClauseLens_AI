from fastapi import FastAPI, UploadFile, File, Form, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
import os
import uuid
from .db import get_db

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
    file_ext = os.path.splitext(file.filename)[1]
    stored_name = f"{uuid.uuid4()}{file_ext}"

    file_path = os.path.join(UPLOAD_DIR, stored_name)

    with open(file_path, "wb") as f:
        f.write(await file.read())

    result = db.execute(
        text("""
        INSERT INTO documents (filename, doc_type, storage_path, status)
        VALUES (:filename, :doc_type, :storage_path, 'uploaded')
        RETURNING id
        """),
        {
            "filename": file.filename,
            "doc_type": doc_type,
            "storage_path": file_path
        }
    )

    document_id = result.fetchone()[0]
    db.commit()

    return {
        "document_id": document_id,
        "message": "File uploaded successfully"
    }