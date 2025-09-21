"""
Simple RAG Chat History System for CYART
Handles conversation memory and context retrieval
"""

import json
import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Any


class RAGChatHistory:
    """Simple RAG system for chat history and context management"""
    
    def __init__(self, db_path="chat_embeddings.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database for chat history"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create messages table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    sender TEXT,
                    message TEXT,
                    message_type TEXT,
                    mode TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create sessions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            print("RAG database initialized successfully")
        except Exception as e:
            print(f"Error initializing RAG database: {e}")
    
    def add_message(self, sender: str, message: str, message_type: str, mode: str, session_id: str):
        """Add a message to the chat history"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insert message
            cursor.execute('''
                INSERT INTO messages (session_id, sender, message, message_type, mode)
                VALUES (?, ?, ?, ?, ?)
            ''', (session_id, sender, message, message_type, mode))
            
            # Update or insert session
            cursor.execute('''
                INSERT OR REPLACE INTO sessions (session_id, last_activity)
                VALUES (?, CURRENT_TIMESTAMP)
            ''', (session_id,))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error adding message to RAG: {e}")
    
    def get_context_for_prompt(self, query: str, mode: str, limit: int = 10) -> str:
        """Get relevant context for a prompt"""
        try:
            recent_messages = self.get_recent_messages(limit=limit)
            
            if not recent_messages:
                return "No previous conversation history."
            
            context_parts = []
            for msg in recent_messages[-limit:]:  # Get last N messages
                sender = msg['sender']
                text = msg['text'][:200]  # Limit length
                context_parts.append(f"{sender}: {text}")
            
            return "\n".join(context_parts)
        except Exception as e:
            print(f"Error getting context: {e}")
            return "Error retrieving context."
    
    def get_recent_messages(self, limit: int = 10) -> List[Dict]:
        """Get recent messages from chat history"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT sender, message, message_type, mode, timestamp 
                FROM messages 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (limit,))
            
            messages = []
            for row in cursor.fetchall():
                messages.append({
                    'sender': row[0],
                    'text': row[1],
                    'type': row[2],
                    'mode': row[3],
                    'timestamp': row[4]
                })
            
            conn.close()
            return list(reversed(messages))  # Return in chronological order
        except Exception as e:
            print(f"Error getting recent messages: {e}")
            return []
    
    def search_messages(self, query: str, limit: int = 5) -> List[Dict]:
        """Search messages by content"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT sender, message, message_type, mode, timestamp 
                FROM messages 
                WHERE message LIKE ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (f'%{query}%', limit))
            
            results = []
            for row in cursor.fetchall():
                results.append({
                    'sender': row[0],
                    'text': row[1],
                    'type': row[2],
                    'mode': row[3],
                    'timestamp': row[4],
                    'similarity_score': 0.8  # Simple placeholder score
                })
            
            conn.close()
            return results
        except Exception as e:
            print(f"Error searching messages: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """Get RAG system statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Count total messages
            cursor.execute('SELECT COUNT(*) FROM messages')
            total_messages = cursor.fetchone()[0]
            
            # Count sessions
            cursor.execute('SELECT COUNT(*) FROM sessions')
            total_sessions = cursor.fetchone()[0]
            
            # Count by mode
            cursor.execute('SELECT mode, COUNT(*) FROM messages GROUP BY mode')
            mode_counts = dict(cursor.fetchall())
            
            conn.close()
            
            return {
                'total_messages': total_messages,
                'total_sessions': total_sessions,
                'index_size': total_messages,
                'model_status': 'active',
                'mode_counts': mode_counts
            }
        except Exception as e:
            print(f"Error getting stats: {e}")
            return {
                'total_messages': 0,
                'total_sessions': 0,
                'index_size': 0,
                'model_status': 'error',
                'mode_counts': {}
            }
    
    def clear_history(self, session_id: Optional[str] = None):
        """Clear chat history"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            if session_id:
                cursor.execute('DELETE FROM messages WHERE session_id = ?', (session_id,))
                cursor.execute('DELETE FROM sessions WHERE session_id = ?', (session_id,))
            else:
                cursor.execute('DELETE FROM messages')
                cursor.execute('DELETE FROM sessions')
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error clearing history: {e}")
