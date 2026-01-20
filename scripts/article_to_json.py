'''
Script to get text of article from html or xml file into json file
'''
import to_json
import os
import sys

if __name__ == '__main__':
    try:
        # Define absolute paths to ensure consistency
        script_dir = os.path.dirname(os.path.abspath(__file__))
        repo_root = os.path.dirname(script_dir)  # Parent of scripts directory
        
        # Create necessary directories
        html_dir = os.path.join(repo_root, 'papers', 'html')
        json_dir = os.path.join(repo_root, 'papers', 'json')
        logs_dir = os.path.join(repo_root, 'papers', 'logs')
        
        for directory in [html_dir, json_dir, logs_dir]:
            os.makedirs(directory, exist_ok=True)
            
        # Set up log file
        log_file_path = os.path.join(logs_dir, 'output_json.txt')
        print(f"Log will be saved to: {log_file_path}")
        
        # Redirect stdout to log file
        original_stdout = sys.stdout
        output_file = open(log_file_path, 'w', encoding='utf-8')
        sys.stdout = output_file
        
        print(f"Script started at: {os.path.abspath(__file__)}")
        print(f"Processing HTML files from: {html_dir}")
        print(f"Saving JSON files to: {json_dir}")
        
        # Get list of files to process
        if os.path.exists(html_dir):
            filenames = [f for f in os.listdir(html_dir) if os.path.isfile(os.path.join(html_dir, f))]
            print(f"Found {len(filenames)} files to process")
            
            if not filenames:
                print("No files found in the HTML directory. Please check the path.")
            
            # Process each file
            success_count = 0
            error_count = 0
            for i, filename in enumerate(filenames):
                print(f"\n[{i+1}/{len(filenames)}] Processing: {filename}")
                try:
                    # Check if the file has a proper extension
                    if filename.endswith('.html') or filename.endswith('.txt'):
                        to_json.article_extractor(filename, html_dir, json_dir)
                        success_count += 1
                        print(f"Successfully processed {filename}")
                    else:
                        print(f"Skipping {filename} - not an HTML or TXT file")
                        error_count += 1
                except Exception as e:
                    print(f"Error processing {filename}: {str(e)}")
                    print(traceback.format_exc())  # Print full stack trace for debugging
                    error_count += 1
                    
            print(f"\nProcessing complete. Successfully converted {success_count} files. Errors: {error_count}")
        else:
            print(f"Error: HTML directory not found: {html_dir}")
            print(f"Current working directory: {os.getcwd()}")
            
        # Restore stdout
        output_file.close()
        sys.stdout = original_stdout
        
        # Print final message to console
        print(f"Processing complete. See log at {log_file_path}")
        print(f"Converted {success_count}/{len(filenames) if 'filenames' in locals() else 0} files to JSON.")
        print(f"JSON files saved to: {json_dir}")
        
    except Exception as e:
        # Restore stdout in case of error
        if 'output_file' in locals() and 'original_stdout' in locals():
            output_file.close()
            sys.stdout = original_stdout
        
        print(f"An error occurred: {str(e)}")
        print(traceback.format_exc())