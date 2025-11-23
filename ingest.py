import os

from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec


load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "rag-index")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")

# Validate required environment variables
if not PINECONE_API_KEY:
    raise ValueError(
        "PINECONE_API_KEY environment variable is not set. "
        "Please add it in Hugging Face Spaces Settings → Repository secrets"
    )


EMBED_DIM = 1536 if EMBED_MODEL.endswith("3-small") else 3072


def ensure_pinecone_index():
    pc = Pinecone(api_key=PINECONE_API_KEY)
    existing = [i.name for i in pc.list_indexes()]
    if PINECONE_INDEX not in existing:
        pc.create_index(
            name=PINECONE_INDEX,
            dimension=EMBED_DIM,
            metric="cosine",
            spec=ServerlessSpec(cloud=PINECONE_CLOUD, region=PINECONE_REGION),
        )
    return pc


