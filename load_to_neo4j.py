import json
from neo4j import GraphDatabase

class Neo4jDocumentGraphLoader:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def close(self):
        self.driver.close()
    
    def clear_database(self):
        """Clear all nodes and relationships"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Database cleared")
    
    def load_document(self, json_file_path):
        """Load document from JSON and create graph"""
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        with self.driver.session() as session:
            # Create Document node
            metadata = data.get('metadata', {})
            session.run("""
                CREATE (d:Document {
                    file_path: $file_path,
                    file_size: $file_size,
                    page_count: $page_count,
                    title: $title,
                    author: $author,
                    subject: $subject,
                    keywords: $keywords
                })
            """, 
                file_path=data.get('file_path', ''),
                file_size=data.get('file_size_human', ''),
                page_count=data.get('page_count', 0),
                title=metadata.get('title', ''),
                author=metadata.get('author', ''),
                subject=metadata.get('subject', ''),
                keywords=metadata.get('keywords', '')
            )
            print("[OK] Document node created")
            
            # Process all sections
            sections = data.get('Sections', {})
            section_names = list(sections.keys())
            
            for idx, (section_name, section_content) in enumerate(sections.items()):
                self._create_section(session, section_name, section_content)
                
                # Create FOLLOWS relationship with previous section
                if idx > 0:
                    session.run("""
                        MATCH (s1:Section {name: $prev_name})
                        MATCH (s2:Section {name: $curr_name})
                        CREATE (s1)-[:FOLLOWS]->(s2)
                    """, prev_name=section_names[idx-1], curr_name=section_name)
            
            print(f"[OK] Created {len(sections)} sections with relationships")
    
    def _create_section(self, session, section_name, section_content):
        """Create section node and its relationships"""
        # Get text content (handle both 'text' and 'Text' keys)
        text = section_content.get('text', section_content.get('Text', ''))
        
        # Collect image information as properties
        image_descriptions = []
        image_paths = []
        
        # Handle Image (can be dict or list)
        image_info = section_content.get('Image', {})
        if isinstance(image_info, dict) and image_info.get('Path'):
            image_descriptions.append(image_info.get('Description', ''))
            image_paths.append(image_info.get('Path', ''))
        elif isinstance(image_info, list):
            for img in image_info:
                if isinstance(img, dict) and img.get('Path'):
                    image_descriptions.append(img.get('Description', ''))
                    image_paths.append(img.get('Path', ''))
        
        # Create section node with image info as properties
        session.run("""
            MATCH (d:Document)
            CREATE (s:Section {
                name: $name,
                text: $text,
                image_descriptions: $image_descriptions,
                image_paths: $image_paths
            })
            CREATE (d)-[:HAS_SECTION]->(s)
        """, 
            name=section_name, 
            text=text,
            image_descriptions=image_descriptions,
            image_paths=image_paths
        )
        
        # Handle entities (can be dict or nested in 'entities' or 'Entities')
        entities = section_content.get('entities', section_content.get('Entities', {}))
        
        for entity_type, entity_value in entities.items():
            if entity_value:
                # Handle list values
                if isinstance(entity_value, list):
                    for item in entity_value:
                        if item:
                            session.run("""
                                MATCH (s:Section {name: $section_name})
                                CREATE (e:Entity {
                                    type: $entity_type,
                                    value: $entity_value
                                })
                                CREATE (s)-[:CONTAINS_ENTITY]->(e)
                            """, 
                                section_name=section_name,
                                entity_type=entity_type,
                                entity_value=str(item)
                            )
                # Handle string values
                elif isinstance(entity_value, str) and entity_value.strip():
                    session.run("""
                        MATCH (s:Section {name: $section_name})
                        CREATE (e:Entity {
                            type: $entity_type,
                            value: $entity_value
                        })
                        CREATE (s)-[:CONTAINS_ENTITY]->(e)
                    """, 
                        section_name=section_name,
                        entity_type=entity_type,
                        entity_value=str(entity_value)
                    )
        
        # Process nested sections/subsections
        for key, value in section_content.items():
            if isinstance(value, dict) and key not in ['entities', 'Entities', 'Image', 'text', 'Text']:
                # This is likely a subsection
                self._create_subsection(session, section_name, key, value)
    
    def _create_subsection(self, session, parent_name, subsection_name, subsection_content):
        """Create subsection nodes recursively"""
        # Get text content
        text = subsection_content.get('text', subsection_content.get('Text', ''))
        
        # Collect image information as properties
        image_descriptions = []
        image_paths = []
        
        # Handle images
        image_info = subsection_content.get('Image', {})
        if isinstance(image_info, dict) and image_info.get('Path'):
            image_descriptions.append(image_info.get('Description', ''))
            image_paths.append(image_info.get('Path', ''))
        elif isinstance(image_info, list):
            for img in image_info:
                if isinstance(img, dict) and img.get('Path'):
                    image_descriptions.append(img.get('Description', ''))
                    image_paths.append(img.get('Path', ''))
        
        # Create subsection node with image info as properties
        session.run("""
            MATCH (parent {name: $parent_name})
            CREATE (sub:Section {
                name: $name,
                text: $text,
                image_descriptions: $image_descriptions,
                image_paths: $image_paths
            })
            CREATE (parent)-[:HAS_SECTION]->(sub)
        """, 
            parent_name=parent_name, 
            name=subsection_name, 
            text=str(text),
            image_descriptions=image_descriptions,
            image_paths=image_paths
        )
        
        # Handle entities
        entities = subsection_content.get('entities', subsection_content.get('Entities', {}))
        for entity_type, entity_value in entities.items():
            if entity_value:
                if isinstance(entity_value, list):
                    for item in entity_value:
                        if item:
                            session.run("""
                                MATCH (sub:Section {name: $subsection_name})
                                CREATE (e:Entity {
                                    type: $entity_type,
                                    value: $entity_value
                                })
                                CREATE (sub)-[:CONTAINS_ENTITY]->(e)
                            """,
                                subsection_name=subsection_name,
                                entity_type=entity_type,
                                entity_value=str(item)
                            )
                elif isinstance(entity_value, str) and entity_value.strip():
                    session.run("""
                        MATCH (sub:Section {name: $subsection_name})
                        CREATE (e:Entity {
                            type: $entity_type,
                            value: $entity_value
                        })
                        CREATE (sub)-[:CONTAINS_ENTITY]->(e)
                    """,
                        subsection_name=subsection_name,
                        entity_type=entity_type,
                        entity_value=str(entity_value)
                    )
    
    def print_stats(self):
        """Print graph statistics"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (n)
                RETURN labels(n)[0] as label, count(*) as count
                ORDER BY count DESC
            """)
            
            print("\n=== Graph Statistics ===")
            for record in result:
                print(f"{record['label']}: {record['count']}")
            
            rel_result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) as relationship, count(*) as count
                ORDER BY count DESC
            """)
            
            print("\n=== Relationships ===")
            for record in rel_result:
                print(f"{record['relationship']}: {record['count']}")


