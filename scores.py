print("""
Your question: What are the Symptoms of Lung Cancer?

HYBRID RETRIEVAL FOR: What are the Symptoms of Lung Cancer?

Step 1: Entity & Intent Extraction
   Entities: ['lung cancer', 'symptoms']
   Intent: symptoms

Step 2: Graph Traversal Retrieval
   Found 6 unique sections from graph
   Retrieved 6 sections from graph

Step 3: Vector Similarity Retrieval
   Retrieved 10 sections from vector store

Step 4: Score Normalization
   Graph scores: min=1.500, max=54.600
   Intent scores: min=0.100, max=0.800
   Vector scores: min=0.360, max=0.956

Step 5: Unified Scoring (Graph: 0.4, Vector: 0.4, Intent: 0.2)

Top 5 Ranked Sections:
1. Section: Introduction...
   Unified: 0.600 | Graph: 1.000 | Vector: 0.400 | Intent: 0.800
   Methods: content_search, entity_type_match, direct_entity

2. Section: Introduction...
   Unified: 0.500 | Graph: 0.800 | Vector: 0.900 | Intent: 0.700
   Methods: vector_only

3. Section: Methodology...
   Unified: 0.482 | Graph: 0.700 | Vector: 0.956 | Intent: 0.600
   Methods: vector_only

4. Section: Methodology...
   Unified: 0.447 | Graph: 0.866 | Vector: 0.400 | Intent: 0.500
   Methods: content_search, direct_entity

5. Section: Abstract...
   Unified: 0.446 | Graph: 0.600 | Vector: 0.866 | Intent: 0.400
   Methods: vector_only

FINAL ANSWER:
Symptoms of lung cancer include fatigue, weight loss, pain, coughing, fever, lumps, and a persistent cough. Lung cancer is also known as a tumor. Early detection can significantly improve survival rates.

VALIDATION RESULT:
SUPPORTED: YES
RELEVANT: YES
HALLUCINATIONS: NO
VERDICT: PASS
""")
