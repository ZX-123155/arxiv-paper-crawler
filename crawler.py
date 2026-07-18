"""
arXiv 论文爬虫：搜索 + 下载 PDF
==============================
提供函数：搜索 arXiv、获取元数据、下载 PDF
"""

import requests
import time
from pathlib import Path
from typing import List, Dict
from xml.etree import ElementTree as ET

ARXIV_API = "http://export.arxiv.org/api/query"


def search_papers(query: str, max_results: int = 10, random_page: bool = False) -> List[Dict]:
    """搜索 arXiv 论文，返回元数据列表
    
    Args:
        query: 搜索关键词
        max_results: 最大结果数
        random_page: True=跳过随机页（每次不同），False=从头开始
    """
    import random
    # 随机翻页 + 按提交日期排序 = 每次搜到不同论文
    start = random.randint(0, min(500, 1000)) if random_page else 0
    params = {
        "search_query": f"all:{query}",
        "start": start,
        "max_results": max_results,
        "sortBy": "submittedDate",      # 按提交日期排序（每天都有新论文）
        "sortOrder": "descending",
    }
    headers = {"User-Agent": "PaperCrawler/1.0 (research use)"}

    print(f"[crawler] 搜索: '{query}' (最多 {max_results} 篇)...")
    resp = requests.get(ARXIV_API, params=params, headers=headers, timeout=30)
    resp.raise_for_status()

    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "arxiv": "http://arxiv.org/schemas/atom",
    }
    root = ET.fromstring(resp.text)
    entries = root.findall("atom:entry", ns)

    papers = []
    for entry in entries:
        title_el = entry.find("atom:title", ns)
        title = " ".join(title_el.text.split()) if title_el is not None and title_el.text else ""

        summary_el = entry.find("atom:summary", ns)
        abstract = " ".join(summary_el.text.split()) if summary_el is not None and summary_el.text else ""

        authors = []
        for author_el in entry.findall("atom:author", ns):
            name_el = author_el.find("atom:name", ns)
            if name_el is not None and name_el.text:
                authors.append(name_el.text.strip())

        id_el = entry.find("atom:id", ns)
        arxiv_url = id_el.text.strip() if id_el is not None and id_el.text else ""
        # 提取纯 ID：去掉 URL 前缀和版本号
        raw_id = arxiv_url.split("/abs/")[-1]
        arxiv_id = raw_id.split("v")[0] if "v" in raw_id else raw_id

        published_el = entry.find("atom:published", ns)
        published = published_el.text[:10] if published_el is not None and published_el.text else ""
        year = published[:4] if published else "unknown"

        pdf_url = ""
        for link in entry.findall("atom:link", ns):
            if link.get("title") == "pdf":
                pdf_url = link.get("href", "")
                break
        if not pdf_url:
            pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"

        primary_el = entry.find("arxiv:primary_category", ns)
        category = primary_el.get("term", "") if primary_el is not None else ""

        papers.append({
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "arxiv_id": arxiv_id,
            "arxiv_url": arxiv_url,
            "pdf_url": pdf_url,
            "category": category,
            "published": published,
            "year": year,
        })

    print(f"[crawler] 找到 {len(papers)} 篇论文")
    return papers


def download_pdf(pdf_url: str, save_path: Path) -> bool:
    """下载一篇论文的 PDF"""
    if save_path.exists():
        print(f"      已存在，跳过")
        return True

    try:
        headers = {"User-Agent": "PaperCrawler/1.0 (research use)"}
        resp = requests.get(pdf_url, headers=headers, timeout=60)
        resp.raise_for_status()

        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_bytes(resp.content)
        return True
    except Exception as e:
        print(f"      下载失败: {e}")
        return False


def make_folder_name(index: int, paper: Dict) -> str:
    """生成文件夹名：index + 第一作者姓氏 + year"""
    idx = f"{index:02d}"
    author = paper["authors"][0].split()[-1] if paper["authors"] else "Unknown"
    year = paper.get("year", "unknown")
    return f"{idx}_{author}_{year}"
