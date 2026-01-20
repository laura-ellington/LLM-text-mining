import json
import os
from utils_6 import search_paper_details
import csv
from datetime import datetime
import re  # Add import for regex

# Get repository root (parent of scripts directory)
script_dir = os.path.dirname(os.path.abspath(__file__))
repo_root = os.path.dirname(script_dir)

# Update output file and response directory as needed
input_file = os.path.join(repo_root, 'batches', 'outputs', 'output_gpt-4o-2024-08-06_prompt2_json1_batch1.jsonl')
output_dir = os.path.join(repo_root, 'batches', 'responses')

def get_base_filename(input_file: str) -> str:
    """Extract base filename without extension and directory, removing 'output_' prefix"""
    # Get filename without directory and extension
    base = os.path.splitext(os.path.basename(input_file))[0]
    # Remove 'output_' prefix if present
    if base.startswith('output_'):
        base = base[7:]  # Length of 'output_' is 7
    return base

def create_null_reference(doi: str = None):
    """Create a reference object with null values when paper lookup fails"""
    return {
        "paperId": None,
        "title": None,
        "year": None,
        "doi": doi,
        "journal": {
            "name": None,
            "pages": None,
            "volume": None
        },
        "authors": []
    }

def log_failed_lookup(doi: str, error_msg: str):
    """Log failed paper lookups to a CSV file"""
    failed_lookups_dir = os.path.join(repo_root, 'batches', 'failed_lookups')
    os.makedirs(failed_lookups_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d')
    filepath = os.path.join(failed_lookups_dir, f'failed_lookups_{timestamp}.csv')
    
    file_exists = os.path.isfile(filepath)
    with open(filepath, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['Timestamp', 'DOI', 'Error'])
        writer.writerow([datetime.now().isoformat(), doi, error_msg])

def extract_message_contents(input_file, output_dir):
    """Extract message content from each line of JSONL file and save to separate JSON files"""
    
    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)
    
    # Get base filename for output files
    base_filename = get_base_filename(input_file)
    
    # Read input file line by line
    with open(input_file, 'r') as f:
        for i, line in enumerate(f, 1):
            try:
                # Parse JSONL line
                data = json.loads(line)
                
                # Extract DOI from custom_id field - avoid potential issues if field is missing
                doi = data.get('custom_id', '')
                if doi:
                    doi = doi.replace("request-", "") # Remove request- prefix

                search_doi = doi
                if doi and "-" in doi:
                    search_doi = doi.replace("-", "/", 1)  # Replace first hyphen with forward slash to search semantic scholar
                
                print(f"Processing request {doi} ({search_doi})")
                
                # Safety check before proceeding with API call
                if not search_doi:
                    print(f"Warning: Empty DOI found in line {i}, skipping API lookup")
                    reference = create_null_reference()
                else:
                    # Get paper details from Semantic Scholar
                    paper_details = search_paper_details(search_doi, fields="paperId,title,year,journal,authors")
                    
                    # Handle failed lookups
                    if isinstance(paper_details, list) and len(paper_details) > 0 and isinstance(paper_details[0], list) and paper_details[0][0] == 404:
                        log_failed_lookup(search_doi, "404 Not Found")
                        reference = create_null_reference(search_doi)
                    else:
                        try:
                            # Extract paper details from first element of returned list
                            paper_info = paper_details[0] if paper_details else {}
                            journal_info = paper_info.get('journal', {})
                            
                            # Create reference object
                            reference = {
                                "paperId": paper_info.get('paperId'),
                                "title": paper_info.get('title'), 
                                "year": paper_info.get('year'),
                                "doi": search_doi,
                                "journal": {
                                    "name": journal_info.get('name') if isinstance(journal_info, dict) else None,
                                    "pages": journal_info.get('pages', '').strip() if isinstance(journal_info, dict) and journal_info.get('pages') else '',
                                    "volume": journal_info.get('volume') if isinstance(journal_info, dict) else None
                                },
                                "authors": [{"name": author.get('name'), "authorId": author.get('authorId')} 
                                          for author in paper_info.get('authors', [])] if paper_info.get('authors') else []
                            }
                        except Exception as e:
                            log_failed_lookup(search_doi if search_doi else "unknown", str(e))
                            reference = create_null_reference(search_doi)

                # Process each choice in the response - with additional safety checks
                if 'response' in data and 'body' in data['response'] and 'choices' in data['response']['body']:
                    for choice_idx, choice in enumerate(data['response']['body']['choices']):
                        if 'message' not in choice or 'content' not in choice['message']:
                            print(f"Warning: Missing message or content in choice {choice_idx} of line {i}")
                            continue
                            
                        # Create output filename with proper indexing to avoid overwriting
                        output_filename = f"response_{base_filename}_r{doi}.json"
                        output_file = os.path.join(output_dir, output_filename)
                        
                        # Extract message content - fix to handle potentially malformed JSON
                        message_content_str = choice['message']['content']
                        
                        if message_content_str is None:
                            print(f"Warning: Null content in choice {choice_idx} of line {i}")
                            message_content = {"error": "Null content in response"}
                        else:
                            try:
                                # Try to parse as JSON
                                message_content = json.loads(message_content_str)
                            except json.JSONDecodeError:
                                # If parsing fails, try to clean the string
                                # Remove newlines, tabs, and extra spaces that might interfere with parsing
                                clean_content = re.sub(r'\s+', ' ', message_content_str)
                                
                                # Find the JSON-like structure between { and }
                                match = re.search(r'({.*})', clean_content)
                                if match:
                                    try:
                                        message_content = json.loads(match.group(1))
                                    except json.JSONDecodeError:
                                        # If still fails, save the raw string as content
                                        message_content = {"raw_content": message_content_str}
                                else:
                                    message_content = {"raw_content": message_content_str}
                                    log_failed_lookup(search_doi if search_doi else "unknown", "Failed to find JSON structure in response")
                        
                        # Add reference information
                        output_data = {
                            "content": message_content,
                            "reference": reference
                        }
                        
                        # Write content to new file
                        with open(output_file, 'w') as out_f:
                            json.dump(output_data, out_f, indent=2)
                            
                        print(f"Processed request {doi}, choice {choice_idx} to {output_file}")
                else:
                    print(f"Warning: Response structure is not as expected in line {i}")
                
            except Exception as e:
                print(f"Error processing line {i}: {e}")
                # Print detailed error information to help diagnose the issue
                import traceback
                print(traceback.format_exc())

if __name__ == "__main__":
    extract_message_contents(input_file, output_dir)