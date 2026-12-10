"""Small local persistent semantic index; hybrid cosine/keyword search."""
import hashlib, json, math, re
from config import VECTOR_DB_DIRECTORY, DATA_DIRECTORY, EMBEDDING_MODEL, TOP_K, CHUNK_SIZE, CHUNK_OVERLAP
from embeddings import embed
from storage import atomic_json
INDEX_PATH=VECTOR_DB_DIRECTORY/'semantic_index.json'

def fingerprint():
    h=hashlib.sha256(f'{EMBEDDING_MODEL}:{CHUNK_SIZE}:{CHUNK_OVERLAP}'.encode())
    for p in sorted(DATA_DIRECTORY.iterdir()):
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in {'.pdf','.docx','.txt'}:
            h.update(p.name.encode()); h.update(str(p.stat().st_size).encode()); h.update(str(p.stat().st_mtime_ns).encode())
    return h.hexdigest()

def index_ready():
    try:
        payload=json.loads(INDEX_PATH.read_text(encoding='utf-8'))
        return payload['fingerprint']==fingerprint() and payload['model']==EMBEDDING_MODEL
    except (OSError,ValueError,KeyError,TypeError): return False

def cosine(a,b):
    if len(a)!=len(b): raise ValueError('Embedding dimension changed; rebuild index')
    denominator=math.sqrt(sum(x*x for x in a)*sum(x*x for x in b))
    return sum(x*y for x,y in zip(a,b))/denominator if denominator else 0.0

def terms(text): return set(re.findall(r'\w+',text.casefold()))-{'the','is','a','an','of','to','what','how','in','and','are','it'}

class LocalVectorStore:
    def reset_collection(self): create_vector_store([])
    def search(self,question,limit=TOP_K):
        if not index_ready(): raise ValueError('Index missing or stale; rebuild documents')
        rows=json.loads(INDEX_PATH.read_text(encoding='utf-8'))['chunks']
        if not rows: return []
        q=embed([question],query=True)[0]; words=terms(question)
        scored=[]
        for row in rows:
            semantic=cosine(q,row['vector'])
            lexical=len(words & terms(row['text']))/max(1,len(words))
            score=.85*semantic+.15*lexical
            scored.append((score,{k:v for k,v in row.items() if k!='vector'}))
        return [{**row,'score':round(score,4)} for score,row in sorted(scored,key=lambda x:x[0],reverse=True)[:limit]]

def create_vector_store(chunks):
    stamp=fingerprint(); rows=[]
    for start in range(0,len(chunks),32):
        batch=chunks[start:start+32]
        rows.extend({**chunk,'vector':vector} for chunk,vector in zip(batch,embed([c['text'] for c in batch])))
    if fingerprint()!=stamp: raise ValueError('Documents changed during indexing; retry')
    atomic_json(INDEX_PATH,{'model':EMBEDDING_MODEL,'fingerprint':stamp,'chunks':rows})
    return get_vector_store()

def get_vector_store(): return LocalVectorStore()