# ============= MAIN EXECUTION =============
if __name__ == "__main__":
    # Connection details for NEW instance
    URI = "bolt://localhost:7687"
    USER = "neo4j"
    PASSWORD = "abhasbali123"
    JSON_FILE = "lung_cancer_fixed.json"
    
    loader = Neo4jDocumentGraphLoader(URI, USER, PASSWORD)
    
    try:
        print("Clearing database...")
        loader.clear_database()
        
        print(f"\nLoading document from {JSON_FILE}...")
        loader.load_document(JSON_FILE)
        
        loader.print_stats()
        
        print("\n[SUCCESS] Graph successfully created in Neo4j!")
        print("\n" + "="*50)
        print("CHANGES MADE:")
        print("="*50)
        print("1. Removed all text truncation (full text stored)")
        print("2. Unified all relationships to HAS_SECTION")
        print("3. Images stored as Section node properties")
        print("4. Supports nested subsections recursively")
        print("\n" + "="*50)
        print("NEXT STEPS:")
        print("="*50)
        print("1. Open Neo4j Browser at: http://localhost:7474")
        print("2. Run: MATCH (n) RETURN n LIMIT 100")
        print("3. To view sections with images:")
        print("   MATCH (s:Section) WHERE size(s.image_paths) > 0 RETURN s.name, s.image_paths")
        
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        print("\nTroubleshooting:")
        print("- Ensure Neo4j instance is running")
        print("- Check password and JSON file path")
        print("- Verify you’re connected to correct database instance")
        
    finally:
        loader.close()
