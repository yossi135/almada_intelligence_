import os 
from langchain_core.documents import Document 
import re 
import openpyxl
from datetime import datetime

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


# ===================== ملف ملخص المشروع (3 شيتات بأشكال مختلفة) =====================
def month_of(v):
    return v.strftime("%Y-%m") if isinstance(v, datetime) else None

def text_lines(cell_value):
    """سطور النص في الخلية (بتتقسم على الأسطر)"""
    return [clean(l) for l in str(cell_value).split("\n") if clean(l)]

# ---------------------------------------------------------------- مقاولين الباطن
def load_subcontractors(ws, project_name):
    title_lines, header, rows = [], None, []
    for row in ws.iter_rows():
        cells = {c.column: clean(c.value) for c in row if c.value is not None and clean(c.value) != ""}
        if not cells:
            continue
        if header is None:
            if "المقاول" in cells.values():
                header = cells
            else:
                for v in cells.values():
                    title_lines += text_lines(v)
            continue
        rows.append(cells)

    section, lines, count = "اعتيادي", [], {"اعتيادي": 0, "ميكانيكا": 0}
    for cells in rows:
        a = cells.get(1)
        if isinstance(a, str) and a.startswith("مقاولين"):
            section = "ميكانيكا"                         # عنوان فاصل بين الاعتيادي والميكانيكا
            continue
        if isinstance(a, str) and a.startswith("الاجمالي"):
            parts = [f"{header[c]}: {v}" for c, v in cells.items() if c in header and c > 2]
            extra = [v for c, v in cells.items() if c not in header]
            line = "الاجمالي (كل المقاولين): " + " | ".join(parts)
            if extra:
                line += f" | مجموع 5% ابتدائي + 5% النهائي: {extra[0]}"
            lines.append(line)
            continue
        if is_num(a):
            count[section] += 1
            parts = [f"بند رقم {a}"] + [f"{header[c]}: {v}" for c, v in cells.items() if c > 1 and c in header]
            parts.insert(2, f"القسم: {section}")
            lines.append(" | ".join(parts))

    total = sum(count.values())
    head = [f"الملف: {project_name}", f"الشيت: {ws.title.strip()}"] + title_lines
    head.append(f"عدد المقاولين: {total} (اعتيادي: {count['اعتيادي']}، ميكانيكا: {count['ميكانيكا']})")
    title = title_lines[0] if title_lines else ws.title.strip()
    return [Document(page_content="\n".join(head + lines),
                     metadata={"title": title, "sheet_name": ws.title.strip(),
                               "project_name": project_name, "doc_type": "subcontractors"})]

