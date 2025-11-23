"""
MongoDB Atlas-based chat session manager for Streamlit app
"""
import os
from datetime import datetime
from typing import List, Dict, Optional
from pymongo import MongoClient, DESCENDING
from pymongo.errors import ConnectionFailure


class MongoDBChatManager:
    def __init__(self, connection_string: str = None, database_name: str = "rag_chatbot"):
        """
        Initialize MongoDB chat manager
        
        Args:
            connection_string: MongoDB Atlas connection string
            database_name: Database name
        """
        self.connection_string = connection_string or os.getenv('MONGODB_URI')
        if not self.connection_string:
            raise ValueError("MongoDB connection string not provided. Set MONGODB_URI in .env")
        
        # Initialize MongoDB client with SSL workaround for Windows
        try:
            import ssl
            import certifi
            
            self.client = MongoClient(
                self.connection_string,
                serverSelectionTimeoutMS=30000,
                tlsCAFile=certifi.where()  # Use certifi's certificate bundle
            )
            self.db = self.client[database_name]
            self.sessions_collection = self.db['chat_sessions']
            
            # Test connection
            self.client.admin.command('ping')
            print("✓ MongoDB connection successful")
            
            # Create indexes for better performance
            self._create_indexes()
        except ConnectionFailure as e:
            print(f"✗ MongoDB connection failed: {e}")
            raise
    
    def _create_indexes(self):
        """Create indexes for efficient queries"""
        try:
            # Index for querying user sessions by updated_at
            self.sessions_collection.create_index([
                ("user_id", 1),
                ("updated_at", DESCENDING)
            ])
            # Index for session lookup
            self.sessions_collection.create_index("session_id", unique=True)
        except Exception as e:
            print(f"Warning: Could not create indexes: {e}")
    
    def test_connection(self) -> bool:
        """Test MongoDB connection"""
        try:
            self.client.admin.command('ping')
            return True
        except ConnectionFailure:
            return False
    
    def create_session(self, user_id: str = "default_user", title: str = "New Chat") -> str:
        """Create a new chat session"""
        timestamp = datetime.utcnow()
        session_id = f"{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        document = {
            'session_id': session_id,
            'user_id': user_id,
            'title': title,
            'created_at': timestamp,
            'updated_at': timestamp,
            'messages': [],
            'message_count': 0
        }
        
        self.sessions_collection.insert_one(document)
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get a specific chat session"""
        try:
            session = self.sessions_collection.find_one(
                {'session_id': session_id},
                {'_id': 0}  # Exclude MongoDB _id field
            )
            return session
        except Exception as e:
            print(f"Error getting session: {e}")
            return None
    
    def list_user_sessions(self, user_id: str = "default_user", limit: int = 50, skip: int = 0) -> List[Dict]:
        """List all sessions for a user with pagination"""
        try:
            sessions = self.sessions_collection.find(
                {'user_id': user_id},
                {'_id': 0, 'messages': 0}  # Exclude _id and messages for performance
            ).sort('updated_at', DESCENDING).skip(skip).limit(limit)
            
            return list(sessions)
        except Exception as e:
            print(f"Error listing sessions: {e}")
            return []
    
    def add_message(self, session_id: str, role: str, content: str) -> bool:
        """Add a message to a session"""
        try:
            timestamp = datetime.utcnow()
            message = {
                'role': role,
                'content': content,
                'timestamp': timestamp.isoformat()
            }
            
            # Get current session to check if title needs updating
            session = self.get_session(session_id)
            update_fields = {
                '$push': {'messages': message},
                '$inc': {'message_count': 1},
                '$set': {'updated_at': timestamp}
            }
            
            # Auto-generate title from first user message
            if session and session.get('message_count', 0) == 0 and role == 'user':
                update_fields['$set']['title'] = content[:50] + ('...' if len(content) > 50 else '')
            
            result = self.sessions_collection.update_one(
                {'session_id': session_id},
                update_fields
            )
            
            return result.modified_count > 0
        except Exception as e:
            print(f"Error adding message: {e}")
            return False
    
    def get_messages(self, session_id: str, limit: int = None) -> List[Dict]:
        """Get messages from a session"""
        try:
            session = self.sessions_collection.find_one(
                {'session_id': session_id},
                {'_id': 0, 'messages': 1}
            )
            
            if not session:
                return []
            
            messages = session.get('messages', [])
            
            # Return last N messages if limit specified
            if limit:
                return messages[-limit:]
            
            return messages
        except Exception as e:
            print(f"Error getting messages: {e}")
            return []
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a chat session"""
        try:
            result = self.sessions_collection.delete_one({'session_id': session_id})
            return result.deleted_count > 0
        except Exception as e:
            print(f"Error deleting session: {e}")
            return False
    
    def rename_session(self, session_id: str, new_title: str) -> bool:
        """Rename a chat session"""
        try:
            result = self.sessions_collection.update_one(
                {'session_id': session_id},
                {
                    '$set': {
                        'title': new_title,
                        'updated_at': datetime.utcnow()
                    }
                }
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error renaming session: {e}")
            return False
    
    def close(self):
        """Close MongoDB connection"""
        self.client.close()
