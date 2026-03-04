import json

def fix_json(input_file, output_file):
    try:
        # Read the input file
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Parse and reformat JSON
        data = json.loads(content)
        
        # Write the formatted JSON
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            
        print(f"Successfully fixed JSON and saved to {output_file}")
        
    except json.JSONDecodeError as e:
        print(f"JSON Error: {str(e)}")
        # Find the problematic area
        lines = content.split('\n')
        error_line = lines[e.lineno - 1]
        print(f"Error on line {e.lineno}:")
        print(error_line)
        print(" " * (e.colno - 1) + "^")

if __name__ == "__main__":
    fix_json("lung_cancer.json", "lung_cancer_fixed.json")