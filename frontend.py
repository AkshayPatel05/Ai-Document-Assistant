import os
from urllib.parse import quote
import requests
import streamlit as st
from dotenv import load_dotenv
load_dotenv()
BASE = os.getenv('API_BASE_URL', 'http://127.0.0.1:8000').rstrip('/')
st.set_page_config(page_title='AI Document Assistant', page_icon='📚', layout='wide')

def api(method, path, **kwargs):
    try:
        r = requests.request(method, BASE + path, timeout=600, **kwargs)
        if not r.ok:
            st.error(str(r.json().get('detail', 'Request failed')))
            return None
        return r.json()
    except (requests.RequestException, ValueError):
        st.error('Backend unavailable or request timed out. Check the API terminal.')
        return None

st.title('AI Document Assistant')
st.caption('Local document intelligence · RAG with source references')
with st.sidebar:
    st.header('Workspace')
    session = st.text_input('Conversation name', 'default').strip()
    st.caption('Use letters, digits, hyphens and underscores only.')
    st.caption('Add PDF, Word or text files. They are prepared automatically.')
    uploader_version = st.session_state.get('uploader_version', 0)
    uploaded = st.file_uploader('Add documents', type=['pdf','docx','txt'], accept_multiple_files=True,
                                key=f'documents_{uploader_version}')
    if uploaded:
        uploaded_count = 0
        with st.spinner('Uploading and preparing documents...'):
            for f in uploaded:
                result = api('POST', '/documents/upload', files={'file': (f.name, f.getvalue(), f.type)})
                if result is not None:
                    uploaded_count += 1
            indexed = api('POST', '/documents/index') if uploaded_count else None
        if uploaded_count and indexed is not None:
            st.success(f'{uploaded_count} document(s) ready to use.')
        elif uploaded_count:
            st.warning('Documents were uploaded but could not be prepared. Use Retry below.')
        # Reset the uploader so Streamlit reruns do not upload the same files again.
        st.session_state['uploader_version'] = uploader_version + 1
    listing = api('GET','/documents')
    if listing:
        if listing['needs_index'] or not listing['documents']:
            st.warning('Index is missing or out of date. Prepare documents before chatting.')
            if st.button('Build / refresh index'):
                with st.spinner('Preparing documents...'):
                    result = api('POST', '/documents/index')
                if result is not None:
                    st.rerun()
        st.subheader('Documents')
        for doc in listing['documents']:
            st.write(doc['name'])
        names = [d['name'] for d in listing['documents']]
        if names:
            selected = st.selectbox('Document to remove', names)
            confirm = st.checkbox('Confirm document deletion')
            if st.button('Delete document', disabled=not confirm):
                result = api('DELETE','/documents/'+quote(selected,safe=''))
                if result: st.rerun()
    if st.button('Check Groq models'):
        result = api('GET','/models')
        if result: st.write(result['models'])

import re
if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', session):
    st.warning('Enter a valid conversation name.')
    st.stop()
if st.sidebar.button('Clear conversation'):
    if api('DELETE','/chat/history/'+session):
        st.session_state.pop('last_response',None)
        st.rerun()
result = api('GET','/chat/history/'+session)
if result is not None:
    for message in result['messages']:
        with st.chat_message('user' if message['role']=='human' else 'assistant'):
            st.markdown(message['content'])
            if message.get('sources'):
                with st.expander('Retrieved sources'):
                    for source in message['sources']:
                        st.write(f"[{source['reference']}] {source['source']}")
                        st.caption(source['preview'])
question = st.chat_input('Ask a question about your documents', disabled=bool(listing is None or listing['needs_index'] or not listing['documents']))
if question:
    with st.chat_message('user'): st.write(question)
    with st.chat_message('assistant'):
        with st.spinner('Retrieving context and generating answer...'):
            answer = api('POST','/chat',json={'session_id':session,'question':question})
        if answer:
            st.markdown(answer['answer'])
            st.session_state['last_response'] = (session,answer)
            st.rerun()
