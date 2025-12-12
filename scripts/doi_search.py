from doi_search_utils import search_papers_bulk, save_papers_json, save_dois_csv, log_search_metadata

def main():
    query = '"porous liquids"'
    fields = "title,abstract,year,authors,externalIds,url"
    fields_of_study = "Chemistry,Materials Science,Physics"
    publication_types = ""
    year_range = "2015-2025"
    
    try:
        results = search_papers_bulk(
            query=query,
            fields=fields,
            year=year_range,
            limit=1000
        )
        
        # Log search metadata
        log_search_metadata(query, publication_types, results, fields, "porous_liquids")
        
        papers = results["data"]
        retrieved = len(papers)
        total_matches = results.get("total", 0)
        
        print(f"Found {total_matches} total matching papers")
        print(f"Retrieved {retrieved} papers in this batch")
        
        # Save results
        save_papers_json(papers, "porous_liquids_papers")
        save_dois_csv(papers, "porous_liquids_dois")
        
        print(f"Results saved in output/porous_liquids_papers.json")
        print(f"DOIs saved in output/porous_liquids_dois.csv")
        
        if "token" in results:
            print(f"More results available. Use token: {results['token']}")
            
    except Exception as e:
        print(f"Error occurred: {e}")

if __name__ == "__main__":
    main()
