from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlmodel import Session
from db.main import get_db
from . import schemas, service
import os
import uuid
from typing import List

router = APIRouter()

UPLOAD_DIR = "uploaded_docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/chat", response_model=schemas.ChatResponse)
async def chat(
    request: schemas.ChatRequest,
    db: Session = Depends(get_db)
):
    try:
        response, session_id = service.process_chat_message(
            db, request.message, request.session_id
        )
        return schemas.ChatResponse(
            response=response,
            session_id=session_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@router.post("/upload", response_model=schemas.DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Save file
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Extract text content
        text_content = service.extract_text_from_file(file_path, file.filename)
        
        # Save to database
        document = service.save_document(db, file.filename, file_path, text_content)
        
        return schemas.DocumentUploadResponse(
            id=document.id,
            filename=document.filename,
            file_size=document.file_size,
            upload_date=document.upload_date
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading document: {str(e)}")

@router.get("/documents", response_model=schemas.DocumentListResponse)
async def list_documents(db: Session = Depends(get_db)):
    try:
        documents = service.get_all_documents(db)
        document_list = [
            schemas.DocumentUploadResponse(
                id=doc.id,
                filename=doc.filename,
                file_size=doc.file_size,
                upload_date=doc.upload_date
            )
            for doc in documents
        ]
        return schemas.DocumentListResponse(documents=document_list)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")

@router.delete("/documents/{doc_id}", response_model=schemas.DeleteDocumentResponse)
async def delete_document(doc_id: int, db: Session = Depends(get_db)):
    try:
        success = service.delete_document(db, doc_id)
        if not success:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return schemas.DeleteDocumentResponse(
            message="Document deleted successfully",
            deleted_id=doc_id
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")

@router.get("/chat/{session_id}/history", response_model=schemas.ChatHistoryResponse)
async def get_chat_history(session_id: str, db: Session = Depends(get_db)):
    try:
        history_data = service.get_chat_history_by_session(db, session_id)
        
        user_messages = [
            schemas.MessageResponse(
                id=msg.id,
                message=msg.message,
                timestamp=msg.timestamp
            )
            for msg in history_data["user_messages"]
        ]
        
        ai_messages = [
            schemas.MessageResponse(
                id=msg.id,
                message=msg.message,
                timestamp=msg.timestamp
            )
            for msg in history_data["ai_messages"]
        ]
        
        return schemas.ChatHistoryResponse(
            session_id=session_id,
            user_messages=user_messages,
            ai_messages=ai_messages,
            conversation=history_data["conversation"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving chat history: {str(e)}")