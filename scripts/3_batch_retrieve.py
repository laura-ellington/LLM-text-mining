from openai import OpenAI
client = OpenAI()

# Script to get output file of extracted data from the LLM
# Update with the output_file_id, which you can find by running 2_batch_status, and your desired output filename
output_file_id = "file-UB9b2funvhp9q2MTBZr25K"
output_filename = "output_gpt-4o-2024-08-06_prompt2_json1_batch1.jsonl"
# 54123
# get output
file_output = client.files.content(output_file_id)

# write output to file
with open(f'batches/outputs/{output_filename}', 'w') as f:
        f.write(file_output.text)

# Note that the output line order may not match the input line order. Instead of relying on order to process your results, we use the custom_id field which will be present in each line of your output file and allows us to map requests in your input to results in your output.