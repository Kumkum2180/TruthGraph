from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List
import fitz
from docx import Document
from io import BytesIO
import uuid

from .engine import extract_claims, analyze_claims, make_graph

app = FastAPI(title="TruthGraph API", version="1.0.0",
              description="Multi-document claim comparison and evidence tracing MVP")
app.add_middleware(
    CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

def parse_file(name: str, data: bytes, doc_id: str):
    ext = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    pages = []
    if ext == "pdf":
        pdf = fitz.open(stream=data, filetype="pdf")
        for i, page in enumerate(pdf):
            pages.append({"location": f"Page {i+1}", "text": page.get_text("text")})
    elif ext == "docx":
        doc = Document(BytesIO(data))
        for i, para in enumerate(doc.paragraphs):
            if para.text.strip():
                pages.append({"location": f"Paragraph {i+1}", "text": para.text})
        for ti, table in enumerate(doc.tables, 1):
            for ri, row in enumerate(table.rows, 1):
                txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if txt:
                    pages.append({"location": f"Table {ti}, row {ri}", "text": txt})
    elif ext == "txt":
        text = data.decode("utf-8", errors="replace")
        pages = [{"location": f"Line group {i+1}", "text": "\n".join(text.splitlines()[i:i+30])}
                 for i in range(0, len(text.splitlines()), 30)]
    else:
        raise HTTPException(400, f"Unsupported file type: {name}. Upload PDF, DOCX or TXT.")
    return {"id": doc_id, "name": name, "pages": pages,
            "page_count": len(pages),
            "empty_pages": sum(1 for p in pages if not p["text"].strip())}

def run_analysis(docs):
    claims = extract_claims(docs)
    contradictions, related = analyze_claims(claims)
    return {
        "summary": {
            "documents": len(docs), "claims": len(claims),
            "contradictions": len(contradictions), "related_pairs": len(related),
            "needs_ocr": sum(d["empty_pages"] for d in docs)
        },
        "documents": [{"id":d["id"], "name":d["name"], "pages":d["page_count"],
                       "empty_pages":d["empty_pages"]} for d in docs],
        "claims": claims, "contradictions": contradictions,
        "related": related, "graph": make_graph(claims, contradictions, related)
    }

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "TruthGraph API"}

@app.post("/api/analyze")
async def analyze(files: List[UploadFile] = File(...)):
    if len(files) < 2:
        raise HTTPException(400, "Upload at least two documents to compare.")
    docs = []
    for f in files:
        data = await f.read()
        if len(data) > 15 * 1024 * 1024:
            raise HTTPException(413, f"{f.filename} exceeds the 15 MB limit.")
        docs.append(parse_file(f.filename or "document.txt", data, str(uuid.uuid4())[:8]))
    return run_analysis(docs)

@app.get("/api/sample")
def sample():
    docs = [
        {"id":"sample-a","name":"Project_Report_A.txt","pages":[
            {"location":"Line group 1","text":"The Metro Rail Phase 2 project was completed in January 2025. The total project budget was 450 crore rupees. The project was approved by the transport authority."}] ,"page_count":1,"empty_pages":0},
        {"id":"sample-b","name":"Audit_Report_B.txt","pages":[
            {"location":"Line group 1","text":"The Metro Rail Phase 2 project was completed in March 2025. The total project budget was 520 crore rupees. The project was approved by the transport authority."}],"page_count":1,"empty_pages":0},
        {"id":"sample-c","name":"News_Report_C.txt","pages":[
            {"location":"Line group 1","text":"The Metro Rail Phase 2 project was completed in February 2025. The total project budget was 450 crore rupees. The project was not approved by the transport authority."}],"page_count":1,"empty_pages":0}
    ]
    return run_analysis(docs)
