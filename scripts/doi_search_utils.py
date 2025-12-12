import requests
from typing import Dict, List, Optional
from dotenv import load_dotenv
import os
import json
import csv
from pathlib import Path
from datetime import datetime

load_dotenv()

BASE_URL = "https://api.semanticscholar.org/graph/v1"
API_KEY = os.getenv('SEMANTIC_SCHOLAR_API_KEY')

def search_papers_bulk(
    query: str,
    fields: Optional[str] = None,
    year: Optional[str] = None,
    token: Optional[str] = None,
    limit: int = 100,
    fields_of_study: Optional[str] = None,
    publication_types: Optional[str] = None
) -> Dict:
    """
    Search for papers using the Semantic Scholar Bulk API endpoint.
    Returns paper data and continuation token if more results exist.
    """
    url = f"{BASE_URL}/paper/search/bulk"
    headers = {"x-api-key": API_KEY} if API_KEY else {}
    
    params = {
        "query": query,
        "limit": min(limit, 1000)  # Bulk API allows up to 1000 papers per request
    }
    
    if fields:
        params["fields"] = fields
    if year:
        params["year"] = year
    if token:
        params["token"] = token
    if fields_of_study:
        params["fieldsOfStudy"] = fields_of_study
    if publication_types:
        params["publicationTypes"] = publication_types

    response = requests.get(url, params=params, headers=headers)
    response.raise_for_status()
    return response.json()

def format_paper_info(paper: Dict) -> str:
    """
    Format paper information into a readable string.
    """
    title = paper.get("title", "No title")
    authors = ", ".join(author["name"] for author in paper.get("authors", []))
    year = paper.get("year", "No year")
    abstract = paper.get("abstract", "No abstract available")
    
    return f"Title: {title}\nYear: {year}\nAuthors: {authors}\n\nAbstract:\n{abstract}\n"

def save_papers_json(papers: List[Dict], filename: str) -> None:
    """Save papers data to JSON file."""
    Path('output').mkdir(exist_ok=True)
    with open(f'output/{filename}.json', 'w', encoding='utf-8') as f:
        json.dump(papers, f, indent=2, ensure_ascii=False)

def save_dois_csv(papers: List[Dict], filename: str) -> None:
    """Save paper DOIs to CSV file (DOIs only, no titles)."""
    Path('output').mkdir(exist_ok=True)
    with open(f'output/{filename}.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['doi'])  # Only DOI column header
        for paper in papers:
            doi = paper.get('externalIds', {}).get('DOI', '')
            if doi:  # Only write rows with non-empty DOIs
                writer.writerow([doi])  # Write DOI as a single column

def log_search_metadata(query: str, publication_types: str, results: Dict, fields: str, filename: str) -> None:
    """Log search metadata including query params and results summary."""
    Path('output').mkdir(exist_ok=True)
    
    # Count papers that have a DOI
    papers_with_doi = sum(1 for paper in results["data"] if paper.get('externalIds', {}).get('DOI', ''))
    
    metadata_entry = {
        "timestamp": str(datetime.now()),
        "query": query,
        "fields_requested": fields,
        "publication_types": publication_types,
        "total_matches": results.get("total", 0),
        "papers_retrieved": len(results["data"]),
        "papers_with_doi": papers_with_doi,  # Add this field to track papers with DOIs
        "continuation_token": results.get("token")
    }
    
    metadata_file = Path(f'output/{filename}_metadata.json')
    
    if metadata_file.exists():
        with open(metadata_file, 'r', encoding='utf-8') as f:
            try:
                metadata = json.load(f)
                if not isinstance(metadata, list):
                    metadata = []
            except json.JSONDecodeError:
                metadata = []
    else:
        metadata = []
    
    metadata.append(metadata_entry)
    
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
