import chromadb
import json
import pandas as pd
from chromadb.utils import embedding_functions

def load_json_to_chroma():
    # Initialize ChromaDB client
    client = chromadb.PersistentClient(path="./chroma_db")
    
    # Create embedding function
    ef = embedding_functions.DefaultEmbeddingFunction()
    
    # Create or get collection
    collection = client.get_or_create_collection(
        name="lung_cancer_research",
        embedding_function=ef,
        metadata={"description": "Lung cancer research paper sections and entities"}
    )
    
    # Load JSON data
    with open('lung_cancer_fixed.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Process sections
    documents = []
    metadatas = []
    ids = []
    doc_id = 0
    
    for section_name, section_data in data['Sections'].items():
        if isinstance(section_data, dict):
            # Add section text
            if 'text' in section_data and section_data['text']:
                doc_id += 1
                documents.append(section_data['text'])
                metadatas.append({
                    "section": section_name,
                    "type": "section_text",
                    "document_title": data['metadata']['title']
                })
                ids.append(f"doc_{doc_id}")
            
            # Process entities
            if 'entities' in section_data:
                for entity_type, entities in section_data['entities'].items():
                    if entity_type != 'Image':
                        if isinstance(entities, list):
                            for entity in entities:
                                doc_id += 1
                                documents.append(str(entity))
                                metadatas.append({
                                    "section": section_name,
                                    "type": "entity",
                                    "entity_type": entity_type,
                                    "document_title": data['metadata']['title']
                                })
                                ids.append(f"doc_{doc_id}")
                        elif isinstance(entities, dict):
                            for entity_name, entity_info in entities.items():
                                if entity_name not in ['Description', 'Path']:
                                    doc_id += 1
                                    if isinstance(entity_info, dict):
                                        text = entity_info.get('text', entity_name)
                                    else:
                                        text = str(entity_info)
                                    documents.append(text)
                                    metadatas.append({
                                        "section": section_name,
                                        "type": "entity",
                                        "entity_type": entity_type,
                                        "entity_name": entity_name,
                                        "document_title": data['metadata']['title']
                                    })
                                    ids.append(f"doc_{doc_id}")
    
    # Add documents to collection
    collection.add(
        documents=documents,
        metadatas=metadatas,
        ids=ids
    )
    
    print(f"✓ Added {len(documents)} documents to ChromaDB")
    return collection

def query_examples(collection):
    print("\nQuery Examples:")
    
    # Query by content
    print("\n1. Query about lung cancer symptoms:")
    results = collection.query(
        query_texts=["What are the symptoms of lung cancer?"],
        n_results=3
    )
    print_results(results)
    
    # Query by section
    print("\n2. Query specific section content:")
    results = collection.query(
        query_texts=["machine learning techniques for detection"],
        n_results=3,
        where={"type": "section_text"}
    )
    print_results(results)
    
    # Query entities
    print("\n3. Query diagnostic techniques:")
    results = collection.query(
        query_texts=["diagnostic techniques and methods"],
        n_results=3,
        where={"entity_type": "Diagnostic Techniques"}
    )
    print_results(results)

def print_results(results):
    for i, (doc, metadata) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
        print(f"\nResult {i+1}:")
        print(f"Section: {metadata.get('section')}")
        print(f"Type: {metadata.get('type')}")
        print(f"Entity Type: {metadata.get('entity_type', 'N/A')}")
        print(f"Content: {doc[:200]}...")

def main():
    try:
        print("Loading data into ChromaDB...")
        collection = load_json_to_chroma()
        print("✓ Data loaded successfully!")
        
        # Run example queries
        query_examples(collection)
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    main()