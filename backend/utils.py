import json
from datetime import datetime
import streamlit as st

def format_for_json(extracted_text):
    return {
        "metadata": {
            "total_pages": len(extracted_text),
            "pages_with_text": sum(1 for t in extracted_text.values() if "No text" not in t),
            "extraction_time": datetime.now().isoformat(),
            "total_characters": sum(len(t) for t in extracted_text.values())
        },
        "content": extracted_text
    }

def save_chat_history(messages, pdf_data):
    return {
        "chat_session": {
            "timestamp": st.session_state.session_timestamp,
            "total_messages": len(messages),
            "messages": messages,
            "model_used": st.session_state.selected_model,
            "parameters": {
                "temperature": st.session_state.temperature,
                "top_p": st.session_state.top_p,
                "top_k": st.session_state.top_k
            }
        },
        "pdf_data": pdf_data
    }
