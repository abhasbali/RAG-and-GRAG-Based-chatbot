import os
import json
from neo4j import GraphDatabase
from langchain_community.graphs import Neo4jGraph
from langchain_community.llms import Ollama
from langchain.chains import GraphCypherQAChain
from langchain.prompts import PromptTemplate
from typing import List, Dict, Tuple
import numpy as np

class Neo4jGraphRetriever:
    """Graph-based retrieval using intent and entity traversal"""
    
    def __init__(self, uri, user, password):
        self.uri = uri
        self.user = user
        self.password = password
        self.graph = Neo4jGraph(url=uri, username=user, password=password)
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
    
    def extract_entities_and_intents(self, query: str, llm) -> Dict:
        """Extract entities and intents from user query using LLM"""
        prompt = f"""Extract entities and query intent from the following question.
        
Question: {query}

Instructions:
- If the user asks for "types", "kinds", "list", "examples", classify as INTENT: listing
- If the user asks "why" or "how", classify as INTENT: explanation
- If the user asks to compare, classify as INTENT: comparison
- If the user asks to count, classify as INTENT: counting
- If the user mentions a medical concept like "symptoms", "treatment", "causes", "prevention", classify INTENT as that word
- Otherwise, classify as INTENT: search

Return in this exact format:
ENTITIES: [list key entities separated by comma]
INTENT: [search/comparison/explanation/listing/counting/symptoms/treatment/etc.]

Example:
ENTITIES: lung cancer, symptoms
INTENT: symptoms
"""
        response = llm.invoke(prompt)
        
        # Parse response
        entities = []
        intent = "search"
        
        for line in response.split('\n'):
            if line.startswith('ENTITIES:'):
                entities_text = line.split(':', 1)[1].strip()
                entities = [e.strip() for e in entities_text.strip('[]').split(',') if e.strip()]
            elif line.startswith('INTENT:'):
                intent = line.split(':', 1)[1].strip()
        
        return {"entities": entities, "intent": intent}
    
    def calculate_intent_boost(self, intent: str, section_text: str) -> float:
        """Calculate intent-based boost score for sections"""
        intent_lower = intent.lower()
        text_lower = section_text.lower()
        
        # Intent keyword mapping
        intent_keywords = {
            'symptoms': ['symptom', 'signs', 'present', 'manifest', 'indication'],
            'treatment': ['treatment', 'therapy', 'medication', 'drug', 'cure', 'manage'],
            'causes': ['cause', 'reason', 'etiology', 'risk factor', 'lead to'],
            'prevention': ['prevent', 'avoid', 'reduce risk', 'protection', 'prophylaxis'],
            'diagnosis': ['diagnose', 'test', 'screening', 'detection', 'identify'],
            'explanation': ['because', 'due to', 'reason', 'explain', 'mechanism'],
            'comparison': ['differ', 'compare', 'versus', 'vs', 'contrast'],
            'listing': ['types', 'kinds', 'categories', 'include', 'such as']
        }
        
        # Get keywords for this intent
        keywords = intent_keywords.get(intent_lower, [])
        
        # Count keyword matches
        match_count = sum(1 for keyword in keywords if keyword in text_lower)
        
        # Calculate boost (0.0 to 1.0)
        if match_count > 0:
            return min(match_count * 0.3, 1.0)
        return 0.0
    
    def graph_traversal_query(self, entities: List[str], intent: str = "search", max_hops: int = 3) -> List[Dict]:
        """
        Traverse graph based on entities with multiple hop strategies
        Returns sections with graph-based scores
        """
        results = []
        
        if not entities or len(entities) == 0:
            print("   ⚠️  No entities extracted, using full-text search")
            entities = [""]  # Will trigger content-based search
        
        with self.driver.session() as session:
            # Strategy 1: Direct entity matches in sections (0-hop)
            for entity in entities:
                if not entity:
                    continue
                    
                cypher = """
                MATCH (s:Section)-[r:CONTAINS_ENTITY]->(e:Entity)
                WHERE toLower(e.value) CONTAINS toLower($entity) 
                   OR toLower(e.type) CONTAINS toLower($entity)
                RETURN DISTINCT s.name as section_id, 
                       s.name as title,
                       s.text as content,
                       count(r) as direct_matches,
                       0 as hops
                ORDER BY direct_matches DESC
                LIMIT 10
                """
                try:
                    result = session.run(cypher, entity=entity)
                    for record in result:
                        if record['content']:  # Only add if content exists
                            results.append({
                                'section_id': record['section_id'],
                                'title': record['title'],
                                'content': record['content'],
                                'score': float(record['direct_matches']) * 2.0,  # Higher weight for direct match
                                'hops': record['hops'],
                                'method': 'direct_entity'
                            })
                except Exception as e:
                    print(f"   ⚠️  Entity match query failed: {e}")
            
            # Strategy 2: Content-based search in sections (fallback and supplement)
            for entity in entities:
                if not entity or len(entity) < 2:
                    continue
                    
                cypher = """
                MATCH (s:Section)
                WHERE toLower(s.text) CONTAINS toLower($entity)
                   OR toLower(s.name) CONTAINS toLower($entity)
                RETURN DISTINCT s.name as section_id,
                       s.name as title,
                       s.text as content,
                       1.0 as content_match,
                       0 as hops
                LIMIT 10
                """
                try:
                    result = session.run(cypher, entity=entity)
                    for record in result:
                        if record['content']:
                            results.append({
                                'section_id': record['section_id'],
                                'title': record['title'],
                                'content': record['content'],
                                'score': 1.5,  # Fixed score for content match
                                'hops': record['hops'],
                                'method': 'content_search'
                            })
                except Exception as e:
                    print(f"   ⚠️  Content search query failed: {e}")
            
            # Strategy 3: Entity type-based search (find sections with same entity types)
            for entity in entities:
                if not entity:
                    continue
                    
                cypher = """
                MATCH (s1:Section)-[:CONTAINS_ENTITY]->(e1:Entity)
                WHERE toLower(e1.value) CONTAINS toLower($entity)
                WITH e1.type as entity_type
                LIMIT 5
                MATCH (s2:Section)-[:CONTAINS_ENTITY]->(e2:Entity)
                WHERE e2.type = entity_type
                RETURN DISTINCT s2.name as section_id,
                       s2.name as title,
                       s2.text as content,
                       count(DISTINCT e2) as related_entities,
                       1 as hops
                ORDER BY related_entities DESC
                LIMIT 10
                """
                try:
                    result = session.run(cypher, entity=entity)
                    for record in result:
                        if record['content']:
                            results.append({
                                'section_id': record['section_id'],
                                'title': record['title'],
                                'content': record['content'],
                                'score': float(record['related_entities']) * 0.8,
                                'hops': record['hops'],
                                'method': 'entity_type_match'
                            })
                except Exception as e:
                    print(f"   ⚠️  Entity type query failed: {e}")
        
        # Aggregate scores for same sections
        section_scores = {}
        for result in results:
            sid = result['section_id']
            if sid not in section_scores:
                # Calculate intent boost
                intent_boost = self.calculate_intent_boost(intent, result['content'])
                
                section_scores[sid] = {
                    'section_id': sid,
                    'title': result['title'],
                    'content': result['content'],
                    'graph_score': 0,
                    'intent_score': intent_boost,
                    'methods': [],
                    'min_hops': result['hops']
                }
            section_scores[sid]['graph_score'] += result['score']
            section_scores[sid]['methods'].append(result['method'])
            section_scores[sid]['min_hops'] = min(section_scores[sid]['min_hops'], result['hops'])
        
        print(f"   ✓ Found {len(section_scores)} unique sections from graph")
        return list(section_scores.values())


