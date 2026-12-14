import os
import chromadb
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("API_KEY"),
    base_url=os.getenv("BASE_URL")
)

EMBED_MODEL = os.getenv("EMBED_MODEL")

#gets the embedding of a text using embed model
def get_embedding(text):
    response = client.embeddings.create(
        model=EMBED_MODEL,
        input=text
    )
    return response.data[0].embedding


chunks = {
    "c0": "leave policy - maternity leave\nMaternity leave is 26 week of paid leave for the first 2 children.",
    "c1": "Medical policy - Maternity cover\nhospitalization for children birth is covered upto 75,000 rupees.",
    "c2": "travel policy - reimbursement\nsubmit expenses cliam within 30 days of trip,approved claims are reimbursed.",
    "c3": "tech docs - deployment window\nproduction deployment are alowed only on tuesdays and thursdays between 11 AM to 4 pm."
}

ids = list(chunks.keys())

documents = list(chunks.values())

embeddings = []
for s in documents:
    embedding = get_embedding(s)
    embeddings.append(embedding)


chroma = chromadb.PersistentClient(path="./chromadbStorage")

zorvex_collection = chroma.get_or_create_collection(
    name="zorvex_technology",
    configuration={
        "hnsw": {
            "space": "cosine",
        }
    }
)

zorvex_collection.upsert( #upsert - update if an id is existing, else insert a new record
    ids= ids,
    documents= documents,
    embeddings= embeddings
)

query = "when is the production deployment allowed?"

query_embedding = get_embedding(query)

results = zorvex_collection.query(
    query_embeddings=[query_embedding],
    n_results=1
)

print(results["documents"][0])


