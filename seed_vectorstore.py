# seed_vectorstore.py
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

from rag.vectorstore import Document, vector_store

def chunk_text(text: str, chunk_size: int = 500) -> list:
    # Simple chunking by paragraph first
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks = []
    
    current_chunk = []
    current_len = 0
    
    for p in paragraphs:
        p_len = len(p)
        if current_len + p_len > chunk_size and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = [p]
            current_len = p_len
        else:
            current_chunk.append(p)
            current_len += p_len + 2
            
    if current_chunk:
        chunks.append("\n\n".join(current_chunk))
        
    return chunks

def seed_namespace(file_path: str, namespace: str):
    print(f"Seeding namespace: '{namespace}' from file: {file_path}...")
    if not os.path.exists(file_path):
        print(f"Error: File {file_path} does not exist!")
        return

    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()

    chunks = chunk_text(text)
    documents = [Document(page_content=chunk, metadata={"source": file_path}) for chunk in chunks]
    
    # Clear existing documents in this namespace to avoid duplicates
    vector_store.clear_namespace(namespace)
    
    # Add new documents (this will fetch embeddings from Gemini API)
    vector_store.add_documents(documents, namespace=namespace)
    print(f"Successfully seeded '{namespace}' with {len(documents)} chunks.")

def main():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is not set!")
        print("Please set it in your environment or create a .env file with GEMINI_API_KEY=your_key")
        sys.exit(1)

    # Define policy files and their corresponding namespaces
    policies = {
        "policies/sales_rules.txt": "sales_rules",
        "policies/kyc_rules.txt": "kyc_rules",
        "policies/underwriting_rules.txt": "underwriting_rules",
        "policies/sanction_templates.txt": "sanction_templates"
    }

    try:
        for file_path, namespace in policies.items():
            seed_namespace(file_path, namespace)
        print("\nAll namespaces seeded successfully in SQLite Vector Store!")
    except Exception as e:
        print(f"\nAn error occurred during seeding: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
