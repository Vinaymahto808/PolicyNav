import streamlit as st
from backend import pii_detector
from backend.ollama_chatbot import OllamaPDFChatbot, RateLimiter
from backend.ocr import extract_text_from_scanned_pdf, preprocess_image
from backend.session_manager import SessionManager
from backend.utils import format_for_json, format_for_txt, save_chat_history
from backend.chunker import TextChunker
from backend.pdf_loader import extract_pdf_text, is_scanned_pdf


st.set_page_config(
    page_title="PolicyNav PDF Chat",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------------
# Title
# -----------------------------
st.title("📄 PolicyNav PDF Chat")

# File uploader
uploaded_file = st.file_uploader("Upload your PDF", type=["pdf"])

if uploaded_file is not None:
    # Save uploaded PDF to temp
    pdf_path = f"temp_{uploaded_file.name}"
    with open(pdf_path, "wb") as f:
        f.write(uploaded_file.read())

    # Try extracting text directly
    text = extract_pdf_text(pdf_path)

    # If scanned → fallback to OCR
    if not text.strip() or is_scanned_pdf(pdf_path):
        st.info("🔍 PDF seems scanned. Running OCR...")
        success, ocr_text, _ = extract_text_from_scanned_pdf(pdf_path)
        if success:
            text = ocr_text
        else:
            st.error("❌ OCR failed. Could not extract text.")

    # Save text in session
    st.session_state.pdf_text = text

    # Chunk text
    chunker = TextChunker(chunk_size=1000, overlap=200)
    st.session_state.pdf_chunks = chunker.chunk_text(text)
    st.success(f"✅ PDF processed into {len(st.session_state.pdf_chunks)} chunks")

    # Preview first chunk
    with st.expander("📑 Preview Extracted Text"):
        st.write(st.session_state.pdf_chunks[0][:500])

# -----------------------------
# Export Extracted Text
# -----------------------------
if st.button("Export Extracted PDF as Text File"):
    if "pdf_text" in st.session_state and st.session_state.pdf_text:
        with open("extracted_pdf.txt", "w", encoding="utf-8") as f:
            f.write(st.session_state.pdf_text)
        st.success("✅ Extracted PDF saved successfully as extracted_pdf.txt!")
    else:
        st.warning("⚠️ No PDF data available to export.")

# -----------------------------
# Initialize Session & Chatbot
# -----------------------------
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if "rate_limiter" not in st.session_state:
    st.session_state.rate_limiter = RateLimiter()

session_manager = SessionManager()
pdf_chatbot = OllamaPDFChatbot()

# -----------------------------
# Chat Interface
# -----------------------------
st.title("💬 Chat with your PDF")
user_input = st.text_input("Type your question here:")

if st.button("Send") and user_input.strip():
    if 'pdf_text' not in st.session_state:
        st.warning("⚠️ Please upload a PDF first!")
    else:
        # Use chunks instead of whole PDF for better results
        response = pdf_chatbot.get_response(
            user_input,
            context=" ".join(st.session_state.pdf_chunks[:5])  # use first few chunks
        )

        # Save history
        st.session_state.chat_history.append({"user": user_input, "bot": response})
        session_manager.save_chat(st.session_state.chat_history)

# -----------------------------
# Display Chat
# -----------------------------
for chat in st.session_state.chat_history:
    st.markdown(f"**You:** {chat['user']}")
    st.markdown(f"**Bot:** {chat['bot']}")
    st.markdown("---")

# -----------------------------
# Export Chat
# -----------------------------
if st.button("Export Chat as Text File"):
    formatted = format_for_txt(st.session_state.chat_history)
    save_chat_history(formatted)
    st.success("✅ Chat history saved successfully!")
