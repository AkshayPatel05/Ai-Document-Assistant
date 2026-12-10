from config import CHUNK_SIZE, CHUNK_OVERLAP

def split_documents(documents, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    if not 0 <= overlap < chunk_size: raise ValueError('Invalid chunk overlap')
    chunks=[]
    for doc in documents:
        text=doc['text'].strip(); start=0
        while start < len(text):
            end=min(len(text),start+chunk_size)
            if end<len(text):
                boundary=max(text.rfind(' ',start,end),text.rfind('\n',start,end))
                if boundary>start+chunk_size//2: end=boundary
            if text[start:end].strip(): chunks.append({**doc,'text':text[start:end].strip(),'chunk':len(chunks)+1})
            if end==len(text): break
            start=max(start+1,end-overlap)
    return chunks
