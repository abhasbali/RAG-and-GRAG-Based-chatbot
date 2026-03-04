import os
from neo4j import GraphDatabase
from langchain_community.graphs import Neo4jGraph
from langchain_community.llms import Ollama
from langchain.chains import GraphCypherQAChain
from langchain.prompts import PromptTemplate

class Neo4jOllamaQA:
    def __init__(self, uri, user, password, ollama_model="qwen2.5:1.5b"):
        """Initialize QA system with Neo4j and local Ollama LLM"""
        self.uri = uri
        self.user = user
        self.password = password
        
        print("🔄 Connecting to Neo4j...")
        # Initialize Neo4j Graph
        self.graph = Neo4jGraph(
            url=uri,
            username=user,
            password=password
        )
        
        print("🔄 Loading Ollama model...")
        # Initialize Ollama LLM (local)
        self.llm = Ollama(
            model=ollama_model,
            temperature=0
        )
        
        # Create custom Cypher generation prompt
        self.cypher_prompt = PromptTemplate(
            input_variables=["schema", "question"],
            template="""You are a Neo4j Cypher expert. Given a question, create a Cypher query to retrieve information from the graph database.

Database Schema:
{schema}

Rules:
1. Only use node labels, relationship types, and properties from the schema
2. Use MATCH to find patterns
3. Use WHERE for filtering
4. Use RETURN to specify what to return
5. Add LIMIT to restrict results
6. For text search, use: WHERE toLower(property) CONTAINS toLower('search_term')
7. Common patterns:
   - Sections: MATCH (s:Section)
   - Entities: MATCH (e:Entity)
   - Section with entities: MATCH (s:Section)-[:CONTAINS_ENTITY]->(e:Entity)
   - Document info: MATCH (d:Document)

Question: {question}

Generate only the Cypher query, nothing else:"""
        )
        
        # Create answer generation prompt
        self.answer_prompt = PromptTemplate(
            input_variables=["question", "context"],
            template="""Based on the database results, answer the question concisely and accurately.

Question: {question}

Database Results:
{context}

Answer (be specific and use the data provided):"""
        )
        
        # Initialize QA Chain
        self.qa_chain = GraphCypherQAChain.from_llm(
            llm=self.llm,
            graph=self.graph,
            verbose=True,
            return_intermediate_steps=True,
            cypher_prompt=self.cypher_prompt,
            qa_prompt=self.answer_prompt,
            allow_dangerous_requests=True  # Required for LangChain security
        )
        
        print("✅ System initialized successfully!\n")
    
    def refresh_schema(self):
        """Refresh and display the graph schema"""
        self.graph.refresh_schema()
        print("="*70)
        print("GRAPH SCHEMA")
        print("="*70)
        print(self.graph.schema)
        print("="*70 + "\n")
    
    def ask(self, question):
        """Ask a question and get answer from the graph"""
        try:
            print("\n" + "="*70)
            print("❓ QUESTION:", question)
            print("="*70)
            
            result = self.qa_chain.invoke({"query": question})
            
            if "intermediate_steps" in result:
                # Show generated Cypher query
                cypher_query = result["intermediate_steps"][0]["query"]
                print("\n🔍 Generated Cypher Query:")
                print("-" * 70)
                print(cypher_query)
                print("-" * 70)
                
                # Show database results
                db_results = result["intermediate_steps"][1]["context"]
                print("\n📊 Database Results:")
                print("-" * 70)
                if isinstance(db_results, list) and len(db_results) > 0:
                    for i, record in enumerate(db_results[:10], 1):  # Show first 10
                        print(f"{i}. {record}")
                    if len(db_results) > 10:
                        print(f"... and {len(db_results) - 10} more results")
                else:
                    print(db_results)
                print("-" * 70)
            
            # Show final answer
            print("\n💡 ANSWER:")
            print("=" * 70)
            print(result["result"])
            print("=" * 70 + "\n")
            
            return result["result"]
            
        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            print("\nTroubleshooting:")
            print("1. Make sure Ollama is running: ollama serve")
            print("2. Verify model is installed: ollama list")
            print("3. Check Neo4j connection")
            return None
    
    def run_custom_cypher(self, cypher_query):
        """Execute a custom Cypher query directly"""
        try:
            print("\n🔍 Executing Custom Query:")
            print("-" * 70)
            print(cypher_query)
            print("-" * 70)
            
            result = self.graph.query(cypher_query)
            
            print("\n📊 Results:")
            print("-" * 70)
            for i, record in enumerate(result, 1):
                print(f"{i}. {record}")
            print("-" * 70 + "\n")
            
            return result
        except Exception as e:
            print(f"\n❌ Query Error: {e}\n")
            return None
    
    def show_example_questions(self):
        """Display example questions users can ask"""
        examples = [
            "What is this document about?",
            "What machine learning models are mentioned?",
            "List all the symptoms of lung cancer",
            "What is the accuracy of Random Forest?",
            "Which sections contain images?",
            "What diagnostic techniques are used?",
            "Tell me about the methodology section",
            "What are the main findings?",
            "Who are the authors of this paper?",
            "What datasets were used?",
            "What are the different types of lung cancer?",
            "What causes lung cancer?",
            "What is the conclusion of the study?"
        ]
        
        print("\n" + "="*70)
        print("💡 EXAMPLE QUESTIONS YOU CAN ASK")
        print("="*70)
        for i, q in enumerate(examples, 1):
            print(f"{i:2d}. {q}")
        print("="*70 + "\n")


