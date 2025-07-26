from openai import OpenAI
client = OpenAI()

# Update with batch_id
batch_id = "batch_32145"

client.batches.cancel(batch_id)