import streamlit as st
from dotenv import load_dotenv
import traceback
import sys
import asyncio
from datetime import datetime

from agent_sdk import ask_agent_sdk, chat_manager


load_dotenv()

# Page config
st.set_page_config(
    page_title="INFO TAX SQUARE ACADEMY",
    page_icon="💬",
    layout="wide"
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = None
if "user_id" not in st.session_state:
    st.session_state.user_id = "default_user"
if "sessions_list" not in st.session_state:
    st.session_state.sessions_list = []

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = None
if "user_id" not in st.session_state:
    st.session_state.user_id = "default_user"
if "sessions_list" not in st.session_state:
    st.session_state.sessions_list = []

# Helper functions
def load_sessions():
    """Load user's chat sessions from MongoDB"""
    if chat_manager:
        try:
            sessions = chat_manager.list_user_sessions(st.session_state.user_id, limit=50)
            st.session_state.sessions_list = sessions
        except Exception as e:
            st.error(f"Error loading sessions: {e}")

def create_new_session():
    """Create a new chat session"""
    if chat_manager:
        try:
            session_id = chat_manager.create_session(st.session_state.user_id, "New Chat")
            st.session_state.current_session_id = session_id
            st.session_state.messages = []
            load_sessions()
            st.rerun()
        except Exception as e:
            st.error(f"Error creating session: {e}")

def load_session(session_id):
    """Load an existing chat session"""
    if chat_manager:
        try:
            messages = chat_manager.get_messages(session_id)
            st.session_state.current_session_id = session_id
            st.session_state.messages = [
                {"role": m["role"], "content": m["content"]} for m in messages
            ]
            st.rerun()
        except Exception as e:
            st.error(f"Error loading session: {e}")

def delete_session(session_id):
    """Delete a chat session"""
    if chat_manager:
        try:
            chat_manager.delete_session(session_id)
            if st.session_state.current_session_id == session_id:
                st.session_state.current_session_id = None
                st.session_state.messages = []
            load_sessions()
            st.rerun()
        except Exception as e:
            st.error(f"Error deleting session: {e}")

# Load sessions on startup
if chat_manager and not st.session_state.sessions_list:
    load_sessions()

# Sidebar for chat history
with st.sidebar:
    st.title("💬 Chat Sessions")
    
    # New Chat button
    if st.button("➕ New Chat", use_container_width=True, type="primary"):
        create_new_session()
    
    st.markdown("---")
    
    # Display sessions
    if chat_manager:
        st.subheader("Your Conversations")
        
        if st.session_state.sessions_list:
            for session in st.session_state.sessions_list:
                session_id = session['session_id']
                title = session.get('title', 'New Chat')
                updated = session.get('updated_at')
                message_count = session.get('message_count', 0)
                
                # Format timestamp
                if updated:
                    if isinstance(updated, str):
                        try:
                            updated_dt = datetime.fromisoformat(updated.replace('Z', '+00:00'))
                            time_str = updated_dt.strftime("%b %d, %I:%M %p")
                        except:
                            time_str = "Recently"
                    else:
                        time_str = updated.strftime("%b %d, %I:%M %p")
                else:
                    time_str = "Recently"
                
                # Highlight current session
                is_current = session_id == st.session_state.current_session_id
                
                col1, col2 = st.columns([4, 1])
                
                with col1:
                    if st.button(
                        f"{'📍 ' if is_current else ''}{title}",
                        key=f"load_{session_id}",
                        use_container_width=True,
                        type="secondary" if is_current else "primary"
                    ):
                        load_session(session_id)
                
                with col2:
                    if st.button("🗑️", key=f"del_{session_id}", help="Delete"):
                        delete_session(session_id)
                
                st.caption(f"💬 {message_count} messages • {time_str}")
                st.markdown("---")
        else:
            st.info("No conversations yet. Start a new chat!")
    else:
        st.warning("MongoDB not connected. Chat history disabled.")
    
    # Refresh button
    if st.button("🔄 Refresh", use_container_width=True):
        load_sessions()
        st.rerun()

# Main chat area
st.title("💬 INFO TAX SQUARE ACADEMY")

# Show current session info
if st.session_state.current_session_id:
    current_session = next(
        (s for s in st.session_state.sessions_list if s['session_id'] == st.session_state.current_session_id),
        None
    )
    if current_session:
        st.caption(f"📍 Current Chat: {current_session.get('title', 'New Chat')}")
else:
    st.caption("💡 Start a new chat or select an existing conversation from the sidebar")

st.markdown("Ask questions about tax documents and get answers based on your knowledge base.")

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Type your message here..."):
    # Create new session if none exists
    if not st.session_state.current_session_id and chat_manager:
        try:
            st.session_state.current_session_id = chat_manager.create_session(
                st.session_state.user_id, 
                prompt[:50] + ('...' if len(prompt) > 50 else '')
            )
            load_sessions()
        except Exception as e:
            st.error(f"Error creating session: {e}")
    
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Get answer from agent, passing full chat history
    with st.chat_message("assistant"):
        with st.spinner("Processing your question..."):
            try:
                # Pass all messages as context along with session_id
                answer = asyncio.run(ask_agent_sdk(
                    st.session_state.messages,
                    session_id=st.session_state.current_session_id,
                    user_id=st.session_state.user_id
                ))

                # Check if answer is valid
                if not answer or len(str(answer).strip()) == 0:
                    answer = "Sorry, I couldn't generate a response. Please try again."

                # Display answer
                st.markdown(str(answer).strip())

                # Add assistant response to chat history
                st.session_state.messages.append({"role": "assistant", "content": str(answer).strip()})
                
                # Refresh sessions list to update message count
                if chat_manager:
                    load_sessions()

            except ValueError as e:
                error_msg = f"**Configuration Error:**\n\n{str(e)}\n\nPlease check environment variables."
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
                print(f"Configuration Error: {e}", file=sys.stderr)

            except Exception as e:
                error_msg = f"**Error:**\n\n{str(e)}\n\nPlease check the logs for more details."
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
                print(f"Error in on_message: {e}", file=sys.stderr)
                print(traceback.format_exc(), file=sys.stderr)
