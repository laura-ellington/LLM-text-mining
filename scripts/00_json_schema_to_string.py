import json
import os
from typing import Dict

# Version number - update as needed
json_version = "1"  

def read_jsonl_schema(file_path: str) -> Dict:
    """Read JSONL schema file and return as dictionary"""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.loads(f.read())

def fix_anyOf(json_string: str) -> str:
    """Fix anyOf structures in JSON string"""
    replacements = [
        ('"anyOf":[{"type":"integer"},{"type":"null"}]', '"type":["integer","null"]'),
        ('"anyOf":[{"type":"number"},{"type":"null"}]', '"type":["number","null"]'),
        ('"anyOf":[{"type":"string"},{"type":"null"}]', '"type":["string","null"]'),
        ('"anyOf":[{"type":"boolean"},{"type":"null"}]', '"type":["boolean","null"]'),
        ('"anyOf":[{"type":"object"},{"type":"null"}]', '"type":["object","null"]'),
        ('"anyOf":[{"type":"array"},{"type":"null"}]', '"type":["array","null"]'),
        ('"anyOf":[{"type":"enum"},{"type":"null"}]', '"type":["enum","null"]')
    ]
    for old, new in replacements:
        json_string = json_string.replace(old, new)
    return json_string

def extract_descriptions(obj, descriptions=None):
    """Extract and replace descriptions with placeholder keys"""
    if descriptions is None:
        descriptions = {}
    
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "description" and isinstance(value, str):
                unique_key = f"__DESC_{len(descriptions)}__"
                descriptions[unique_key] = value
                obj[key] = unique_key
            elif isinstance(value, (dict, list)):
                extract_descriptions(value, descriptions)
    elif isinstance(obj, list):
        for item in obj:
            extract_descriptions(item, descriptions)
    return descriptions

def process_schema():
    # Get repository root (parent of scripts directory)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)
    
    # Read schema
    schema_path = os.path.join(repo_root, 'batches', 'json_schema', f'json_schema_{json_version}.jsonl')
    schema = read_jsonl_schema(schema_path)
    
    # Initial JSON string with indentation
    json_string = json.dumps(schema, indent=2)
    schema_dict = json.loads(json_string)
    
    # Extract descriptions
    descriptions = extract_descriptions(schema_dict)
    
    # Convert to string and remove spaces
    json_string = ''.join(json.dumps(schema_dict).split())
    
    # Fix anyOf structures
    json_string = fix_anyOf(json_string)
    
    # Restore descriptions
    for key, value in descriptions.items():
        json_string = json_string.replace(f'"{key}"', f'"{value}"')
    
    # Save result
    output_dir = os.path.join(repo_root, 'batches', 'json_strings')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    output_path = os.path.join(output_dir, f'json_string_{json_version}.txt')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(json_string)

if __name__ == "__main__":
    process_schema()
