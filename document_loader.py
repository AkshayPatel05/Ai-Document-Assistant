from pathlib import Path
from config import DATA_DIRECTORY

def load_documents():
    documents = []
    for path in sorted(DATA_DIRECTORY.iterdir()):
        if not path.is_file() or path.is_symlink(): continue
        suffix = path.suffix.lower()
        if suffix == '.txt':
            sections = [(None,path.read_text(encoding='utf-8-sig'))]
        elif suffix == '.pdf':
            from pypdf import PdfReader
            sections = [(i+1,p.extract_text() or '') for i,p in enumerate(PdfReader(path).pages)]
        elif suffix == '.docx':
            from docx import Document
            d=Document(path)
            text='\n'.join(p.text for p in d.paragraphs)
            text+='\n'+'\n'.join(' | '.join(c.text for c in row.cells) for table in d.tables for row in table.rows)
            sections=[(None,text)]
        else: continue
        readable=[{'text':text.strip(),'source':path.name,'page':page} for page,text in sections if text.strip()]
        if not readable: raise ValueError(f'No readable text in {path.name}; scanned PDFs require OCR')
        documents.extend(readable)
    return documents
