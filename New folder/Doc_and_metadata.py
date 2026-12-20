import os 
from langchain_core.documents import Document 
import re 
import openpyxl
from torch import tile

def clean(v):
    if isinstance(v, str):
        return re.sub(r"[ \t]+", " ", v).strip()
    if isinstance(v, float):
        v = round(v, 4)
        return int(v) if v == int(v) else v
    return v




TOTAL_MARKERS = ("اجمالي", "إجمالي", "اجمــ", "اجمـ", "إجمالى", "اجمالى", "ارباح", "أرباح")



def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)

def sheet_to_lines(ws):
    rows = []
    for row in ws.iter_rows():
        cells = [(c.column, clean(c.value)) for c in row
                 if c.value is not None and clean(c.value) != ""]
        if cells:
            rows.append(cells)

    h_idx = next((i for i, cells in enumerate(rows)
                  if any(v in ("فئة", "الفئة") for _, v in cells)), None)
    if h_idx is None:
        return None, []

    headers = {col: v for col, v in rows[h_idx] if isinstance(v, str)}
    lead_col = min(headers)
    head_titles, lines = [], []

    for cells in rows[:h_idx]:
        if any(isinstance(v, str) for _, v in cells):
            line = " | ".join(str(v) for _, v in cells)
            lines.append(line)
            if line.startswith("تحليل سعر"):
                head_titles.append(line)
    if not lines:
        return None, []

    for cells in rows[h_idx + 1:]:
        if not any(isinstance(v, str) for _, v in cells):
            continue
        if str(cells[0][1]).startswith("المكتب الفني"):
            continue
        first_col, first_val = cells[0]

        if first_col == lead_col and isinstance(first_val, str) and first_val.startswith(TOTAL_MARKERS):
            rest = [str(v) for _, v in cells[1:]]
            line = f"{first_val}: {rest[0]}" if rest else first_val
            if len(rest) > 1:
                if any(isinstance(v, str) for _, v in cells[2:]):
                    line += " | " + " | ".join(rest[1:])
                else:
                    line += " | حسابات جانبية بلا عنوان: " + " ، ".join(rest[1:])
        else:
            parts = []
            for col, v in cells:
                h = headers.get(col)
                if col == lead_col:
                    parts.append(f"بند رقم {v}" if is_num(v) else str(v))
                elif h and not (h == "ملاحظات" and is_num(v)):
                    parts.append(f"{h}: {v}")
                else:
                    parts.append(f"حساب جانبي بلا عنوان: {v}")
            line = " | ".join(parts)
        lines.append(line)

    if head_titles:
        for t in head_titles[:-1]:
            lines.remove(t)
    return head_titles, lines


def Document_from_excel(file_path='C:\\Users\\almada-AIEnge\\Desktop\\RAG\\تحليل الاسعار.xlsx', project_name=None):

    wb = openpyxl.load_workbook(file_path, data_only=True)
    DOCUMENTS = []
    skipped = []

    for ws in wb:
        head_titles, all_rows = sheet_to_lines(ws)
        if not all_rows:
            skipped.append(ws.title.strip())
            continue

        title = (head_titles[-1] if head_titles else all_rows[0]).split("\n")[0][:150]
        sheet_name = ws.title.strip()

        DOCUMENTS.append(
            Document(
                page_content=f"الملف: {project_name}\nالشيت: {sheet_name}\n" + "\n".join(all_rows),
                metadata={"title": title, "sheet_name": sheet_name, "project_name": project_name},
            )
        )

    print(f"عدد المستندات: {len(DOCUMENTS)} | شيتات اتشالت: {skipped}")
    return DOCUMENTS


def Document_from_summary_excel(file_path='C:\\Users\\almada-AIEnge\\Desktop\\RAG\\ملخص المشروع.xlsx 8-2-2026.xlsx',project_name=None):
    wb=openpyxl.load_workbook(file_path, data_only=True)
    DOCUMENT=[]
        
    for ws in wb:
     lines = []
     for row in ws.iter_rows(values_only=True):
        values = [clean(v) for v in row if v is not None and clean(v) != ""]
        if not values:
            continue                      
        if str(values[0]).startswith("المكتب الفني"):
            continue                      
        lines.append(" | ".join(str(v) for v in values))

     if not lines:
        continue

     title = lines[0]                      
     if title == "م":                    
        title = ws.title.strip()
     if title.startswith('م | البند | المقايسه | اجمالي المقايسة | اجمالي حصر الاعمال | 2025-10-01 00:00:00 | المستخلص | 2025-11-01 00:00:00 | المستخلص | 2025-12-01 00:00:00 | المستخلص | 2026-01-01 00:00:00 | المستخلص | 2026-02-01 00:00:00 | المستخلص | اجمالي المستخلصات | التامين 10% | ختامي المستخلصات | نسبة الصرف | سابق صرفه | 2026-01-01 00:00:00'):
        title='موقف الشركة المالي لختامي مشروع العبور'
     DOCUMENT.append(
         Document(page_content="\n".join(lines),
                   metadata={"title": title, "sheet_name": ws.title.strip(), 
                             "project_name": project_name}))
    print(f"عدد المستندات: {len(DOCUMENT)}")
    return DOCUMENT