class HybridQASystem:
    """Hybrid QA system combining graph and vector retrieval with learning to rank"""
    
    def __init__(self, uri, user, password, vector_retriever, ollama_model="qwen2.5:1.5b"):
        self.uri = uri
        self.user = user
        self.password = password
        
        print("🔄 Initializing Hybrid QA System...")
        
        # Initialize Graph Retriever
        self.graph_retriever = Neo4jGraphRetriever(uri, user, password)
        
        # Initialize Vector Retriever
        self.vector_retriever = vector_retriever
        
        # Initialize LLM
        self.llm = Ollama(model=ollama_model, temperature=0)
        
        print("✅ Hybrid QA System initialized!\n")
    
    def normalize_scores(self, scores: List[float]) -> List[float]:
        """Min-Max normalization"""
        if not scores or len(scores) == 0:
            return []
        
        min_score = min(scores)
        max_score = max(scores)
        
        if max_score == min_score:
            return [1.0] * len(scores)
        
        return [(s - min_score) / (max_score - min_score) for s in scores]
    
    def retrieve_and_rank(self, query: str, top_n: int = 5, 
                          graph_weight: float = 0.4, 
                          vector_weight: float = 0.4,
                          intent_weight: float = 0.2) -> List[Dict]:
        """
        Hybrid retrieval: Graph + Vector + Intent with learning to rank
        """
        print(f"\n{'='*70}")
        print(f"🔍 HYBRID RETRIEVAL FOR: {query}")
        print(f"{'='*70}")
        
        # Step 1: Extract entities and intents
        print("\n📋 Step 1: Entity & Intent Extraction")
        entities_intents = self.graph_retriever.extract_entities_and_intents(query, self.llm)
        print(f"   Entities: {entities_intents['entities']}")
        print(f"   Intent: {entities_intents['intent']}")
        
        # Step 2: Graph-based retrieval
        print("\n🕸️  Step 2: Graph Traversal Retrieval")
        graph_results = self.graph_retriever.graph_traversal_query(
            entities_intents['entities'],
            intent=entities_intents['intent'],
            max_hops=3
        )
        print(f"   Retrieved {len(graph_results)} sections from graph")
        
        # Step 3: Vector-based retrieval
        print("\n🔢 Step 3: Vector Similarity Retrieval")
        vector_results = self.vector_retriever.retrieve(query, top_k=20)
        print(f"   Retrieved {len(vector_results)} sections from vector store")
        
        # Step 4: Normalize scores
        print("\n⚖️  Step 4: Score Normalization")
        
        # Normalize graph scores
        graph_scores = [r['graph_score'] for r in graph_results]
        intent_scores = [r['intent_score'] for r in graph_results]
        
        if graph_scores and max(graph_scores) > 0:
            normalized_graph = self.normalize_scores(graph_scores)
            for i, result in enumerate(graph_results):
                result['normalized_graph_score'] = normalized_graph[i]
            print(f"   Graph scores: min={min(graph_scores):.3f}, max={max(graph_scores):.3f}")
        else:
            for result in graph_results:
                result['normalized_graph_score'] = 0.0
            print("   Graph scores: No graph scores > 0")
        
        if intent_scores and max(intent_scores) > 0:
            normalized_intent = self.normalize_scores(intent_scores)
            for i, result in enumerate(graph_results):
                result['normalized_intent_score'] = normalized_intent[i]
            print(f"   Intent scores: min={min(intent_scores):.3f}, max={max(intent_scores):.3f}")
        else:
            for result in graph_results:
                result['normalized_intent_score'] = 0.0
            print("   Intent scores: No intent matches")
        
        # Normalize vector scores
        vector_scores = [r['vector_score'] for r in vector_results]
        if vector_scores and max(vector_scores) > 0:
            normalized_vector = self.normalize_scores(vector_scores)
            for i, result in enumerate(vector_results):
                result['normalized_vector_score'] = normalized_vector[i]
            print(f"   Vector scores: min={min(vector_scores):.3f}, max={max(vector_scores):.3f}")
        else:
            for result in vector_results:
                result['normalized_vector_score'] = 0.0
            print("   Vector scores: No vector scores > 0")
        
        # Ensure all results have normalized scores
        for r in graph_results:
            if 'normalized_graph_score' not in r:
                r['normalized_graph_score'] = 0.0
            if 'normalized_intent_score' not in r:
                r['normalized_intent_score'] = 0.0
        
        for r in vector_results:
            if 'normalized_vector_score' not in r:
                r['normalized_vector_score'] = 0.0

        # Step 5: Merge and calculate unified scores
        print(f"\n🎯 Step 5: Unified Scoring (Graph: {graph_weight}, Vector: {vector_weight}, Intent: {intent_weight})")
        
        unified_results = {}
        
        # Add graph results
        for result in graph_results:
            sid = result['section_id']
            unified_results[sid] = {
                'section_id': sid,
                'title': result['title'],
                'content': result['content'],
                'graph_score': result['normalized_graph_score'],
                'vector_score': 0.0,
                'intent_score': result['normalized_intent_score'],
                'unified_score': 0.0,
                'methods': result.get('methods', [])
            }
        
        # Add/merge vector results
        for result in vector_results:
            sid = result['section_id']
            if sid in unified_results:
                unified_results[sid]['vector_score'] = result['normalized_vector_score']
            else:
                unified_results[sid] = {
                    'section_id': sid,
                    'title': result['title'],
                    'content': result['content'],
                    'graph_score': 0.0,
                    'vector_score': result['normalized_vector_score'],
                    'intent_score': 0.0,
                    'unified_score': 0.0,
                    'methods': ['vector_only']
                }
        
        # Calculate unified scores
        for sid, result in unified_results.items():
            result['unified_score'] = (
                graph_weight * result['graph_score'] + 
                vector_weight * result['vector_score'] +
                intent_weight * result['intent_score']
            )
        
        # Sort by unified score and get top N
        ranked_results = sorted(
            unified_results.values(), 
            key=lambda x: x['unified_score'], 
            reverse=True
        )[:top_n]
        
        # Display ranking
        print(f"\n📊 Top {top_n} Ranked Sections:")
        print(f"{'='*70}")
        for i, result in enumerate(ranked_results, 1):
            print(f"{i}. Section: {result['title'][:50]}...")
            print(f"   Unified: {result['unified_score']:.3f} | "
                  f"Graph: {result['graph_score']:.3f} | "
                  f"Vector: {result['vector_score']:.3f} | "
                  f"Intent: {result['intent_score']:.3f}")
            print(f"   Methods: {', '.join(set(result['methods']))}")
            print()
        
        return ranked_results
    
    def generate_answer(self, query: str, context_sections: List[Dict]) -> str:
        """Generate answer from retrieved sections with validation"""
        
        # Build context from retrieved sections (filter out None values)
        context_parts = []
        for s in context_sections:
            title = s.get('title') or 'Untitled Section'
            content = s.get('content') or ''
            if content and len(content) > 10:  # Only include sections with content
                preview = content[:500] if len(content) > 500 else content
                context_parts.append(f"Section: {title}\nContent: {preview}...")
        
        if not context_parts:
            return "No relevant information found in the database.", "N/A"
        
        context = "\n\n".join(context_parts)
        
        # Generation prompt
        generation_prompt = f"""Based on the following retrieved information, answer the user's question accurately and concisely.

Question: {query}

Retrieved Context:
{context}

Instructions:
- Answer directly and specifically using the provided context
- If the context doesn't contain enough information, say so
- Be factual and avoid speculation
- Keep the answer concise but complete

Answer:"""
        
        print("\n🤖 Generating Answer...")
        answer = self.llm.invoke(generation_prompt)
        
        # Validation prompt
        validation_prompt = f"""You are a fact-checker. Validate if the answer is supported by the context.

Question: {query}

Context: {context[:1000]}...

Proposed Answer: {answer}

Is this answer:
1. Factually supported by the context? (YES/NO)
2. Relevant to the question? (YES/NO)
3. Any hallucinations or unsupported claims? (YES/NO)

Respond in format:
SUPPORTED: YES/NO
RELEVANT: YES/NO
HALLUCINATIONS: YES/NO
VERDICT: PASS/FAIL
"""
        
        print("🔍 Validating Answer...")
        validation = self.llm.invoke(validation_prompt)
        
        return answer, validation
    
    def ask(self, query: str, top_n: int = 5, graph_weight: float = 0.4, 
            vector_weight: float = 0.4, intent_weight: float = 0.2):
        """Main QA pipeline"""
        try:
            # Retrieve and rank
            ranked_sections = self.retrieve_and_rank(
                query, 
                top_n=top_n,
                graph_weight=graph_weight,
                vector_weight=vector_weight,
                intent_weight=intent_weight
            )
            
            if not ranked_sections:
                print("\n⚠️  No relevant sections found.")
                return None
            
            # Generate answer
            print(f"\n{'='*70}")
            print("💡 ANSWER GENERATION")
            print(f"{'='*70}")
            
            answer, validation = self.generate_answer(query, ranked_sections)
            
            print("\n" + "="*70)
            print("📝 FINAL ANSWER:")
            print("="*70)
            print(answer)
            print("="*70)
            
            print("\n" + "="*70)
            print("✅ VALIDATION RESULT:")
            print("="*70)
            print(validation)
            print("="*70 + "\n")
            
            return {
                'answer': answer,
                'validation': validation,
                'retrieved_sections': ranked_sections
            }
            
        except Exception as e:
            print(f"\n❌ ERROR: {e}")
            import traceback
            traceback.print_exc()
            return None


