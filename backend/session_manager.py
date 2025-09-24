import streamlit as st
from datetime import datetime
from backend.ollama_chatbot import RateLimiter

class SessionManager:
    @staticmethod
    def initialize_session_state():
        defaults = {
            "messages": [],
            "pdf_text": {},
            "pdf_name": None,
            "selected_model": "llama2",
            "temperature": 0.7,
            "top_p": 0.9,
            "top_k": 40,
            "max_tokens": 2000,
            "session_timestamp": datetime.now().isoformat(),
            "rate_limiter": RateLimiter(),
            "chat_sessions": {},
            "current_session": "default",
            "model_loaded": False
        }
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value

    @staticmethod
    def create_chat_session(name: str = None):
        if not name:
            name = f"session_{len(st.session_state.chat_sessions)+1}"
        st.session_state.chat_sessions[name] = {
            "messages": [],
            "timestamp": datetime.now().isoformat(),
            "pdf_name": st.session_state.pdf_name,
            "pdf_text": st.session_state.pdf_text.copy()
        }
        st.session_state.current_session = name
        return name

    @staticmethod
    def switch_chat_session(session_name: str):
        if session_name in st.session_state.chat_sessions:
            s = st.session_state.chat_sessions[session_name]
            st.session_state.current_session = session_name
            st.session_state.messages = s["messages"]
            st.session_state.pdf_name = s["pdf_name"]
            st.session_state.pdf_text = s.get("pdf_text", {})
            return True
        return False

    @staticmethod
    def save_current_session():
        if st.session_state.current_session in st.session_state.chat_sessions:
            st.session_state.chat_sessions[st.session_state.current_session].update({
                "messages": st.session_state.messages.copy(),
                "pdf_name": st.session_state.pdf_name,
                "pdf_text": st.session_state.pdf_text.copy()
            })
