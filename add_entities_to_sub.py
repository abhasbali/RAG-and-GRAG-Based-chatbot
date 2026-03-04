from neo4j import GraphDatabase

print("="*70)
print("ADDING ENTITIES TO MISSING SUBSECTIONS")
print("="*70)

URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "abhasbali123"

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

# Define entities for key subsections
subsection_entities = {
    "Comparison with benchmark": {
        "Best_Model": ["Random Forest"],
        "Proposed_Models": ["Random Forest", "Support Vector Machine", "Multiple Linear Regression", "Artificial Neural Network"],
        "Accuracy": ["99.99%", "98.91%", "77.54%", "65.75%"],
        "Performance_Comparison": ["highest accuracy", "outperforming", "most reliable"],
        "Evaluation_Criteria": ["accuracy", "benchmark comparison"]
    },
    "Limitations and findings": {
        "Study_Limitations": ["demographic bias", "limited sample size", "absence of external validation"],
        "Key_Findings": ["Random Forest exceptional accuracy", "generalizability requires investigation"],
        "Model_Performance": ["Random Forest", "ANN weaker performance"]
    }
}

with driver.session() as session:
    for subsection_name, entities_dict in subsection_entities.items():
        print(f"\n{'='*70}")
        print(f"Processing: {subsection_name}")
        print(f"{'='*70}")
        
        # Check if subsection exists
        result = session.run("""
            MATCH (s:Section {name: $name})
            RETURN s.name as name
        """, name=subsection_name)
        
        if not result.single():
            print(f"⚠️  Subsection '{subsection_name}' not found. Skipping.")
            continue
        
        print(f"✅ Found subsection")
        
        # Add entities
        total_added = 0
        for entity_type, values in entities_dict.items():
            for value in values:
                session.run("""
                    MATCH (s:Section {name: $section_name})
                    MERGE (e:Entity {type: $entity_type, value: $value})
                    MERGE (s)-[:CONTAINS_ENTITY]->(e)
                """, 
                    section_name=subsection_name,
                    entity_type=entity_type,
                    value=value
                )
                total_added += 1
        
        print(f"✅ Added {total_added} entities")
        
        # Verify
        result = session.run("""
            MATCH (s:Section {name: $name})-[:CONTAINS_ENTITY]->(e:Entity)
            RETURN e.type as type, e.value as value
            ORDER BY e.type
        """, name=subsection_name)
        
        print(f"\nEntities in '{subsection_name}':")
        current_type = None
        for record in result:
            if record['type'] != current_type:
                current_type = record['type']
                print(f"\n  {current_type}:")
            print(f"    - {record['value']}")

# Final verification
print("\n" + "="*70)
print("VERIFICATION TEST")
print("="*70)

with driver.session() as session:
    # Test: Find sections with "Random Forest" and "accuracy" entities
    result = session.run("""
        MATCH (s:Section)-[:CONTAINS_ENTITY]->(e:Entity)
        WHERE toLower(e.value) CONTAINS 'random forest'
           OR toLower(e.type) CONTAINS 'accuracy'
           OR toLower(e.type) CONTAINS 'best'
        RETURN DISTINCT s.name as section, 
               count(e) as entity_count
        ORDER BY entity_count DESC
    """)
    
    print("\nSections with relevant entities:")
    for record in result:
        print(f"  ✅ {record['section']}: {record['entity_count']} entities")
    
    # Test with traversal
    print("\n" + "-"*70)
    print("Testing subsection traversal:")
    print("-"*70)
    
    result = session.run("""
        MATCH path = ()-[:HAS_SECTION*0..2]->(s:Section)
        MATCH (s)-[:CONTAINS_ENTITY]->(e:Entity)
        WHERE toLower(e.value) CONTAINS 'random forest'
        RETURN DISTINCT s.name as section,
               size(relationships(path)) as depth,
               count(e) as matches
        ORDER BY depth ASC, matches DESC
    """)
    
    for record in result:
        depth_str = "  " * record['depth']
        print(f"{depth_str}└─ {record['section']} (depth: {record['depth']}, matches: {record['matches']})")

driver.close()

print("\n" + "="*70)
print("✅ ENTITY ADDITION COMPLETE!")
print("="*70)
print("\nNext steps:")
print("1. Re-run your hybrid query")
print("2. 'Comparison with benchmark' should now have graph score > 0")
print("3. Run: python fix_vector_retriever_subsections.py")
print("="*70)