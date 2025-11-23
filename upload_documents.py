"""
Script to upload PDF documents from .cache folder to Pinecone vector database
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_community.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from ingest import ensure_pinecone_index


load_dotenv()

CACHE_DIR = Path(".cache")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "rag-index")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


def ingest_pdfs():
    """Load PDFs from .cache folder and upload to Pinecone"""
    
    # Ensure Pinecone index exists
    print("Ensuring Pinecone index exists...")
    ensure_pinecone_index()
    print("✓ Pinecone index ready\n")
    
    # Get all PDF files
    pdf_files = list(CACHE_DIR.glob("*.pdf"))
    
    if not pdf_files:
        print(f"⚠️  No PDF files found in {CACHE_DIR}")
        return
    
    print(f"Found {len(pdf_files)} PDF files to process:\n")
    for pdf in pdf_files:
        print(f"  - {pdf.name}")
    print()
    
    # Load and split documents
    all_documents = []
    
    for pdf_path in pdf_files:
        print(f"Processing: {pdf_path.name}...")
        try:
            loader = PyPDFLoader(str(pdf_path))
            documents = loader.load()
            
            # Add source metadata
            for doc in documents:
                doc.metadata["source"] = pdf_path.name
            
            all_documents.extend(documents)
            print(f"  ✓ Loaded {len(documents)} pages")
        except Exception as e:
            print(f"  ✗ Error loading {pdf_path.name}: {e}")
    
    if not all_documents:
        print("\n⚠️  No documents were successfully loaded")
        return
    
    print(f"\n✓ Total pages loaded: {len(all_documents)}")
    
    # Split documents into chunks
    print("\nSplitting documents into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
    )
    chunks = text_splitter.split_documents(all_documents)
    print(f"✓ Created {len(chunks)} chunks\n")
    
    # Create embeddings and upload to Pinecone
    print("Uploading to Pinecone vector database...")
    print("(This may take a few minutes...)\n")
    
    embeddings = OpenAIEmbeddings(model=EMBED_MODEL, api_key=OPENAI_API_KEY)
    
    # Upload in batches
    batch_size = 100
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        batch_num = i // batch_size + 1
        total_batches = (len(chunks) + batch_size - 1) // batch_size
        
        print(f"Uploading batch {batch_num}/{total_batches} ({len(batch)} chunks)...")
        
        try:
            if i == 0:
                # First batch - create the vector store
                vectorstore = PineconeVectorStore.from_documents(
                    batch,
                    embeddings,
                    index_name=PINECONE_INDEX,
                    namespace="default"
                )
            else:
                # Subsequent batches - add to existing
                vectorstore.add_documents(batch)
            
            print(f"  ✓ Batch {batch_num} uploaded successfully")
        except Exception as e:
            print(f"  ✗ Error uploading batch {batch_num}: {e}")
    
    print(f"\n{'=' * 60}")
    print("✅ UPLOAD COMPLETE!")
    print(f"{'=' * 60}")
    print(f"Total documents uploaded: {len(chunks)} chunks")
    print(f"From {len(pdf_files)} PDF files")
    print(f"Index: {PINECONE_INDEX}")
    print(f"Namespace: default")
    print(f"{'=' * 60}\n")


if __name__ == "__main__":
    try:
        print("=" * 60)
        print("PDF DOCUMENT INGESTION TO PINECONE")
        print("=" * 60)
        print()
        ingest_pdfs()
    except KeyboardInterrupt:
        print("\n\n⚠️  Upload interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
