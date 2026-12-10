import os
from pathlib import Path
from dotenv import load_dotenv
ROOT_DIRECTORY = Path(__file__).resolve().parent
load_dotenv(ROOT_DIRECTORY / '.env')
BASE_DIR = ROOT_DIRECTORY
DATA_DIRECTORY = ROOT_DIRECTORY / os.getenv('DATA_DIRECTORY','data')
VECTOR_DB_DIRECTORY = ROOT_DIRECTORY / os.getenv('VECTOR_DB_DIRECTORY','vector_db')
CHAT_HISTORY_DIRECTORY = ROOT_DIRECTORY / os.getenv('CHAT_HISTORY_DIRECTORY','chat_history')
for directory in (DATA_DIRECTORY,VECTOR_DB_DIRECTORY,CHAT_HISTORY_DIRECTORY):
    directory.mkdir(parents=True, exist_ok=True)
GROQ_API_KEY = os.getenv('GROQ_API_KEY', '').strip()
GROQ_BASE_URL = os.getenv('GROQ_BASE_URL', 'https://api.groq.com/openai/v1').rstrip('/')
GROQ_MODEL = os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL','sentence-transformers/all-MiniLM-L6-v2')
CHUNK_SIZE = int(os.getenv('CHUNK_SIZE','1000'))
CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP','200'))
TOP_K = int(os.getenv('TOP_K','4'))
MAX_HISTORY_MESSAGES = int(os.getenv('MAX_HISTORY_MESSAGES','10'))
if not (0 <= CHUNK_OVERLAP < CHUNK_SIZE and TOP_K > 0 and MAX_HISTORY_MESSAGES >= 2):
    raise ValueError('Invalid chunk or history configuration')