# ---------------------------------------------------------------- الموقف المالي
def load_financial_status(ws, project_name):
    h = {c.column: c.value for c in ws[1] if c.value is not None}
    names = {c: clean(v) for c, v in h.items() if isinstance(v, str)}
    month_cols = {c: month_of(v) for c, v in h.items() if month_of(v)}
    pairs = [(c, c + 1) for c in month_cols if clean(h.get(c + 1)) == "المستخلص"]
    pair_cols = {c for p in pairs for c in p}
    other_dates = {c: m for c, m in month_cols.items() if c not in pair_cols}

    items, category = [], None
    for r in range(2, ws.max_row + 1):
        val = lambda col: clean(ws.cell(r, col).value)
        if val(1) is not None and isinstance(val(1), str) and val(1).startswith("الاجمالي"):
            break
        if val(2):
            category = val(2)
        invoices = []
        for amt_c, lab_c in pairs:
            amt, lab = val(amt_c), val(lab_c)
            if amt is not None and lab:
                n = re.search(r"\d+", str(lab))
                invoices.append((int(n.group()) if n else 0, amt, month_cols[amt_c]))
        name = val(3)
        if not name:
            if items and invoices:                       # صف تكملة للبند اللي قبله
                items[-1]["invoices"] += invoices
            continue
        items.append({"m": val(1), "category": category, "name": name, "invoices": invoices,
                      "vals": {c: val(c) for c in names if val(c) is not None}})

    docs, n_items = [], len(items)
    for it in items:
        inv = sorted(it["invoices"])
        parts = [f"القسم (البند): {it['category']}", f"المقايسه: {it['name']} (م {it['m']})"]
        for c in (4, 5):
            if c in it["vals"]:
                parts.append(f"{names[c]}: {it['vals'][c]}")
        if inv:
            parts.append("المستخلصات: " + " ؛ ".join(f"جاري {n}: {a} (تحت عمود {m})" for n, a, m in inv))
        for c in sorted(names):
            if c > 15 and c in it["vals"]:
                parts.append(f"{names[c]}: {it['vals'][c]}" + (f" (= {round(it['vals'][c]*100, 2)}%)" if names[c] == "نسبة الصرف" and is_num(it['vals'][c]) else ""))
        for c, m in other_dates.items():
            if c in it["vals"]:
                parts.append(f"قيمة تحت عمود {m} (بعد سابق صرفه): {it['vals'][c]}")
        sheet = ws.title.strip()
        text = (f"الملف: {project_name}\nالشيت: {sheet}\nعدد البنود في الجدول: {n_items}\n" + " | ".join(parts))
        docs.append(Document(page_content=text,
                             metadata={"title": f"الموقف المالي - {it['category']} - {it['name']}",
                                       "sheet_name": sheet, "project_name": project_name,
                                       "doc_type": "financial_status"}))

    # مستند الاجمالي (الصفوف تحت الجدول)
    tot = {}
    for r in range(2, ws.max_row + 1):
        a = ws.cell(r, 1).value
        if isinstance(a, str) and a.strip().startswith("الاجمالي"):
            tot_row = r; break
    else:
        return docs
    t = lambda col, rr=tot_row: clean(ws.cell(rr, col).value)
    parts = []
    for c in (4, 5):
        parts.append(f"{names[c]}: {t(c)}")
    for c, m in month_cols.items():
        if c in pair_cols and t(c) is not None:
            parts.append(f"مجموع المستخلصات تحت عمود {m}: {t(c)}")
    for c in sorted(names):
        if c > 15 and t(c) is not None:
            parts.append(f"{names[c]}: {t(c)}")
    lines = ["الاجمالي لكل البنود: " + " | ".join(parts)]
    r2 = tot_row + 1
    for c in range(1, ws.max_column + 1):
        lab = clean(ws.cell(r2, c).value)
        if lab == "ما تم صرفه":
            lines.append(f"ما تم صرفه: {t(c + 1, r2)}")
    for c in range(1, ws.max_column + 1):
        v = clean(ws.cell(r2, c).value)
        if is_num(v) and c < 16:
            lines.append(f"رقم بلا عنوان تحت عمود {month_cols.get(c, c)}: {v}")
    for rr in range(tot_row + 2, ws.max_row + 1):
        a = clean(ws.cell(rr, 1).value)
        if isinstance(a, str) and a.startswith("المتبق"):
            lines.append(f"المتبقي من الحصر: {t(16, rr)}")
    sheet = ws.title.strip()
    docs.append(Document(page_content=f"الملف: {project_name}\nالشيت: {sheet}\nعدد البنود في الجدول: {n_items}\n" + "\n".join(lines),
                         metadata={"title": "الموقف المالي - الاجمالي", "sheet_name": sheet,
                                   "project_name": project_name, "doc_type": "financial_status"}))
    return docs

# ---------------------------------------------------------------- ملخص الشركة
def load_company_summary(ws, project_name):
    title_lines, header, lines = [], None, []
    for row in ws.iter_rows():
        cells = {c.column: clean(c.value) for c in row if c.value is not None and clean(c.value) != ""}
        if not cells:
            continue
        if header is None:
            if "الاجمالي" in cells.values() and "البند" in cells.values():
                header = cells
            else:
                for v in cells.values():
                    title_lines += text_lines(v)
            continue
        parts = []
        for c, v in sorted(cells.items()):
            if c in header and header[c] == "م":
                parts.append(f"بند رقم {v}")
            elif c in header:
                parts.append(f"{header[c]}: {v}")
            else:
                parts.append(f"رقم إضافي بلا عنوان: {v}")
        lines.append(" | ".join(parts))
    sheet = ws.title.strip()
    head = [f"الملف: {project_name}", f"الشيت: {sheet}"] + title_lines
    return [Document(page_content="\n".join(head + lines),
                     metadata={"title": title_lines[0] if title_lines else sheet, "sheet_name": sheet,
                               "project_name": project_name, "doc_type": "company_summary"})]


def Document_from_summary_excel(file_path='C:\\Users\\almada-AIEnge\\Desktop\\RAG\\ملخص المشروع.xlsx 8-2-2026.xlsx', project_name=None):
    wb = openpyxl.load_workbook(file_path, data_only=True)
    DOCUMENT = []
    for ws in wb:
        name = ws.title.strip()
        if "مقاولين" in name:
            DOCUMENT += load_subcontractors(ws, project_name)
        elif name.startswith("ملخص"):
            DOCUMENT += load_company_summary(ws, project_name)
        else:
            DOCUMENT += load_financial_status(ws, project_name)
    print(f"عدد المستندات: {len(DOCUMENT)}")
    return DOCUMENT
