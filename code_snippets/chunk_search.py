import os
import numpy
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.environ.get("API_KEY")
)

EMBED_MODEL= os.getenv("EMBED_MODEL")
KB_FOLDER = os.getenv("KB_FOLDER")
VECTOR_STORE_FILE = os.getenv("VECTOR_STORE_FILE")

#get the embedding for a given text from embedding model
def get_embedding(text):
    response = client.embeddings.create(
        model = os.getenv("EMBED_MODEL"),
        input = text
    )
    return response.data[0].embedding

#compute the cosine similarity between two vectors
def cosine_similarity(A, B):
    dot_product = numpy.dot(A, B)
    norm_a = numpy.linalg.norm(A)
    norm_b = numpy.linalg.norm(B)
    return dot_product / (norm_a * norm_b)

#load the documents
def load_documents(folder=KB_FOLDER):
    documents = []

    for filename in sorted(os.listdir(folder)):
        if not filename.endswith(".txt"):
            continue

        path = os.path.join(folder, filename)
        with open(path, "r", encoding="utf-8") as f:
            documents.append(
                {
                    "source": filename,
                    "text": f.read()
                }
            )

    return documents

#add embeddings to the documents
def add_embeddings(chunks):
    for chunk in chunks:
        vector = get_embedding(chunk["text"])
        chunk["vector"]= vector

    return chunks

#search the top k chunks for the user query
def search(query, chunks, top_k=3):
    query_vector = get_embedding(query)

    result =[]
    for chunk in chunks:
        score = cosine_similarity(query_vector, chunk["vector"])
        result.append(
            {
                "score": float(score),
                "source": chunk["source"],
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "size": len(chunk["text"])
            }
        )

    result.sort(key=lambda rec: rec["score"], reverse=True)
    return result[:top_k]

#takes one file and create multiple chunks from it. here one section = one chunk
def chunk_document(document):
    chunks =[]

    chunk_id = 0
    for part in document["text"].split("\n\n"):
        part = part.strip()

        if part:
            chunks.append(
                {
                    "source": document["source"],
                    "chunk_id": chunk_id,
                    "text": part
                }
            )
            chunk_id += 1

    return chunks

#create chunks
def create_chunks():
    documents = load_documents()
    chunks = []

    for document in documents:
        chunks.extend(chunk_document(document))

    return chunks

#testing method
def test(user_query, chunks, top_k):
    print(f"\nUser query: {user_query}\n")

    results = search(user_query, chunks, top_k)

    for r in results:
        print(f" {r['score']:.2f} - {r['source']} - {r['size']} chars")
        print(f" {r['text']}\n")

def save_vector_store(chunks):
    with open(VECTOR_STORE_FILE, "w", encoding="utf-8") as f:
        json.dump(chunks,f,indent=4)

def load_vector_store():
    with open(VECTOR_STORE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

    
#lets start testing
chunks = []

if os.path.exists(VECTOR_STORE_FILE):
    chunks = load_vector_store()
    print(f"Loading {len(chunks)} chunks from the vector store file {VECTOR_STORE_FILE}")
else:
    chunks = create_chunks()
    chunks = add_embeddings(chunks)
    save_vector_store(chunks)
    print(f"created and embedded {len(chunks)} chunks and saved to the vector store file {VECTOR_STORE_FILE}")


print(f"we have embedded {len(chunks)} chunks form our knowledge base")

user_query = "what are the benefits of maternity leave?"

test(user_query, chunks, 3)



