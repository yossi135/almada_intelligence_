from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from pathlib import Path
import os
import shutil
import hashlib
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
PERSIST_DIR = str(BASE_DIR / "chroma_db_3")
COLLECTION_NAME = "price_analysis"
MODEL_NAME = "BAAI/bge-m3"
FINGERPRINT_FILE = os.path.join(PERSIST_DIR, "fingerprint.txt")

EXCEL_EXTS = {".xlsx", ".xlsm", ".xls"}
SKIP_DIRS = {".git", "chroma_db_3", "__pycache__", "venv", ".venv"}

embeddings = HuggingFaceEmbeddings(
    model_name=MODEL_NAME,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)


def _find_excel_files():
    files = []
    for p in BASE_DIR.rglob("*"):
        rel = p.relative_to(BASE_DIR)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.is_file() and p.suffix.lower() in EXCEL_EXTS and not p.name.startswith("~$"):
            files.append(p)
    return sorted(files)


def _source_fingerprint(excel_files):
    h = hashlib.sha256()
    h.update(MODEL_NAME.encode("utf-8"))
    for path in excel_files + [BASE_DIR / "documents.py"]:
        h.update(path.name.encode("utf-8"))
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return h.hexdigest()


def _load_existing():
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=PERSIST_DIR,
    )


@st.cache_resource
def Storage():
    excel_files = _find_excel_files()
    db_exists = os.path.exists(FINGERPRINT_FILE)

    # مفيش إكسل بس فيه قاعدة جاهزة (مترفوعة مع الـ repo): حمّلها زي ما هي
    if not excel_files:
        if db_exists:
            print("No Excel files found, loading prebuilt Vector Database...")
            return _load_existing()
        raise RuntimeError(
            f"مفيش ملفات إكسل ولا قاعدة جاهزة. BASE_DIR={BASE_DIR} | "
            f"المحتوى: {sorted(os.listdir(BASE_DIR))}"
        )

    fingerprint = _source_fingerprint(excel_files)

    if db_exists:
        with open(FINGERPRINT_FILE, encoding="utf-8") as f:
            if f.read().strip() == fingerprint:
                print("Loading existing Vector Database...")
                return _load_existing()

    print("Creating new Vector Database...")
    from documents import docs

    DOCS1, DOCS2 = docs()
    documents = DOCS1 + DOCS2

    shutil.rmtree(PERSIST_DIR, ignore_errors=True)
    if os.path.exists(PERSIST_DIR):
        raise RuntimeError(f"مقدرتش أمسح الفولدر {PERSIST_DIR}.")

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

    with open(FINGERPRINT_FILE, "w", encoding="utf-8") as f:
        f.write(fingerprint)

    return vectorstore