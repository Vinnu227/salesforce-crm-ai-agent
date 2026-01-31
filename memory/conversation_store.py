"""
Conversation Store - Persistent storage for chat history

Provides:
- Session-based conversation tracking
- Persistent storage using SQLite
- Conversation retrieval and search
"""

import sqlite3
import json
from typing import Dict, List, Optional
from datetime import datetime
from loguru import logger
import os


class ConversationStore:
    """
    Stores and retrieves conversation history for AI agent sessions.
    
    Features:
    - SQLite-based persistence
    - Session management
    - Message history retrieval
    - Conversation search
    """
    
    def __init__(self, db_path: str = "agent_memory.db"):
        self.db_path = db_path
        self._init_database()
        logger.info(f"ConversationStore initialized: {db_path}")
    
    def _init_database(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                metadata TEXT
            )
        """)
        
        # Messages table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                agent TEXT,
                timestamp TEXT NOT NULL,
                metadata TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id)
            )
        """)
        
        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_session 
            ON messages(session_id)
        """)
        
        conn.commit()
        conn.close()
    
    def create_session(self, session_id: str, metadata: Dict = None) -> str:
        """Create a new conversation session"""
        now = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO sessions (session_id, created_at, updated_at, metadata)
            VALUES (?, ?, ?, ?)
        """, (session_id, now, now, json.dumps(metadata or {})))
        
        conn.commit()
        conn.close()
        
        logger.debug(f"Created session: {session_id}")
        return session_id
    
    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        agent: str = None,
        metadata: Dict = None
    ):
        """Add a message to a conversation"""
        now = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Ensure session exists
        cursor.execute("""
            INSERT OR IGNORE INTO sessions (session_id, created_at, updated_at, metadata)
            VALUES (?, ?, ?, ?)
        """, (session_id, now, now, "{}"))
        
        # Add message
        cursor.execute("""
            INSERT INTO messages (session_id, role, content, agent, timestamp, metadata)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session_id, role, content, agent, now, json.dumps(metadata or {})))
        
        # Update session timestamp
        cursor.execute("""
            UPDATE sessions SET updated_at = ? WHERE session_id = ?
        """, (now, session_id))
        
        conn.commit()
        conn.close()
    
    def get_conversation(
        self,
        session_id: str,
        limit: int = None,
        as_messages: bool = True
    ) -> List[Dict]:
        """
        Get conversation history for a session
        
        Args:
            session_id: Session to retrieve
            limit: Maximum messages to return (most recent)
            as_messages: Format as API messages (role/content only)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = """
            SELECT role, content, agent, timestamp, metadata
            FROM messages
            WHERE session_id = ?
            ORDER BY id ASC
        """
        
        if limit:
            query = f"""
                SELECT * FROM (
                    SELECT role, content, agent, timestamp, metadata
                    FROM messages
                    WHERE session_id = ?
                    ORDER BY id DESC
                    LIMIT {limit}
                ) ORDER BY rowid ASC
            """
        
        cursor.execute(query, (session_id,))
        rows = cursor.fetchall()
        conn.close()
        
        if as_messages:
            return [{"role": row[0], "content": row[1]} for row in rows]
        
        return [
            {
                "role": row[0],
                "content": row[1],
                "agent": row[2],
                "timestamp": row[3],
                "metadata": json.loads(row[4]) if row[4] else {}
            }
            for row in rows
        ]
    
    def search_conversations(
        self,
        query: str,
        session_id: str = None,
        limit: int = 20
    ) -> List[Dict]:
        """Search across conversations"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if session_id:
            cursor.execute("""
                SELECT session_id, role, content, timestamp
                FROM messages
                WHERE session_id = ? AND content LIKE ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (session_id, f"%{query}%", limit))
        else:
            cursor.execute("""
                SELECT session_id, role, content, timestamp
                FROM messages
                WHERE content LIKE ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (f"%{query}%", limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                "session_id": row[0],
                "role": row[1],
                "content": row[2],
                "timestamp": row[3]
            }
            for row in rows
        ]
    
    def get_sessions(self, limit: int = 50) -> List[Dict]:
        """Get recent sessions"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT session_id, created_at, updated_at, metadata
            FROM sessions
            ORDER BY updated_at DESC
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                "session_id": row[0],
                "created_at": row[1],
                "updated_at": row[2],
                "metadata": json.loads(row[3]) if row[3] else {}
            }
            for row in rows
        ]
    
    def delete_session(self, session_id: str):
        """Delete a session and all its messages"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Deleted session: {session_id}")
    
    def get_session_summary(self, session_id: str) -> Dict:
        """Get summary statistics for a session"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                COUNT(*) as message_count,
                MIN(timestamp) as first_message,
                MAX(timestamp) as last_message
            FROM messages
            WHERE session_id = ?
        """, (session_id,))
        
        row = cursor.fetchone()
        
        cursor.execute("""
            SELECT DISTINCT agent FROM messages 
            WHERE session_id = ? AND agent IS NOT NULL
        """, (session_id,))
        
        agents = [r[0] for r in cursor.fetchall()]
        
        conn.close()
        
        return {
            "session_id": session_id,
            "message_count": row[0],
            "first_message": row[1],
            "last_message": row[2],
            "agents_used": agents
        }

