# rag_system.py
import json
import os
from datetime import datetime
from typing import List, Dict, Tuple, Optional
import sqlite3
import hashlib

# Global flag for advanced features
ADVANCED_RAG = False

# Try to import advanced dependencies, fall back to simple implementation if not available
try:
    import numpy as np
    from sentence_transformers import SentenceTransformer
    import faiss
    ADVANCED_RAG = True
    print("Advanced RAG dependencies loaded successfully!")
except ImportError:
    print("Advanced RAG dependencies not found, using simple text matching...")

class RAGChatHistory:
    def __init__(self, db_path="chat_embeddings.db", model_name="all-MiniLM-L6-v2"):
        self.db_path = db_path
        self.model_name = model_name
        self.model = None
        self.dimension = 384 if ADVANCED_RAG else 0
        self.index = None
        self.message_store = []
        
        if ADVANCED_RAG:
            self._init_model()
        self._init_database()
        if ADVANCED_RAG:
            self._load_existing_data()
        else:
            self._load_simple_data()

    def _init_model(self):
        """Initialize the sentence transformer model (only if dependencies available)"""
        global ADVANCED_RAG
        if not ADVANCED_RAG:
            return
            
        try:
            print("Loading RAG model...")
            self.model = SentenceTransformer(self.model_name)
            print("RAG model loaded successfully!")
        except Exception as e:
            print(f"Failed to load RAG model: {e}")
            ADVANCED_RAG = False

    def _load_simple_data(self):
        """Load data without embeddings for simple text matching"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT timestamp, sender, text, msg_type, mode, session_id FROM messages ORDER BY timestamp')
        rows = cursor.fetchall()
        
        self.message_store = []
        for row in rows:
            self.message_store.append({
                'timestamp': row[0],
                'sender': row[1],
                'text': row[2],
                'msg_type': row[3],
                'mode': row[4],
                'session_id': row[5]
            })
        
        conn.close()
        print(f"Loaded {len(self.message_store)} messages (simple mode)")

    def _init_database(self):
        """Initialize SQLite database for metadata storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                sender TEXT,
                text TEXT,
                msg_type TEXT,
                mode TEXT,
                session_id TEXT,
                embedding_index INTEGER,
                text_hash TEXT UNIQUE
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                embedding BLOB,
                message_id INTEGER,
                FOREIGN KEY (message_id) REFERENCES messages (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                start_time TEXT,
                end_time TEXT,
                mode TEXT,
                message_count INTEGER DEFAULT 0
            )
        ''')
        
        # Create indexes for better performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_mode ON messages(mode)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id)')
        
        conn.commit()
        conn.close()

    def _load_existing_data(self):
        """Load existing embeddings and rebuild FAISS index"""
        if not self.model:
            return
            
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Load messages
        cursor.execute('SELECT * FROM messages ORDER BY id')
        messages = cursor.fetchall()
        
        if messages:
            # Load embeddings
            cursor.execute('SELECT embedding FROM embeddings ORDER BY message_id')
            embeddings_data = cursor.fetchall()
            
            if embeddings_data:
                embeddings = []
                for (embedding_blob,) in embeddings_data:
                    embedding = np.frombuffer(embedding_blob, dtype=np.float32)
                    embeddings.append(embedding)
                
                embeddings_array = np.array(embeddings)
                
                # Rebuild FAISS index
                self.index = faiss.IndexFlatIP(self.dimension)  # Inner product for similarity
                faiss.normalize_L2(embeddings_array)  # Normalize for cosine similarity
                self.index.add(embeddings_array)
                
                # Store message metadata
                self.message_store = [
                    {
                        'id': msg[0],
                        'timestamp': msg[1],
                        'sender': msg[2],
                        'text': msg[3],
                        'msg_type': msg[4],
                        'mode': msg[5],
                        'session_id': msg[6],
                        'embedding_index': msg[7]
                    } for msg in messages
                ]
                
                print(f"Loaded {len(self.message_store)} messages into RAG system")
        
        if self.index is None:
            self.index = faiss.IndexFlatIP(self.dimension)
        
        conn.close()

    def _get_text_hash(self, text: str) -> str:
        """Generate hash for text to avoid duplicates"""
        return hashlib.md5(text.encode()).hexdigest()

    def add_message(self, sender: str, text: str, msg_type: str, mode: str, session_id: str = None):
        """Add a message with embedding to the RAG system"""
        global ADVANCED_RAG
        
        if session_id is None:
            session_id = datetime.now().date().isoformat()
        
        text_hash = self._get_text_hash(text)
        
        # Check if message already exists
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM messages WHERE text_hash = ?', (text_hash,))
        if cursor.fetchone():
            conn.close()
            return  # Skip duplicate
        
        try:
            if ADVANCED_RAG and self.model:
                # Generate embedding
                embedding = self.model.encode([text])[0]
                
                # Insert message
                cursor.execute('''
                    INSERT INTO messages (timestamp, sender, text, msg_type, mode, session_id, embedding_index, text_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    datetime.now().isoformat(),
                    sender,
                    text,
                    msg_type,
                    mode,
                    session_id,
                    len(self.message_store),
                    text_hash
                ))
                
                message_id = cursor.lastrowid
                
                # Store embedding
                embedding_blob = embedding.tobytes()
                cursor.execute('INSERT INTO embeddings (embedding, message_id) VALUES (?, ?)', 
                             (embedding_blob, message_id))
                
                # Add to FAISS index
                embedding_normalized = embedding.reshape(1, -1).astype('float32')
                import faiss
                faiss.normalize_L2(embedding_normalized)
                self.index.add(embedding_normalized)
                
            else:
                # Simple mode - just store text
                cursor.execute('''
                    INSERT INTO messages (timestamp, sender, text, msg_type, mode, session_id, text_hash)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    datetime.now().isoformat(),
                    sender,
                    text,
                    msg_type,
                    mode,
                    session_id,
                    text_hash
                ))
            
            # Add to in-memory store
            self.message_store.append({
                'timestamp': datetime.now().isoformat(),
                'sender': sender,
                'text': text,
                'msg_type': msg_type,
                'mode': mode,
                'session_id': session_id
            })
            
            conn.commit()
            
        except Exception as e:
            print(f"Error adding message: {e}")
            conn.rollback()
        finally:
            conn.close()

    def retrieve_relevant_context(self, query: str, k: int = 5, mode_filter: str = None, 
                                 similarity_threshold: float = 0.3) -> List[Dict]:
        """Retrieve relevant messages based on query similarity"""
        global ADVANCED_RAG
        
        if len(self.message_store) == 0:
            return []
        
        if not ADVANCED_RAG or not self.model:
            # Simple text matching fallback
            return self._simple_text_search(query, k, mode_filter)
        
        try:
            # Generate query embedding
            query_embedding = self.model.encode([query])[0]
            query_embedding = query_embedding.reshape(1, -1).astype(np.float32)
            import faiss
            faiss.normalize_L2(query_embedding)
            
            # Search for similar messages
            search_k = min(k * 3, len(self.message_store))  # Search more to filter later
            scores, indices = self.index.search(query_embedding, search_k)
            
            relevant_messages = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.message_store) and score > similarity_threshold:
                    message = self.message_store[idx].copy()
                    message['similarity_score'] = float(score)
                    
                    # Apply mode filter if specified
                    if mode_filter is None or message['mode'] == mode_filter:
                        relevant_messages.append(message)
                    
                    if len(relevant_messages) >= k:
                        break
            
            # Sort by relevance score
            relevant_messages.sort(key=lambda x: x['similarity_score'], reverse=True)
            return relevant_messages
            
        except Exception as e:
            print(f"Error in embedding search: {e}")
            # Fallback to simple search
            return self._simple_text_search(query, k, mode_filter)
    
    def _simple_text_search(self, query: str, k: int = 5, mode_filter: str = None) -> List[Dict]:
        """Simple text matching when embeddings are not available"""
        query_words = set(query.lower().split())
        scored_messages = []
        
        for message in self.message_store:
            # Apply mode filter
            if mode_filter and message['mode'] != mode_filter:
                continue
                
            message_words = set(message['text'].lower().split())
            
            # Calculate simple word overlap score
            common_words = query_words.intersection(message_words)
            if common_words:
                score = len(common_words) / len(query_words.union(message_words))
                message_copy = message.copy()
                message_copy['similarity_score'] = score
                scored_messages.append(message_copy)
        
        # Sort by score and return top k
        scored_messages.sort(key=lambda x: x['similarity_score'], reverse=True)
        return scored_messages[:k]

    def get_context_for_prompt(self, query: str, mode: str = None, max_context_length: int = 2000) -> str:
        """Get formatted context for AI prompt with emphasis on personal information"""
        # Get relevant messages
        relevant_messages = self.retrieve_relevant_context(query, k=10, mode_filter=mode)
        
        # Also get recent messages for immediate context
        recent_messages = self.get_recent_messages(limit=5, mode_filter=mode)
        
        # Get personal information (look for introduction patterns)
        personal_keywords = ["my name", "i am", "call me", "i'm", "myself"]
        personal_messages = []
        for msg in self.message_store:
            if any(keyword in msg['text'].lower() for keyword in personal_keywords):
                personal_messages.append(msg)
        
        if not relevant_messages and not recent_messages and not personal_messages:
            return ""
        
        context_parts = []
        total_length = 0
        
        # Add personal information first (highest priority)
        if personal_messages:
            context_parts.append("=== PERSONAL INFORMATION ===")
            for msg in personal_messages[-3:]:  # Last 3 personal messages
                context_line = f"{msg['sender']}: {msg['text']}"
                if total_length + len(context_line) < max_context_length:
                    context_parts.append(context_line)
                    total_length += len(context_line)
        
        # Add recent context for continuity
        if recent_messages and total_length < max_context_length:
            context_parts.append("\n=== RECENT CONVERSATION ===")
            for msg in recent_messages[-3:]:
                context_line = f"{msg['sender']}: {msg['text']}"
                if total_length + len(context_line) < max_context_length:
                    context_parts.append(context_line)
                    total_length += len(context_line)
        
        # Add relevant context based on similarity
        if relevant_messages and total_length < max_context_length:
            context_parts.append("\n=== RELEVANT CONTEXT ===")
            for msg in relevant_messages:
                context_line = f"[Score:{msg['similarity_score']:.2f}] {msg['sender']}: {msg['text']}"
                if total_length + len(context_line) < max_context_length:
                    context_parts.append(context_line)
                    total_length += len(context_line)
        
        if context_parts:
            return "\n".join(context_parts) + "\n=== END CONTEXT ===\n"
        
        return ""

    def get_recent_messages(self, limit: int = 5, mode_filter: str = None) -> List[Dict]:
        """Get recent messages for immediate context"""
        messages = self.message_store
        if mode_filter:
            messages = [msg for msg in messages if msg['mode'] == mode_filter]
        
        return messages[-limit:] if len(messages) >= limit else messages

    def search_messages(self, query: str, limit: int = 10) -> List[Dict]:
        """Search through all messages"""
        return self.retrieve_relevant_context(query, k=limit, similarity_threshold=0.2)

    def get_stats(self) -> Dict:
        """Get statistics about the RAG system"""
        if not self.model:
            return {"status": "RAG model not available"}
            
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM messages')
        total_messages = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT mode) FROM messages')
        total_modes = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(DISTINCT session_id) FROM messages')
        total_sessions = cursor.fetchone()[0]
        
        cursor.execute('SELECT mode, COUNT(*) FROM messages GROUP BY mode')
        mode_counts = dict(cursor.fetchall())
        
        conn.close()
        
        return {
            'total_messages': total_messages,
            'total_modes': total_modes,
            'total_sessions': total_sessions,
            'mode_counts': mode_counts,
            'index_size': self.index.ntotal if self.index else 0,
            'model_status': 'loaded' if self.model else 'not_available'
        }

    def cleanup_old_sessions(self, days_old: int = 30):
        """Remove old sessions to keep database clean"""
        cutoff_date = datetime.now().timestamp() - (days_old * 24 * 60 * 60)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Delete old messages and their embeddings
        cursor.execute('''
            DELETE FROM embeddings WHERE message_id IN (
                SELECT id FROM messages WHERE timestamp < ?
            )
        ''', (datetime.fromtimestamp(cutoff_date).isoformat(),))
        
        cursor.execute('DELETE FROM messages WHERE timestamp < ?', 
                      (datetime.fromtimestamp(cutoff_date).isoformat(),))
        
        conn.commit()
        conn.close()
        
        # Rebuild index
        self._load_existing_data()
