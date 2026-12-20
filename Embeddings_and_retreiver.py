from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from documents import docs
import os
import shutil
import hashlib
import streamlit as st

PERSIST_DIR = "chroma_db_3"
COLLECTION_NAME = "price_analysis"
MODEL_NAME = "BAAI/bge-m3"
FINGERPRINT_FILE = os.path.join(PERSIST_DIR, "fingerprint.txt")

embeddings = HuggingFaceEmbeddings(
        model_name=MODEL_NAME,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def _fingerprint(documents):
    """بصمة للداتا: لو أي مستند اتغير (محتوى أو metadata) أو الموديل اتغير، القاعدة تتبني من جديد."""
    h = hashlib.sha256()
    h.update(MODEL_NAME.encode("utf-8"))
    for d in documents:
        h.update(d.page_content.encode("utf-8"))
        h.update(repr(sorted(d.metadata.items())).encode("utf-8"))
    return h.hexdigest()


@st.cache_resource
def Storage():

    DOCS1, DOCS2 = docs()
    documents = DOCS1 + DOCS2
    fingerprint = _fingerprint(documents)

    # لو القاعدة موجودة ومبنية من نفس الداتا بالظبط، حمّلها
    if os.path.exists(FINGERPRINT_FILE):
        with open(FINGERPRINT_FILE, encoding="utf-8") as f:
            saved = f.read().strip()
        if saved == fingerprint:
            print("Loading existing Vector Database...")
            return Chroma(
                collection_name=COLLECTION_NAME,
                embedding_function=embeddings,
                persist_directory=PERSIST_DIR,
            )

    # غير كده (أول مرة، أو الداتا اتغيرت): امسح القديم وابني من جديد
    print("Creating new Vector Database...")
    shutil.rmtree(PERSIST_DIR, ignore_errors=True)
    if os.path.exists(PERSIST_DIR):
        raise RuntimeError(
            f"مقدرتش أمسح الفولدر {PERSIST_DIR}. اقفل أي تطبيق شغال عليه وجرّب تاني."
        )

    ids = [
        f"{d.metadata['project_name']}_{d.metadata['sheet_name']}_{i}"
        for i, d in enumerate(documents)
    ]

    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        ids=ids,
        collection_name=COLLECTION_NAME,
        collection_metadata={"hnsw:space": "cosine"},
        persist_directory=PERSIST_DIR
    )

    with open(FINGERPRINT_FILE, "w", encoding="utf-8") as f:
        f.write(fingerprint)

    return vectorstore
