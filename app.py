import streamlit as st
import requests
import json
import time
import uuid
from typing import Optional

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"

# Page configuration
st.set_page_config(
    page_title="RAG Document Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sidebar-header {
        font-size: 1.5rem;
        color: #ff7f0e;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
    }
    .user-message {
        background-color: #e6f3ff;
        border-left: 4px solid #1f77b4;
    }
    .ai-message {
        background-color: #f0f8ff;
        border-left: 4px solid #2ca02c;
    }
    .file-upload {
        border: 2px dashed #ccc;
        border-radius: 0.5rem;
        padding: 2rem;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

def initialize_session_state():
    """Initialize session state variables"""
    if 'session_id' not in st.session_state:
        st.session_state.session_id = None
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'uploaded_files' not in st.session_state:
        st.session_state.uploaded_files = []

def test_api_connection():
    """Test connection to the backend API"""
    try:
        response = requests.get(f"{API_BASE_URL.replace('/api/v1', '')}/health")
        return response.status_code == 200
    except:
        return False

def upload_document(file):
    """Upload a document to the backend"""
    try:
        files = {"file": (file.name, file.getvalue(), file.type)}
        response = requests.post(f"{API_BASE_URL}/upload", files=files)
        
        if response.status_code == 200:
            return True, "Document uploaded successfully!"
        else:
            return False, f"Error uploading document: {response.text}"
    except Exception as e:
        return False, f"Connection error: {str(e)}"

def get_documents():
    """Get list of uploaded documents"""
    try:
        response = requests.get(f"{API_BASE_URL}/documents")
        if response.status_code == 200:
            return response.json()["documents"]
        return []
    except:
        return []

def delete_document(doc_id):
    """Delete a document"""
    try:
        response = requests.delete(f"{API_BASE_URL}/documents/{doc_id}")
        return response.status_code == 200
    except:
        return False

def send_chat_message(message: str, session_id: Optional[str] = None):
    """Send a chat message to the backend"""
    try:
        payload = {
            "message": message,
            "session_id": session_id
        }
        response = requests.post(f"{API_BASE_URL}/chat", json=payload)
        
        if response.status_code == 200:
            data = response.json()
            return True, data["response"], data["session_id"]
        else:
            return False, f"Error: {response.text}", None
    except Exception as e:
        return False, f"Connection error: {str(e)}", None

def get_chat_history(session_id: str):
    """Get chat history for a session"""
    try:
        response = requests.get(f"{API_BASE_URL}/chat/{session_id}/history")
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None

def main():
    # Initialize session state
    initialize_session_state()
    
    # Main header
    st.markdown('<div class="main-header">🤖 RAG Document Chatbot</div>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.markdown('<div class="sidebar-header">🔧 Control Panel</div>', unsafe_allow_html=True)
        
        # API Connection Status
        st.subheader("Connection Status")
        if test_api_connection():
            st.success("✅ Connected to API")
        else:
            st.error("❌ Cannot connect to API")
            st.info("Make sure your FastAPI server is running on http://localhost:8000")
            return
        
        # Session Management
        st.subheader("Session Management")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🆕 New Chat", use_container_width=True):
                st.session_state.session_id = None
                st.session_state.chat_history = []
                st.rerun()
        
        with col2:
            if st.session_state.session_id:
                st.success(f"Session: {st.session_state.session_id[:8]}...")
            else:
                st.info("No active session")
        
        # Document Management
        st.subheader("📁 Document Management")
        
        # File upload
        st.markdown("### Upload Document")
        uploaded_file = st.file_uploader(
            "Choose a file", 
            type=['pdf', 'docx', 'txt'],
            help="Supported formats: PDF, DOCX, TXT"
        )
        
        if uploaded_file is not None:
            if st.button("📤 Upload File", use_container_width=True):
                with st.spinner("Uploading document..."):
                    success, message = upload_document(uploaded_file)
                    if success:
                        st.success(message)
                        st.session_state.uploaded_files = get_documents()
                    else:
                        st.error(message)
        
        # Document list
        st.markdown("### Uploaded Documents")
        documents = get_documents()
        
        if documents:
            for doc in documents:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"📄 {doc['filename']} ({doc['file_size']} bytes)")
                with col2:
                    if st.button("🗑️", key=f"delete_{doc['id']}"):
                        if delete_document(doc['id']):
                            st.success("Document deleted!")
                            st.session_state.uploaded_files = get_documents()
                            st.rerun()
                        else:
                            st.error("Failed to delete document")
        else:
            st.info("No documents uploaded yet")
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Chat interface
        st.markdown("### 💬 Chat Interface")
        
        # Display chat history
        chat_container = st.container()
        
        with chat_container:
            for message in st.session_state.chat_history:
                if message["type"] == "user":
                    st.markdown(
                        f'<div class="chat-message user-message">'
                        f'<strong>👤 You:</strong><br>{message["message"]}'
                        f'</div>', 
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f'<div class="chat-message ai-message">'
                        f'<strong>🤖 Assistant:</strong><br>{message["message"]}'
                        f'</div>', 
                        unsafe_allow_html=True
                    )
        
        # Chat input
        st.markdown("---")
        user_input = st.text_area(
            "Your message:",
            placeholder="Ask a question about your documents...",
            key="user_input",
            height=100
        )
        
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            if st.button("🚀 Send Message", use_container_width=True, type="primary"):
                if user_input.strip():
                    # Add user message to chat
                    st.session_state.chat_history.append({
                        "type": "user",
                        "message": user_input
                    })
                    
                    # Send to API and get response
                    with st.spinner("Thinking..."):
                        success, response, session_id = send_chat_message(
                            user_input, 
                            st.session_state.session_id
                        )
                        
                        if success:
                            # Update session ID
                            st.session_state.session_id = session_id
                            
                            # Add AI response to chat
                            st.session_state.chat_history.append({
                                "type": "ai", 
                                "message": response
                            })
                            
                            # Clear input
                            st.session_state.user_input = ""
                            st.rerun()
                        else:
                            st.error(response)
        
        with col2:
            if st.button("🗑️ Clear Chat", use_container_width=True):
                st.session_state.chat_history = []
                st.rerun()
        
        with col3:
            if st.button("📋 Load History", use_container_width=True) and st.session_state.session_id:
                with st.spinner("Loading history..."):
                    history = get_chat_history(st.session_state.session_id)
                    if history:
                        st.session_state.chat_history = history["conversation"]
                        st.rerun()
    
    with col2:
        # Information panel
        st.markdown("### ℹ️ How to Use")
        
        st.markdown("""
        **1. Upload Documents**
        - Use the sidebar to upload PDF, DOCX, or TXT files
        - The system will extract text and make it searchable
        
        **2. Ask Questions**
        - Type your questions in the chat interface
        - The AI will answer based on your uploaded documents
        
        **3. Manage Sessions**
        - Start a new chat anytime
        - Your conversation history is automatically saved
        
        **Supported File Types:**
        - 📄 PDF documents
        - 📝 Word documents (.docx)
        - 📋 Text files (.txt)
        """)
        
        # Quick tips
        st.markdown("### 💡 Quick Tips")
        st.markdown("""
        - Upload multiple documents for better context
        - Ask specific questions for more accurate answers
        - Use "New Chat" to start fresh conversations
        - Check your uploaded files in the sidebar
        """)
        
        # Example questions
        st.markdown("### 🎯 Example Questions")
        example_questions = [
            "What are the main topics in my documents?",
            "Can you summarize the key points?",
            "Find information about [specific topic]",
            "What does the document say about [subject]?"
        ]
        
        for question in example_questions:
            if st.button(question, key=f"example_{question}"):
                st.session_state.user_input = question
                st.rerun()

if __name__ == "__main__":
    main()