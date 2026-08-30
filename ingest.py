import os
import sqlite3
import json
from pypdf import PdfReader
from foundry_local_sdk import Configuration, FoundryLocalManager


def chunk_text(text, chunk_size=450):
    paragraphs = [
        p.strip()
        for p in text.split("\n")
        if p.strip()
    ]

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:
        if len(current_chunk) + len(paragraph) < chunk_size:
            current_chunk += paragraph + " "
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())

            current_chunk = paragraph + " "

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


documents = []

# PDF'leri oku
for filename in os.listdir("documents"):

    if not filename.lower().endswith(".pdf"):
        continue

    file_path = os.path.join("documents", filename)

    print(f"Okunuyor: {filename}")

    reader = PdfReader(file_path)

    for page_number, page in enumerate(reader.pages, start=1):

        page_text = page.extract_text()

        if not page_text:
            continue

        chunks = chunk_text(page_text)

        for chunk in chunks:
            documents.append({
                "source": filename,
                "page": page_number,
                "content": chunk
            })


if not documents:
    print("documents klasorunde okunabilir PDF bulunamadi.")
    raise SystemExit


print(f"\nToplam {len(documents)} dokuman parcasi olusturuldu.")


# Foundry Local
config = Configuration(app_name="local_rag_assistant")
FoundryLocalManager.initialize(config)

manager = FoundryLocalManager.instance


print("Embedding modeli hazirlaniyor...")

embedding_model = manager.catalog.get_model("qwen3-embedding-0.6b")
embedding_model.download()
embedding_model.load()

embedding_client = embedding_model.get_embedding_client()


texts = [
    document["content"]
    for document in documents
]


print("Embeddingler olusturuluyor...")

embeddings = []

batch_size = 25

for start in range(0, len(texts), batch_size):

    batch = texts[start:start + batch_size]

    print(
        f"Embedding: {start + 1}-"
        f"{min(start + batch_size, len(texts))} / {len(texts)}"
    )

    response = embedding_client.generate_embeddings(batch)

    for item in response.data:
        embeddings.append(item.embedding)

# SQLite
connection = sqlite3.connect("knowledge.db")
cursor = connection.cursor()

cursor.execute("DROP TABLE IF EXISTS documents")

cursor.execute("""
CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    page INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding TEXT NOT NULL
)
""")


for document, embedding in zip(documents, embeddings):

    cursor.execute(
        """
        INSERT INTO documents (source, page, content, embedding)
        VALUES (?, ?, ?, ?)
        """,
        (
            document["source"],
            document["page"],
            document["content"],
            json.dumps(embedding)
        )
    )


connection.commit()
connection.close()

embedding_model.unload()


print()
print(f"{len(documents)} dokuman parcasi knowledge.db dosyasina kaydedildi.")
print("PDF bilgi bankasi sayfa bilgileriyle hazir!")