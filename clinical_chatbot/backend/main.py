"""
FastAPI backend for Clinical Trial Query Chatbot.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
from pathlib import Path

from .data_loader import DataLoader
from .vector_store import VectorStore
from .session_manager import SessionManager
from .query_engine import QueryEngine
from .logger import ChatLogger


# Request/Response models
class ChatRequest(BaseModel):
    session_id: str
    user_message: str


class ChatResponse(BaseModel):
    assistant_message: str
    source_citation: str
    retrieved_count: int


class MetricsResponse(BaseModel):
    total_turns: int
    clarifications_asked: int
    unknown_responses: int
    doc_queries: int
    excel_queries: int
    both_queries: int


# Initialize FastAPI app
app = FastAPI(
    title="Clinical Trial Query Chatbot",
    description="A chatbot for querying clinical trial data from DOCX and Excel sources",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
data_loader: Optional[DataLoader] = None
vector_store: Optional[VectorStore] = None
session_manager: Optional[SessionManager] = None
query_engine: Optional[QueryEngine] = None
chat_logger: Optional[ChatLogger] = None


@app.on_event("startup")
async def startup_event():
    """Initialize all components on startup."""
    global data_loader, vector_store, session_manager, query_engine, chat_logger
    
    # Determine data file paths
    base_path = Path(__file__).parent.parent.parent
    docx_path = base_path / "Pharma_Clinical_Trial_Notes.docx"
    excel_path = base_path / "Pharma_Clinical_Trial_AllDrugs.xlsx"
    
    # Check if files exist
    if not docx_path.exists():
        raise FileNotFoundError(f"DOCX file not found: {docx_path}")
    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")
    
    print(f"Loading data from:\n  DOCX: {docx_path}\n  Excel: {excel_path}")
    
    # Initialize components
    data_loader = DataLoader(str(docx_path), str(excel_path))
    data_loader.load_docx()
    data_loader.load_excel()
    
    vector_store = VectorStore()
    vector_store.build_index(data_loader.doc_chunks)
    
    session_manager = SessionManager()
    query_engine = QueryEngine(data_loader, vector_store, session_manager)
    chat_logger = ChatLogger(log_dir=str(base_path / "clinical_chatbot" / "logs"))
    
    print("Chatbot initialized successfully!")
    print(f"Loaded {len(data_loader.doc_chunks)} document chunks")
    print(f"Loaded {len(data_loader.excel_df)} Excel records")
    print(f"Available drugs: {', '.join(data_loader.get_drug_names())}")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process a chat message and return response."""
    if query_engine is None:
        raise HTTPException(status_code=503, detail="Chatbot not initialized")
    
    result = query_engine.process_query(request.session_id, request.user_message)
    
    # Log the turn
    chat_logger.log_turn(
        session_id=request.session_id,
        user_message=request.user_message,
        source=result.source,
        retrieved_count=result.retrieved_count,
        clarification=result.clarification_asked,
        unknown=result.is_unknown,
        response=result.answer
    )
    
    return ChatResponse(
        assistant_message=result.answer,
        source_citation=result.source,
        retrieved_count=result.retrieved_count
    )


@app.get("/metrics", response_model=MetricsResponse)
async def get_metrics(session_id: Optional[str] = None):
    """Get chatbot usage metrics (global or per-session)."""
    if chat_logger is None:
        raise HTTPException(status_code=503, detail="Logger not initialized")
    
    metrics = chat_logger.get_metrics(session_id)
    return MetricsResponse(**metrics)


@app.get("/logs")
async def get_logs(n: int = 10):
    """Get recent conversation logs."""
    if chat_logger is None:
        raise HTTPException(status_code=503, detail="Logger not initialized")
    
    return {"logs": chat_logger.get_recent_logs(n)}


@app.post("/export-logs")
async def export_logs():
    """Export all logs to a JSON file."""
    if chat_logger is None:
        raise HTTPException(status_code=503, detail="Logger not initialized")
    
    filepath = chat_logger.export_logs()
    return {"message": "Logs exported", "filepath": filepath}


@app.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """Clear a session's conversation history and metrics."""
    if session_manager is None:
        raise HTTPException(status_code=503, detail="Session manager not initialized")
    if chat_logger is None:
        raise HTTPException(status_code=503, detail="Logger not initialized")
    
    session_manager.clear_session(session_id)
    chat_logger.clear_session_metrics(session_id)
    return {"message": f"Session {session_id} cleared"}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "initialized": query_engine is not None
    }


@app.get("/drugs")
async def list_drugs():
    """List all available drugs."""
    if data_loader is None:
        raise HTTPException(status_code=503, detail="Data loader not initialized")
    
    return {"drugs": data_loader.get_drug_names()}
