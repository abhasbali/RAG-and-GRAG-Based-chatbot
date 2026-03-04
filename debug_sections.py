from neo4j import GraphDatabase

# Connection
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "abhasbali123"

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

with driver.session() as session:
    # Check Literature Review section
    print("="*70)
    print("CHECKING 'Literature Review' SECTION")
    print("="*70)
    
    # Get section text
    result = session.run("""
        MATCH (s:Section {name: 'Literature Review'})
        RETURN s.text as text
    """)
    
    for record in result:
        text = record['text']
        print(f"\nSection Text Preview:\n{text[:500]}...\n")
    
    # Get entities for this section
    print("\n" + "="*70)
    print("ENTITIES IN 'Literature Review'")
    print("="*70)
    
    result = session.run("""
        MATCH (s:Section {name: 'Literature Review'})-[:CONTAINS_ENTITY]->(e:Entity)
        RETURN e.type as type, e.value as value
        ORDER BY e.type
    """)
    
    entities = list(result)
    if entities:
        current_type = None
        for record in entities:
            if record['type'] != current_type:
                current_type = record['type']
                print(f"\n{current_type}:")
            print(f"  - {record['value'][:100]}...")
    else:
        print("\n❌ NO ENTITIES FOUND!")
        print("\nThis is why graph retrieval didn't find it!")
    
    print(f"\nTotal entities: {len(entities)}")
    
    # Check what entities contain "machine learning"
    print("\n" + "="*70)
    print("SECTIONS WITH 'MACHINE LEARNING' ENTITIES")
    print("="*70)
    
    result = session.run("""
        MATCH (s:Section)-[:CONTAINS_ENTITY]->(e:Entity)
        WHERE toLower(e.value) CONTAINS 'machine learning'
           OR toLower(e.type) CONTAINS 'machine learning'
        RETURN s.name as section, e.type as type, e.value as value
        ORDER BY s.name
    """)
    
    for record in result:
        print(f"\nSection: {record['section']}")
        print(f"  Type: {record['type']}")
        print(f"  Value: {record['value'][:100]}...")

driver.close()

print("\n" + "="*70)
print("CONCLUSION:")
print("="*70)
print("If 'Literature Review' has no entities, that's why graph score = 0")
print("Vector retrieval found it because it searches the full text content")
print("="*70)