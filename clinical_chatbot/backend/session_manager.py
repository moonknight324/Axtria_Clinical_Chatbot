"""
Session manager for maintaining conversation context.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Message:
    role: str  # 'user' or 'assistant'
    content: str
    source: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class Session:
    session_id: str
    messages: List[Message] = field(default_factory=list)
    last_drug_mentioned: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    
    def add_message(self, role: str, content: str, source: str = None):
        self.messages.append(Message(role=role, content=content, source=source))
        # Keep only last 10 messages (5 turns)
        if len(self.messages) > 10:
            self.messages = self.messages[-10:]
    
    def get_recent_context(self, n_turns: int = 5) -> List[Message]:
        """Get last n turns of conversation."""
        return self.messages[-(n_turns * 2):]
    
    def update_drug_context(self, drug_name: str):
        """Update the last mentioned drug for follow-up resolution."""
        self.last_drug_mentioned = drug_name


class SessionManager:
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
    
    def get_or_create_session(self, session_id: str) -> Session:
        if session_id not in self.sessions:
            self.sessions[session_id] = Session(session_id=session_id)
        return self.sessions[session_id]
    
    def get_session(self, session_id: str) -> Optional[Session]:
        return self.sessions.get(session_id)
    
    def clear_session(self, session_id: str):
        if session_id in self.sessions:
            del self.sessions[session_id]
