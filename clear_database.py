from neo4j import GraphDatabase

def clear_database():
    uri = "neo4j://127.0.0.1:7687"
    user = "neo4j"
    password = "abhasbali123"  # Your Neo4j password

    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        with driver.session() as session:
            # Delete all nodes and relationships
            session.run("MATCH (n) DETACH DELETE n")
            print("✓ Database cleared successfully")
            
            # Drop all constraints
            session.run("SHOW CONSTRAINTS")
            session.run("DROP CONSTRAINT section_name_unique IF EXISTS")
            session.run("DROP CONSTRAINT entity_name_unique IF EXISTS")
            print("✓ Constraints dropped successfully")
            
    except Exception as e:
        print(f"❌ Error clearing database: {e}")
    finally:
        driver.close()

if __name__ == "__main__":
    clear_database()