# import os
# import uuid
# from sqlmodel import Session, select
# from db.models import Document, ChatSession, UserMessage, AIMessage
# from typing import List, Optional, Tuple
# import shutil
# from langchain_core.messages import HumanMessage, AIMessage as LangchainAIMessage
# from rag_utensils.utensils import retriever, vector_store  # Fixed import
# from langchain_ollama.llms import OllamaLLM
# from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# from langchain_core.output_parsers import StrOutputParser
# from langchain_core.runnables import RunnablePassthrough
# from config import settings
# import PyPDF2
# from docx import Document as DocxDocument
# from datetime import datetime

import os
import uuid
from sqlmodel import Session, select
from db.models import Document, ChatSession, UserMessage, AIMessage
from typing import List, Optional, Tuple
import shutil
from langchain_core.messages import HumanMessage, AIMessage as LangchainAIMessage
from rag_utensils.utensils import retriever, vector_store
from langchain_ollama.llms import OllamaLLM
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from config import settings
import pypdf
# REMOVE THIS LINE: from docx import Document as DocxDocument
from datetime import datetime

# Initialize LLM
llm = OllamaLLM(model=settings.OLLAMA_MODEL, base_url=settings.OLLAMA_BASE_URL)

# Define prompts (same as your example)
contextualize_q_system_prompt = """
Given a chat history and the latest user question which might reference context in the chat history,
formulate a standalone question which can be understood without the chat history. 
Do NOT answer the question, just reformulate it if needed and otherwise return it as is.
"""

contextualize_q_prompt = ChatPromptTemplate.from_messages([
    ("system", contextualize_q_system_prompt),
    MessagesPlaceholder("chat_history"),
    ("human", "{input}"),
])

qa_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful AI assistant. Use the following context to answer the user's question."),
    ("system", "Context: {context}"),
    MessagesPlaceholder(variable_name="chat_history"),
    ("human", "{input}")
])

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

def get_or_create_session(db: Session, session_id: Optional[str] = None) -> ChatSession:
    if session_id:
        statement = select(ChatSession).where(ChatSession.session_id == session_id)
        session = db.exec(statement).first()
        if session:
            return session
    
    new_session_id = session_id or str(uuid.uuid4())
    session = ChatSession(session_id=new_session_id)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

def save_user_message(db: Session, session_id: str, message: str) -> UserMessage:
    user_message = UserMessage(
        session_id=session_id,
        message=message
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    return user_message

def save_ai_message(db: Session, session_id: str, message: str) -> AIMessage:
    ai_message = AIMessage(
        session_id=session_id,
        message=message
    )
    db.add(ai_message)
    db.commit()
    db.refresh(ai_message)
    return ai_message

def get_chat_history(db: Session, session_id: str) -> List:
    """Get chat history in LangChain message format"""
    user_stmt = select(UserMessage).where(UserMessage.session_id == session_id).order_by(UserMessage.timestamp)
    ai_stmt = select(AIMessage).where(AIMessage.session_id == session_id).order_by(AIMessage.timestamp)
    
    user_messages = db.exec(user_stmt).all()
    ai_messages = db.exec(ai_stmt).all()
    
    chat_history = []
    
    # Combine and sort by timestamp
    all_messages = []
    for msg in user_messages:
        all_messages.append(('human', msg.timestamp, msg.message))
    for msg in ai_messages:
        all_messages.append(('ai', msg.timestamp, msg.message))
    
    # Sort by timestamp
    all_messages.sort(key=lambda x: x[1])
    
    # Convert to LangChain format
    for msg_type, timestamp, content in all_messages:
        if msg_type == 'human':
            chat_history.append(HumanMessage(content=content))
        else:
            chat_history.append(LangchainAIMessage(content=content))
    
    return chat_history

def process_chat_message(db: Session, message: str, session_id: Optional[str] = None) -> Tuple[str, str]:
    # Get or create session
    session = get_or_create_session(db, session_id)
    
    # Get chat history
    chat_history = get_chat_history(db, session.session_id)
    
    # Create RAG chain
    rag_chain = (
        RunnablePassthrough.assign(
            standalone_question=contextualize_q_prompt | llm | StrOutputParser()
        )
        .assign(
            context=lambda x: format_docs(retriever().invoke(x["standalone_question"]))
        )
        | qa_prompt
        | llm
        | StrOutputParser()
    )
    
    # Get response
    response = rag_chain.invoke({
        "input": message, 
        "chat_history": chat_history
    })
    
    # Save messages
    save_user_message(db, session.session_id, message)
    save_ai_message(db, session.session_id, response)
    
    # Update session timestamp
    session.updated_at = datetime.now()
    db.add(session)
    db.commit()
    
    return response, session.session_id

'''def extract_text_from_file(file_path: str, filename: str) -> str:
    """Extract text from various file types"""
    if filename.lower().endswith('.pdf'):
        with open(file_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
    
    elif filename.lower().endswith(('.docx', '.doc')):
        doc = DocxDocument(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text
    
    elif filename.lower().endswith('.txt'):
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    
    else:
        # For other file types, try to read as text
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except:
            return "" '''
def extract_text_from_file(file_path: str, filename: str) -> str:
    """Extract text from various file types - SIMPLIFIED VERSION"""
    try:
        if filename.lower().endswith('.pdf'):
            with open(file_path, 'rb') as file:
                reader = pypdf.PdfReader(file)  # Changed from PyPDF2 to pypdf
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                return text
        
        elif filename.lower().endswith(('.docx', '.doc')):
            # Use docx2txt for Word documents
            import docx2txt
            return docx2txt.process(file_path)
        
        elif filename.lower().endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        
        else:
            # For other file types
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    return file.read()
            except:
                return f"Unsupported file type: {filename}"
    
    except Exception as e:
        return f"Error extracting text from {filename}: {str(e)}"

def save_document(db: Session, filename: str, file_path: str, content: str) -> Document:
    file_size = os.path.getsize(file_path)
    
    document = Document(
        filename=filename,
        file_path=file_path,
        file_size=file_size,
        content=content
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # Add document to vector store
    try:
        vector_store(file_path)
        print(f"Document {filename} added to vector store successfully")
    except Exception as e:
        print(f"Warning: Failed to add document to vector store: {str(e)}")
    
    return document

def get_all_documents(db: Session) -> List[Document]:
    statement = select(Document)
    return db.exec(statement).all()

def delete_document(db: Session, doc_id: int) -> bool:
    document = db.get(Document, doc_id)
    if document:
        # Remove file from filesystem
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # Remove from database
        db.delete(document)
        db.commit()
        return True
    return False

def get_chat_history_by_session(db: Session, session_id: str):
    user_stmt = select(UserMessage).where(UserMessage.session_id == session_id).order_by(UserMessage.timestamp)
    ai_stmt = select(AIMessage).where(AIMessage.session_id == session_id).order_by(AIMessage.timestamp)
    
    user_messages = db.exec(user_stmt).all()
    ai_messages = db.exec(ai_stmt).all()
    
    # Combine messages in chronological order for conversation
    conversation = []
    all_messages = []
    
    for msg in user_messages:
        all_messages.append(('user', msg))
    for msg in ai_messages:
        all_messages.append(('ai', msg))
    
    all_messages.sort(key=lambda x: x[1].timestamp)
    
    for msg_type, msg in all_messages:
        conversation.append({
            "type": msg_type,
            "message": msg.message,
            "timestamp": msg.timestamp
        })
    
    return {
        "user_messages": user_messages,
        "ai_messages": ai_messages,
        "conversation": conversation
    }