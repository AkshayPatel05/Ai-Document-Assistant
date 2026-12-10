"""Local, single-user HTTP interface for the existing DocIntel modules."""
import os
import re
from pathlib import Path
from threading import RLock
from tempfile import NamedTemporaryFile
from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel, Field
import requests

app = FastAPI(title='AI Document Assistant', version='1.0')
lock = RLock()
MAX_BYTES = 20 * 1024 * 1024
EXTENSIONS = {'.pdf', '.docx', '.txt'}

class ChatRequest(BaseModel):
    session_id: str = Field(default='default', pattern=r'^[a-zA-Z0-9_-]{1,64}$')
    question: str = Field(min_length=1, max_length=4000)

def valid_session(value):
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', value):
        raise HTTPException(400, 'Invalid session ID')

def data_dir():
    from config import DATA_DIRECTORY
    return DATA_DIRECTORY

def safe_path(name):
    if not name or name in {'.', '..'} or '/' in name or '\\' in name or ':' in name or Path(name).suffix.lower() not in EXTENSIONS:
        raise HTTPException(400, 'Invalid filename or unsupported format')
    path = data_dir() / name
    if path.is_symlink() or path.resolve().parent != data_dir().resolve():
        raise HTTPException(400, 'Invalid file path')
    return path

def rebuild():
    from document_loader import load_documents
    from text_splitter import split_documents
    from vector_store import create_vector_store, get_vector_store
    docs = load_documents()
    chunks = split_documents(docs) if docs else []
    if chunks:
        create_vector_store(chunks)
    else:
        get_vector_store().reset_collection()
    return len(chunks)

# A marker prevents queries against a stale index after file changes or failed indexing.
def dirty_path():
    from config import VECTOR_DB_DIRECTORY
    return VECTOR_DB_DIRECTORY / '.needs_index'

def mark_dirty():
    dirty_path().touch()

def do_index():
    mark_dirty()
    count = rebuild()
    dirty_path().unlink(missing_ok=True)
    return count

@app.get('/health')
def health():
    return {'status': 'ok'}

@app.get('/models')
def models():
    from config import GROQ_API_KEY, GROQ_BASE_URL
    if not GROQ_API_KEY:
        raise HTTPException(503, 'GROQ_API_KEY is not configured')
    try:
        r = requests.get(
            GROQ_BASE_URL + '/models',
            headers={'Authorization': f'Bearer {GROQ_API_KEY}'},
            timeout=10,
        )
        r.raise_for_status()
        return {'models': [m['id'] for m in r.json().get('data', [])]}
    except (requests.RequestException, ValueError, KeyError):
        raise HTTPException(503, 'Groq is unavailable')

@app.get('/v1/models')
def openai_models():
    """Expose Groq models to clients that discover /v1/models."""
    return {
        'object': 'list',
        'data': [
            {'id': name, 'object': 'model', 'owned_by': 'groq'}
            for name in models()['models']
        ],
    }

@app.get('/documents')
def documents():
    with lock:
        from vector_store import index_ready
        return {'documents': [{'name': p.name, 'bytes': p.stat().st_size} for p in sorted(data_dir().iterdir()) if p.is_file() and not p.is_symlink() and p.suffix.lower() in EXTENSIONS], 'needs_index': dirty_path().exists() or not index_ready()}

@app.post('/documents/upload', status_code=201)
def upload(file: UploadFile = File(...)):
    target = safe_path(file.filename or '')
    with lock:
        if target.exists():
            raise HTTPException(409, 'File already exists')
        temp = None
        try:
            with NamedTemporaryFile(dir=data_dir(), delete=False) as out:
                temp = Path(out.name)
                size = 0
                while block := file.file.read(1024 * 1024):
                    size += len(block)
                    if size > MAX_BYTES:
                        raise HTTPException(413, 'Maximum file size is 20 MB')
                    out.write(block)
            if not size:
                raise HTTPException(400, 'Empty file')
            mark_dirty()
            temp.replace(target)
            return {'name': target.name, 'bytes': size, 'needs_index': True}
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
            file.file.close()

@app.post('/documents/index')
def index():
    with lock:
        try:
            return {'chunks': do_index()}
        except Exception as exc:
            raise HTTPException(503, 'Indexing failed; check documents and the embedding model') from exc

@app.delete('/documents/{name}')
def delete(name: str):
    with lock:
        path = safe_path(name)
        if not path.is_file():
            raise HTTPException(404, 'File not found')
        mark_dirty()
        path.unlink()
        try:
            return {'deleted': name, 'chunks': do_index()}
        except Exception:
            return {'deleted': name, 'needs_index': True, 'warning': 'Reindex failed; retry indexing'}

@app.post('/chat')
def chat(body: ChatRequest):
    from conversational_rag import ConversationalRAG
    with lock:
        from vector_store import index_ready
        if dirty_path().exists() or not index_ready():
            raise HTTPException(409, 'Index documents first')
        if not body.question.strip():
            raise HTTPException(400, 'Question is empty')
        try:
            return ConversationalRAG(body.session_id).ask(body.question)
        except Exception as exc:
            raise HTTPException(503, 'Chat failed; check Groq configuration and the index') from exc

@app.get('/chat/history/{session_id}')
def history(session_id: str):
    from memory import ChatMemory
    valid_session(session_id)
    with lock:
        return {'messages': ChatMemory(session_id).get_history()}

@app.delete('/chat/history/{session_id}')
def clear(session_id: str):
    from memory import ChatMemory
    valid_session(session_id)
    with lock:
        ChatMemory(session_id).clear_history()
        return {'cleared': True}
