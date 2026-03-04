"""
JSON Structure Inspector
Helps diagnose JSON structure issues
"""

import json
import sys

def inspect_json(json_file):
    """Inspect and print JSON structure"""
    print("\n" + "="*70)
    print("JSON STRUCTURE INSPECTOR".center(70))
    print("="*70 + "\n")
    
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"✅ Successfully loaded: {json_file}\n")
        
        # Top level structure
        print("📊 TOP-LEVEL STRUCTURE:")
        print("-" * 70)
        if isinstance(data, dict):
            print(f"Type: Dictionary with {len(data)} keys")
            print(f"Keys: {list(data.keys())}")
        elif isinstance(data, list):
            print(f"Type: List with {len(data)} items")
        else:
            print(f"Type: {type(data)}")
        print()
        
        # Detect sections
        print("🔍 LOOKING FOR SECTIONS:")
        print("-" * 70)
        
        sections_found = False
        sections_data = None
        sections_key = None
        
        if isinstance(data, dict):
            # Check for various section keys (case-insensitive)
            for key in data.keys():
                if 'section' in key.lower():
                    sections_key = key
                    sections_data = data[key]
                    sections_found = True
                    print(f"✅ Found key: '{key}'")
                    
                    if isinstance(sections_data, dict):
                        print(f"   Type: Dictionary with {len(sections_data)} sections")
                        print(f"   Section names: {list(sections_data.keys())[:5]}...")
                    elif isinstance(sections_data, list):
                        print(f"   Type: List with {len(sections_data)} items")
                    print()
                    break
        
        if not sections_found:
            print("⚠️  No 'sections' key found. Available keys:")
            if isinstance(data, dict):
                for key in data.keys():
                    print(f"   - {key}")
            return False
        
        # Analyze section structure
        if sections_data:
            print("📋 SECTION STRUCTURE ANALYSIS:")
            print("-" * 70)
            
            if isinstance(sections_data, dict):
                # Analyze first section
                first_section_name = list(sections_data.keys())[0]
                first_section = sections_data[first_section_name]
                
                print(f"Example section: '{first_section_name}'")
                print(f"Type: {type(first_section)}")
                
                if isinstance(first_section, dict):
                    print(f"Keys in section: {list(first_section.keys())}")
                    
                    # Check for text content
                    text_keys = ['text', 'Text', 'content', 'Content']
                    for tk in text_keys:
                        if tk in first_section:
                            content = first_section[tk]
                            preview = content[:100] if isinstance(content, str) else str(content)[:100]
                            print(f"\n✅ Content found in key '{tk}':")
                            print(f"   Preview: {preview}...")
                            print(f"   Length: {len(content) if isinstance(content, str) else 'N/A'} chars")
                
                print(f"\n📊 Total sections to process: {len(sections_data)}")
                
            elif isinstance(sections_data, list):
                if len(sections_data) > 0:
                    first_item = sections_data[0]
                    print(f"First item type: {type(first_item)}")
                    if isinstance(first_item, dict):
                        print(f"Keys in item: {list(first_item.keys())}")
                
                print(f"\n📊 Total sections to process: {len(sections_data)}")
        
        print("\n" + "="*70)
        print("✅ INSPECTION COMPLETE")
        print("="*70 + "\n")
        
        return True
        
    except FileNotFoundError:
        print(f"❌ File not found: {json_file}")
        return False
    except json.JSONDecodeError as e:
        print(f"❌ Invalid JSON: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    json_file = "lung_cancer_fixed.json"
    
    if len(sys.argv) > 1:
        json_file = sys.argv[1]
    
    print(f"\nInspecting: {json_file}\n")
    inspect_json(json_file)