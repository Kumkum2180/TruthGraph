# TruthGraph — Multi-Document Contradiction Detection

A runnable MVP for extracting claims from PDF/DOCX/TXT documents, comparing claims across sources,
detecting likely contradictions, tracing evidence to page/source, and visualizing a claim graph.

## Architecture
- Backend: FastAPI + PyMuPDF + python-docx + scikit-learn
- Frontend: React + Vite
- Claim extraction: sentence segmentation + factual sentence filtering
- Similarity: TF-IDF cosine similarity
- Contradiction engine: explicit numeric/date/entity mismatch and negation/opposite-polarity checks
- Graph: nodes/edges returned by API and rendered in React

**Research note:** This MVP is an explainable baseline, not a validated legal fact-checker. Its confidence score is a heuristic, not a calibrated probability. For production/research-grade NLI, add a trained NLI model and evaluate on a labeled benchmark.

## Requirements
- Python 3.10–3.12 recommended
- Node.js 20+
- Windows 10/11, macOS or Linux

## 1. Start backend (Windows PowerShell)
```powershell
cd TruthGraph\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Backend: http://127.0.0.1:8000
API docs: http://127.0.0.1:8000/docs

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```
Or use `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` and
`.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`.

## 2. Start frontend (new terminal)
```powershell
cd TruthGraph\frontend
npm install
npm run dev
```
Open the URL printed by Vite (normally http://localhost:5173).

## 3. Try it
Upload 2 or more PDF, DOCX or TXT files. The app extracts sentences, compares claims across
different documents, flags likely conflicts, and displays the evidence and graph.

Sample files are in `sample_docs/`.

## API
- `GET /api/health`
- `POST /api/analyze` — multipart `files` field, accepts multiple files
- `GET /api/sample` — built-in sample analysis

## How the baseline works
1. Extract text and page/paragraph provenance.
2. Split into candidate claims.
3. Build TF-IDF vectors for claims.
4. Compare claims across different documents.
5. For sufficiently similar topics, detect incompatible numbers/dates, negation mismatch,
   or selected opposing terms.
6. Return explainable evidence pairs and graph links.

## Limitations / next research steps
- Sentence extraction is a baseline; it does not understand every implied or multi-hop conflict.
- Numeric/date mismatches are only flagged when claims are semantically related.
- Scanned PDFs need OCR; this version reports pages with no extractable text.
- No external LLM/API key is required.
- Add OCR (Tesseract), transformer NLI (e.g. DeBERTa MNLI), Neo4j persistence, and a labeled
  multi-document benchmark as future research extensions.
