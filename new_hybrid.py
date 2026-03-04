import os
import json
from neo4j import GraphDatabase
from langchain_community.llms import Ollama
from typing import List, Dict, Tuple
import numpy as np

class Neo4jGraphRetriever:
    """Graph-based retrieval using intent and entity traversal"""
    
    def __init__(self, uri, user, password):
        self.uri = uri
        self.user = user
        self.password = password
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        
        # Verify connection and schema
        with self.driver.session() as session:
            try:
                result = session.run("MATCH (n:Section) RETURN count(n) as count")
                count = result.single()["count"]
                print(f"[+] Connected to Neo4j - Found {count} sections")
                
                # DEBUG: Print sample section names
                sample = session.run("MATCH (s:Section) RETURN s.name as name LIMIT 5")
                print("[DEBUG] Sample section names from Neo4j:")
                for record in sample:
                    print(f"  - '{record['name']}'")
                    
            except Exception as e:
                print(f"[!] Neo4j connection error: {e}")
                raise

    def extract_entities_and_intents(self, query: str, llm) -> Dict:
        """Extract entities and intents from user query using LLM with improved prompt"""
        prompt = f"""You are an expert at analyzing medical questions. Extract the main intent and entities from the question.

Question: "{query}"

Instructions:
1. INTENT: Identify what the user wants to know. Choose the most specific intent:
   - "symptoms" - if asking about signs, symptoms, or manifestations
   - "treatment" - if asking about treatments, therapies, or medications
   - "causes" - if asking about causes, risk factors, or etiology
   - "diagnosis" - if asking about diagnostic methods, tests, or procedures (CT scans, X-rays, biopsies)
   - "prevention" - if asking about prevention or risk reduction
   - "prognosis" - if asking about outcomes, survival, or progression
   - "types" - if asking about types, subtypes, or classifications
   - "definition" - if asking what something is or for explanations
   - "comparison" - if comparing multiple things
   - "models" - if asking about machine learning models, algorithms, or AI techniques
   - "methods" - if asking about research methods, approaches, or methodologies
   - "results" - if asking about accuracy, performance, findings, or outcomes
   - "statistics" - if asking about data, numbers, or statistical information
   - "general_info" - for general information requests

2. ENTITIES: Extract the main medical entities (diseases, conditions, body parts, drugs, etc.)
   - Focus on the PRIMARY entities (e.g., "lung cancer", not just "cancer")
   - Include specific medical terms mentioned
   - Keep entities concise and specific

Examples:
Question: "What are the symptoms of lung cancer?"
INTENT: symptoms
ENTITIES: lung cancer

Question: "How is stage 3 lung cancer treated?"
INTENT: treatment
ENTITIES: lung cancer, stage 3

Question: "What causes non-small cell lung cancer?"
INTENT: causes
ENTITIES: non-small cell lung cancer

Question: "What is the difference between NSCLC and SCLC?"
INTENT: comparison
ENTITIES: NSCLC, SCLC

Question: "What machine learning algorithms were used?"
INTENT: models
ENTITIES: machine learning

Question: "What is the accuracy of the Random Forest model?"
INTENT: results
ENTITIES: Random Forest

Now analyze the given question and respond in EXACTLY this format:
INTENT: <single intent word>
ENTITIES: <comma-separated entities>

Response:"""
        
        response = llm.invoke(prompt)
        
        # Parse response with improved parsing logic
        entities = []
        intent = "general_info"
        
        lines = response.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('INTENT:'):
                intent = line.split(':', 1)[1].strip().lower()
                intent = intent.split()[0] if intent else "general_info"
            elif line.startswith('ENTITIES:'):
                entity_text = line.split(':', 1)[1].strip()
                entities = [e.strip() for e in entity_text.split(',') if e.strip()]
        
        if not entities:
            entities = [query.lower()]
        
        return {"entities": entities, "intent": intent}
    
    def normalize_section_id(self, section_id: str) -> str:
        """Normalize section IDs to ensure consistent matching"""
        if not section_id:
            return ""
        return section_id.strip()
    
    def graph_traversal_query(self, entities: List[str], intent: str = None, max_hops: int = 3) -> List[Dict]:
        """
        Traverse graph based on entities and intent with multiple hop strategies
        Returns sections with graph-based scores
        """
        results = []
        
        with self.driver.session() as session:
            # Strategy 1: Direct entity matches in sections (0-hop)
            for entity in entities:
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
                result = session.run(cypher, entity=entity)
                for record in result:
                    section_id = self.normalize_section_id(record['section_id'])
                    results.append({
                        'section_id': section_id,
                        'title': record['title'],
                        'content': record['content'],
                        'score': record['direct_matches'] * 1.0,
                        'hops': record['hops'],
                        'method': 'direct_entity'
                    })
            
            # Strategy 1b: Intent-based entity matching (NEW!)
            # Match sections that have entities of the type matching the intent
            if intent and intent != "general_info":
                # Map intents to entity types
                intent_to_entity_type = {
                    'symptoms': 'Symptoms',
                    'treatment': 'Treatment',
                    'causes': 'Causes',
                    'diagnosis': 'Diagnostic Techniques',
                    'types': 'Type of Cancer',
                    'models': 'Proposed Models',  # NEW
                    'methods': 'ML Tools',  # NEW
                    'results': 'Evaluation Criteria',  # NEW
                    'statistics': 'Statistics'  # NEW
                }
                
                entity_type = intent_to_entity_type.get(intent)
                if entity_type:
                    cypher = """
                    MATCH (s:Section)-[r:CONTAINS_ENTITY]->(e:Entity)
                    WHERE e.type = $entity_type
                    RETURN DISTINCT s.name as section_id, 
                           s.name as title,
                           s.text as content,
                           count(r) as intent_matches,
                           0 as hops
                    ORDER BY intent_matches DESC
                    LIMIT 10
                    """
                    result = session.run(cypher, entity_type=entity_type)
                    for record in result:
                        section_id = self.normalize_section_id(record['section_id'])
                        results.append({
                            'section_id': section_id,
                            'title': record['title'],
                            'content': record['content'],
                            'score': record['intent_matches'] * 1.5,  # Higher weight for intent match
                            'hops': record['hops'],
                            'method': 'intent_entity_match'
                        })
            
            # Strategy 2: Content-based search in sections
            for entity in entities:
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
                result = session.run(cypher, entity=entity)
                for record in result:
                    section_id = self.normalize_section_id(record['section_id'])
                    results.append({
                        'section_id': section_id,
                        'title': record['title'],
                        'content': record['content'],
                        'score': record['content_match'] * 0.8,
                        'hops': record['hops'],
                        'method': 'content_search'
                    })
            
            # Strategy 3: Entity type-based search
            for entity in entities:
                cypher = """
                MATCH (s1:Section)-[:CONTAINS_ENTITY]->(e1:Entity)
                WHERE toLower(e1.value) CONTAINS toLower($entity)
                WITH e1.type as entity_type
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
                result = session.run(cypher, entity=entity)
                for record in result:
                    section_id = self.normalize_section_id(record['section_id'])
                    results.append({
                        'section_id': section_id,
                        'title': record['title'],
                        'content': record['content'],
                        'score': record['related_entities'] * 0.6,
                        'hops': record['hops'],
                        'method': 'entity_type_match'
                    })
        
        # Aggregate scores for same sections
        section_scores = {}
        for result in results:
            sid = result['section_id']
            if sid not in section_scores:
                section_scores[sid] = {
                    'section_id': sid,
                    'title': result['title'],
                    'content': result['content'],
                    'graph_score': 0,
                    'methods': [],
                    'min_hops': result['hops']
                }
            section_scores[sid]['graph_score'] += result['score']
            section_scores[sid]['methods'].append(result['method'])
            section_scores[sid]['min_hops'] = min(section_scores[sid]['min_hops'], result['hops'])
        
        return list(section_scores.values())


class HybridQASystem:
    """Hybrid QA system combining graph and vector retrieval with learning to rank"""
    
    def __init__(self, uri, user, password, vector_retriever, ollama_model="qwen2.5:1.5b"):
        self.uri = uri
        self.user = user
        self.password = password
        
        print("[*] Initializing Hybrid QA System...")
        
        self.graph_retriever = Neo4jGraphRetriever(uri, user, password)
        self.vector_retriever = vector_retriever
        self.llm = Ollama(model=ollama_model, temperature=0)
        
        print("[+] Hybrid QA System initialized!\n")
    
    def normalize_scores(self, scores: List[float]) -> List[float]:
        """Min-Max normalization"""
        if not scores or len(scores) == 0:
            return []
        
        min_score = min(scores)
        max_score = max(scores)
        
        if max_score == min_score:
            return [1.0] * len(scores)
        
        return [(s - min_score) / (max_score - min_score) for s in scores]
    
    def normalize_section_id(self, section_id: str) -> str:
        """Normalize section IDs for consistent matching"""
        if not section_id:
            return ""
        # Handle both formats: "Introduction" and "introduction"
        return section_id.strip()
    
    def section_ids_match(self, id1: str, id2: str) -> bool:
        """Check if two section IDs match (case-insensitive, flexible)"""
        if not id1 or not id2:
            return False
        
        # Normalize both IDs
        norm1 = id1.strip().lower().replace('_', ' ').replace('-', ' ')
        norm2 = id2.strip().lower().replace('_', ' ').replace('-', ' ')
        
        return norm1 == norm2
    
    def retrieve_and_rank(self, query: str, top_n: int = 5, 
                          graph_weight: float = 0.5, 
                          vector_weight: float = 0.5) -> List[Dict]:
        """
        Hybrid retrieval: Graph + Vector with learning to rank
        """
        print(f"\n{'='*70}")
        print(f"[*] HYBRID RETRIEVAL FOR: {query}")
        print(f"{'='*70}")
        
        # Step 1: Extract entities and intents
        print("\n[*] Step 1: Entity & Intent Extraction")
        entities_intents = self.graph_retriever.extract_entities_and_intents(query, self.llm)
        print(f"   Intent: {entities_intents['intent']}")
        print(f"   Entities: {entities_intents['entities']}")
        
        # Step 2: Graph-based retrieval
        print("\n[*] Step 2: Graph Traversal Retrieval")
        graph_results = self.graph_retriever.graph_traversal_query(
            entities_intents['entities'],
            intent=entities_intents['intent'],  # Pass intent to graph retrieval
            max_hops=10
        )
        print(f"   Retrieved {len(graph_results)} sections from graph")
        
        # DEBUG: Print graph section IDs
        if graph_results:
            print("[DEBUG] Graph section IDs:")
            for gr in graph_results[:3]:
                print(f"  - '{gr['section_id']}' (score: {gr['graph_score']:.2f})")
        
        # Step 3: Vector-based retrieval
        print("\n[*] Step 3: Vector Similarity Retrieval")
        vector_results = self.vector_retriever.retrieve(query, top_k=20)
        print(f"   Retrieved {len(vector_results)} sections from vector store")
        
        # DEBUG: Print vector section IDs
        if vector_results:
            print("[DEBUG] Vector section IDs:")
            for vr in vector_results[:3]:
                print(f"  - '{vr['section_id']}' (score: {vr['vector_score']:.2f})")
        
        # Step 4: Normalize scores
        print("\n[*] Step 4: Score Normalization")
        
        # Normalize graph scores
        if graph_results:
            graph_scores = [r['graph_score'] for r in graph_results]
            normalized_graph = self.normalize_scores(graph_scores)
            for i, result in enumerate(graph_results):
                result['normalized_graph_score'] = normalized_graph[i]
            print(f"   Graph scores: min={min(graph_scores):.3f}, max={max(graph_scores):.3f}")
        
        # Normalize vector scores
        if vector_results:
            vector_scores = [r['vector_score'] for r in vector_results]
            normalized_vector = self.normalize_scores(vector_scores)
            for i, result in enumerate(vector_results):
                result['normalized_vector_score'] = normalized_vector[i]
            print(f"   Vector scores: min={min(vector_scores):.3f}, max={max(vector_scores):.3f}")
        
        # Step 5: Merge and calculate unified scores
        print("\n[*] Step 5: Unified Scoring (Learning to Rank)")
        
        unified_results = {}
        
        # Add graph results
        for result in graph_results:
            sid = self.normalize_section_id(result['section_id'])
            unified_results[sid] = {
                'section_id': sid,
                'title': result['title'],
                'content': result['content'],
                'graph_score': result['normalized_graph_score'],
                'vector_score': 0.0,
                'unified_score': 0.0,
                'methods': result.get('methods', [])
            }
        
        # Add/merge vector results with flexible matching
        matches_found = 0
        for result in vector_results:
            v_sid = self.normalize_section_id(result['section_id'])
            
            # Try to find matching graph result
            matched = False
            for g_sid in unified_results.keys():
                if self.section_ids_match(v_sid, g_sid):
                    # MATCH FOUND!
                    unified_results[g_sid]['vector_score'] = result['normalized_vector_score']
                    unified_results[g_sid]['methods'].append('vector_match')
                    matches_found += 1
                    matched = True
                    break
            
            if not matched:
                # New section from vector only
                unified_results[v_sid] = {
                    'section_id': v_sid,
                    'title': result['title'],
                    'content': result['content'],
                    'graph_score': 0.0,
                    'vector_score': result['normalized_vector_score'],
                    'unified_score': 0.0,
                    'methods': ['vector_only']
                }
        
        print(f"[DEBUG] Found {matches_found} matching sections between graph and vector")
        
        # Calculate unified scores
        for sid, result in unified_results.items():
            result['unified_score'] = (
                graph_weight * result['graph_score'] + 
                vector_weight * result['vector_score']
            )
        
        # Sort by unified score and get top N
        ranked_results = sorted(
            unified_results.values(), 
            key=lambda x: x['unified_score'], 
            reverse=True
        )[:top_n]
        
        # Display ranking
        print(f"\n[*] Top {top_n} Ranked Sections:")
        print(f"{'='*70}")
        for i, result in enumerate(ranked_results, 1):
            print(f"{i}. Section: {result['title']}")
            print(f"   Unified Score: {result['unified_score']:.3f} "
                  f"(Graph: {result['graph_score']:.3f}, Vector: {result['vector_score']:.3f})")
            print(f"   Methods: {', '.join(result['methods'])}")
            print()
        
        return ranked_results
    
    def generate_answer(self, query: str, context_sections: List[Dict]) -> Tuple[str, str]:
        """Generate answer from retrieved sections with validation"""
        
        # Build context from retrieved sections
        context_parts = []
        for s in context_sections:
            title = s.get('title') or 'Untitled Section'
            content = s.get('content') or ''
            if content and len(content) > 10:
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
        
        print("\n[*] Generating Answer...")
        answer = self.llm.invoke(generation_prompt)
        
        print("[*] Validating Answer...")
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
        
        validation = self.llm.invoke(validation_prompt)
        
        return answer, validation
    
    def ask(self, query: str, top_n: int = 5, graph_weight: float = 0.5):
        """Main QA pipeline"""
        try:
            # Retrieve and rank
            ranked_sections = self.retrieve_and_rank(
                query, 
                top_n=top_n,
                graph_weight=graph_weight,
                vector_weight=1.0 - graph_weight
            )
            
            if not ranked_sections:
                print("\n⚠  No relevant sections found.")
                return None
            
            # Generate answer
            print(f"\n{'='*70}")
            print("[*] ANSWER GENERATION")
            print(f"{'='*70}")
            
            answer, validation = self.generate_answer(query, ranked_sections)
            
            print("\n" + "="*70)
            print("[*] FINAL ANSWER:")
            print("="*70)
            print(answer)
            print("="*70)
            
            print("\n" + "="*70)
            print("[*] VALIDATION RESULT:")
            print("="*70)
            print(validation)
            print("="*70 + "\n")
            
            return {
                'answer': answer,
                'validation': validation,
                'retrieved_sections': ranked_sections
            }
            
        except Exception as e:
            print(f"\n[!] ERROR: {e}")
            import traceback
            traceback.print_exc()
            return None


# ============= MAIN EXECUTION =============
if __name__ == "__main__":
    print("\n" + "="*70)
    print("HYBRID GRAPH + VECTOR QA SYSTEM".center(70))
    print("="*70 + "\n")
    
    try:
        # Import your existing vector retriever
        from vector_retriever import VectorRetriever
        
        # Neo4j Configuration
        NEO4J_URI = "bolt://localhost:7687"
        NEO4J_USER = "neo4j"
        NEO4J_PASSWORD = "abhasbali123"
        OLLAMA_MODEL = "qwen2.5:1.5b"
        
        # Initialize Vector Retriever with BGE
        print("[*] Initializing Vector Retriever with BGE...")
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
        print("\n[*] INTERACTIVE MODE")
        print("="*70)
        print("Commands:")
        print("  • Type your question")
        print("  • 'quit' or 'exit' - Exit program")
        print("  • 'weight X' - Set graph weight (e.g., 'weight 0.7')")
        print("="*70 + "\n")
        
        graph_weight = 0.5
        
        while True:
            try:
                user_input = input("[?] Your question: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['quit', 'exit', 'q']:
                    print("\n[*] Goodbye!\n")
                    break
                
                if user_input.lower().startswith('weight '):
                    try:
                        graph_weight = float(user_input.split()[1])
                        print(f"[+] Graph weight set to {graph_weight}, Vector weight: {1-graph_weight}\n")
                    except:
                        print("[!] Invalid weight format. Use: weight 0.7\n")
                    continue
                
                # Ask the question
                qa.ask(user_input, top_n=5, graph_weight=graph_weight)
                
            except KeyboardInterrupt:
                print("\n\n[*] Interrupted. Goodbye!\n")
                break
            except Exception as e:
                print(f"\n[!] Error: {e}\n")
                continue
    
    except ImportError:
        print("[!] Vector retriever module not found!")
        print("Please make sure vector_retriever.py is in the current directory.\n")
    except Exception as e:
        print(f"[!] Initialization error: {e}\n")
        import traceback
        traceback.print_exc()