from sqlmodel import SQLModel, create_engine, Session
from config import settings

# Create engine
engine = create_engine(
    settings.DATABASE_URL, 
    connect_args={"check_same_thread": False},
    echo=True  # Set to False in production
)

def get_session():
    with Session(engine) as session:
        yield session

def init_db():
    from .models import Document, ChatSession, UserMessage, AIMessage
    SQLModel.metadata.create_all(engine)

def get_db():
    with Session(engine) as session:
        try:
            yield session
        finally:
            session.close()