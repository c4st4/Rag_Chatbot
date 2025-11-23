---
title: INFO TAX SQUARE ACADEMY
emoji: 💬
colorFrom: blue
colorTo: purple
sdk: docker
sdk_version: "4.0.0"
app_file: Dockerfile
pinned: false
---

# INFO TAX SQUARE ACADEMY

Yeh ek RAG (Retrieval Augmented Generation) application hai jo Streamlit, OpenAI, aur Pinecone use karta hai.

## Setup

Environment variables Hugging Face Spaces ke Secrets section mein add karein:
- `OPENAI_API_KEY`: OpenAI API key
- `PINECONE_API_KEY`: Pinecone API key  
- `PINECONE_INDEX`: Pinecone index name (default: "rag-index")
- `CHAT_MODEL`: Chat model name (default: "gpt-4o-mini")
- `EMBED_MODEL`: Embedding model (default: "text-embedding-3-small")
- `PINECONE_CLOUD`: Pinecone cloud provider (default: "aws")
- `PINECONE_REGION`: Pinecone region (default: "us-east-1")

## Usage

App automatically start ho jayega jab aap Space ko open karenge.
