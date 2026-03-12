from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import ChatSession

class Document(SQLModel, table=True):
    __tablename__ = "documents"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    filename: str = Field(index=True)
    file_path: str
    file_size: int
    upload_date: datetime = Field(default_factory=datetime.now)
    content: str  # Store extracted text content

class ChatSession(SQLModel, table=True):
    __tablename__ = "chat_sessions"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    # Relationships
    user_messages: List["UserMessage"] = Relationship(back_populates="session")
    ai_messages: List["AIMessage"] = Relationship(back_populates="session")

class UserMessage(SQLModel, table=True):
    __tablename__ = "user_messages"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    # FIX: Use the correct table name "chat_sessions" not "chatsession"
    session_id: str = Field(foreign_key="chat_sessions.session_id")
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # Relationship
    session: "ChatSession" = Relationship(back_populates="user_messages")

class AIMessage(SQLModel, table=True):
    __tablename__ = "ai_messages"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    # FIX: Use the correct table name "chat_sessions" not "chatsession"
    session_id: str = Field(foreign_key="chat_sessions.session_id")
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # Relationship
    session: "ChatSession" = Relationship(back_populates="ai_messages")