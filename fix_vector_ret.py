import json
import shutil
import os
from sentence_transformers import SentenceTransformer
import chromadb
from tqdm import tqdm

print("="*70)
print("FIXING VECTOR RETRIEVER - ADDING SUBSECTIONS")
print("="*70)

# Delete old ChromaDB
if os.path.exists("./chroma_db"):
    print("\n🗑️  Deleting old ChromaDB...")
    shutil.rmtree("./chroma_db")
    print("✅ Deleted")

# Load JSON
print("\n📖 Loading JSON...")
with open("lung_cancer_fixed.json", 'r', encoding='utf-8') as f:
    data = json.load(f)

sections_data = data.get('Sections', {})

# Initialize embedding model
print("\n🔄 Loading BGE model...")
embedding_model = SentenceTransformer("BAAI/bge-base-en-v1.5")
print("✅ Model loaded")

# Initialize ChromaDB
print("\n🔄 Initializing ChromaDB...")
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.create_collection(
    name="lung_cancer_sections",
    metadata={"hnsw:space": "cosine"}
)
print("✅ Collection created")

# Extract all sections AND subsections
def extract_all_sections(sections_dict, parent_path=""):
    """Recursively extract sections and subsections"""
    all_sections = []
    
    for section_name, section_data in sections_dict.items():
        # Current section path
        section_path = f"{parent_path}/{section_name}" if parent_path else section_name
        
        # Get text content
        if isinstance(section_data, dict):
            text = section_data.get('text', section_data.get('Text', ''))
            
            # Add this section if it has text
            if text and len(str(text).strip()) > 10:
                all_sections.append({
                    'title': section_name,
                    'full_path': section_path,
                    'content': str(text),
                    'section_id': section_name.lower().replace(' ', '_').replace('&', 'and'),
                    'is_subsection': bool(parent_path)
                })
            
            # Look for subsections (keys that have dict values with 'text' or 'Text')
            for key, value in section_data.items():
                if key not in ['text', 'Text', 'entities', 'Entities', 'Image']:
                    if isinstance(value, dict):
                        # Check if this is a subsection (has text)
                        subsection_text = value.get('text', value.get('Text', ''))
                        if subsection_text and len(str(subsection_text).strip()) > 10:
                            # This is a subsection - add it
                            all_sections.append({
                                'title': key,
                                'full_path': f"{section_path}/{key}",
                                'content': str(subsection_text),
                                'section_id': key.lower().replace(' ', '_').replace('&', 'and'),
                                'parent': section_name,
                                'is_subsection': True
                            })
                        
                        # Recursively check for deeper subsections
                        nested = extract_all_sections({key: value}, section_path)
                        all_sections.extend(nested)
    
    return all_sections

print("\n📊 Extracting sections and subsections...")
all_sections = extract_all_sections(sections_data)

print(f"✅ Found {len(all_sections)} total sections (including subsections)")

# Show what we found
print("\n" + "="*70)
print("SECTIONS TO BE INDEXED:")
print("="*70)
for i, section in enumerate(all_sections, 1):
    is_sub = "  └─" if section['is_subsection'] else ""
    parent = f" (parent: {section.get('parent', 'N/A')})" if section['is_subsection'] else ""
    print(f"{i}. {is_sub} {section['title']}{parent}")
    print(f"    ID: {section['section_id']}")
    print(f"    Text length: {len(section['content'])} chars")

# Prepare for indexing
documents = []
metadatas = []
ids = []

print("\n🔢 Preparing documents...")
for section in tqdm(all_sections, desc="Processing"):
    # Combine title and content
    searchable_text = f"{section['title']}\n\n{section['content']}"
    
    documents.append(searchable_text)
    metadatas.append({
        'section_id': section['section_id'],
        'title': section['title'],
        'content': section['content'],
        'full_path': section['full_path'],
        'is_subsection': section['is_subsection']
    })
    
    # Create unique ID
    doc_id = f"doc_{section['section_id']}"
    # If duplicate, append parent
    if doc_id in ids:
        if section['is_subsection']:
            parent_id = section.get('parent', '').lower().replace(' ', '_')
            doc_id = f"doc_{parent_id}_{section['section_id']}"
    ids.append(doc_id)

print(f"\n✅ Prepared {len(documents)} documents")

# Generate embeddings
print("\n🔢 Generating embeddings...")
batch_size = 32
all_embeddings = []

for i in tqdm(range(0, len(documents), batch_size), desc="Embedding batches"):
    batch = documents[i:i+batch_size]
    embeddings = embedding_model.encode(
        batch,
        normalize_embeddings=True,
        show_progress_bar=False
    )
    all_embeddings.extend(embeddings.tolist())

print(f"✅ Generated {len(all_embeddings)} embeddings")

# Index into ChromaDB
print("\n💾 Indexing into ChromaDB...")
collection.add(
    embeddings=all_embeddings,
    documents=documents,
    metadatas=metadatas,
    ids=ids
)

print(f"✅ Successfully indexed {len(documents)} sections")

# Verify
count = collection.count()
print(f"\n✅ Verification: ChromaDB now contains {count} documents")

# Test query
print("\n" + "="*70)
print("TESTING WITH YOUR QUERY")
print("="*70)

query = "Which algorithm had the best accuracy?"
query_embedding = embedding_model.encode(query, normalize_embeddings=True).tolist()

results = collection.query(
    query_embeddings=[query_embedding],
    n_results=5,
    include=['documents', 'metadatas', 'distances']
)

print(f"\nQuery: '{query}'")
print("\nTop 5 Results:")
for i in range(len(results['ids'][0])):
    meta = results['metadatas'][0][i]
    distance = results['distances'][0][i]
    similarity = 1 - distance
    
    is_sub = "└─ " if meta['is_subsection'] else ""
    print(f"\n{i+1}. {is_sub}{meta['title']} (similarity: {similarity:.3f})")
    print(f"   Path: {meta['full_path']}")
    print(f"   Preview: {meta['content'][:150]}...")

print("\n" + "="*70)
print("✅ DONE! ChromaDB now includes subsections!")
print("="*70)
print("\nNext steps:")
print("1. Run your hybrid query again")
print("2. 'Comparison with benchmark' should now appear in results!")
print("="*70)