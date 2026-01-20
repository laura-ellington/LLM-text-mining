import json
import re
import math
import tiktoken
import os

# Update these to your requirements

model = "gpt-4o-2024-08-06" # Which OpenAI model to use
MAX_BATCH_TOKENS = 1800000  # Set maximum tokens per batch - check OpenAI limits for your account
json_version = "1" # JSON version to use
prompt_version = "2" # Prompt version to use

# You can also update these, but recommend leave as is
max_completion_tokens = "16384" # Recommend 16384. An upper bound for the number of tokens that can be generated in a singular response by the LLM. 
temperature = "0" # Recommend 0. What sampling temperature to use, between 0 and 2. Higher values will make the output more random.
default_prompt = """You are an AI assistant that extracts data from documents. Extract data from the following document and return it in JSON format according to the JSON schema provided. If a value is not stated in the document, provide null."""

def format_doi_filename(doi: str) -> str:
    """Convert DOI to valid filename"""
    # Replace invalid filename characters with underscore
    clean_doi = re.sub(r'[/\\:*?"<>|]', '-', doi)
    return f'{clean_doi}.json'


def clean_text(text):
    """Escape special characters from text: \, /, \""""
    text = text.replace('\\', '\\\\')
    text = text.replace('/', '\\/')
    text = text.replace('"', '\\"')
    
    return text.strip()

def flatten_section_content(content):
    """Recursively flatten section content that may be nested"""
    if isinstance(content, str):
        return clean_text(content)
    elif isinstance(content, dict):
        # If it's a dictionary with content, process its content
        if 'content' in content:
            return ' '.join(filter(None, (flatten_section_content(item) for item in content['content'])))
        return ''
    elif isinstance(content, list):
        # Process each item in the list
        return ' '.join(filter(None, (flatten_section_content(item) for item in content)))
    return ''

def get_sections(filename):
    """Read and process sections from JSON file"""
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Initialize paper string with metadata
    paper_string = f"""Title: {data.get('Title', '')} """
    paper_string += f"""Journal: {data.get('Journal', '')} """
    paper_string += f"""DOI: {data.get('DOI', '')} """
    paper_string += f"""Keywords: {', '.join(data.get('Keywords', []))} """
    
    # Add sections content
    sections = data.get('Sections', [])
    if not sections:
        return paper_string

    # Handle both simple string list and complex nested structure
    if isinstance(sections[0], str):
        # Simple string list format
        paper_string += "CONTENT: " + " ".join(sections) + " "
    else:
        # Complex nested structure format
        for section in sections:
            section_name = section.get('name', '').upper()
            section_content = flatten_section_content(section.get('content', []))
            if section_content:  # Only add non-empty sections
                paper_string += f"{section_name}: {section_content} "

    return paper_string

def read_json_string(json_version: str, repo_root: str) -> str:
    """Read JSON string from file"""
    filepath = os.path.join(repo_root, 'batches', 'json_strings', f'json_string_{json_version}.txt')
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()

def read_prompt(prompt_version: str, repo_root: str) -> str:
    """Read prompt from file, skipping the first line that contains 'Prompt X: [description]. Fallback to default prompt.'"""
    
    try:
        filepath = os.path.join(repo_root, 'batches', 'prompts', f'prompt_{prompt_version}.txt')
        with open(filepath, 'r', encoding='utf-8') as f:
            # Skip first line and read the rest
            next(f)  # skip first line
            return f.read().strip()
    except (FileNotFoundError, OSError, ValueError) as e:
        print(f"Warning: Could not read prompt file for version {prompt_version}. Using default prompt. Error: {e}")
        return default_prompt

def escape_quotes(s: str) -> str:
    """Escape quotes in string for JSON compatibility"""
    # First replace single backslash with double backslash
    s = s.replace('\\', '\\\\')
    # Then escape quotes
    s = s.replace('"', '\\"')
    # Remove clusters of newlines between words
    s = re.sub(r'\s*\n\s*\n', '', s)
    # Remove all remaining newlines with spaces
    s = s.replace('\n', ' ')
    return s

