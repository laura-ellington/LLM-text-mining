from openai import OpenAI
import os

client = OpenAI()

# Script to get output file of extracted data from the LLM
# Update with the output_file_id, which you can find by running 2_batch_status, and your desired output filename
output_file_id = "file-54123"
output_filename = "output_gpt-4o-2024-08-06_prompt2_json1_batch1.jsonl"

# Get repository root (parent of scripts directory)
script_dir = os.path.dirname(os.path.abspath(__file__))
repo_root = os.path.dirname(script_dir)

# get output
file_output = client.files.content(output_file_id)

# write output to file
with open(os.path.join(repo_root, 'batches', 'outputs', output_filename), 'w') as f:
        f.write(file_output.text)

# Note that the output line order may not match the input line order. Instead of relying on order to process your results, we use the custom_id field which will be present in each line of your output file and allows us to map requests in your input to results in your output.