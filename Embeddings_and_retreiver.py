from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
import os
import glob
import shutil
import hashlib
import streamlit as st

PERSIST_DIR = "chroma_db_3"
COLLECTION_NAME = "price_analysis"
MODEL_NAME = "BAAI/bge-m3"
FINGERPRINT_FILE = os.path.join(PERSIST_DIR, "fingerprint.txt")

# عدّل المسار ده على مكان ملفات الإكسل عندك
EXCEL_FILES = sorted(glob.glob("data/*.xlsx"))
# documents.py داخل في البصمة: لو غيّرت منطق بناء المستندات القاعدة تتبني تاني
SOURCE_FILES = EXCEL_FILES + ["documents.py"]

embeddings = HuggingFaceEmbeddings(
    model_name=MODEL_NAME,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)


def _source_fingerprint():
    """بصمة من ملفات المصدر نفسها (من غير ما نقرا الإكسل بـ pandas/openpyxl)."""
    if not EXCEL_FILES:
        raise RuntimeError("مفيش ملفات إكسل متلقية. راجع EXCEL_FILES.")
    h = hashlib.sha256()
    h.update(MODEL_NAME.encode("utf-8"))
    for path in SOURCE_FILES:
        h.update(os.path.basename(path).encode("utf-8"))
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


@st.cache_resource
def Storage():
    fingerprint = _source_fingerprint()

    # القاعدة موجودة ومبنية من نفس الملفات: حمّلها على طول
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

    # أول مرة أو الملفات اتغيرت: هنا بس الإكسل بيتقرا
    print("Creating new Vector Database...")
    from documents import docs   # import هنا عشان ميتنفذش غير وقت البناء

    DOCS1, DOCS2 = docs()
    documents = DOCS1 + DOCS2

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
        persist_directory=PERSIST_DIR,
    )

    # البصمة بتتكتب في الآخر، فلو البناء فشل في النص هيتعاد في المرة الجاية
    with open(FINGERPRINT_FILE, "w", encoding="utf-8") as f:
        f.write(fingerprint)

    return vectorstore