# ============= MAIN EXECUTION =============
if __name__ == "__main__":
    
    # Neo4j Connection Details
    URI = "bolt://localhost:7687"
    USER = "neo4j"
    PASSWORD = "abhasbali123"
    OLLAMA_MODEL = "qwen2.5:1.5b"  # Your local Ollama model
    
    print("\n" + "="*70)
    print("NEO4J QUESTION-ANSWER SYSTEM WITH OLLAMA".center(70))
    print("="*70)
    print(f"📍 Neo4j URI: {URI}")
    print(f"🤖 Ollama Model: {OLLAMA_MODEL}")
    print("="*70 + "\n")
    
    try:
        # Initialize QA System
        qa = Neo4jOllamaQA(URI, USER, PASSWORD, OLLAMA_MODEL)
        
        # Show schema
        qa.refresh_schema()
        
        # Show example questions
        qa.show_example_questions()
        
        # Interactive Q&A Loop
        print("💬 INTERACTIVE MODE")
        print("="*70)
        print("Type your questions below (or 'quit' to exit)")
        print("Commands:")
        print("  • 'examples' - Show example questions")
        print("  • 'schema' - Show database schema")
        print("  • 'quit' or 'exit' - Exit program")
        print("="*70 + "\n")
        
        while True:
            try:
                user_input = input("❓ Your question: ").strip()
                
                if not user_input:
                    continue
                
                # Handle commands
                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\n👋 Goodbye!\n")
                    break
                
                elif user_input.lower() == 'examples':
                    qa.show_example_questions()
                    continue
                
                elif user_input.lower() == 'schema':
                    qa.refresh_schema()
                    continue
                
                # Ask the question
                qa.ask(user_input)
                
            except KeyboardInterrupt:
                print("\n\n👋 Interrupted by user. Goodbye!\n")
                break
            except Exception as e:
                print(f"\n❌ Unexpected error: {e}\n")
                continue
    
    except Exception as e:
        print(f"\n❌ INITIALIZATION ERROR: {e}")
        print("\nTroubleshooting Steps:")
        print("1. Ensure Ollama is running:")
        print("   $ ollama serve")
        print("\n2. Verify model is installed:")
        print("   $ ollama list")
        print("   $ ollama pull qwen2.5:1.5b")
        print("\n3. Check Neo4j is running:")
        print("   • Open Neo4j Desktop")
        print("   • Start your database instance")
        print("\n4. Verify credentials:")
        print(f"   • URI: {URI}")
        print(f"   • Username: {USER}")
        print(f"   • Password: {PASSWORD}")
        print("\n5. Install required packages:")
        print("   $ pip install langchain langchain-community neo4j")
        print()