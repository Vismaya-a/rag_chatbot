from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader
from typing import List
from langchain_core.documents import Document
import os

def load_documents(file_path: str) -> List[Document]:
    """Load a single document from file path"""
    documents = []
    
    if file_path.endswith(".pdf"):
        loader = PyPDFLoader(file_path)
    elif file_path.endswith(".docx"):
        loader = Docx2txtLoader(file_path)
    elif file_path.endswith(".txt"):
        loader = TextLoader(file_path, encoding='utf-8')
    else:
        raise ValueError(f"Unsupported file type: {file_path}")
    
    documents.extend(loader.load())
    return documents

def document_splitter(file_path: str):
    """Split documents from a single file"""
    documents = load_documents(file_path)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    splits = text_splitter.split_documents(documents)
    return splits

def embedding():
    embedding_function = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    return embedding_function

def vector_store(file_path: str):
    """Create vector store from a single file"""
    collection_name = "my_collection"
    
    # Check if vector store already exists
    if os.path.exists("RAG_CHATBOT/chroma_db"):
        # Add to existing vector store
        vectorstore = Chroma(
            collection_name=collection_name,
            embedding_function=embedding(),
            persist_directory="RAG_CHATBOT/chroma_db"
        )
        
        # Add new documents
        splits = document_splitter(file_path)
        vectorstore.add_documents(splits)
    else:
        # Create new vector store
        splits = document_splitter(file_path)
        vectorstore = Chroma.from_documents(
            collection_name=collection_name,
            documents=splits,
            embedding=embedding(),
            persist_directory="RAG_CHATBOT/chroma_db"
        )
    
    return vectorstore

def retriever():
    """Get retriever from existing vector store"""
    try:
        vectorstore = Chroma(
            collection_name="my_collection",
            embedding_function=embedding(),
            persist_directory="RAG_CHATBOT/chroma_db"
        )
        retriever_obj = vectorstore.as_retriever(search_kwargs={"k": 2})
        return retriever_obj
    except Exception as e:
        raise Exception(f"Failed to initialize retriever: {str(e)}")