def create_batch_request(prompt_version: str, prompt_string: str, paper_string: str, json_string: str) -> str:
    """Create a single batch request string"""
    # Ensure strings are handled with utf-8 encoding
    prompt_string = prompt_string.encode('utf-8').decode('utf-8')
    paper_string = paper_string.encode('utf-8').decode('utf-8')
    # Escape quotes in prompt string
    prompt_string = escape_quotes(prompt_string)
    paper_string = escape_quotes(paper_string)
    # Create API request structure
    intro = """{"custom_id": "request-""" + prompt_version + """\", "method": "POST", "url": "/v1/chat/completions", "body": {"model": \"""" + model + """\", "messages": ["""
    intro_prompt_linker = """{"role": "system", "content":"""
    prompt_paper_linker = """},{"role":"user", "content": \""""
    paper_json_linker = """ "}], "max_completion_tokens": """ + max_completion_tokens + """, "temperature": """ + temperature + """, "n": 1, "response_format": {"type":"json_schema","json_schema":"""
    outro = """}}}"""
    # Create batch request string
    return intro + intro_prompt_linker + f'"{prompt_string}"' + prompt_paper_linker + paper_string + paper_json_linker + json_string + outro

def count_tokens(text: str) -> int:
    """Count tokens using tiktoken GPT-4 tokenizer"""
    try:
        enc = tiktoken.encoding_for_model("gpt-4o-mini")
        return len(enc.encode(text))
    except:
        # Fallback to base encoding if model-specific not available
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))

def create_batch_input(json_version: str, repo_root: str):
    """Create batch input files from JSON string and paper files and prompts"""
    # Read the JSON string once
    json_string = read_json_string(json_version, repo_root)
    # Read the prompt
    prompt_string = read_prompt(str(prompt_version), repo_root)
    # Initialize tracking variables
    current_batch = 1
    current_tokens = 0
    # Ensure output directory exists
    inputs_dir = os.path.join(repo_root, 'batches', 'inputs')
    os.makedirs(inputs_dir, exist_ok=True)
    # Create first batch file
    batch_filename = os.path.join(inputs_dir, f'input_{model}_prompt{prompt_version}_json{json_version}_batch{current_batch}.jsonl')
    current_file = open(batch_filename, 'w', encoding='utf-8')
    print(f"Creating batch file: {batch_filename}")
    try:
        for paper in papers:
            print(f"\nProcessing paper: {paper}")
            # Extract DOI from filename by removing .json extension
            doi = paper[:-5]
            # Get paper content
            paper_string = get_sections(os.path.join(repo_root, 'papers', 'json', paper))
            # Create batch request
            batch_request = create_batch_request(str(doi), prompt_string, paper_string, json_string)
            # Count tokens accurately using tiktoken
            request_tokens = count_tokens(batch_request)
            # Check if adding this request would exceed token limit
            if current_tokens + request_tokens > MAX_BATCH_TOKENS:
                # Close current file and start new one
                current_file.close()
                current_batch += 1
                batch_filename = os.path.join(inputs_dir, f'input_{model}_prompt{prompt_version}_json{json_version}_batch{current_batch}.jsonl')
                current_file = open(batch_filename, 'w', encoding='utf-8')
                current_tokens = 0
                print(f"Creating new batch file: {batch_filename}")
            # Write request and update token count
            current_file.write(batch_request + '\n')
            current_tokens += request_tokens
            print(f"Added paper {doi} to batch {current_batch}, current tokens: {current_tokens}")
    except Exception as e:
        print(f"Error processing {paper}: {str(e)}")
    finally:
        # Ensure file is closed
        current_file.close()
        print(f"Batch file {batch_filename} created successfully.")

def get_papers_from_directory(repo_root: str) -> list:
    """Get list of paper JSON files from papers directory"""
    papers_dir = os.path.join(repo_root, 'papers', 'json')
    return [f for f in os.listdir(papers_dir) if f.endswith('.json')]

if __name__ == "__main__":
    # Get repository root (parent of scripts directory)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)
    
    papers = get_papers_from_directory(repo_root)
    create_batch_input(json_version, repo_root)