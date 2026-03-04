"""
Check Neo4j schema to understand the actual property names and relationships
"""

from neo4j import GraphDatabase

def check_neo4j_schema():
    """Inspect Neo4j database schema"""
    uri = "bolt://localhost:7687"
    user = "neo4j"
    password = "abhasbali123"
    
    print("\n" + "="*70)
    print("NEO4J SCHEMA INSPECTOR".center(70))
    print("="*70 + "\n")
    
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        
        with driver.session() as session:
            # Check all node labels
            print("📌 NODE LABELS:")
            print("-"*70)
            result = session.run("CALL db.labels()")
            labels = [record[0] for record in result]
            print(f"Available labels: {labels}\n")
            
            # Check Section node properties
            print("📋 SECTION NODE PROPERTIES:")
            print("-"*70)
            result = session.run("""
                MATCH (s:Section)
                WITH s LIMIT 1
                RETURN keys(s) as properties
            """)
            section_props = []
            for record in result:
                section_props = record['properties']
                print(f"Properties: {section_props}")
            
            if not section_props:
                print("⚠️  No Section nodes found!")
            
            # Check all Section nodes
            print("\n📊 SECTION NODES (first 5):")
            print("-"*70)
            result = session.run("""
                MATCH (s:Section)
                RETURN s
                LIMIT 5
            """)
            section_count = 0
            for i, record in enumerate(result, 1):
                section_count = i
                node = record['s']
                node_dict = dict(node)
                print(f"\n{i}. Section Node:")
                for key, value in node_dict.items():
                    if value:
                        preview = str(value)[:100]
                        print(f"   {key}: {preview}{'...' if len(str(value)) > 100 else ''}")
                    else:
                        print(f"   {key}: None")
            
            if section_count == 0:
                print("⚠️  No Section nodes found in database!")
            
            # Count total sections
            result = session.run("MATCH (s:Section) RETURN count(s) as count")
            total_sections = result.single()['count']
            print(f"\n📊 Total Section nodes: {total_sections}")
            
            # Check Entity node properties
            print("\n\n🏷️  ENTITY NODE PROPERTIES:")
            print("-"*70)
            result = session.run("""
                MATCH (e:Entity)
                WITH e LIMIT 1
                RETURN keys(e) as properties
            """)
            entity_props = []
            for record in result:
                entity_props = record['properties']
                print(f"Properties: {entity_props}")
            
            if not entity_props:
                print("⚠️  No Entity nodes found!")
            
            # Sample entities
            print("\n🏷️  ENTITY EXAMPLES (first 5):")
            print("-"*70)
            result = session.run("""
                MATCH (e:Entity)
                RETURN e
                LIMIT 5
            """)
            for i, record in enumerate(result, 1):
                node = record['e']
                node_dict = dict(node)
                print(f"\n{i}. Entity Node:")
                for key, value in node_dict.items():
                    preview = str(value)[:80] if value else "None"
                    print(f"   {key}: {preview}")
            
            # Count total entities
            result = session.run("MATCH (e:Entity) RETURN count(e) as count")
            total_entities = result.single()['count']
            print(f"\n📊 Total Entity nodes: {total_entities}")
            
            # Check relationships
            print("\n\n🔗 RELATIONSHIP TYPES:")
            print("-"*70)
            result = session.run("CALL db.relationshipTypes()")
            rel_types = [record[0] for record in result]
            for rel_type in rel_types:
                print(f"   - {rel_type}")
            
            if not rel_types:
                print("⚠️  No relationships found!")
            
            # Check CONTAINS_ENTITY relationship
            print("\n\n🔍 CONTAINS_ENTITY EXAMPLES:")
            print("-"*70)
            result = session.run("""
                MATCH (s:Section)-[r:CONTAINS_ENTITY]->(e:Entity)
                RETURN s, e, r
                LIMIT 3
            """)
            rel_count = 0
            for i, record in enumerate(result, 1):
                rel_count = i
                section = record['s']
                entity = record['e']
                section_dict = dict(section)
                entity_dict = dict(entity)
                
                print(f"\n{i}. Section -> Entity:")
                print(f"   Section keys: {list(section_dict.keys())}")
                print(f"   Entity keys: {list(entity_dict.keys())}")
                
                # Show sample values
                if 'name' in section_dict:
                    print(f"   Section name: {section_dict.get('name', 'N/A')}")
                if 'title' in section_dict:
                    print(f"   Section title: {section_dict.get('title', 'N/A')}")
                if 'name' in entity_dict:
                    print(f"   Entity name: {entity_dict.get('name', 'N/A')[:50]}...")
                if 'type' in entity_dict:
                    print(f"   Entity type: {entity_dict.get('type', 'N/A')}")
            
            if rel_count == 0:
                print("⚠️  No CONTAINS_ENTITY relationships found!")
            
            # Count relationships
            result = session.run("""
                MATCH ()-[r:CONTAINS_ENTITY]->()
                RETURN count(r) as count
            """)
            total_rels = result.single()['count']
            print(f"\n📊 Total CONTAINS_ENTITY relationships: {total_rels}")
            
            # Check for other relationships
            if 'RELATED_TO' in rel_types:
                print("\n\n🔗 RELATED_TO EXAMPLES:")
                print("-"*70)
                result = session.run("""
                    MATCH (e1:Entity)-[r:RELATED_TO]->(e2:Entity)
                    RETURN e1, e2
                    LIMIT 3
                """)
                for i, record in enumerate(result, 1):
                    e1 = dict(record['e1'])
                    e2 = dict(record['e2'])
                    print(f"\n{i}. Entity1 -> Entity2:")
                    print(f"   Entity1: {e1.get('name', 'N/A')[:50]}")
                    print(f"   Entity2: {e2.get('name', 'N/A')[:50]}")
            
            # Summary
            print("\n\n" + "="*70)
            print("📊 SUMMARY")
            print("="*70)
            print(f"Total Section nodes: {total_sections}")
            print(f"Total Entity nodes: {total_entities}")
            print(f"Total CONTAINS_ENTITY relationships: {total_rels}")
            print(f"Node labels: {', '.join(labels)}")
            print(f"Relationship types: {', '.join(rel_types)}")
            
            if section_props:
                print(f"\nSection properties: {', '.join(section_props)}")
            if entity_props:
                print(f"Entity properties: {', '.join(entity_props)}")
            
            print("="*70 + "\n")
        
        driver.close()
        
    except Exception as e:
        print(f"\n❌ Error connecting to Neo4j: {e}")
        print("\nMake sure:")
        print("1. Neo4j is running")
        print("2. Credentials are correct (URI, username, password)")
        print("3. Database has data loaded\n")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    check_neo4j_schema()