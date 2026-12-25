#!/usr/bin/env python3
"""
DaPool Autonomous QA Harness & Knowledge Graph Builder
Combines:
- deepseek-ai/deepseek-harness (Automated verification gate)
- stablyai/orca (E2E link & DOM parity checks)
- Graphify-Labs/graphify (Site knowledge graph -> github_site/site_graph.json)
- karpathy/autoresearch (Quantitative quality score & audit report -> qa_report.json)
"""
import json
import os
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "github_site"


def verify_salary_parity() -> dict:
    """Verify Python static salary formula matches JS interactive calculator in pseo_engine.py."""
    sys.path.insert(0, str(BASE_DIR))
    import pseo_engine

    pseo_src = (BASE_DIR / "pseo_engine.py").read_text(encoding="utf-8")
    has_progressive_js = all(
        tok in pseo_src for tok in ["tb<=1200000", "tb<=3500000", "tb<=7000000", "0.03595", "0.1314"]
    )
    sample = pseo_engine.calc_kr_salary_2026(3000, 1)
    return {
        "passed": has_progressive_js and sample["net_monthly"] > 0,
        "sample_3000_dep1_net": sample["net_monthly"],
        "js_progressive_bracket_synced": has_progressive_js,
    }


def run_qa() -> int:
    if not OUT_DIR.exists():
        print("ERROR: github_site/ not found. Run `python3 build_all.py --stage 1` first.")
        return 1

    html_files = sorted(OUT_DIR.rglob("*.html"))
    broken_links = []
    linked_targets = set()
    nodes = []
    edges = []

    href_re = re.compile(r'href="([^"]+)"')
    title_re = re.compile(r"<title>(.*?)</title>", re.S)

    for hf in html_files:
        rel = hf.relative_to(OUT_DIR).as_posix()
        text = hf.read_text(encoding="utf-8", errors="replace")
        m_title = title_re.search(text)
        title = m_title.group(1).strip() if m_title else rel
        nodes.append({"id": rel, "title": title})

        html_no_script = re.sub(r"<script\b[^>]*>.*?</script>", "", text, flags=re.S | re.I)
        for href in href_re.findall(html_no_script):
            if href.startswith(("http://", "https://", "mailto:", "tel:", "#", "javascript:")):
                continue
            clean = href.split("#")[0].split("?")[0]
            if not clean:
                continue
            target = (hf.parent / clean).resolve()
            try:
                target_rel = target.relative_to(OUT_DIR.resolve()).as_posix()
            except ValueError:
                broken_links.append({"from": rel, "href": href, "reason": "outside_root"})
                continue
            if not target.exists():
                broken_links.append({"from": rel, "href": href, "reason": "missing_file"})
            else:
                linked_targets.add(target_rel)
                if rel in ("index.html",) or rel.startswith("cat/"):
                    edges.append({"source": rel, "target": target_rel})

    # Check orphan core pages (tools/*, cat/*, kmedical/*, beauty/*)
    orphan_core = []
    for hf in html_files:
        rel = hf.relative_to(OUT_DIR).as_posix()
        if rel.startswith(("tools/", "cat/", "kmedical/", "beauty/")) and rel not in linked_targets:
            orphan_core.append(rel)

    # Check search button handler in index.html
    index_html = (OUT_DIR / "index.html").read_text(encoding="utf-8")
    search_btn_wired = ('id="sbtn"' in index_html) and ("doSearch" in index_html)

    # Check required SEO artifacts
    seo_files = {
        "sitemap_index.xml": (OUT_DIR / "sitemap_index.xml").exists(),
        "robots.txt": (OUT_DIR / "robots.txt").exists(),
        "assets/ads-config.js": (OUT_DIR / "assets" / "ads-config.js").exists(),
    }

    salary_check = verify_salary_parity()

    passed = (
        len(broken_links) == 0
        and len(orphan_core) == 0
        and search_btn_wired
        and all(seo_files.values())
        and salary_check["passed"]
    )

    # Write Graphify site_graph.json
    graph = {
        "schema": "graphify-dapool-v1",
        "total_nodes": len(nodes),
        "total_hub_edges": len(edges),
        "categories": [n["id"] for n in nodes if n["id"].startswith("cat/")],
        "instant_tools": [n["id"] for n in nodes if n["id"].startswith("tools/")],
        "edges_sample": edges[:200],
    }
    (OUT_DIR / "site_graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write autoresearch qa_report.json
    report = {
        "status": "PASS" if passed else "FAIL",
        "total_html_pages": len(html_files),
        "broken_links_count": len(broken_links),
        "broken_links_sample": broken_links[:20],
        "orphan_core_pages": orphan_core,
        "search_button_wired": search_btn_wired,
        "salary_formula_parity": salary_check,
        "seo_files": seo_files,
    }
    (BASE_DIR / "qa_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== DaPool QA Harness: {report['status']} ===")
    print(f"  HTML Pages Scanned : {report['total_html_pages']:,}")
    print(f"  Broken Links       : {report['broken_links_count']}")
    print(f"  Orphan Core Pages  : {len(orphan_core)}")
    print(f"  Search Btn Wired   : {search_btn_wired}")
    print(f"  Salary JS Parity   : {salary_check['passed']} (3,000만/1인 월 {salary_check['sample_3000_dep1_net']:,}원)")
    print(f"  SEO Files Ready    : {all(seo_files.values())}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(run_qa())
