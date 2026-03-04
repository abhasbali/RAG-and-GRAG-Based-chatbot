import json

def fix_json_file(input_file, output_file):
    try:
        # Read the file content
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Parse JSON to validate it
        data = json.loads(content)
        
        # Write back formatted JSON
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            
        print(f"JSON successfully validated and saved to {output_file}")
        
    except json.JSONDecodeError as e:
        print(f"JSON Error: {str(e)}")
        print(f"Error occurred near position {e.pos}")
        # Print the problematic section
        start = max(0, e.pos - 50)
        end = min(len(content), e.pos + 50)
        print(f"Context: ...{content[start:end]}...")

if __name__ == "__main__":
    input_file = "lung_cancer.json"
    output_file = "lung_cancer_fixed.json"
    fix_json_file(input_file, output_file)