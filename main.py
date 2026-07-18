"""
arXiv 论文爬取 + 解析 + 组织 — 主入口
======================================
流程：
  1. search_papers()            → 搜索 arXiv，获取 10 篇论文元数据
  2. download_pdf()             → 下载每篇 PDF
  3. extract_all()              → 解析 PDF（标题/摘要/正文/图片/表格/参考文献）
  4. save_metadata / save_abstract / save_summary → 保存到独立文件夹
  5. save_master_index()        → 生成总索引

输出结构：
  papers/
    _index.json                 ← 所有论文的总索引
    01_Author_2023/
      paper.json               ← 元数据
      abstract.json            ← 摘要
      summary.json             ← 统计信息
      text/                    ← 各章节 JSON
        abstract.json
        introduction.json
        body.json
        conclusion.json
        references.json
      images/                  ← 提取的图片
      tables.json              ← 表格摘要
      paper.pdf                ← 原始 PDF
"""

import sys
from pathlib import Path
from crawler import search_papers, download_pdf, make_folder_name
from parser import extract_all
from organizer import save_metadata, save_abstract, save_summary, save_master_index

# 配置
# 关键词池：每次随机选一个，保证次次不同
QUERY_POOL = [
    "robot learning manipulation",
    "reinforcement learning robotics",
    "SLAM visual odometry",
    "computer vision object detection",
    "imitation learning robot",
    "motion planning autonomous",
    "deep learning point cloud",
    "sensor fusion IMU",
    "grasping manipulation robot",
    "human robot interaction",
]
QUERY = QUERY_POOL[0]   # 默认用第一个，运行时随机切换
MAX_PAPERS = 10
RANDOM_PAGE = True
PAPERS_DIR = Path(__file__).parent / "papers"


def main():
    import random
    query = random.choice(QUERY_POOL) if RANDOM_PAGE else QUERY
    papers = search_papers(query, max_results=MAX_PAPERS, random_page=RANDOM_PAGE)
    print("=" * 60)
    print("arXiv 论文爬取 + 解析工具")
    print("=" * 60)
    print(f"搜索关键词: {query}")
    print(f"输出目录: {PAPERS_DIR}")
    print()

    # ---- Step 1: 搜索论文 ----
    papers = search_papers(QUERY, max_results=MAX_PAPERS, random_page=RANDOM_PAGE)

    if not papers:
        print("未找到论文，退出")
        return

    # ---- Step 2-4: 逐篇下载 + 解析 + 保存 ----
    all_results = []

    for i, paper in enumerate(papers, 1):
        folder_name = make_folder_name(i, paper)
        paper_dir = PAPERS_DIR / folder_name
        paper_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n{'─'*50}")
        print(f"[{i}/{len(papers)}] {paper['title'][:60]}...")
        print(f"      文件夹: {folder_name}")

        # 2. 下载 PDF
        pdf_path = paper_dir / "paper.pdf"
        if not download_pdf(paper["pdf_url"], pdf_path):
            print(f"      跳过（下载失败）")
            continue

        # 3. 解析 PDF
        parse_result = extract_all(pdf_path, paper_dir)

        # 4. 保存元数据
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

    # ---- Step 5: 总索引 ----
    save_master_index(PAPERS_DIR, all_results)

    print(f"\n{'='*60}")
    print(f"完成！成功处理 {len(all_results)}/{len(papers)} 篇论文")
    print(f"输出目录: {PAPERS_DIR}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
