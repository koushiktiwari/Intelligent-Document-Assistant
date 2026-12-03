"""FastAPI application entry point."""

import logging
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

load_dotenv()

from config import (  # noqa: E402
    CORS_ORIGINS,
    DEFAULT_MAX_DISTANCE,
    DEFAULT_TOP_K,
    MAX_UPLOAD_BYTES,
)
from services.document_pipeline import DocumentPipeline  # noqa: E402
from services.rag_pipeline import RAGPipeline  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Intelligent Document Assistant",
    description="AI-powered document question answering using local RAG and Puter.js",
    version="2.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = DocumentPipeline()
rag_pipeline = RAGPipeline(
    embedding_generator=pipeline.embedding_generator,
    vector_store=pipeline.vector_store,
)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(DEFAULT_TOP_K, ge=1, le=20)
    max_distance: float = Field(DEFAULT_MAX_DISTANCE, ge=0, le=2)
    document_id: Optional[str] = Field(None, max_length=64)

    @field_validator("document_id")
    @classmethod
    def validate_document_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if value.lower() == "string":
            raise ValueError(
                "document_id='string' is a Swagger placeholder; provide a real document ID or null."
            )
        return value


@app.get("/")
def home():
    return {
        "message": "Intelligent Document Assistant API is running",
        "generation_provider": "Puter.js",
        "vector_store": "ChromaDB",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "indexed_chunks": pipeline.vector_store.get_collection_count(),
    }


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    try:
        pdf_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
        if len(pdf_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"PDF must not exceed {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
            )

        if not pdf_bytes:
            raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")
        if not pdf_bytes.startswith(b"%PDF-"):
            raise HTTPException(status_code=400, detail="Invalid PDF file signature.")

        result = pipeline.process_document(pdf_bytes=pdf_bytes, filename=file.filename)
        return {
            "success": True,
            "message": "Document processed and stored successfully.",
            "document": result,
        }
    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Unexpected document processing failure")
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while processing the PDF.",
        )
    finally:
        await file.close()


@app.get("/documents")
def list_documents():
    documents = pipeline.vector_store.list_documents()
    return {
        "success": True,
        "documents": documents,
        "count": len(documents),
        "total_chunks": pipeline.vector_store.get_collection_count(),
    }


@app.get("/documents/stats")
def document_stats():
    documents = pipeline.vector_store.list_documents()
    return {
        "total_documents": len(documents),
        "total_chunks": pipeline.vector_store.get_collection_count(),
        "recent_documents": documents[:5],
    }


@app.get("/documents/{document_id}")
def get_document(document_id: str):
    document = pipeline.vector_store.get_document(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"success": True, "document": document}


@app.delete("/documents/{document_id}")
def delete_document(document_id: str):
    deleted = pipeline.vector_store.delete_document(document_id)
    if deleted == 0:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {
        "success": True,
        "document_id": document_id,
        "deleted_chunks": deleted,
    }


@app.post("/chat")
def chat_with_documents(request: ChatRequest):
    try:
        result = rag_pipeline.ask(
            question=request.question,
            top_k=request.top_k,
            max_distance=request.max_distance,
            document_id=request.document_id,
        )
        return {"success": True, "data": result}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Unexpected chat retrieval failure")
        raise HTTPException(status_code=500, detail="Failed to retrieve document context.")


@app.post("/retrieve-context")
def retrieve_context(request: ChatRequest):
    try:
        context, citations = rag_pipeline.build_context(
            rag_pipeline.retrieve_context(
                question=request.question,
                top_k=request.top_k,
                max_distance=request.max_distance,
                document_id=request.document_id,
            )
        )
        return {
            "success": True,
            "context": context,
            "citations": citations,
            "sources": list(citations.values()),
            "retrieved_chunks": len(citations),
            "message": (
                "Relevant document content retrieved successfully."
                if citations
                else "No sufficiently relevant document content found."
            ),
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        logger.exception("Context retrieval failed")
        raise HTTPException(status_code=500, detail="Failed to retrieve document context.")


@app.get("/evaluation/report")
def evaluation_report():
    from pathlib import Path
    import json

    report_path = Path(__file__).resolve().parent / "evaluation" / "evaluation_report.json"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="No evaluation report has been generated.")
    try:
        return json.loads(report_path.read_text(encoding="utf-8"))
    except Exception:
        raise HTTPException(status_code=500, detail="The evaluation report could not be read.")

