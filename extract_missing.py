from neo4j import GraphDatabase
import chromadb
from sentence_transformers import SentenceTransformer

# Neo4j check
print("="*70)
print("CHECKING 'Results' AND 'Conclusion' SECTIONS")
print("="*70)

URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "abhasbali123"

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

# Check Neo4j
print("\n[1] NEO4J - Results Section")
print("-"*70)

with driver.session() as session:
    result = session.run("""
        MATCH (s:Section)
        WHERE s.name IN ['Results', 'Conclusion']
        RETURN s.name as name, s.text as text
        ORDER BY s.name
    """)
    
    for record in result:
        name = record['name']
        text = record['text'] or 'No text'
        
        print(f"\nSection: {name}")
        print(f"Text length: {len(text)} chars")
        print(f"Full text:\n{text}\n")
        
        # Check for key terms
        has_random_forest = 'random forest' in text.lower()
        has_accuracy = '99' in text
        
        print(f"Contains 'Random Forest': {has_random_forest}")
        print(f"Contains '99%': {has_accuracy}")
        print("-"*70)
    
    # Check entities for Results section
    print("\n[2] ENTITIES in Results Section")
    print("-"*70)
    
    result = session.run("""
        MATCH (s:Section {name: 'Results'})-[:CONTAINS_ENTITY]->(e:Entity)
        RETURN e.type as type, e.value as value
    """)
    
    entities = list(result)
    if entities:
        for record in entities:
            print(f"{record['type']}: {record['value']}")
    else:
        print("❌ NO ENTITIES FOUND in Results section!")
    
    # Check for subsections
    print("\n[3] SUBSECTIONS of Results")
    print("-"*70)
    
    result = session.run("""
        MATCH (s:Section {name: 'Results'})-[:HAS_SECTION]->(sub:Section)
        RETURN sub.name as name, sub.text as text
    """)
    
    subsections = list(result)
    if subsections:
        for record in subsections:
            print(f"\nSubsection: {record['name']}")
            print(f"Text: {record['text'][:200]}...")
    else:
        print("No subsections found")

driver.close()

# Check ChromaDB
print("\n" + "="*70)
print("[4] CHROMADB - Checking Results & Conclusion")
print("="*70)

embedding_model = SentenceTransformer("BAAI/bge-base-en-v1.5")
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_collection(name="lung_cancer_sections")

# Search for "best algorithm accuracy Random Forest"
query = "Which algorithm had the best accuracy for lung cancer detection? Random Forest"
query_embedding = embedding_model.encode(query, normalize_embeddings=True).tolist()

results = collection.query(
    query_embeddings=[query_embedding],
    n_results=10,
    include=['documents', 'metadatas', 'distances']
)

print("\nTop 10 vector results for query:")
print(f"'{query}'\n")

for i in range(len(results['ids'][0])):
    meta = results['metadatas'][0][i]
    doc = results['documents'][0][i]
    distance = results['distances'][0][i]
    
    print(f"{i+1}. {meta['title']} (distance: {distance:.3f})")
    
    # Check if it contains the answer
    doc_lower = doc.lower()
    has_rf = 'random forest' in doc_lower
    has_99 = '99' in doc
    has_best = 'best' in doc_lower or 'highest' in doc_lower
    
    print(f"   Has 'Random Forest': {has_rf}")
    print(f"   Has '99%': {has_99}")
    print(f"   Has 'best/highest': {has_best}")
    
    if has_rf and has_99:
        print(f"   ✅ THIS SECTION HAS THE ANSWER!")
        print(f"   Preview: {doc[:300]}...")
    print()

print("="*70)
print("DIAGNOSIS")
print("="*70)

print("\nThe issue is likely one of these:")
print("1. Results section text is truncated (check text length)")
print("2. Results section has no entities (check entities)")
print("3. Vector embeddings don't capture the comparison well")
print("4. Results section is split into subsections")
print("\nCheck the output above to see which is the problem!")