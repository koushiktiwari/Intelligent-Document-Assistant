# Intelligent Document Assistant

A portfolio-quality retrieval-augmented generation application for querying PDF documents. The backend uses FastAPI, PyMuPDF, LangChain RecursiveCharacterTextSplitter, `sentence-transformers/all-MiniLM-L6-v2`, and persistent ChromaDB. Frontend answer generation uses Puter.js; no OpenAI API key is required.

## Features

- PDF signature, corruption, encryption, and text-content validation
- Page-level extraction and scanned-document warnings
- Stable document-aware chunk IDs and metadata
- Duplicate-safe ChromaDB upserts and document deletion
- Configurable top-K and cosine-distance filtering
- Puter.js chat generation with verified source-ID citations
- Document dashboard and drag-and-drop upload
- Source preview and chat history within the active session
- Fixed-K retrieval evaluation with Precision@K, Recall@K, F1, MRR, and latency
- Responsive light and dark React interface

## Architecture

```text
React / Puter.js
      |
      v
FastAPI retrieval API
      |
      v
PyMuPDF -> RecursiveCharacterTextSplitter -> MiniLM embeddings -> ChromaDB
```

Puter.js generation occurs in the browser. The frontend sends retrieved document context to Puter, so users are informed in the UI that document text leaves the browser for Puter's AI service.

## Local setup

### Backend

```bash
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Backend URL: `http://127.0.0.1:8000`  
API documentation: `http://127.0.0.1:8000/docs`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: `http://127.0.0.1:5173`

Optional frontend environment variable:

```env
VITE_API_URL=http://127.0.0.1:8000
```

## API endpoints

| Method | Endpoint                   | Purpose                                        |
| ------ | -------------------------- | ---------------------------------------------- |
| GET    | `/health`                  | Health and indexed chunk count                 |
| POST   | `/upload`                  | Upload and index a PDF                         |
| GET    | `/documents`               | List indexed documents                         |
| GET    | `/documents/{document_id}` | Document details                               |
| DELETE | `/documents/{document_id}` | Delete document chunks                         |
| GET    | `/documents/stats`         | Dashboard statistics                           |
| POST   | `/retrieve-context`        | Retrieve context and citations                 |
| POST   | `/chat`                    | Retrieve context for frontend Puter generation |
| GET    | `/evaluation/report`       | Latest generated evaluation report             |

## Retrieval configuration

Cosine distance is used by ChromaDB. Lower values indicate stronger similarity. The default maximum distance is `0.80`, and both it and top-K can be configured by request or environment variables. For a new document collection, calibrate the threshold using `evaluation/evaluation_dataset.json` rather than treating `0.35` or any other fixed value as universal.

## Evaluation

Inspect the collection:

```bash
cd backend
python -m evaluation.inspect_database
python -m evaluation.inspect_database --json
```

Run the baseline:

```bash
python -m evaluation.evaluate_retrieval
```

This writes `evaluation/evaluation_report.json` and prints question-level and aggregate results. The dashboard reads this report. Results are real measurements and must be updated after documents or labels change.

## Tests

```bash
cd backend
python -m pytest -q
```

Tests use temporary vector databases and mocks for model-dependent behavior. Paid AI API calls are not required.

## Security and privacy

- The upload limit defaults to 15 MB.
- PDF files are checked by signature and opened safely with PyMuPDF.
- Password-protected and corrupted PDFs return validation errors.
- Retrieved text is explicitly treated as untrusted context.
- Citations are constructed only from backend source mappings.
- Puter.js authentication is handled in the browser.
- No API keys or secrets should be placed in frontend source.

## Known limitations

- There is no authentication or multi-user isolation in this local prototype.
- OCR is detected and reported but not implemented automatically.
- Chat history is maintained for the active browser session, not in a PostgreSQL database.
- PostgreSQL is not required unless persistent user accounts, chat history, or document ownership are added.
- Evaluation labels must be manually expanded for a statistically meaningful portfolio dataset.
- Optional reranking and hybrid search should be evaluated only after the baseline is stable.
