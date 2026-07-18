"""文件组织器：一篇论文一个文件夹，保存元数据和解析结果"""

import json
from pathlib import Path
from typing import Dict
from datetime import datetime


def save_metadata(paper_dir: Path, metadata: Dict):
    meta = {
        "title": metadata.get("title", ""),
        "authors": metadata.get("authors", []),
        "arxiv_id": metadata.get("arxiv_id", ""),
        "arxiv_url": metadata.get("arxiv_url", ""),
        "pdf_url": metadata.get("pdf_url", ""),
        "category": metadata.get("category", ""),
        "published": metadata.get("published", ""),
        "year": metadata.get("year", ""),
        "crawled_at": datetime.now().isoformat(),
    }
    (paper_dir / "paper.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def save_abstract(paper_dir: Path, abstract: str):
    (paper_dir / "abstract.json").write_text(
        json.dumps({"abstract": abstract}, ensure_ascii=False, indent=2), encoding="utf-8")


def save_summary(paper_dir: Path, metadata: Dict, parse_result: Dict):
    summary = {
        "index": paper_dir.name.split("_")[0],
        "title": metadata.get("title", ""),
        "authors": metadata.get("authors", []),
        "year": metadata.get("year", ""),
        "arxiv_id": metadata.get("arxiv_id", ""),
        "abstract_length": len(metadata.get("abstract", "")),
        "text_length": parse_result.get("full_text_length", 0),
        "tables_count": len(parse_result.get("tables", [])),
        "images_count": len(parse_result.get("images", [])),
        "references_count": len(parse_result.get("references", [])),
        "crawled_at": datetime.now().isoformat(),
    }
    (paper_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def save_master_index(papers_dir: Path, all_results: list, append: bool = False):
    """保存总索引。append=True 时追加到已有索引后面，不会覆盖。"""
    new_entries = []
    for item in all_results:
        meta = item["metadata"]
        parse = item.get("parse_result", {})
        new_entries.append({
            "folder": item["folder_name"],
            "title": meta.get("title", ""),
            "authors": meta.get("authors", []),
            "year": meta.get("year", ""),
            "arxiv_id": meta.get("arxiv_id", ""),
            "images": len(parse.get("images", [])),
            "tables": len(parse.get("tables", [])),
            "references": len(parse.get("references", [])),
        })

    if append:
        index_path = papers_dir / "_index.json"
        old_entries = []
        if index_path.exists():
            try:
                old_entries = json.loads(index_path.read_text("utf-8"))
            except Exception:
                pass
        all_entries = old_entries + new_entries
    else:
        all_entries = new_entries

    path = papers_dir / "_index.json"
    path.write_text(json.dumps(all_entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[done] 总索引: {path} ({len(all_entries)} 篇)")
