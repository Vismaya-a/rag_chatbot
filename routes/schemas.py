from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str

class DocumentUploadResponse(BaseModel):
    id: int
    filename: str
    file_size: int
    upload_date: datetime

class DocumentListResponse(BaseModel):
    documents: List[DocumentUploadResponse]

class DeleteDocumentResponse(BaseModel):
    message: str
    deleted_id: int

class MessageResponse(BaseModel):
    id: int
    message: str
    timestamp: datetime

class ChatHistoryResponse(BaseModel):
    session_id: str
    user_messages: List[MessageResponse]
    ai_messages: List[MessageResponse]
    conversation: List[dict]  # Combined conversation in order