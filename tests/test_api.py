from fastapi.testclient import TestClient
import api
import pytest
import vector_store

@pytest.fixture
def client(tmp_path, monkeypatch):
    data = tmp_path / 'data'; data.mkdir()
    marker = tmp_path / '.dirty'
    monkeypatch.setattr(api, 'data_dir', lambda: data)
    monkeypatch.setattr(api, 'dirty_path', lambda: marker)
    monkeypatch.setattr(api, 'rebuild', lambda: len(list(data.glob('*.txt'))))
    monkeypatch.setattr(vector_store, 'index_ready', lambda: True)
    return TestClient(api.app)

def test_health(client):
    assert client.get('/health').json() == {'status':'ok'}

def test_upload_and_index(client):
    assert client.post('/documents/upload', files={'file':('a.txt',b'hello')}).status_code == 201
    assert client.get('/documents').json()['needs_index']
    assert client.post('/documents/index').json() == {'chunks':1}
    assert not client.get('/documents').json()['needs_index']

def test_duplicate(client):
    for code in (201,409):
        assert client.post('/documents/upload', files={'file':('a.txt',b'hello')}).status_code == code

def test_invalid_filename(client):
    assert client.post('/documents/upload', files={'file':('../a.txt',b'hello')}).status_code == 400

def test_invalid_extension(client):
    assert client.post('/documents/upload', files={'file':('a.exe',b'hello')}).status_code == 400

def test_empty(client):
    assert client.post('/documents/upload', files={'file':('a.txt',b'')}).status_code == 400

def test_delete(client):
    client.post('/documents/upload', files={'file':('a.txt',b'hello')})
    assert client.delete('/documents/a.txt').json()['chunks'] == 0
    assert client.delete('/documents/a.txt').status_code == 404

def test_invalid_chat(client):
    assert client.post('/chat',json={'session_id':'../bad','question':'hi'}).status_code == 422

def test_failed_index(client, monkeypatch):
    def fail(): raise RuntimeError('failure')
    monkeypatch.setattr(api,'rebuild',fail)
    assert client.post('/documents/index').status_code == 503
    assert client.get('/documents').json()['needs_index']
