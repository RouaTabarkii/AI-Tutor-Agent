import shutil
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel

from generation import chat_ai
from retrieval import ingestion, is_ingested
from fastapi.middleware.cors import CORSMiddleware


UPLOAD_DIR = Path(__file__).resolve().parent / "uploaded_files"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
def upload_file(file: UploadFile):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Aucun fichier fourni")

    file_name = Path(file.filename).name
    if not file_name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Le fichier doit être un PDF")

    path = UPLOAD_DIR / file_name
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    if not is_ingested(str(path)):
        ingestion(str(path))

    return {"file_name": file_name}


class ChatRequest(BaseModel):
    file_name: str
    message: str


@app.post("/chat")
def chat(request: ChatRequest):
    file_path = UPLOAD_DIR / Path(request.file_name).name
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Fichier introuvable")

    result = chat_ai(user_input=request.message, file_path=str(file_path))
    return {"response": result}


if __name__ == "__main__":
    uvicorn.run("main:app", reload=True)