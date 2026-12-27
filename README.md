# Intelligent Document Assistant

Ask clear, source-backed questions about your PDF documents.

Intelligent Document Assistant is a local-first document chat application. Upload PDFs, then ask questions in plain English. The application finds the most relevant passages on your computer and uses them as evidence for an AI-generated answer with page-level citations.

> **Important:** document search and storage are local. The final answer is generated through Puter, so the retrieved passages for a question are sent to Puter's AI service. The interface makes this clear before use.

## What it does

- Upload and index text-based PDFs (up to 15 MB by default).
- Search document meaning, not only exact keywords.
- Show the retrieved document passages and page numbers behind each answer.
- Refuse to generate an answer when no passage passes the relevance threshold.
- Keep chat available while moving between Dashboard, Documents, and Chat until it is cleared or the page is refreshed.
- Manage indexed documents from one dashboard.

## How it works, simply

```text
PDF upload
   ↓
Extract text from each page
   ↓
Split text into small overlapping passages
   ↓
Create a numeric meaning-vector for every passage
   ↓
Store vectors locally in ChromaDB

Question
   ↓
Find the closest passages locally
   ↓
Check that they are relevant enough
   ↓
Send only those passages to Puter for an answer with citations
```

This pattern is called **Retrieval-Augmented Generation (RAG)**:

- **Retrieval** finds evidence from your uploaded PDFs.
- **Generation** turns that evidence into a readable answer.

## Tech stack

| Area | Technology |
| --- | --- |
| Frontend | React + Vite |
| Backend API | FastAPI |
| PDF text extraction | PyMuPDF |
| Text splitting | LangChain RecursiveCharacterTextSplitter |
| Local embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Local vector database | ChromaDB |
| Answer generation | Puter.js (`gpt-5-nano`) |

## Quick start

### 1. Start the backend

```bash
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The first run downloads the embedding model. After it is cached, embedding and document retrieval run locally.

Backend API: `http://127.0.0.1:8000`

Interactive API docs: `http://127.0.0.1:8000/docs`

### 2. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

If the backend runs elsewhere, create `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

### 3. Use the app

1. Open **Documents** and upload a PDF.
2. Wait for indexing to finish.
3. Open **AI Chat** and ask a question.
4. Select a citation to inspect the exact source passage and page number.

On the first question, Puter may ask the user to sign in before it generates an answer.

## Retrieval and answer safety

The application uses a default of five retrieved passages and a cosine-distance threshold of `0.80`. Lower distance means a closer semantic match.

If no result meets that threshold, the app returns an **insufficient evidence** message instead of asking the language model to guess. If the generated answer has no valid source citation, the app withholds it and asks the user to rephrase or inspect the sources.

These settings are configurable in `backend/.env`:

```env
CHUNK_SIZE=500
CHUNK_OVERLAP=100
DEFAULT_TOP_K=5
DEFAULT_MAX_DISTANCE=0.80
```

`0.80` is a starting point, not a universal value. Tune it against your own labelled questions and documents.

## API overview

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | API health and number of indexed chunks |
| `POST` | `/upload` | Validate, process, and index a PDF |
| `GET` | `/documents` | List indexed documents |
| `GET` | `/documents/{document_id}` | Get one document's metadata |
| `DELETE` | `/documents/{document_id}` | Delete an indexed document |
| `GET` | `/documents/stats` | Dashboard statistics |
| `POST` | `/retrieve-context` | Retrieve source passages and citation mappings |
| `GET` | `/evaluation/report` | Return the latest locally generated evaluation report |

## Evaluation

The project includes a small labelled retrieval dataset and calculates:

- **Precision@K** — how many returned passages are relevant.
- **Recall@K** — how much of the known relevant evidence was found.
- **F1@K** — balance of precision and recall.
- **MRR** — how early the first relevant passage appears.
- **Abstention accuracy** — whether the system correctly declines unanswerable questions.

Inspect the active local collection:

```bash
cd backend
python -m evaluation.inspect_database
```

Run evaluation:

```bash
python -m evaluation.evaluate_retrieval
```

The command creates `backend/evaluation/evaluation_report.json`, which is intentionally ignored by Git and displayed in the Evaluation view. If chunk IDs change after re-indexing, update `evaluation/evaluation_dataset.json` before running the evaluation again.

## Tests

```bash
cd backend
python -m pytest -q
```

Tests use temporary vector stores and mocked model behavior. They do not require a Puter sign-in or paid AI API calls.

## Project structure

```text
backend/
├── main.py                 # FastAPI routes
├── services/
│   ├── pdf_processor.py    # PDF validation and text extraction
│   ├── chunking.py         # Page-aware passage creation
│   ├── embeddings.py       # Local embedding model
│   ├── vector_store.py     # Persistent ChromaDB access
│   └── rag_pipeline.py     # Retrieval and evidence decision
├── evaluation/             # Retrieval-quality tools and labels
└── tests/                  # Backend tests

frontend/
└── src/
    ├── App.jsx             # Navigation and dashboard
    ├── Chat.jsx            # Chat, citations, and session state
    └── components/         # Document-management UI
```

## Privacy and limitations

- PDF text, embeddings, and the ChromaDB index remain on the local machine.
- Retrieved text is sent to Puter only when an answer is generated.
- Password-protected, corrupted, or non-PDF files are rejected.
- Scanned PDFs are detected, but automatic OCR is not included yet.
- This is a local prototype: it has no authentication, multi-user isolation, or persistent server-side chat history.
- The included evaluation dataset is intentionally small. Expand it with your own documents and labelled questions before making quality claims.

## Author

**Koushik Kumar Tiwari**  
Aspiring AI Engineer · Python · Generative AI · RAG · NLP · FastAPI

## License

Add a license file before distributing or open-sourcing the project.
