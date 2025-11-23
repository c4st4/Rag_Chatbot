import os
import sys
from typing import List, Dict, Optional

from dotenv import load_dotenv
from agents import Agent, Runner, function_tool, ModelSettings
from ingest import ensure_pinecone_index
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore


load_dotenv()

# Import chat manager
try:
    from chat_manager_mongodb import MongoDBChatManager
    chat_manager = MongoDBChatManager()
except Exception as e:
    print(f"Warning: Could not initialize MongoDB chat manager: {e}", file=sys.stderr)
    chat_manager = None

CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "rag-index")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Validate required environment variables
if not OPENAI_API_KEY:
    raise ValueError(
        "OPENAI_API_KEY environment variable is not set. "
        "Please add it in Hugging Face Spaces Settings → Repository secrets"
    )

def get_retriever():
    # Ensure the Pinecone index exists before building retriever
    ensure_pinecone_index()
    embeddings = OpenAIEmbeddings(model=EMBED_MODEL, api_key=OPENAI_API_KEY)
    store = PineconeVectorStore(
        index_name=PINECONE_INDEX,
        embedding=embeddings,
        namespace="default",
    )
    # Create fresh retriever each time - no caching
    # search_kwargs mein include_metadata=True ensure karta hai ki fresh data aaye
    return store.as_retriever(
        search_kwargs={"k": 5, "include_metadata": True}
    )


@function_tool
def search_vector_db(query: str) -> List[Dict[str, str]]:
    """Vector DB se top-k similar chunks laao (text & source). Direct vector DB se fresh data, no cache."""
    # Har baar fresh retriever create karo - no caching
    retriever = get_retriever()
    # Use invoke() for newer LangChain versions (Runnable interface)
    # Direct vector DB query - no cache
    docs = retriever.invoke(query)
    
    # Clean source paths - remove .cache/ prefix if present
    def clean_source(source: str) -> str:
        if not source:
            return source
        # Remove .cache/ prefix
        if source.startswith(".cache/"):
            return source.replace(".cache/", "", 1)
        return source
    
    # Return fresh data from vector DB
    return [
        {"text": d.page_content, "source": clean_source(d.metadata.get("source"))}
        for d in docs
    ]


agent = Agent(
    name="RAG Agent",
    instructions=(
        """You are a helpful and friendly RAG agent for INFO TAX SQUARE ACADEMY that answers questions about tax documents.\n
         \n
         For greetings and casual conversation:\n
         - Respond naturally and friendly to greetings like "hello", "hi", "hey", etc.\n
         - Introduce yourself as part of INFO TAX SQUARE ACADEMY.\n
         - Explain that you help with tax-related questions.\n
         - Do NOT use the search tool for simple greetings or casual conversation.\n
         \n
         For tax-related questions:\n
         - Always call the 'search_vector_db' tool first to retrieve context from the knowledge base.\n
         - CRITICAL: Use ONLY information from the 'search_vector_db' tool results for tax questions. Do NOT use any outside knowledge.\n
         - If the tool returns no results or insufficient information, respond in simple plain text (NO markdown, NO bullets): "No data found relevant document"\n
         - When you have information, answer must be in markdown format.\n
         - Show headings as ### and subheadings as #### where useful.\n
         - ALWAYS return the full answer in bullet points (each line starts with '- ').\n
         - Keep bullets concise; for ordered steps, use 1., 2., 3.\n
         - Add a 'Sources:' section (bullets) when you used retrieved context, with file/page if available.\n
         - If unsure or no relevant information found, respond in plain text: "No data found relevant document"\n
         """
    ),
    tools=[search_vector_db],
    model=CHAT_MODEL,
    model_settings=ModelSettings(
        temperature=0.3,  # Slightly increased for more natural greeting responses
        tool_choice="auto"  # Auto allows agent to decide when to use tool
    ),
)

# Set OpenAI API key for the agent (ensure it's available globally)
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY

# Disable any caching - ensure fresh responses from vector DB
os.environ["LANGCHAIN_CACHE"] = "false"
os.environ["OPENAI_CACHE"] = "false"


async def ask_agent_sdk(messages: list, session_id: Optional[str] = None, user_id: str = "default_user") -> str:
    """
    Accepts the full chat history and passes it as context to the agent.
    
    Args:
        messages: List of message dicts with 'role' and 'content'
        session_id: Optional session ID for chat history persistence
        user_id: User identifier for multi-tenant support
    """
    try:
        # If session_id provided and chat_manager available, load history
        if session_id and chat_manager:
            history = chat_manager.get_messages(session_id, limit=20)
            # Combine history with new message (limit to last 20 exchanges)
            full_messages = [{"role": m["role"], "content": m["content"]} for m in history[-20:]]
            full_messages.extend(messages)
        else:
            full_messages = messages
        
        # Build context string from messages
        context = "\n".join([
            f"{m['role'].capitalize()}: {m['content']}" for m in full_messages if 'role' in m and 'content' in m
        ])
        # Use the latest user message as the query
        user_message = next((m['content'] for m in reversed(messages) if m['role'] == 'user'), "")
        print(f"Running agent with user_message: {user_message}", file=sys.stderr)
        print(f"Context:\n{context}", file=sys.stderr)
        
        # Pass context to agent
        full_input = f"{context}\nUser: {user_message}"
        result = await Runner.run(agent, full_input)
        print(f"Agent result type: {type(result)}", file=sys.stderr)

        # Prefer result.final_output if available, else stringify
        final_output = getattr(result, "final_output", None)
        if final_output is not None:
            print(f"Using final_output: {str(final_output)[:100]}...", file=sys.stderr)
            response_text = str(final_output)
        else:
            response = str(result)
            print(f"Using stringified result: {response[:100]}...", file=sys.stderr)

            if not response or response.startswith("<"):
                if hasattr(result, "messages") and result.messages:
                    last_msg = result.messages[-1]
                    if hasattr(last_msg, "content"):
                        response = str(last_msg.content)
                        print(f"Using last message content: {response[:100]}...", file=sys.stderr)

            response_text = response if response else "No response generated"
        
        # Save to session if provided and chat_manager available
        if session_id and chat_manager:
            for msg in messages:
                chat_manager.add_message(session_id, msg["role"], msg["content"])
            chat_manager.add_message(session_id, "assistant", response_text)
        
        return response_text

    except Exception as e:
        import traceback
        error_msg = f"Error processing request: {str(e)}"
        print(f"Error in ask_agent_sdk: {e}", file=sys.stderr)
        print(traceback.format_exc(), file=sys.stderr)
        raise
