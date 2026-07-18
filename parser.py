"""
PDF 解析器：提取标题、摘要、正文、图片、表格、参考文献
====================================================
使用 pdfplumber 提取文字和表格，PyMuPDF 提取图片。
"""

import re
import json
from pathlib import Path
from typing import List, Dict
import pdfplumber

# PyMuPDF 可选（提取图片用）
try:
    import fitz
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False


def extract_all(pdf_path: Path, output_dir: Path) -> Dict:
    """解析 PDF，返回结构化的论文内容"""
    print(f"[parser] 解析: {pdf_path.name}")

    result = {
        "file": str(pdf_path.name),
        "sections": {},
        "images": [],
        "tables": [],
        "references": [],
    }

    # ---- 用 pdfplumber 提取文字和表格 ----
    full_text = ""
    all_tables = []

    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if text:
                full_text += text + "\n"

            # 提取表格
            tables_on_page = page.extract_tables()
            for tbl in tables_on_page:
                if tbl:
                    all_tables.append({
                        "page": page_num,
                        "rows": len(tbl),
                        "cols": len(tbl[0]) if tbl else 0,
                        "data": tbl,
                    })

    result["tables"] = all_tables

    # ---- 分割各部分 ----
    result["abstract"] = _extract_abstract(full_text)
    result["introduction"] = _extract_section(full_text, r"(?:1[\.\s]*|I[\.\s])\s*Introduction\b", r"(?:\d[\.\s]*|II[\.\s])\s*\w+")
    result["body"] = _extract_body(full_text)
    result["conclusion"] = _extract_section(full_text, r"\d+[\.\s]*\s*Conclusion\b", r"(?:\d+[\.\s]*\s*Reference|Acknowledge)")
    result["references"] = _extract_references(full_text)
    result["full_text_length"] = len(full_text)

    # ---- 用 PyMuPDF 提取图片 ----
    result["images"] = _extract_images(pdf_path, output_dir)

    # 保存各部分文字到 JSON
    _save_text_sections(output_dir, result)

    return result


def _extract_abstract(text: str) -> str:
    """提取摘要（Abstract 到 Introduction 之前）"""
    m = re.search(r"Abstract[\.\s]*(.*?)(?:\d[\.\s]*\s*Introduction|\bI[\.\s]+\s*Introduction)", text, re.DOTALL | re.IGNORECASE)
    return m.group(1).strip()[:3000] if m else text[:1000]


def _extract_section(text: str, start_pat: str, end_pat: str) -> str:
    """按起止正则提取某个章节"""
    pattern = start_pat + r"(.*?)" + end_pat
    m = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    return m.group(1).strip()[:5000] if m else ""


def _extract_body(text: str) -> str:
    """提取正文主体（Introduction 后、Conclusion 前）"""
    m = re.search(r"(?:1[\.\s]*|I[\.\s])\s*Introduction\b(.*?)(?:\d+[\.\s]*\s*Conclusion\b)", text, re.DOTALL | re.IGNORECASE)
    return m.group(1).strip()[:10000] if m else text[2000:12000]


def _extract_references(text: str) -> List[str]:
    """提取参考文献列表"""
    m = re.search(r"(?:References?|Bibliography)\s*\n+(.*?)(?:\n\s*\n\s*$|\Z)", text, re.DOTALL | re.IGNORECASE)
    if not m:
        return []

    ref_text = m.group(1).strip()
    # 按 [1] 或 1. 等方式分割
    refs = re.split(r'\n(?=\[\d+\]|\d+\.\s)', ref_text)
    return [r.strip()[:300] for r in refs if len(r.strip()) > 10][:50]


def _extract_images(pdf_path: Path, output_dir: Path) -> List[Dict]:
    """用 PyMuPDF 提取 PDF 中的图片（如果不可用则跳过）"""
    if not HAS_PYMUPDF:
        return []
    images = []
    img_dir = output_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    try:
        doc = fitz.open(pdf_path)
        for page_num in range(len(doc)):
            page = doc[page_num]
            img_list = page.get_images(full=True)
            for img_idx, img in enumerate(img_list):
                xref = img[0]
                base_image = doc.extract_image(xref)
                if base_image["width"] < 50 or base_image["height"] < 50:
                    continue  # 跳过太小的图标
                ext = base_image["ext"]
                img_path = img_dir / f"p{page_num+1}_img{img_idx+1}.{ext}"
                img_path.write_bytes(base_image["image"])
                images.append({
                    "page": page_num + 1,
                    "width": base_image["width"],
                    "height": base_image["height"],
                    "file": str(img_path.name),
                })
        doc.close()
    except Exception as e:
        print(f"      图片提取失败: {e}")

    return images


def _save_text_sections(output_dir: Path, result: Dict):
    """将文字部分保存为独立 JSON 文件"""
    text_dir = output_dir / "text"
    text_dir.mkdir(parents=True, exist_ok=True)

    sections = {
        "abstract": result.get("abstract", ""),
        "introduction": result.get("introduction", ""),
        "body": result.get("body", ""),
        "conclusion": result.get("conclusion", ""),
    }

    for key, content in sections.items():
        if content:
            path = text_dir / f"{key}.json"
            path.write_text(json.dumps({"section": key, "content": content}, ensure_ascii=False, indent=2), encoding="utf-8")

    # 表格 + 参考文献
    if result.get("tables"):
        path = output_dir / "tables.json"
        # 只保留摘要信息，不存完整数据（太大）
        path.write_text(json.dumps([
            {"page": t["page"], "rows": t["rows"], "cols": t["cols"]} for t in result["tables"]
        ], ensure_ascii=False, indent=2), encoding="utf-8")

    if result.get("references"):
        path = text_dir / "references.json"
        path.write_text(json.dumps(result["references"], ensure_ascii=False, indent=2), encoding="utf-8")
