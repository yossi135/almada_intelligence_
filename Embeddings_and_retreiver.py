from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from documents import docs
import os
import streamlit as st    

PERSIST_DIR = "chroma_db_3"
COLLECTION_NAME = "price_analysis"

embeddings = HuggingFaceEmbeddings(
        model_name="BAAI/bge-m3",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )

@st.cache_resource
def Storage():



    # Check if database already exists
    if os.path.exists(PERSIST_DIR):

        vectorstore = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=PERSIST_DIR,
        )

        # If collection contains documents, load it
        if vectorstore._collection.count() > 0:

            print("Loading existing Vector Database...")

            return vectorstore

    # If database does not exist or is empty, create it
    print("Creating new Vector Database...")


    DOCS1, DOCS2 = docs()
    documents = DOCS1 + DOCS2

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

    return vectorstore
