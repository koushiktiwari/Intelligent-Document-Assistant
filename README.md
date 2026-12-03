# Intelligent Document Assistant

An AI-powered document question-answering system built using **Retrieval-Augmented Generation (RAG)**. It allows users to upload PDF documents, retrieve relevant information through semantic search, and ask questions in natural language.

The project demonstrates practical implementation of document processing, vector search, embedding generation, and LLM-powered response generation.

## Key Features

- **PDF Processing:** Extracts text and splits documents into manageable chunks.
- **Semantic Search:** Generates embeddings using Sentence Transformers and retrieves relevant content using ChromaDB.
- **RAG Pipeline:** Supplies retrieved document context to an AI model to generate grounded answers.
- **Source Citations:** Connects generated answers with retrieved document sources.
- **Interactive Chat Interface:** React-based interface for document-based conversations.
- **Document Retrieval:** Supports searching across uploaded document content.

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS |
| Backend | Python, FastAPI |
| Embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector Database | ChromaDB |
| Document Processing | PyMuPDF |
| Text Chunking | LangChain |
| AI Response Generation | Puter.js |

## Architecture

```text
           PDF Upload
                |
                v
       FastAPI Backend
                |
                v
        PDF Text Extraction
                |
                v
          Text Chunking
                |
                v
       Sentence Transformers
          (Embeddings)
                |
                v
           ChromaDB
         (Vector Storage)


         User Question
                |
                v
       React Chat Interface
                |
                v
         FastAPI Retrieval
                |
                v
       Query Embedding
                |
                v
           ChromaDB
       (Semantic Search)
                |
                v
       Relevant Document Context
                |
                v
            Puter.js
        (AI Generation)
                |
                v
        Grounded AI Answer
         + Source Citations
```

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/Intelligent-document-associate.git
cd Intelligent-document-associate
```

### 2. Backend Setup

```bash
cd backend

python -m venv venv
```

Activate the virtual environment:

**macOS / Linux**
```bash
source venv/bin/activate
```

**Windows**
```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
uvicorn main:app --reload
```

Backend API documentation:

`http://localhost:8000/docs`

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL provided by Vite in your terminal.

## How It Works

1. Upload a PDF document through the web interface.
2. The backend extracts and chunks the document text.
3. Sentence Transformers converts chunks into vector embeddings.
4. ChromaDB stores the embeddings for semantic retrieval.
5. Submit a natural-language question through the chat interface.
6. The backend retrieves relevant document chunks.
7. Puter.js generates an answer using the retrieved context.

## Engineering Highlights

- Implemented an end-to-end RAG workflow.
- Integrated semantic retrieval using vector embeddings.
- Built a persistent vector storage layer with ChromaDB.
- Connected a React frontend with a FastAPI backend.
- Separated document ingestion, embedding generation, retrieval, and response generation into modular components.

## Future Improvements

- Hybrid search combining semantic and keyword retrieval.
- Reranking for improved retrieval relevance.
- User authentication and document-level access control.
- Retrieval evaluation using Precision@K, Recall@K, and MRR.
- Production deployment and monitoring.

## Author

**KOUSHIK KUMAR TIWARI**

Aspiring AI Engineer | Python | Generative AI | RAG | NLP | FastAPI

