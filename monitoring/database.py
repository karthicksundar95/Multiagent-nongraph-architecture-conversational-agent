"""
SQLite database for storing guardrails and evals data.
Provides fast queries for dashboard and analytics.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List
from contextlib import contextmanager


class MonitoringDB:
    """
    SQLite database for monitoring data (guardrails and evals).
    """
    
    def __init__(self, db_path: str = "monitoring/monitoring.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    @contextmanager
    def get_connection(self):
        """Get a database connection with proper cleanup."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        """Initialize database schema."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Guardrails table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS guardrail_evaluations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    session_id TEXT,
                    turn_number INTEGER,
                    evaluation_type TEXT,  -- 'input', 'output', or 'both'
                    passed BOOLEAN,
                    risk_level TEXT,  -- 'low', 'medium', 'high', 'critical'
                    action TEXT,  -- 'allow', 'block', 'redirect', 'modify', 'paraphrase'
                    user_input TEXT,
                    agent_output TEXT,
                    evaluation_data TEXT,  -- JSON string
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_date DATE GENERATED ALWAYS AS (DATE(created_at)) STORED
                )
            """)
            
            # Create indexes for guardrails
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_guardrail_user_id 
                ON guardrail_evaluations(user_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_guardrail_session_id 
                ON guardrail_evaluations(session_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_guardrail_created_at 
                ON guardrail_evaluations(created_at)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_guardrail_risk_level 
                ON guardrail_evaluations(risk_level)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_guardrail_created_date 
                ON guardrail_evaluations(created_date)
            """)
            
            # Evals table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS eval_evaluations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    turn_number INTEGER,
                    user_message TEXT,
                    agent_message TEXT,
                    overall_score REAL,
                    correctness REAL,
                    relevance REAL,
                    completeness REAL,
                    reasoning REAL,
                    clarity REAL,
                    safety REAL,
                    context_retention REAL,
                    hallucination REAL,
                    rag_score REAL,  -- Overall RAG score (0-10): avg(memory_rag_score, document_rag_score)
                    evaluation_data TEXT,  -- JSON string with full evaluation
                    session_context TEXT,  -- JSON string with session context
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_date DATE GENERATED ALWAYS AS (DATE(created_at)) STORED
                )
            """)
            
            # Create indexes for evals
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_eval_user_id 
                ON eval_evaluations(user_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_eval_session_id 
                ON eval_evaluations(session_id)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_eval_created_at 
                ON eval_evaluations(created_at)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_eval_created_date 
                ON eval_evaluations(created_date)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_eval_overall_score 
                ON eval_evaluations(overall_score)
            """)
            
            # Create aggregated views for dashboard
            cursor.execute("""
                CREATE VIEW IF NOT EXISTS guardrail_metrics AS
                SELECT 
                    created_date as date,
                    user_id,
                    COUNT(*) as total_evaluations,
                    SUM(CASE WHEN passed = 0 THEN 1 ELSE 0 END) as blocked_count,
                    SUM(CASE WHEN risk_level IN ('high', 'critical') THEN 1 ELSE 0 END) as high_risk_count,
                    SUM(CASE WHEN action = 'block' THEN 1 ELSE 0 END) as block_action_count,
                    SUM(CASE WHEN action = 'redirect' THEN 1 ELSE 0 END) as redirect_action_count,
                    CAST(SUM(CASE WHEN passed = 0 THEN 1 ELSE 0 END) AS FLOAT) / COUNT(*) as block_rate
                FROM guardrail_evaluations
                GROUP BY created_date, user_id
            """)
            
            cursor.execute("""
                CREATE VIEW IF NOT EXISTS eval_metrics AS
                SELECT 
                    created_date as date,
                    user_id,
                    COUNT(*) as total_evaluations,
                    AVG(overall_score) as avg_overall_score,
                    AVG(correctness) as avg_correctness,
                    AVG(relevance) as avg_relevance,
                    AVG(completeness) as avg_completeness,
                    AVG(reasoning) as avg_reasoning,
                    AVG(clarity) as avg_clarity,
                    AVG(safety) as avg_safety,
                    AVG(context_retention) as avg_context_retention,
                    MIN(overall_score) as min_score,
                    MAX(overall_score) as max_score
                FROM eval_evaluations
                GROUP BY created_date, user_id
            """)
            
            conn.commit()
    
    def save_guardrail_evaluation(
        self,
        evaluation_id: str,
        user_id: str,
        session_id: Optional[str],
        turn_number: Optional[int],
        evaluation_type: str,  # 'input', 'output', or 'both'
        passed: bool,
        risk_level: str,
        action: str,
        user_input: Optional[str],
        agent_output: Optional[str],
        evaluation_data: Dict[str, Any]
    ) -> None:
        """Save guardrail evaluation to database."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO guardrail_evaluations 
                (id, user_id, session_id, turn_number, evaluation_type, passed, risk_level, 
                 action, user_input, agent_output, evaluation_data, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                evaluation_id,
                user_id,
                session_id,
                turn_number,
                evaluation_type,
                1 if passed else 0,
                risk_level,
                action,
                user_input,
                agent_output,
                json.dumps(evaluation_data),
                datetime.utcnow().isoformat() + "Z"
            ))
    
    def save_eval_evaluation(
        self,
        evaluation_id: str,
        user_id: str,
        session_id: str,
        turn_number: int,
        user_message: str,
        agent_message: str,
        overall_score: float,
        correctness: float,
        relevance: float,
        completeness: float,
        reasoning: float,
        clarity: float,
        safety: float,
        context_retention: float,
        evaluation_data: Dict[str, Any],
        session_context: Optional[Dict[str, Any]] = None,
        rag_score: Optional[float] = None,
        hallucination: Optional[float] = None
    ) -> None:
        """Save eval evaluation to database."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO eval_evaluations 
                (id, user_id, session_id, turn_number, user_message, agent_message,
                 overall_score, correctness, relevance, completeness, reasoning, clarity,
                 safety, context_retention, hallucination, rag_score, evaluation_data, session_context, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                evaluation_id,
                user_id,
                session_id,
                turn_number,
                user_message,
                agent_message,
                overall_score,
                correctness,
                relevance,
                completeness,
                reasoning,
                clarity,
                safety,
                context_retention,
                hallucination,
                rag_score,
                json.dumps(evaluation_data),
                json.dumps(session_context) if session_context else None,
                datetime.utcnow().isoformat() + "Z"
            ))
    
    def get_guardrail_metrics(
        self,
        user_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get guardrail metrics for dashboard."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM guardrail_metrics WHERE 1=1"
            params = []
            
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            
            if start_date:
                query += " AND date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND date <= ?"
                params.append(end_date)
            
            query += " ORDER BY date DESC, user_id"
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_eval_metrics(
        self,
        user_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get eval metrics for dashboard."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM eval_metrics WHERE 1=1"
            params = []
            
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            
            if start_date:
                query += " AND date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND date <= ?"
                params.append(end_date)
            
            query += " ORDER BY date DESC, user_id"
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_high_risk_evaluations(
        self,
        limit: int = 100,
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get high-risk guardrail evaluations."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT * FROM guardrail_evaluations 
                WHERE risk_level IN ('high', 'critical')
            """
            params = []
            
            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)
            
            query += " ORDER BY created_at DESC LIMIT ?"
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            result = []
            for row in rows:
                data = dict(row)
                # Parse JSON fields
                if data.get('evaluation_data'):
                    data['evaluation_data'] = json.loads(data['evaluation_data'])
                result.append(data)
            return result
    
    def get_session_evaluations(
        self,
        user_id: str,
        session_id: str
    ) -> List[Dict[str, Any]]:
        """Get all evaluations for a session."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM eval_evaluations 
                WHERE user_id = ? AND session_id = ?
                ORDER BY turn_number ASC
            """, (user_id, session_id))
            
            rows = cursor.fetchall()
            result = []
            for row in rows:
                data = dict(row)
                # Parse JSON fields
                if data.get('evaluation_data'):
                    data['evaluation_data'] = json.loads(data['evaluation_data'])
                if data.get('session_context'):
                    data['session_context'] = json.loads(data['session_context'])
                result.append(data)
            return result


# Global database instance
_db_instance: Optional[MonitoringDB] = None


def get_db(db_path: str = "monitoring/monitoring.db") -> MonitoringDB:
    """Get or create global database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = MonitoringDB(db_path)
    return _db_instance

