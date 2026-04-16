from fastapi import FastAPI, UploadFile, File, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from .database import init_db
from .service import save_upload_bytes, ingest_document, check_document, load_report_payload
from .repository import (
    document_count,
    segment_count,
    report_count,
    list_recent_documents,
    list_recent_reports,
)

app = FastAPI(
    title="Антиплагиат — прототип",
    version="0.2.0",
    description="Русскоязычная система проверки оригинальности статей: шинглы, TF-IDF, семантическое сходство.",
)

templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    context = {
        "request": request,
        "stats": {
            "documents": document_count(),
            "segments": segment_count(),
            "reports": report_count(),
        },
        "recent_documents": list_recent_documents(8),
        "recent_reports": list_recent_reports(8),
    }
    return templates.TemplateResponse("index.html", context)

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/dashboard")
async def dashboard():
    return {
        "stats": {
            "documents": document_count(),
            "segments": segment_count(),
            "reports": report_count(),
        },
        "recent_documents": list_recent_documents(10),
        "recent_reports": list_recent_reports(10),
    }

@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    try:
        content = await file.read()
        path = save_upload_bytes(file.filename, content)
        result = ingest_document(file.filename, path)
        return {
            "status": "success",
            "message": f"Документ «{file.filename}» добавлен в корпус.",
            **result,
        }
    except Exception as e:
        return JSONResponse(status_code=400, content={"status": "error", "message": str(e)})

@app.post("/check")
async def run_check(request: Request, file: UploadFile = File(...)):
    try:
        content = await file.read()
        path = save_upload_bytes(f"submitted__{file.filename}", content)
        result = check_document(file.filename, path, str(request.base_url))
        return {"status": "success", "message": "Проверка завершена.", **result}
    except Exception as e:
        return JSONResponse(status_code=400, content={"status": "error", "message": str(e)})

@app.get("/reports/{report_id}", response_class=HTMLResponse)
async def report_view(report_id: int):
    payload = load_report_payload(report_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    return FileResponse(payload["html_path"], media_type="text/html")

@app.get("/api/reports/{report_id}")
async def report_json(report_id: int):
    payload = load_report_payload(report_id)
    if not payload:
        raise HTTPException(status_code=404, detail="Отчёт не найден")
    return payload
