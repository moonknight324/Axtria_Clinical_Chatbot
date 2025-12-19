"""
Logging and metrics module for observability.
"""
import json
import logging
from datetime import datetime
from typing import Dict, Any, List
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class TurnLog:
    timestamp: str
    session_id: str
    user_message: str
    source: str  # Changed from source_used to match test expectations
    retrieved_count: int
    clarification: bool  # Changed from clarification_asked to match test expectations
    unknown: bool  # Changed from is_unknown to match test expectations
    response_preview: str


@dataclass
class Metrics:
    total_turns: int = 0
    clarifications_asked: int = 0
    unknown_responses: int = 0
    doc_queries: int = 0
    excel_queries: int = 0
    both_queries: int = 0


class ChatLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        self.turn_logs: List[TurnLog] = []
        self.metrics = Metrics()
        self.session_metrics: Dict[str, Metrics] = {}  # Per-session metrics
        
        # Setup file logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_dir / 'chatbot.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def log_turn(self, session_id: str, user_message: str, source: str,
                 retrieved_count: int, clarification: bool, unknown: bool,
                 response: str):
        """Log a single conversation turn."""
        turn = TurnLog(
            timestamp=datetime.now().isoformat(),
            session_id=session_id,
            user_message=user_message[:100],
            source=source,
            retrieved_count=retrieved_count,
            clarification=clarification,
            unknown=unknown,
            response_preview=response[:150]
        )
        
        self.turn_logs.append(turn)
        self._update_metrics(source, clarification, unknown, session_id)
        
        # Log to file
        self.logger.info(
            f"Turn: session={session_id}, source={source}, "
            f"retrieved={retrieved_count}, clarification={clarification}, unknown={unknown}"
        )
    
    def _update_metrics(self, source: str, clarification: bool, unknown: bool, session_id: str = None):
        """Update running metrics (both global and per-session)."""
        # Update global metrics
        self.metrics.total_turns += 1
        if clarification:
            self.metrics.clarifications_asked += 1
        if unknown:
            self.metrics.unknown_responses += 1
        if source == "Pharma_Clinical_Trial_Notes.docx":
            self.metrics.doc_queries += 1
        elif source == "Pharma_Clinical_Trial_AllDrugs.xlsx":
            self.metrics.excel_queries += 1
        elif "Pharma_Clinical_Trial_Notes.docx" in source and "Pharma_Clinical_Trial_AllDrugs.xlsx" in source:
            self.metrics.both_queries += 1
        
        # Update per-session metrics
        if session_id:
            if session_id not in self.session_metrics:
                self.session_metrics[session_id] = Metrics()
            
            session_metric = self.session_metrics[session_id]
            session_metric.total_turns += 1
            if clarification:
                session_metric.clarifications_asked += 1
            if unknown:
                session_metric.unknown_responses += 1
            if source == "Pharma_Clinical_Trial_Notes.docx":
                session_metric.doc_queries += 1
            elif source == "Pharma_Clinical_Trial_AllDrugs.xlsx":
                session_metric.excel_queries += 1
            elif "Pharma_Clinical_Trial_Notes.docx" in source and "Pharma_Clinical_Trial_AllDrugs.xlsx" in source:
                session_metric.both_queries += 1
    
    def get_metrics(self, session_id: str = None) -> Dict[str, Any]:
        """Get current metrics (global or per-session)."""
        if session_id:
            # Return per-session metrics if available, otherwise return zeros
            if session_id in self.session_metrics:
                return asdict(self.session_metrics[session_id])
            else:
                # Return empty metrics for new/cleared sessions
                return asdict(Metrics())
        # Return global metrics if no session_id specified
        return asdict(self.metrics)
    
    def clear_session_metrics(self, session_id: str):
        """Clear metrics for a specific session."""
        if session_id in self.session_metrics:
            del self.session_metrics[session_id]
    
    def get_recent_logs(self, n: int = 10) -> List[Dict[str, Any]]:
        """Get recent turn logs."""
        return [asdict(log) for log in self.turn_logs[-n:]]
    
    def export_logs(self, filename: str = None):
        """Export logs to JSON file."""
        if filename is None:
            filename = f"logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        output = {
            "metrics": asdict(self.metrics),
            "turns": [asdict(log) for log in self.turn_logs]
        }
        
        with open(self.log_dir / filename, 'w') as f:
            json.dump(output, f, indent=2)
        
        return str(self.log_dir / filename)
