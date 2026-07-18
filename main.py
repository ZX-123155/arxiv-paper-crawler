"""
arXiv 论文爬取 + 解析 + 组织 — 主入口
======================================
流程:
  1. 读取 _index.json 获取已下载的 arxiv_id
  2. 从"已下载数量"处开始搜索（相关度优先，自动跳过重复）
  3. 下载 PDF → 解析 → 保存到一个文件夹

策略: sortBy=relevance（相关度排序），每次跳过已下载的，不重复。
"""

from pathlib import Path
from crawler import search_papers, download_pdf, make_folder_name, load_downloaded_ids
from parser import extract_all
from organizer import save_metadata, save_abstract, save_summary, save_master_index

# 配置
QUERY = "robot learning"
MAX_PAPERS = 10
PAPERS_DIR = Path(__file__).parent / "papers"


def main():
    # ---- 读取已下载记录，跳过已下载的 ----
    downloaded = load_downloaded_ids(PAPERS_DIR)
    skip_count = len(downloaded)

    print("=" * 60)
    print("arXiv 论文爬取 + 解析工具")
    print("=" * 60)
    print(f"搜索关键词: {QUERY}")
    if skip_count > 0:
        print(f"已下载: {skip_count} 篇，从第 {skip_count+1} 篇继续")
    print(f"本次获取: {MAX_PAPERS} 篇")
    print()

    # ---- 搜索（相关度排序，跳过已下载的） ----
    papers = search_papers(QUERY, max_results=MAX_PAPERS, skip=skip_count)

    if not papers:
        print("未找到新论文（可能全部已下载）")
        return

    # ---- 逐篇下载 + 解析 + 保存 ----
    all_results = []

    for i, paper in enumerate(papers, 1):
        paper["index"] = skip_count + i  # 全局序号

        folder_name = make_folder_name(skip_count + i, paper)
        paper_dir = PAPERS_DIR / folder_name
        paper_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n{'─'*50}")
        print(f"[{skip_count + i}] {paper['title'][:60]}...")
        print(f"      文件夹: {folder_name}")

        # 下载 PDF
        pdf_path = paper_dir / "paper.pdf"
        if not download_pdf(paper["pdf_url"], pdf_path):
            print(f"      跳过（下载失败）")
            continue

        # 解析 PDF
        parse_result = extract_all(pdf_path, paper_dir)

        # 保存元数据
        save_metadata(paper_dir, paper)
        save_abstract(paper_dir, paper["abstract"])
        save_summary(paper_dir, paper, parse_result)

        all_results.append({
            "folder_name": folder_name,
            "metadata": paper,
            "parse_result": parse_result,
        })

        print(f"      ✅ 完成 — {len(parse_result.get('images',[]))} 张图, "
              f"{len(parse_result.get('tables',[]))} 个表格, "
              f"{len(parse_result.get('references',[]))} 条参考文献")

    # ---- 总索引 ----
    save_master_index(PAPERS_DIR, all_results, append=True)

    total = skip_count + len(all_results)
    print(f"\n{'='*60}")
    print(f"完成！累计已下载 {total} 篇论文")
    print(f"输出目录: {PAPERS_DIR}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
