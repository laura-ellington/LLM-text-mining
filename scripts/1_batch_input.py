from openai import OpenAI
import os

client = OpenAI()

# Script to submit input file to LLM for data extraction
# Remember to set your OpenAI key before running this script
# Update to match your filename, and add an optional short description for the batch if you like
filename = "input_gpt-4o-2024-08-06_prompt2_json1_batch1.jsonl"
description = "test run"

# Get repository root (parent of scripts directory)
script_dir = os.path.dirname(os.path.abspath(__file__))
repo_root = os.path.dirname(script_dir)

# uploading batch input file, print info
batch_input_file = client.files.create(
    file=open(os.path.join(repo_root, "batches", "inputs", filename), "rb"),
    purpose="batch"
)

print(batch_input_file)

# creating batch job
batch_job = client.batches.create(
    input_file_id=batch_input_file.id,
    endpoint="/v1/chat/completions",
    completion_window="24h",
    metadata={
        "description": str(description)
    }
)

# print batch job status to see batch id: "Batch(id='batch_32145'...."
batch = client.batches.retrieve(batch_job.id)
print(batch)

# This script should print something similar to the following in your terminal:
# FileObject(id='file-12345', bytes=12345, created_at=1750676433, filename='input_gpt-4o-2024-08-06_prompt2_json1_batch1.jsonl', object='file', purpose='batch', status='processed', status_details=None, expires_at=None)
# Batch(id='batch_32145', completion_window='24h', created_at=1750676434, endpoint='/v1/chat/completions', input_file_id='file-12345', object='batch', status='validating', cancelled_at=None, cancelling_at=None, completed_at=None, error_file_id=None, errors=None, expired_at=None, expires_at=1750762834, failed_at=None, finalizing_at=None, in_progress_at=None, metadata={'description': 'test run'}, output_file_id=None, request_counts=BatchRequestCounts(completed=0, failed=0, total=0))

# Related:
# To get a list of all submitted batch jobs (most recent at top), run:
# print(client.batches.list())
# or to limit to 10 most recent batch jobs:
# print(client.batches.list(limit=10))