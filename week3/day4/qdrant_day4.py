import os 
from pathlib import Path
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer
from groq import Groq

# load variables from .env
load_dotenv

QDRANT_URL = os.getenv(" QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# part2 = Connect to Qdrant
client = QdrantClient(url = QDRANT_URL, api_key = QDRANT_API_KEY)
print("Connected to Qdrant Cloud")

# part3 = create Qdrant Collection
COLLECTION_NAME = "knowledge"
EMBEDDING_SIZE = 384

# Delete collection if it already exists
if client.collection_exists(COLLECTION_NAME):
    print(f"Deleting existing collection: {COLLECTION_NAME}")
    client.delete_collection(COLLECTION_NAME)

#Create Collection
client.create_collection(
    collection_name = COLLECTION_NAME,
    vectors_config = VectorParams(
        size = EMBEDDING_SIZE,
        distance = Distance.COSINE,
    ),
)

print(f"Created collection: {COLLECTION_NAME}")
print(f"Vector size: {EMBEDDING_SIZE}")
print(f"Distance: COSINE")

# part4 = Load our knowledge

with open("knowledge.txt", "r", encoding="utf-8") as f:
    documents = [
        line.strip()
        for line in f
        if line.strip()
    ]
# ["line1", "line2", "line3".....]    

print(f"Loaded {len(documents)} documents")

# part5 = Create Embeddings

print("Loading embedding model...")
model = SentenceTransformer("all-MiniLM-L6-v2")

print("Embedding model ready!")

embeddings = model.encode(documents)

print(f"Generated {len(embeddings)} embeddings")
print(f"Embeddings size: {len(embeddings[0])}")

# part6 = Create Qdrant Points

points = []

for i, embeddings in enumerate(embeddings):

    point = PointStruct(
        id = i+1,
        vector = embedding.tolist(),
        payload={
            "text":documents[i]
        }
    )
    points.append(point)

# part7 = Upload to Qdrant
client.upsert(# upload and insert
    collection_name = COLLECTION_NAME,
    points = points
)

print(f"Uploaded {len(points)} documents to Qdrant")

# part8 = Search Qdrant
def search(query, top_k=3):
    #Convert the question into an embedding
    query_vector = model.encode(query).tolist()

    #search Qdrant for similar vectors
    results = client.query_points(
        collection_name = COLLECTION_NAME,
        query = query_vector,
        limit = top_k,
        with_payload = True
    ).points

    return results

# part9 = test search 
query = "how many vacation days do I get?"

results = search(query,top_k=3)

print("\nSearch results:")

for result in results:
    print(f"Score: {result.score:.3f}")
    print(result.payload["text"])
    print()

# part10 = Connect to Groq
groq_client = Groq(
    api_key = GROQ_API_KEY
)

# part 11 = Ask LLm 
def ask_llm(question,context):

    prompt = f"""Answer the question using only the information provided below.
    Context: {context}
    
    Quetion:{question}

    If the answer is not present in the content, say:
    "I don,t know based on the provided information."
    """

    message = {
        "role" : "user",
        "content" : question
    }

    messages = [message]
    response = client.chat.completions.create(model = llm_model, messages = messages)
    answer = response.choices[0].message.content
    return answer

# part 12 = Complete RAG pipeline
question = "How many vacation days do I get?"
results = search(question, top_k=3)

# Extract text from the search results
context = "\n".join(
    result.payload["text"]
    for result in results
)

answer = ask_llm(question,context)

print("\nFinal Answer:")
print(answer)