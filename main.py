from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from db.main import init_db, engine
from db.models import SQLModel
from routes import api
import uvicorn

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database on startup
    print("Initializing database...")
    init_db()
    print("Database initialized successfully!")
    yield
    # Clean up on shutdown
    print("Shutting down...")

app = FastAPI(
    title="Document Chatbot API",
    description="A RAG-based document chatbot with FastAPI backend using SQLModel",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(api.router, prefix="/api/v1")

@app.get("/")
async def root():
    return {
        "message": "Document Chatbot API is running",
        "docs": "/docs",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "database": "connected"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )