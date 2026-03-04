"""
Force reindex ChromaDB - deletes existing collection and recreates it
"""

import shutil
import os
from vector_retriever import VectorRetriever

def force_reindex():
    """Delete ChromaDB and force reindexing"""
    print("\n" + "="*70)
    print("FORCE REINDEX - CHROMADB".center(70))
    print("="*70 + "\n")
    
    chroma_dir = "./chroma_db"
    
    # Delete existing ChromaDB directory
    if os.path.exists(chroma_dir):
        print(f"🗑️  Deleting existing ChromaDB directory: {chroma_dir}")
        try:
            shutil.rmtree(chroma_dir)
            print("✅ Directory deleted successfully\n")
        except Exception as e:
            print(f"⚠️  Error deleting directory: {e}")
            print("Please manually delete the 'chroma_db' folder and try again\n")
            return False
    else:
        print(f"ℹ️  No existing ChromaDB directory found\n")
    
    # Create new retriever (will trigger indexing)
    print("🔄 Creating new vector retriever and indexing data...\n")
    try:
        retriever = VectorRetriever(
            json_file="lung_cancer_fixed.json",
            persist_directory=chroma_dir
        )
        
        # Get stats
        stats = retriever.get_collection_stats()
        print("\n" + "="*70)
        print("✅ REINDEXING COMPLETE!".center(70))
        print("="*70)
        print(f"\n📊 Collection Statistics:")
        for key, value in stats.items():
            print(f"  {key}: {value}")
        print("\n" + "="*70 + "\n")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Reindexing failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    force_reindex()