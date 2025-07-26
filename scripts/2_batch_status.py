from openai import OpenAI
client = OpenAI()

# Script to check status of LLM data extraction job
# Update with "id" field of batch object: "Batch(id='batch_32145'...."
batch_id = "batch_688521ad9bbc8190a07a36d13a141ece"
# 32145
# Update with "id" field of batch object: "Batch(id='batch_32145'...."
batch = client.batches.retrieve(batch_id)
print(batch)

# When complete, you should see a response like this with an output_file_id you can use in 3_batch_retrieve
# 