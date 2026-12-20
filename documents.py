import shutil
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from Docs_and_metadata import Document_from_excel ,Document_from_summary_excel 
import importlib

import Docs_and_metadata

importlib.reload(Docs_and_metadata)
def file_doc(name,path,project_name,process):
 
 if process=='تحليل الاسعار':
    Documents=Document_from_excel(path, project_name)

 elif process=='ملخص المشروع':
    Documents=Document_from_summary_excel(path,project_name) 

 print(f"Total documents created: {len(Documents)}")
 with open(name, "w", encoding="utf-8") as f:
    for doc in Documents:
        f.write(f'Title: {doc.metadata["title"]}\n'
                f'Sheet: {doc.metadata["sheet_name"]}\n'
                f'Project: {doc.metadata["project_name"]}\n'
                f'CONTENT:\n{doc.page_content}\n\n{"-"*60}\n\n')
 return Documents

def docs():
    global DOCS1, DOCS2
    DOCS1=file_doc("Doc.txt", r"C:\Users\almada-AIEnge\Desktop\almada_intelligence\تحليل الاسعار.xlsx", "تحليل الاسعار قسم الاعتيادي  مشروع هناجر العبور",'تحليل الاسعار')
    DOCS2=file_doc("Doc2.txt", r"C:\Users\almada-AIEnge\Desktop\almada_intelligence\ملخص المشروع.xlsx 8-2-2026.xlsx", "ملخص المشروع هناجر العبور",'ملخص المشروع')
    return DOCS1, DOCS2