# ============= MAIN EXECUTION =============
if __name__ == "__main__":
    print("\n" + "="*70)
    print("HYBRID GRAPH + VECTOR + INTENT QA SYSTEM".center(70))
    print("="*70 + "\n")
    
    # Import vector retriever (will be created separately)
    try:
        from vector_retriever import VectorRetriever
        
        # Neo4j Configuration
        NEO4J_URI = "bolt://localhost:7687"
        NEO4J_USER = "neo4j"
        NEO4J_PASSWORD = "abhasbali123"
        OLLAMA_MODEL = "qwen2.5:1.5b"
        
        # Initialize Vector Retriever
        print("🔄 Initializing Vector Retriever...")
        vector_retriever = VectorRetriever(
            json_file="lung_cancer_fixed.json",
            persist_directory="./chroma_db"
        )
        
        # Initialize Hybrid QA System
        qa = HybridQASystem(
            NEO4J_URI, 
            NEO4J_USER, 
            NEO4J_PASSWORD,
            vector_retriever,
            OLLAMA_MODEL
        )
        
        # Interactive mode
        print("\n💬 INTERACTIVE MODE")
        print("="*70)
        print("Commands:")
        print("  • Type your question")
        print("  • 'quit' or 'exit' - Exit program")
        print("  • 'weights G V I' - Set weights (e.g., 'weights 0.4 0.4 0.2')")
        print("="*70 + "\n")
        
        graph_weight = 0.4
        vector_weight = 0.4
        intent_weight = 0.2
        
        while True:
            try:
                user_input = input("❓ Your question: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\n👋 Goodbye!\n")
                    break
                
                if user_input.lower().startswith('weights '):
                    try:
                        parts = user_input.split()
                        graph_weight = float(parts[1])
                        vector_weight = float(parts[2])
                        intent_weight = float(parts[3])
                        total = graph_weight + vector_weight + intent_weight
                        if abs(total - 1.0) > 0.01:
                            print(f"⚠️  Weights should sum to 1.0 (currently {total:.2f})")
                        print(f"✅ Weights set - Graph: {graph_weight}, Vector: {vector_weight}, Intent: {intent_weight}\n")
                    except:
                        print("❌ Invalid format. Use: weights 0.4 0.4 0.2\n")
                    continue
                
                # Ask the question
                qa.ask(user_input, top_n=5, 
                      graph_weight=graph_weight, 
                      vector_weight=vector_weight,
                      intent_weight=intent_weight)
                
            except KeyboardInterrupt:
                print("\n\n👋 Interrupted. Goodbye!\n")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}\n")
                continue
    
    except ImportError:
        print("❌ Vector retriever module not found!")
        print("Please create vector_retriever.py first.\n")
    except Exception as e:
        print(f"❌ Initialization error: {e}\n")
        import traceback
        traceback.print_exc()