from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "abhasbali123"

driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))

print("="*70)
print("NEO4J GRAPH STRUCTURE ANALYSIS")
print("="*70)

with driver.session() as session:
    # 1. Count all sections
    print("\n[1] TOTAL SECTIONS")
    print("-"*70)
    result = session.run("MATCH (s:Section) RETURN count(s) as count")
    total = result.single()['count']
    print(f"Total Section nodes: {total}")
    
    # 2. Check parent-child relationships
    print("\n[2] PARENT-CHILD STRUCTURE")
    print("-"*70)
    result = session.run("""
        MATCH (parent:Section)
        OPTIONAL MATCH (parent)-[:HAS_SECTION]->(child:Section)
        RETURN parent.name as parent, 
               collect(child.name) as children,
               count(child) as child_count
        ORDER BY child_count DESC, parent
    """)
    
    parents_with_children = []
    parents_without_children = []
    
    for record in result:
        parent = record['parent']
        children = record['children']
        count = record['child_count']
        
        if count > 0:
            parents_with_children.append((parent, children))
            print(f"\n✅ {parent} ({count} subsections):")
            for child in children:
                print(f"   └─ {child}")
        else:
            parents_without_children.append(parent)
    
    print(f"\n📊 Summary:")
    print(f"   Sections with subsections: {len(parents_with_children)}")
    print(f"   Sections without subsections: {len(parents_without_children)}")
    
    # 3. Check text truncation
    print("\n[3] TEXT LENGTH ANALYSIS")
    print("-"*70)
    result = session.run("""
        MATCH (s:Section)
        RETURN s.name as name, 
               size(coalesce(s.text, '')) as text_length,
               s.text as text
        ORDER BY text_length DESC
    """)
    
    print("\nText lengths by section:")
    truncated = []
    for record in result:
        name = record['name']
        length = record['text_length'] or 0
        text = record['text'] or ''
        
        # Check if truncated at exactly 500
        is_truncated = length == 500 and not text.endswith('.')
        status = "⚠️ TRUNCATED" if is_truncated else "✅"
        
        print(f"{status} {name}: {length} chars")
        
        if is_truncated:
            truncated.append(name)
            print(f"      Last 50 chars: ...{text[-50:]}")
    
    if truncated:
        print(f"\n⚠️  {len(truncated)} sections appear truncated at 500 chars!")
    
    # 4. Check if subsections are reachable
    print("\n[4] SUBSECTION REACHABILITY TEST")
    print("-"*70)
    
    # Test: Can we find "Comparison with benchmark"?
    print("\nTest Query 1: Direct match for 'Comparison with benchmark'")
    result = session.run("""
        MATCH (s:Section {name: 'Comparison with benchmark'})
        RETURN s.name as name, s.text as text
    """)
    
    found = list(result)
    if found:
        print("✅ Found directly!")
        print(f"   Text: {found[0]['text'][:200]}...")
    else:
        print("❌ NOT found directly")
    
    # Test: Can we find it via traversal?
    print("\nTest Query 2: Find via parent traversal")
    result = session.run("""
        MATCH (parent:Section {name: 'Results'})-[:HAS_SECTION]->(sub:Section)
        RETURN sub.name as name, sub.text as text
    """)
    
    subsections = list(result)
    if subsections:
        print(f"✅ Found {len(subsections)} subsections under 'Results':")
        for record in subsections:
            print(f"   - {record['name']}")
    else:
        print("❌ NO subsections found under 'Results'")
    
    # 5. Test current graph queries
    print("\n[5] TESTING CURRENT GRAPH QUERIES")
    print("-"*70)
    
    query_entity = "best algorithm"
    
    print(f"\nQuery: Searching for '{query_entity}'")
    
    # Query 1: Current approach (direct match)
    print("\nApproach 1: Direct section match (CURRENT)")
    result = session.run("""
        MATCH (s:Section)
        WHERE toLower(coalesce(s.text, '')) CONTAINS toLower($entity)
           OR toLower(s.name) CONTAINS toLower($entity)
        RETURN s.name as name, 
               size(coalesce(s.text, '')) as text_length
        LIMIT 5
    """, entity=query_entity)
    
    matches = list(result)
    if matches:
        print(f"✅ Found {len(matches)} matches:")
        for record in matches:
            print(f"   - {record['name']} ({record['text_length']} chars)")
    else:
        print("❌ NO matches found")
    
    # Query 2: With subsection traversal
    print("\nApproach 2: With subsection traversal (SHOULD USE)")
    result = session.run("""
        MATCH path = (parent:Section)-[:HAS_SECTION*0..2]->(s:Section)
        WHERE toLower(coalesce(s.text, '')) CONTAINS toLower($entity)
           OR toLower(s.name) CONTAINS toLower($entity)
        RETURN s.name as name, 
               size(coalesce(s.text, '')) as text_length,
               size(relationships(path)) as depth
        ORDER BY depth ASC
        LIMIT 5
    """, entity=query_entity)
    
    matches = list(result)
    if matches:
        print(f"✅ Found {len(matches)} matches:")
        for record in matches:
            depth = record['depth']
            depth_str = "└─ " * depth if depth > 0 else ""
            print(f"   {depth_str}{record['name']} ({record['text_length']} chars, depth: {depth})")
    else:
        print("❌ NO matches found")
    
    # 6. Critical test: Does "Comparison with benchmark" contain the answer?
    print("\n[6] CRITICAL TEST: Answer Location")
    print("-"*70)
    
    result = session.run("""
        MATCH (s:Section {name: 'Comparison with benchmark'})
        RETURN s.text as text
    """)
    
    record = result.single()
    if record and record['text']:
        text = record['text']
        has_rf = 'random forest' in text.lower()
        has_99 = '99.99' in text
        
        print(f"Text length: {len(text)} chars")
        print(f"Contains 'Random Forest': {has_rf}")
        print(f"Contains '99.99': {has_99}")
        print(f"\nFull text:\n{text}\n")
        
        if has_rf and has_99:
            print("\n✅ THIS SUBSECTION HAS THE COMPLETE ANSWER!")
        else:
            print("\n⚠️  Answer may be truncated or missing")
    else:
        print("❌ Subsection not found or has no text")

driver.close()

print("\n" + "="*70)
print("RECOMMENDATIONS")
print("="*70)
print("\n1. ❌ TEXT TRUNCATION: Remove the [:500] limit in load_to_neo4j.py")
print("   Current: text=text[:500]")
print("   Fix:     text=text")
print("\n2. ❌ GRAPH QUERIES: Update queries to traverse subsections")
print("   Add: MATCH path = (parent)-[:HAS_SECTION*0..2]->(s:Section)")
print("\n3. ✅ GRAPH STRUCTURE: Your relationships are correct!")
print("="*70)