"""
Test MongoDB connection
"""
from dotenv import load_dotenv
from chat_manager_mongodb import MongoDBChatManager

# Load environment variables
load_dotenv()

try:
    print("Testing MongoDB connection...")
    chat_manager = MongoDBChatManager()
    
    if chat_manager.test_connection():
        print("✓ Connection successful!")
        
        # Test creating a session
        print("\nTesting session creation...")
        session_id = chat_manager.create_session("test_user", "Test Chat")
        print(f"✓ Session created: {session_id}")
        
        # Test adding a message
        print("\nTesting message addition...")
        chat_manager.add_message(session_id, "user", "Hello, this is a test")
        chat_manager.add_message(session_id, "assistant", "Hi! I'm responding to your test.")
        print("✓ Messages added")
        
        # Test retrieving messages
        print("\nTesting message retrieval...")
        messages = chat_manager.get_messages(session_id)
        print(f"✓ Retrieved {len(messages)} messages")
        for msg in messages:
            print(f"  - {msg['role']}: {msg['content'][:50]}...")
        
        # Test listing sessions
        print("\nTesting session listing...")
        sessions = chat_manager.list_user_sessions("test_user")
        print(f"✓ Found {len(sessions)} sessions")
        
        # Test deleting session
        print("\nTesting session deletion...")
        if chat_manager.delete_session(session_id):
            print("✓ Session deleted successfully")
        
        print("\n✅ All tests passed! MongoDB is working correctly.")
        
    else:
        print("✗ Connection failed!")
        
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
