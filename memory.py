import json,re
from config import CHAT_HISTORY_DIRECTORY
from storage import atomic_json
class ChatMemory:
    def __init__(self,session_id):
        if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',session_id): raise ValueError('Invalid session ID')
        self.path=CHAT_HISTORY_DIRECTORY/f'{session_id}.json'
    def get_history(self):
        if not self.path.exists(): return []
        return json.loads(self.path.read_text(encoding='utf-8'))
    def add_conversation(self,question,answer,sources):
        history=self.get_history()
        history.extend([{'role':'human','content':question},{'role':'assistant','content':answer,'sources':sources}])
        atomic_json(self.path,history)
    def clear_history(self): self.path.unlink(missing_ok=True)
