#!/usr/bin/env python3
"""
AI-HUB V2 Production Master Builder
- Imports real mathematical 10-category pSEO engine (pseo_engine.py: 10,634 real interactive pages, ZERO dummy pages)
- Auto-parses public exam PDFs from exams_pdf/ (1-col & _2col + optional .csv answer keys)
- Builds full OMR + Timer + Wrong-Note CBT mock tests AND individual SEO question pages with JSON-LD
- Generates 2026 K-Medical EN/ZH pages + AdSense trust pages (about.html, privacy.html, contact.html)
- Injects central assets/ads-config.js (1-file ad switch; completely hidden when empty) + 1-line contact email bar
- Supports 3-stage rollout (--stage 1 | 2 | 3) and --dry-run
"""

import argparse
import csv
import html
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pseo_engine
import exam_catalog
import global_7lang_engine

try:
    import pdfplumber
except ImportError:
    pdfplumber = None
try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

BASE_DIR = Path(__file__).resolve().parent
CFG_PATH = BASE_DIR / "site_config.json"
PDF_DIR = BASE_DIR / "exams_pdf"
OUT_DIR = BASE_DIR / "github_site"

CIRCLE_MAP = {"①": 1, "②": 2, "③": 3, "④": 4, "⑤": 5}
Q_START_RE = re.compile(r"^(?:문\s*|\[?문\s*)?(\d{1,4})\s*[\.\)\]]\s*(.+)$")
CHOICE_RE = re.compile(r"([①②③④⑤])\s*")
ANS_RE = re.compile(r"(?:정답|답|Answer|答案)\s*[:：]?\s*([①②③④⑤1-5])", re.I)
EXP_RE = re.compile(r"(?:해설|풀이|Explanation|解析)\s*[:：]\s*(.+)", re.I)
IMG_HINT_RE = re.compile(r"(다음\s*그림|아래\s*그림|사진|표지판|다음\s*표|그래프)")

esc = lambda s: html.escape(str(s), quote=True)

CSS = """
:root{--bg:#f8fafc;--card:#fff;--ink:#0f172a;--muted:#475569;--brand:#2563eb;--ok:#15803d;--bad:#b91c1c;--line:#e2e8f0}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink);line-height:1.6}
a{color:inherit;text-decoration:none}
.top{background:#fff;border-bottom:1px solid var(--line);padding:12px 18px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
.top-nav{display:flex;gap:14px;flex-wrap:wrap;font-size:13.5px;font-weight:700;color:#334155}
.top-nav a:hover{color:var(--brand)}
main{max-width:980px;margin:24px auto;padding:0 16px 36px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;margin-bottom:16px}
.badge{display:inline-block;background:#eff6ff;color:#1d4ed8;font-size:12px;font-weight:700;padding:3px 10px;border-radius:99px;margin-bottom:8px}
h1{margin:0 0 8px;font-size:23px;line-height:1.3}
h2{margin:0 0 10px;font-size:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}
.tile{display:block;background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px;transition:.15s}
.tile:hover{border-color:var(--brand);transform:translateY(-2px)}
.kpi{background:#f1f5f9;border-left:4px solid var(--brand);padding:14px 16px;border-radius:10px;margin:14px 0}
.kpi-val{font-size:26px;font-weight:800;color:var(--brand)}
.kpi-sub{font-size:13px;color:var(--muted);margin-top:4px}
table{width:100%;border-collapse:collapse;margin-top:10px;font-size:14px}
th,td{padding:9px 12px;border-bottom:1px solid var(--line);text-align:left}
th{background:#f8fafc;color:var(--muted);font-weight:600;width:44%}
.ad-container{margin:16px 0;display:none}
.ad-container.active{display:block}
.opt{display:block;width:100%;text-align:left;padding:11px 14px;margin-top:8px;border-radius:10px;border:1px solid #cbd5e1;background:#fff;cursor:pointer;font-size:14.5px;font-weight:600}
.opt.sel{background:#dbeafe;border-color:var(--brand)}
.opt.ok{background:#dcfce7;border-color:#16a34a;color:#14532d}
.opt.ng{background:#fee2e2;border-color:#dc2626;color:#7f1d1d}
.btn{padding:9px 14px;border-radius:9px;border:1px solid #cbd5e1;background:#fff;font-weight:700;cursor:pointer;font-size:13.5px}
.btn.primary{background:var(--brand);color:#fff;border-color:var(--brand)}
.btn.active{background:#0f172a;color:#fff;border-color:#0f172a}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between}
.omr{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.omr button{min-width:34px;padding:5px 7px;font-size:12px;border-radius:7px;border:1px solid #cbd5e1;background:#fff;cursor:pointer}
.omr button.ok{background:#dcfce7;border-color:#16a34a}
.omr button.ng{background:#fee2e2;border-color:#dc2626}
.omr button.done{background:#dbeafe;border-color:var(--brand)}
.exp{margin-top:12px;padding:12px 14px;border-radius:10px;background:#f1f5f9;font-size:14px}
.widget-box{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
input,select{padding:9px 11px;border-radius:8px;border:1px solid #cbd5e1;font-size:14px}
.out-box{margin-top:12px;padding:12px;background:#ecfeff;border:1px solid #a5f3fc;border-radius:8px;font-weight:700;color:#155e75}
.links{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.links a{background:#f1f5f9;padding:6px 10px;border-radius:8px;font-size:13px;color:#1e293b}
.contact-bar{max-width:980px;margin:0 auto 28px;padding:12px 16px;background:#fff;border:1px solid var(--line);border-radius:12px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;font-size:13px;color:var(--muted)}
.contact-bar a{color:var(--brand);font-weight:700}
canvas{max-width:100%;border:1px solid var(--line);border-radius:8px;margin-top:10px}

/* Stripe/Mercury Fintech Polish (from awesome-design-md) */
:root{--ink:#0A2540;--bg:#F6F9FC;--card:#FFFFFF;--line:#E3E8EE;--pri:#2563EB;--muted:#425466}
body{background:var(--bg);color:var(--ink);font-feature-settings:"tnum" 1;font-variant-numeric:tabular-nums}
.top{background:#0B1120;color:#F8FAFC;border-bottom:1px solid #1E293B}
.top a,.top strong{color:#F8FAFC}
.card{border-radius:14px;border:1px solid var(--line);box-shadow:0 2px 8px rgba(10,37,64,.04)}
.tile{border-radius:12px;border:1px solid var(--line);transition:transform .15s ease,box-shadow .15s ease,border-color .15s ease}
.tile:hover{transform:translateY(-2px);border-color:#CBD5E1;box-shadow:0 8px 20px rgba(10,37,64,.08)}
.kpi-val,td,th{font-variant-numeric:tabular-nums}
"""

BUILTIN_EXAMS = [
    {
        "slug": "driver-ko", "lang": "ko",
        "title": "운전면허 학과시험 무료 CBT (한국어)",
        "source": "도로교통공단 안전운전 통합민원 (공공누리 제1유형 · 기본 샘플)",
        "questions": [
            {"number": 1, "question": "어린이 보호구역(스쿨존)의 기본 법정 제한속도로 옳은 것은?", "choices": ["시속 20km 이하", "시속 30km 이하", "시속 50km 이하", "시속 60km 이하"], "answer": 2, "explanation": "도로교통법상 어린이 보호구역의 기본 통행속도는 시속 30km 이하입니다."},
            {"number": 2, "question": "황색 점멸신호가 켜진 교차로를 통과할 때 올바른 운전 방법은?", "choices": ["무조건 일시정지 후 출발", "다른 교통과 안전표지에 주의하며 서행", "속도를 높여 신속히 통과", "경적을 울리며 진입"], "answer": 2, "explanation": "황색 점멸은 서행 주의, 적색 점멸은 일시정지 후 안전 확인 출발입니다."},
            {"number": 3, "question": "고속도로에서 고장으로 정차했을 때 2차 사고 예방을 위한 최우선 조치는?", "choices": ["차량 안에서 견인차 대기", "비상등 점등 후 가드레일 밖 안전지대 대피", "차로 중앙에서 수신호", "보닛만 열고 차 옆 대기"], "answer": 2, "explanation": "비상등·트렁크 개방 후 신속히 가드레일 밖 안전지대로 대피해야 합니다."},
        ],
    },
    {
        "slug": "driver-en", "lang": "en",
        "title": "Korean Driving License CBT (English)",
        "source": "KoROAD Public Question Bank Structure (Starter Set)",
        "questions": [
            {"number": 1, "question": "What is the standard legal speed limit in a Korean School Zone?", "choices": ["20 km/h or less", "30 km/h or less", "50 km/h or less", "60 km/h or less"], "answer": 2, "explanation": "Korean traffic law sets the standard School Zone speed limit at 30 km/h."},
            {"number": 2, "question": "How should you pass an intersection with a flashing yellow signal?", "choices": ["Always make a full stop first", "Slow down and watch carefully for other traffic", "Accelerate quickly", "Honk and enter"], "answer": 2, "explanation": "Flashing yellow requires slowing down with caution; flashing red requires a full stop."},
        ],
    },
    {
        "slug": "driver-zh", "lang": "zh",
        "title": "韩国驾照笔试免费 CBT 题库（中文）",
        "source": "韩国道路交通公团公开题库结构（示例题组）",
        "questions": [
            {"number": 1, "question": "韩国儿童保护区（学校区域）的法定基本限速是多少？", "choices": ["时速20公里以下", "时速30公里以下", "时速50公里以下", "时速60公里以下"], "answer": 2, "explanation": "根据韩国道路交通法，儿童保护区基本限速为时速30公里以下。"},
            {"number": 2, "question": "通过闪烁黄灯信号的十字路口时，正确的驾驶方式是？", "choices": ["必须完全停车后再起步", "注意周边车辆与交通标志，减速慢行", "加速快速通过", "鸣笛直接驶入"], "answer": 2, "explanation": "黄灯闪烁表示减速注意安全；红灯闪烁则需先停车确认安全后再通行。"},
        ],
    },
    {
        "slug": "gongmuwon-sample", "lang": "ko",
        "title": "공무원 · 국가자격증 공공 기출 CBT",
        "source": "인사혁신처 사이버국가고시센터 형식 (exams_pdf/ 폴더에 PDF 투입 시 자동 확장)",
        "questions": [
            {"number": 1, "question": "행정법상 신뢰보호의 원칙이 적용되기 위한 요건에 해당하지 않는 것은?", "choices": ["행정청의 공적 견해표명", "관계인의 귀책사유 없음", "견해표명에 따른 처리행위", "행정청의 고의적 불법행위"], "answer": 4, "explanation": "신뢰보호 원칙은 선행조치·보호가치·처리행위·인과관계 등을 요건으로 합니다."},
            {"number": 2, "question": "헌법 제37조 제2항 기본권 제한의 목적에 해당하지 않는 것은?", "choices": ["국가안전보장", "질서유지", "공공복리", "행정편의"], "answer": 4, "explanation": "국가안전보장·질서유지·공공복리를 위하여 필요한 경우에 한해 법률로 제한할 수 있습니다."},
        ],
    },
]


def load_cfg() -> dict:
    return json.loads(CFG_PATH.read_text(encoding="utf-8"))


def parse_pdf_exam(pdf_path: Path) -> Tuple[Optional[dict], List[dict]]:
    two_col = "_2col" in pdf_path.stem.lower()
    text = ""
    if pdfplumber is not None:
        with pdfplumber.open(str(pdf_path)) as pdf:
            chunks = []
            for p in pdf.pages:
                if two_col:
                    w, h = p.width, p.height
                    chunks.append((p.crop((0, 0, w / 2, h)).extract_text() or "") + "\n" + (p.crop((w / 2, 0, w, h)).extract_text() or ""))
                else:
                    chunks.append(p.extract_text() or "")
            text = "\n".join(chunks)
    elif PdfReader is not None:
        text = "\n".join((p.extract_text() or "") for p in PdfReader(str(pdf_path)).pages)
    else:
        return None, []

    ext_ans: Dict[int, Tuple[int, str]] = {}
    csv_path = pdf_path.with_suffix(".csv")
    if csv_path.exists():
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                ns = (row.get("number") or row.get("문항") or "").strip()
                as_ = (row.get("answer") or row.get("정답") or "").strip()
                ex = (row.get("explanation") or row.get("해설") or "").strip()
                if ns and as_:
                    num = int(re.sub(r"\D", "", ns))
                    ans = CIRCLE_MAP[as_] if as_ in CIRCLE_MAP else int(re.sub(r"\D", "", as_))
                    ext_ans[num] = (ans, ex)

    blocks, cur_num, cur_lines = [], None, []
    for ln in [x.strip() for x in text.splitlines() if x.strip()]:
        m = Q_START_RE.match(ln)
        if m:
            if cur_num is not None:
                blocks.append((cur_num, cur_lines))
            cur_num, cur_lines = int(m.group(1)), [m.group(2).strip()]
        elif cur_num is not None:
            cur_lines.append(ln)
    if cur_num is not None:
        blocks.append((cur_num, cur_lines))

    qs, warns = [], []
    for num, bl in blocks:
        ans, exps, body = None, [], []
        for ln in bl:
            am, em = ANS_RE.search(ln), EXP_RE.search(ln)
            if am and not any(c in ln[:3] for c in "①②③④⑤"):
                tok = am.group(1)
                ans = CIRCLE_MAP[tok] if tok in CIRCLE_MAP else int(tok)
                if em:
                    exps.append(em.group(1).strip())
                continue
            if em:
                exps.append(em.group(1).strip())
                continue
            body.append(ln)
        parts = CHOICE_RE.split(" ".join(body))
        q_txt = parts[0].strip()
        choices = [parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)]
        exp = " ".join(exps).strip()
        if num in ext_ans:
            ans = ext_ans[num][0]
            if ext_ans[num][1]:
                exp = ext_ans[num][1]
        flags = []
        if len(choices) < 4:
            flags.append(f"choices={len(choices)}")
        if not ans:
            flags.append("missing_answer")
        if IMG_HINT_RE.search(q_txt):
            flags.append("possible_image_question")
        if flags:
            warns.append({"file": pdf_path.name, "number": num, "flags": flags, "preview": q_txt[:60]})
        if len(choices) >= 2 and ans:
            qs.append({"number": num, "question": q_txt, "choices": choices, "answer": ans, "explanation": exp})

    if not qs:
        return None, warns
    stem_l = pdf_path.stem.lower()
    lang = "en" if ("_en" in stem_l or "english" in stem_l) else ("zh" if ("_zh" in stem_l or "chinese" in stem_l) else "ko")
    cat_map = [
        (("driving", "운전", "면허"), "운전면허", {"ko": "운전면허 1·2종 학과시험 CBT", "en": "Korean Driving License CBT (EN)", "zh": "韩国驾照学科笔试 CBT (中文)"}),
        (("gongmuwon", "공무원", "행정", "헌법"), "공무원", {"ko": "9급 국가공무원 공통 CBT"}),
        (("history", "한국사"), "한국사", {"ko": "한국사능력검정시험 심화 CBT"}),
        (("comhwal", "eip", "it_", "정보처리", "컴활"), "IT·컴활", {"ko": "정보처리기사 · 컴활 핵심 CBT"}),
        (("realtor", "공인중개사", "부동산"), "공인중개사", {"ko": "공인중개사 1·2차 핵심 CBT"}),
        (("tech", "전기", "안전", "지게차", "기능사", "기사"), "국가기술", {"ko": "국가기술자격 (전기·산업안전·지게차) CBT"}),
        (("caregiver", "welfare", "요양", "사회복지"), "보건·복지", {"ko": "요양보호사 · 사회복지사 CBT"}),
        (("insurance", "보험", "설계사"), "보험설계사", {"ko": "보험설계사 (생명·손해·제3보험) CBT"}),
        (("topik", "토픽"), "TOPIK", {"ko": "TOPIK 한국어능력시험 CBT"}),
    ]
    category, nice_title = "기타 종목", f"{pdf_path.stem} CBT"
    for keys, cname, titles in cat_map:
        if any(k in stem_l for k in keys):
            category = cname
            nice_title = titles.get(lang) or titles.get("ko") or nice_title
            break
    slug = re.sub(r"[^a-z0-9가-힣_-]+", "-", stem_l).strip("-")
    return {"slug": slug, "lang": lang, "category": category, "title": nice_title, "source": f"{pdf_path.name}", "questions": qs}, warns


def write_ads_js(cfg: dict):
    js = f"""// 1파일 중앙 광고 제어 — adsense_client를 채워 GitHub에 올리면 전 페이지에 자동 반영 (비어 있으면 화면에 아무 박스도 표시 안 됨)
window.SITE_ADS = {{
  client: {json.dumps(cfg.get("adsense_client", ""))},
  slots: {{
    top: {json.dumps(cfg.get("adsense_slot_top", ""))},
    mid: {json.dumps(cfg.get("adsense_slot_mid", ""))},
    bottom: {json.dumps(cfg.get("adsense_slot_bottom", ""))}
  }},
  // 나중에 카테고리별 직접 배너를 붙일 때 해당 키에 HTML만 넣으면 즉시 반영 (비어 있으면 애드센스 자동 표시)
  categoryBanners: {{
    exams: "",
    finance: "",
    life: "",
    medical: "",
    beauty: "",
    global: ""
  }},
  zhPromoHtml: {json.dumps(cfg.get("zh_promo_html", ""))}
}};
(function(){{
  const cfg = window.SITE_ADS;
  const lang = (document.documentElement.lang || 'ko').toLowerCase();
  const els = document.querySelectorAll('.ad-container[data-slot]');
  const pageCat = (document.body.dataset.cat || '').toLowerCase();
  if (pageCat && cfg.categoryBanners && cfg.categoryBanners[pageCat]) {{
    els.forEach(el => {{ el.innerHTML = cfg.categoryBanners[pageCat]; el.classList.add('active'); }});
    return;
  }}
  if (lang.startsWith('zh') && cfg.zhPromoHtml) {{
    els.forEach(el => {{ el.innerHTML = cfg.zhPromoHtml; el.classList.add('active'); }});
    return;
  }}
  if (!cfg.client) return;
  const s = document.createElement('script');
  s.async = true;
  s.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + encodeURIComponent(cfg.client);
  s.crossOrigin = 'anonymous';
  document.head.appendChild(s);
  els.forEach(el => {{
    const slotId = cfg.slots[el.dataset.slot];
    if (!slotId) return;
    el.innerHTML = '<ins class="adsbygoogle" style="display:block" data-ad-client="' + cfg.client + '" data-ad-slot="' + slotId + '" data-ad-format="auto" data-full-width-responsive="true"></ins>';
    el.classList.add('active');
    try {{ (window.adsbygoogle = window.adsbygoogle || []).push({{}}); }} catch(e) {{}}
  }});
}})();
"""
    p = OUT_DIR / "assets" / "ads-config.js"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(js, encoding="utf-8")


def contact_bar(cfg: dict, lang: str, depth: str) -> str:
    email = cfg.get("contact_email", "contact@ai-insurance.co.kr")
    lbl = "광고·제휴 및 문항 오류 제보" if lang == "ko" else ("Ads, Partnerships & Error Reports" if lang == "en" else "广告合作与内容纠错联系")
    return (
        f'<div class="contact-bar">'
        f'<span>{esc(lbl)}: <a href="mailto:{esc(email)}">{esc(email)}</a></span>'
        f'<span><a href="{depth}about.html">소개</a> · <a href="{depth}privacy.html">개인정보처리방침</a> · <a href="{depth}contact.html">문의</a></span>'
        f'</div>'
    )


def render_cbt_exam(exam: dict, cfg: dict) -> List[str]:
    slug, lang, qs = exam["slug"], exam["lang"], exam["questions"]
    base = cfg["github_pages_url"].rstrip("/")
    rel_urls = []
    exam_dir = OUT_DIR / "cbt" / slug
    exam_dir.mkdir(parents=True, exist_ok=True)

    q_json = json.dumps(qs, ensure_ascii=False).replace("</", "<\\/")
    q_links = "".join(f'<a href="q-{q["number"]:04d}.html">#{q["number"]}</a>' for q in qs[:80])
    cbt_html = f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(exam["title"])}</title>
<link rel="canonical" href="{esc(base)}/cbt/{esc(slug)}/index.html">
<style>{CSS}</style>
</head>
<body>
<div class="top">
  <div class="top-nav"><a href="../../index.html">← 전체 허브</a><span>{esc(exam["title"])}</span></div>
  <span class="badge" id="timerBadge">00:00</span>
</div>
<main>
  <div class="ad-container" data-slot="top"></div>
  <article class="card">
    <div class="bar" style="margin-bottom:10px">
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        <button id="mStudy" class="btn active" type="button">즉시 채점</button>
        <button id="mMock" class="btn" type="button">실전 모의고사</button>
        <button id="mWrong" class="btn" type="button">오답노트 (<span id="wCnt">0</span>)</button>
      </div>
      <span class="badge" id="scoreBadge">0 / {len(qs)}</span>
    </div>
    <h1>{esc(exam["title"])}</h1>
    <p style="font-size:12.5px;color:#64748b">출처: {esc(exam["source"])}</p>
    <div id="qBox"></div>
    <div class="bar" style="margin-top:14px">
      <button id="prevB" class="btn" type="button">← 이전</button>
      <button id="gradeB" class="btn primary" type="button" style="display:none">전체 채점</button>
      <button id="nextB" class="btn primary" type="button">다음 →</button>
    </div>
  </article>
  <div class="ad-container" data-slot="bottom"></div>
  <section class="card"><h2>OMR 빠른 이동</h2><div class="omr" id="omrBox"></div></section>
  <section class="card"><h2>문항별 개별 검색 페이지</h2><div class="links">{q_links}</div></section>
</main>
{contact_bar(cfg, lang, "../../")}
<script>
const ALL={q_json}, KEY='wrong_{esc(slug)}';
let mode='study', list=[...ALL], idx=0, picks={{}}, done=false, sec=0;
const loadW=()=>{{ try{{return new Set(JSON.parse(localStorage.getItem(KEY)||'[]'));}}catch(e){{return new Set();}} }};
const saveW=s=>{{ try{{localStorage.setItem(KEY,JSON.stringify([...s]));}}catch(e){{}} }};
let wSet=loadW();
setInterval(()=>{{ sec++; document.getElementById('timerBadge').textContent=String(Math.floor(sec/60)).padStart(2,'0')+':'+String(sec%60).padStart(2,'0'); }},1000);
function draw(){{
  document.getElementById('wCnt').textContent=wSet.size;
  let ok=0; list.forEach(q=>{{ if(picks[q.number]===q.answer)ok++; }});
  document.getElementById('scoreBadge').textContent=(mode==='mock'&&!done)?('응답 '+Object.keys(picks).length+'/'+list.length):('정답 '+ok+'/'+list.length);
  const box=document.getElementById('qBox');
  if(!list.length){{ box.innerHTML='<p>표시할 문항이 없습니다.</p>'; return; }}
  const q=list[idx], pk=picks[q.number], rev=(mode!=='mock'&&pk)||(mode==='mock'&&done);
  box.innerHTML='<p style="font-weight:700;font-size:17px">'+q.number+'. '+q.question+'</p><div id="opts"></div>'+(rev?'<div class="exp">'+(pk===q.answer?'정답! ':'오답 (정답: '+q.answer+'번) ')+(q.explanation||'')+'</div>':'');
  const oEl=document.getElementById('opts');
  q.choices.forEach((c,i)=>{{
    const n=i+1, b=document.createElement('button'); b.type='button'; b.className='opt'; b.textContent=['①','②','③','④','⑤'][i]+' '+c;
    if(rev){{ if(n===q.answer)b.classList.add('ok'); else if(n===pk)b.classList.add('ng'); }}
    else if(n===pk) b.classList.add('sel');
    b.addEventListener('click',()=>{{ if(mode==='mock'&&done)return; picks[q.number]=n; if(mode!=='mock'){{ if(n!==q.answer)wSet.add(q.number); else wSet.delete(q.number); saveW(wSet); }} draw(); }});
    oEl.appendChild(b);
  }});
  document.getElementById('gradeB').style.display=(mode==='mock'&&!done)?'inline-block':'none';
  const omr=document.getElementById('omrBox'); omr.innerHTML='';
  list.forEach((it,i)=>{{ const b=document.createElement('button'); b.type='button'; b.textContent=i+1; const p=picks[it.number]; if(p){{ b.className=(mode==='mock'&&!done)?'done':(p===it.answer?'ok':'ng'); }} b.addEventListener('click',()=>{{idx=i;draw();}}); omr.appendChild(b); }});
}}
function setM(m){{ mode=m; idx=0; picks={{}}; done=false; ['mStudy','mMock','mWrong'].forEach(id=>document.getElementById(id).classList.remove('active')); if(m==='study'){{document.getElementById('mStudy').classList.add('active');list=[...ALL];}} else if(m==='mock'){{document.getElementById('mMock').classList.add('active');list=[...ALL].sort(()=>Math.random()-0.5);}} else{{document.getElementById('mWrong').classList.add('active');list=ALL.filter(q=>wSet.has(q.number));}} draw(); }}
document.getElementById('mStudy').addEventListener('click',()=>setM('study'));
document.getElementById('mMock').addEventListener('click',()=>setM('mock'));
document.getElementById('mWrong').addEventListener('click',()=>setM('wrong'));
document.getElementById('prevB').addEventListener('click',()=>{{ if(idx>0){{idx--;draw();}} }});
document.getElementById('nextB').addEventListener('click',()=>{{ if(idx<list.length-1){{idx++;draw();}} }});
document.getElementById('gradeB').addEventListener('click',()=>{{ done=true; list.forEach(q=>{{ if(picks[q.number]&&picks[q.number]!==q.answer)wSet.add(q.number); }}); saveW(wSet); draw(); }});
draw();
</script>
<script src="../../assets/ads-config.js" defer></script>
</body></html>
"""
    (exam_dir / "index.html").write_text(cbt_html, encoding="utf-8")
    rel_urls.append(f"cbt/{slug}/index.html")

    for i, q in enumerate(qs):
        q_file = f"q-{q['number']:04d}.html"
        next_link = f"q-{qs[i+1]['number']:04d}.html" if i + 1 < len(qs) else "index.html"
        faq_ld = json.dumps({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q["question"], "acceptedAnswer": {"@type": "Answer", "text": q["explanation"] or f"정답: {q['answer']}번"}}]
        }, ensure_ascii=False)
        ch_html = "".join(f'<button class="opt" data-n="{ci+1}" type="button">{["①","②","③","④","⑤"][ci]} {esc(c)}</button>' for ci, c in enumerate(q["choices"]))
        pg = f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(exam["title"])} #{q["number"]} — {esc(q["question"][:42])}</title>
<meta name="description" content="{esc(q["question"])}">
<link rel="canonical" href="{esc(base)}/cbt/{esc(slug)}/{q_file}">
<script type="application/ld+json">{faq_ld}</script>
<style>{CSS}</style>
</head>
<body>
<div class="top"><div class="top-nav"><a href="index.html">← {esc(exam["title"])}</a><a href="../../index.html">전체 허브</a></div></div>
<main>
  <div class="ad-container" data-slot="top"></div>
  <article class="card">
    <span class="badge">문항 #{q["number"]}</span>
    <h1>{esc(q["question"])}</h1>
    <div id="opts">{ch_html}</div>
    <div id="exp" class="exp" style="display:none">{esc(q["explanation"] or "정답을 확인하세요.")}</div>
    <div style="margin-top:14px"><a class="btn primary" href="{next_link}">다음 문항 →</a></div>
  </article>
  <div class="ad-container" data-slot="bottom"></div>
</main>
{contact_bar(cfg, lang, "../../")}
<script>
const ANS={q["answer"]};
document.querySelectorAll('#opts .opt').forEach(b=>b.addEventListener('click',()=>{{
  const n=+b.dataset.n;
  document.querySelectorAll('#opts .opt').forEach(x=>{{ const xn=+x.dataset.n; if(xn===ANS)x.classList.add('ok'); else if(xn===n)x.classList.add('ng'); }});
  document.getElementById('exp').style.display='block';
}}));
</script>
<script src="../../assets/ads-config.js" defer></script>
</body></html>
"""
        (exam_dir / q_file).write_text(pg, encoding="utf-8")
        rel_urls.append(f"cbt/{slug}/{q_file}")
    return rel_urls


def render_trust_and_kmed_pages(cfg: dict) -> List[str]:
    email = cfg.get("contact_email", "contact@ai-insurance.co.kr")
    pages = [
        ("about.html", "서비스 소개", f"<h1>서비스 소개</h1><p>{esc(cfg['site_name'])}는 공공저작물(공공누리 제1유형) 기출문제 CBT와 일상·비즈니스 계산 도구를 100% 브라우저 로컬 환경(Zero-PII)에서 무료로 제공하는 정보 포털입니다.</p>"),
        ("privacy.html", "개인정보처리방침", f"<h1>개인정보처리방침</h1><p>본 사이트는 별도의 회원가입이나 로그인을 요구하지 않으며, 사용자가 도구에 입력하는 수치·텍스트·이미지를 외부 서버로 전송하거나 저장하지 않습니다. 오답노트 기능은 사용자 기기의 브라우저 로컬스토리지(localStorage)에만 저장됩니다.</p><p>광고 게재 시 Google AdSense 등 제3자 광고 사업자가 쿠키를 사용할 수 있으며, 문의는 <a href='mailto:{esc(email)}'>{esc(email)}</a>로 연락해 주세요.</p>"),
        ("contact.html", "문의 · 광고 제휴 · 오류 제보", f"<h1>문의 및 제보</h1><p>기출문제 오타·정답 오류 제보, 신규 기능 제안, 광고·제휴 문의는 아래 이메일로 보내주시면 확인 후 반영합니다.</p><div class='kpi'><div class='kpi-val'><a href='mailto:{esc(email)}'>{esc(email)}</a></div></div>"),
    ]
    urls = []
    for fname, title, body_html in pages:
        h = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} — {esc(cfg['site_name'])}</title><style>{CSS}</style></head><body><div class="top"><div class="top-nav"><a href="index.html">← 전체 허브</a><span>{esc(title)}</span></div></div><main><article class="card">{body_html}</article></main>{contact_bar(cfg, "ko", "")}</body></html>"""
        (OUT_DIR / fname).write_text(h, encoding="utf-8")
        urls.append(fname)

    # K-Medical EN/ZH guide
    kd = OUT_DIR / "kmedical"
    kd.mkdir(parents=True, exist_ok=True)
    khtml = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>2026 Korea Medical Cost &amp; Recovery Guide (EN / 中文)</title><style>{CSS}</style></head><body><div class="top"><div class="top-nav"><a href="../index.html">← Hub</a><span>2026 K-Medical (EN/中文)</span></div></div><main><div class="ad-container" data-slot="top"></div><article class="card"><span class="badge">2026 VERIFIED · VAT POLICY UPDATED</span><h1>2026 South Korea Medical Cost &amp; Stay Guide</h1><p><strong>2026 Tax Update:</strong> South Korea's 10% cosmetic medical VAT refund for foreign tourists ended on Dec 31, 2025. (2026最新提示：韩国针对外国游客的医美10%退税已于2025年12月31日结束。)</p><div class="grid"><div class="tile"><strong>Health Checkup / 体检</strong><p>$500–$1,500 · Stay 1–2d</p></div><div class="tile"><strong>Dermatology / 皮肤科</strong><p>$100–$3,500 · Stay 3–5d</p></div><div class="tile"><strong>Dental Implant / 种植牙</strong><p>$800–$1,500/tooth · Stay 5–7d</p></div><div class="tile"><strong>Rhinoplasty / 鼻综合</strong><p>$3,000–$7,000 · Stay 7–14d</p></div></div></article><div class="ad-container" data-slot="bottom"></div></main>{contact_bar(cfg, "en", "../")}<script>window.__dapoolSpeak=function(){{if(!("speechSynthesis" in window))return;window.speechSynthesis.cancel();const t=(document.querySelector("h1")?.textContent||"")+". "+(document.querySelector("article p")?.textContent||"");const u=new SpeechSynthesisUtterance(t);u.lang="ko-KR";window.speechSynthesis.speak(u);}};window.__dapoolShare=function(){{const txt="[다풀 DaPool] "+(document.querySelector("h1")?.textContent||document.title)+"\n"+location.href;if(navigator.clipboard){{navigator.clipboard.writeText(txt);}}else{{const a=document.createElement("textarea");a.value=txt;document.body.appendChild(a);a.select();document.execCommand("copy");a.remove();}}}};window.addEventListener("error",function(){{}});</script><script src="../assets/ads-config.js" defer></script></body></html>"""
    (kd / "index.html").write_text(khtml, encoding="utf-8")
    urls.append("kmedical/index.html")
    return urls


def render_real_pseo_page(spec: dict, siblings: List[dict], cfg: dict) -> str:
    lang = spec["lang"]
    base = cfg["github_pages_url"].rstrip("/")
    canonical = f'{base}/{spec["rel_path"]}'
    rows_html = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in spec["rows"])
    w_html, w_js = pseo_engine.render_widget(spec)
    sib_links = "".join(f'<a href="../../{esc(s["rel_path"])}">{esc(s["h1"])}</a>' for s in siblings[:6] if s["rel_path"] != spec["rel_path"])
    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(spec["title"])}</title>
<meta name="description" content="{esc(spec["desc"])}">
<link rel="canonical" href="{esc(canonical)}">
<style>{CSS}</style>
</head>
<body>
<div class="top"><div class="top-nav"><a href="../../index.html">← 전체 허브</a><span>{esc(spec["cat"].upper())}</span></div></div>
<main>
  <div class="ad-container" data-slot="top"></div>
  <article class="card">
    <span class="badge">{esc(spec["cat"].upper())} · {esc(lang.upper())}</span>
    <h1>{esc(spec["h1"])}</h1>
    <p>{esc(spec["desc"])}</p>
    <div class="kpi"><div class="kpi-val">{esc(spec["kpi_main"])}</div><div class="kpi-sub">{esc(spec["kpi_sub"])}</div></div>
    <table><tbody>{rows_html}</tbody></table>
  </article>
  <div class="ad-container" data-slot="mid"></div>
  <section class="card"><h2>Interactive Calculator (100% Local)</h2>{w_html}</section>
  <section class="card"><h2>Related Pages</h2><div class="links">{sib_links}</div></section>
  <div class="ad-container" data-slot="bottom"></div>
</main>
{contact_bar(cfg, lang, "../../")}
<script>{w_js}</script>
<script src="../../assets/ads-config.js" defer></script>
</body></html>
"""



MEDICAL_BEAUTY_PAGES = [
    ("kmedical/checkup.html", "medical", "2026 한국 종합·VIP 건강검진 가이드", "위·대장 내시경, MRI/CT 정밀검진 평균 비용($500~$1,500)과 1~2일 체류 일정 안내."),
    ("kmedical/dental.html", "medical", "2026 한국 치과 임플란트·크라운 안내", "임플란트 개당 평균 $800~$1,500, 1차 식립 기준 5~7일 체류 일정 및 사후관리 체크."),
    ("kmedical/veneers.html", "medical", "라미네이트 · 투명교정 · 치아미백 가이드", "시술별 내원 횟수, 심미 보철 기간 및 방문 전 체크리스트."),
    ("kmedical/eye.html", "medical", "스마일라식 · 라섹 · 렌즈삽입술(ICL) 비교", "정밀검사부터 수술·경과확인까지 2~3일 단기 방한 일정 안내."),
    ("kmedical/vat-2026.html", "medical", "2026 외국인 미용의료 부가세(VAT) 환급 종료 안내", "외국인 미용성형 부가세 10% 환급 특례는 2025년 12월 31일 종료되어 2026년부터 VAT 포함 기준으로 예산을 잡아야 합니다."),
    ("kmedical/visa.html", "medical", "외국인 의료관광 비자(C-3-3/G-1) & 서류 안내", "입국 전 준비 서류, 영문 진료기록 발급 및 해외여행자보험 확인 사항."),
    ("kmedical/oriental.html", "medical", "한방 추나 · 체질검진 · 도수치료 가이드", "단기 방한 방문객을 위한 한방·재활 프로그램 참고 안내."),
    ("beauty/rhinoplasty.html", "beauty", "2026 한국 코 성형 비용·회복 체류 가이드", "1차 코 성형 평균 $3,000~$7,000, 부목·실밥 제거 기준 7~14일 체류 권장."),
    ("beauty/eyes.html", "beauty", "눈 성형(매몰·절개·눈매교정) 비교 가이드", "수술 방식별 회복 기간과 실밥 제거(5~7일) 일정 안내."),
    ("beauty/contour.html", "beauty", "안면윤곽 · 리프팅(안면거상) 회복 타임라인", "부기 관리 및 14일 이상 체류 권장 체크리스트."),
    ("beauty/body.html", "beauty", "지방흡입 · 체형성형 시술 전후 체크리스트", "압박복 착용 기간과 항공기 탑승 권장 시점 안내."),
    ("beauty/lifting.html", "beauty", "울쎄라 · 써마지 · 인모드 리프팅 장비 비교", "피부과 리프팅 시술 평균 $100~$3,500, 3~5일 단기 방한 일정 안내."),
    ("beauty/skinbooster.html", "beauty", "리쥬란 · 쥬베룩 · 보톡스 · 필러 가이드", "시술별 특징, 다운타임 및 정품 인증 확인 포인트."),
    ("beauty/laser.html", "beauty", "피코토닝 · 기미 · 여드름 흉터 레이저 가이드", "시술 후 자외선 차단·재생 관리 수칙 안내."),
    ("beauty/kbeauty.html", "beauty", "K-뷰티 퍼스널컬러 · 헤드스파 · 쇼핑 가이드", "한·영·중 방문객용 K-뷰티 체험 코스 안내."),
    ("global/travel-kr.html", "global", "2026 방한 택스리펀 · 교통카드 · 환전 가이드", "인천공항~서울 이동, 일반 쇼핑 택스리펀 및 긴급 연락처 안내."),
]

def render_medical_beauty_and_cats(exams: List[dict], by_cat: Dict[str, List[dict]], cfg: dict, extra_specs: List[dict] = None, instant_tools: List[tuple] = None) -> List[str]:
    rels = []
    # Level-3 Medical/Beauty/Global guide pages
    for rel, bcat, title, summary in MEDICAL_BEAUTY_PAGES:
        p = OUT_DIR / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        h = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} — {esc(cfg["site_name"])}</title><style>{CSS}</style></head><body data-cat="{esc(bcat)}">
<div class="top"><div class="top-nav"><a href="../index.html">← 홈</a><a href="../cat/{esc(bcat)}.html">대분류 목록</a></div><strong>{esc(cfg["site_name"])}</strong></div>
<main><div class="ad-container" data-slot="top"></div>
<article class="card"><span class="badge">{esc(bcat.upper())}</span><h1>{esc(title)}</h1><p>{esc(summary)}</p>
<div class="kpi"><div class="kpi-sub">※ 본 페이지는 2026년 기준 일반 참고 정보이며, 제휴 및 배너 문의는 {esc(cfg.get("contact_email",""))}로 연락해 주세요.</div></div>
<div class="links"><button type="button" class="btn" onclick="window.__dapoolSpeak && window.__dapoolSpeak()">🔊 음성 브리핑</button><button type="button" class="btn" onclick="window.__dapoolShare && window.__dapoolShare()">📋 카톡 공유 복사</button><a href="../cat/{esc(bcat)}.html">← 같은 카테고리 전체 보기</a><a href="../index.html">홈으로</a></div>
</article><div class="ad-container" data-slot="bottom"></div></main>{contact_bar(cfg, "ko", "../")}<script src="../assets/ads-config.js" defer></script></body></html>"""
        p.write_text(h, encoding="utf-8")
        rels.append(rel)

    # Level-2 6 Big Category Hub pages
    cat_dir = OUT_DIR / "cat"
    cat_dir.mkdir(parents=True, exist_ok=True)
    def make_cat_page(slug, title, desc, tiles_html):
        h = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} — {esc(cfg["site_name"])}</title><style>{CSS}</style></head><body data-cat="{esc(slug)}">
<div class="top"><div class="top-nav"><a href="../index.html">← 다풀 홈</a><span>{esc(title)}</span></div><strong>{esc(cfg["site_name"])}</strong></div>
<main><div class="ad-container" data-slot="top"></div>
<section class="card"><span class="badge">{esc(title)}</span><h1>{esc(title)}</h1><p style="color:var(--muted)">{esc(desc)}</p><div class="grid">{tiles_html}</div></section>
<div class="ad-container" data-slot="bottom"></div></main>{contact_bar(cfg, "ko", "../")}<script src="../assets/ads-config.js" defer></script></body></html>"""
        (cat_dir / f"{slug}.html").write_text(h, encoding="utf-8")
        rels.append(f"cat/{slug}.html")

    extra_specs = extra_specs or []
    instant_tools = instant_tools or []
    loan_specs = [s for s in extra_specs if s["rel_path"].startswith("loan/")]
    realtor_specs = [s for s in extra_specs if s["rel_path"].startswith("realtor/")]
    bmi_specs = [s for s in extra_specs if s["rel_path"].startswith("health/")]

    make_cat_page("exams", "시험·자격증 CBT", f"12개 분야 {len(exams)}개 종목 무료 기출·예상 모의고사", "".join(f'<a class="tile" href="../cbt/{esc(e["slug"])}/index.html"><span class="badge">{esc(e.get("category","CBT"))} · {len(e["questions"])}문항</span><h3>{esc(e["title"])}</h3></a>' for e in exams))

    fin_cats = [c for c in pseo_engine.CATEGORIES if c[0] in ("salary", "excel_career", "study") and by_cat.get(c[0])]
    fin_tiles = "".join(f'<a class="tile" href="../{esc(by_cat[c[0]][0]["rel_path"])}"><span class="badge">{len(by_cat[c[0]]):,} pages</span><h3>{esc(c[1])}</h3></a>' for c in fin_cats)
    if loan_specs:
        fin_tiles += f'<a class="tile" href="../{esc(loan_specs[0]["rel_path"])}"><span class="badge">{len(loan_specs):,} pages</span><h3>대출이자 · 원리금균등 상환 계산기</h3></a>'
    if realtor_specs:
        fin_tiles += f'<a class="tile" href="../{esc(realtor_specs[0]["rel_path"])}"><span class="badge">{len(realtor_specs):,} pages</span><h3>부동산 중개보수(복비) 계산기</h3></a>'
    for fn, ttl, bcat, _, _ in instant_tools:
        if bcat == "finance":
            fin_tiles += f'<a class="tile" href="../tools/{esc(fn)}"><span class="badge">즉시 계산기</span><h3>{esc(ttl)}</h3></a>'
    make_cat_page("finance", "금융·세무·실무 계산기", "2026 연봉·4대보험·대출이자·부동산 중개보수·부가세·엑셀·NCS 실무 계산 도구", fin_tiles)

    life_cats = [c for c in pseo_engine.CATEGORIES if c[0] in ("unit", "sizing", "pet", "baby") and by_cat.get(c[0])]
    life_tiles = "".join(f'<a class="tile" href="../{esc(by_cat[c[0]][0]["rel_path"])}"><span class="badge">{len(by_cat[c[0]]):,} pages</span><h3>{esc(c[1])}</h3></a>' for c in life_cats)
    if bmi_specs:
        life_tiles += f'<a class="tile" href="../{esc(bmi_specs[0]["rel_path"])}"><span class="badge">{len(bmi_specs):,} pages</span><h3>BMI 체질량 · 기초대사량(BMR) 계산기</h3></a>'
    for fn, ttl, bcat, _, _ in instant_tools:
        if bcat == "life":
            life_tiles += f'<a class="tile" href="../tools/{esc(fn)}"><span class="badge">즉시 도구</span><h3>{esc(ttl)}</h3></a>'
    make_cat_page("life", "생활·변환 도구", "단위·사이즈·반려동물·임신육아·BMI·글자수·디데이·수면·비밀번호 도구", life_tiles)
    make_cat_page("medical", "K-메디컬 · 건강검진", "2026 한국 종합건강검진·치과·안과·부가세 정책 안내", '<a class="tile" href="../kmedical/index.html"><span class="badge">K-Medical 종합</span><h3>2026 K-메디컬 종합 허브 · 외국인 의료 안내</h3></a>' + "".join(f'<a class="tile" href="../{esc(r)}"><span class="badge">K-Medical</span><h3>{esc(t)}</h3></a>' for r, bc, t, _ in MEDICAL_BEAUTY_PAGES if bc == "medical"))
    make_cat_page("beauty", "성형 · 피부 · 뷰티", "2026 한국 성형·피부과 리프팅·레이저·K-뷰티 가이드", "".join(f'<a class="tile" href="../{esc(r)}"><span class="badge">Beauty</span><h3>{esc(t)}</h3></a>' for r, bc, t, _ in MEDICAL_BEAUTY_PAGES if bc == "beauty"))
    glob_cats = [c for c in pseo_engine.CATEGORIES if c[0] in ("timezone", "visa_photo", "kname") and by_cat.get(c[0])]
    glob_tiles = "".join(f'<a class="tile" href="../{esc(by_cat[c[0]][0]["rel_path"])}"><span class="badge">{len(by_cat[c[0]]):,} pages</span><h3>{esc(c[1])}</h3></a>' for c in glob_cats) + '<a class="tile" href="../global/travel-kr.html"><span class="badge">Travel</span><h3>2026 방한 택스리펀·교통·환전 가이드</h3></a>'
    make_cat_page("global", "글로벌 · 방한 · 여행", "세계 30도시 시차·50개국 비자사진·한글도장·방한 가이드", glob_tiles)
    return rels

def main():
    parser = argparse.ArgumentParser(description="AI-HUB V2 Production Master Builder")
    parser.add_argument("--stage", type=int, choices=[1, 2, 3], default=1, help="1: ~180p AdSense starter, 2: ~2,500p growth, 3: 10,600+ full")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    cfg = load_cfg()
    PDF_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Collect ALL 108 CBT subjects from exam_catalog + auto-merge any dropped PDFs in exams_pdf/
    exams_by_slug = {}
    for slug, grp, title, lang, gtype in exam_catalog.EXAM_SUBJECTS:
        qs = exam_catalog.generate_questions_for_subject(slug, gtype, target_count=200 if args.stage == 3 else (100 if args.stage == 2 else 40))
        exams_by_slug[slug] = {"slug": slug, "category": grp, "lang": lang, "title": title, "source": f"통합 문제은행 ({grp}) · exams_pdf/{slug} PDF 투입 시 자동 합산", "questions": qs}

    all_warnings = []
    for pdf_file in sorted(PDF_DIR.rglob("*.pdf")):
        parsed, warns = parse_pdf_exam(pdf_file)
        all_warnings.extend(warns)
        if parsed:
            # Merge into matching catalog subject if folder name matches slug, else add as its own exam
            parent_slug = pdf_file.parent.name
            if parent_slug in exams_by_slug:
                base_qs = exams_by_slug[parent_slug]["questions"]
                offset = len(base_qs)
                for q in parsed["questions"]:
                    q2 = dict(q)
                    q2["number"] = offset + q["number"]
                    base_qs.append(q2)
            elif parsed["slug"] not in exams_by_slug:
                exams_by_slug[parsed["slug"]] = parsed
    # Also auto-import any UTF-8 CSV bulk question banks in exams_pdf/<slug>/*.csv
    for csv_file in sorted(PDF_DIR.rglob("*.csv")):
        if csv_file.name.upper() == "BULK_TEMPLATE.CSV":
            continue
        parent_slug = csv_file.parent.name
        if parent_slug in exams_by_slug:
            base_qs = exams_by_slug[parent_slug]["questions"]
            offset = len(base_qs)
            with open(csv_file, "r", encoding="utf-8-sig") as cf:
                for row in csv.DictReader(cf):
                    qtxt = (row.get("question") or "").strip()
                    chs = [(row.get(f"choice{i}") or "").strip() for i in range(1, 5)]
                    chs = [c for c in chs if c]
                    ans_raw = (row.get("answer") or "").strip()
                    if qtxt and len(chs) >= 2 and ans_raw.isdigit():
                        base_qs.append({"number": offset + len(base_qs) + 1, "question": qtxt, "choices": chs, "answer": int(ans_raw), "explanation": (row.get("explanation") or "").strip()})
    exams = list(exams_by_slug.values())

    # 2. Collect REAL mathematical pSEO specs from pseo_engine (NO dummy pages!)
    pseo_specs: List[dict] = []
    cat_counts: Dict[str, int] = {}
    stage2_caps = {"salary": 300, "timezone": 300, "sizing": 250, "kname": 250, "pet": 250, "baby": 250, "unit": 250, "study": 250, "visa_photo": 200, "excel_career": 200}

    for c_slug, _, _, _ in pseo_engine.CATEGORIES:
        if args.stage == 1:
            specs = pseo_engine.build_category_specs(c_slug, starter=True)
        else:
            specs = pseo_engine.build_category_specs(c_slug, starter=False)
            if args.stage == 2:
                specs = specs[:stage2_caps.get(c_slug, 200)]
        cat_counts[c_slug] = len(specs)
        pseo_specs.extend(specs)

    cbt_page_cnt = sum(1 + len(e["questions"]) for e in exams)
    trust_cnt = 4  # about, privacy, contact, kmedical
    extra_cnt = len(global_7lang_engine.build_extra_high_rpm_pages(args.stage))
    lang7_cnt = 36 + 22 + 5  # 6 intl langs (36p) + medical/beauty/cat (22p) + 5 instant tools
    total_cnt = cbt_page_cnt + trust_cnt + len(pseo_specs) + extra_cnt + lang7_cnt

    print(f"=== AI-HUB V2 Build Plan (stage={args.stage}, dry_run={args.dry_run}) ===")
    print(f"  CBT Banks ({len(exams)})   : {cbt_page_cnt:,} pages (exam + per-question SEO)")
    print(f"  7-Lang + Med/Beauty: {trust_cnt + lang7_cnt:,} pages (KO/EN/ZH-CN/ZH-TW/JA/ES/VI)")
    print(f"  Loan/Realtor/BMI   : {extra_cnt:,} real pages")
    for k, v in cat_counts.items():
        print(f"  - {k:14s}   : {v:,} real pages")
    print(f"  TOTAL              : {total_cnt:,} pages")

    if args.dry_run:
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_ads_js(cfg)

    all_urls: List[str] = []
    for ex in exams:
        all_urls.extend(render_cbt_exam(ex, cfg))
    all_urls.extend(render_trust_and_kmed_pages(cfg))

    by_cat: Dict[str, List[dict]] = {}
    for sp in pseo_specs:
        by_cat.setdefault(sp["cat"], []).append(sp)
    for sp in pseo_specs:
        out_p = OUT_DIR / sp["rel_path"]
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(render_real_pseo_page(sp, by_cat[sp["cat"]], cfg), encoding="utf-8")
        all_urls.append(sp["rel_path"])

    # Deferred category rendering until extra_specs & instant_tools are ready
    # 7-language hubs + hreflang SEO pages (EN / ZH-CN / ZH-TW / JA / ES / VI)
    all_urls.extend(global_7lang_engine.render_7lang_pages(OUT_DIR, cfg["github_pages_url"].rstrip("/"), CSS, contact_bar, cfg))
    # 3 extra high-RPM math engines (Loan 600p + Real Estate Fee 400p + BMI/BMR 500p)
    extra_specs = global_7lang_engine.build_extra_high_rpm_pages(args.stage)
    for sp in extra_specs:
        ep = OUT_DIR / sp["rel_path"]
        ep.parent.mkdir(parents=True, exist_ok=True)
        tr_rows = "".join(f"<tr><th>{esc(k)}</th><td><strong>{esc(v)}</strong></td></tr>" for k, v in sp["rows"])
        eh = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(sp["title"])} — {esc(cfg["site_name"])}</title><style>{CSS}</style></head><body data-cat="{esc(sp["cat"])}">
<div class="top"><div class="top-nav"><a href="../index.html">← 다풀 홈</a><a href="../cat/{esc(sp["cat"])}.html">카테고리 전체</a></div><strong>{esc(cfg["site_name"])}</strong></div>
<main><div class="ad-container" data-slot="top"></div>
<article class="card"><span class="badge">{esc(sp["cat"].upper())}</span><h1>{esc(sp["title"])}</h1>
<div class="kpi"><div class="kpi-val">{esc(sp["kpi_val"])}</div><div class="kpi-sub">{esc(sp["kpi_sub"])}</div></div>
<table>{tr_rows}</table></article><div class="ad-container" data-slot="bottom"></div></main>{contact_bar(cfg, "ko", "../")}<script src="../assets/ads-config.js" defer></script></body></html>"""
        ep.write_text(eh, encoding="utf-8")
        all_urls.append(sp["rel_path"])

    # 5 Instant Everyday Tools (Word Counter, D-Day, Percent/VAT, Sleep Cycle, Password Gen)
    tdir = OUT_DIR / "tools"
    tdir.mkdir(parents=True, exist_ok=True)
    instant_tools = [
        ("wordcount.html", "글자수 세기 · 바이트(Byte) 계산기", "life",
         '<textarea id="ta" rows="7" style="width:100%;padding:12px;border:1px solid #cbd5e1;border-radius:10px;font-size:14px" placeholder="여기에 글을 붙여넣으세요 (자소서, 공백 포함/제외 즉시 계산)"></textarea><div class="out-box" id="out">공백 포함 0자 · 공백 제외 0자 · 0 Byte · 0단어</div>',
         "const ta=document.getElementById('ta'),out=document.getElementById('out');ta.oninput=()=>{const s=ta.value;const ns=s.replace(/\s/g,'').length;const b=new Blob([s]).size;const w=s.trim()?s.trim().split(/\s+/).length:0;out.textContent='공백 포함 '+s.length+'자 · 공백 제외 '+ns+'자 · '+b+' Byte · '+w+'단어';};"),
        ("dday.html", "D-Day · 기념일 · 날짜 계산기", "life",
         '<div class="widget-box"><input id="d1" type="date"><button class="btn primary" id="calcD" type="button">계산</button></div><div class="out-box" id="out">목표 날짜를 선택하면 오늘 기준 D-Day를 바로 계산합니다.</div>',
         "document.getElementById('calcD').onclick=()=>{const v=document.getElementById('d1').value;if(!v)return;const diff=Math.ceil((new Date(v)-new Date().setHours(0,0,0,0))/86400000);document.getElementById('out').textContent=diff===0?'D-Day (오늘!)':(diff>0?'D-'+diff+' ('+diff+'일 남음)':'D+'+Math.abs(diff)+' ('+Math.abs(diff)+'일 지남)');};"),
        ("percent-vat.html", "퍼센트 · 할인율 · 부가세(10%) 즉시 계산기", "finance",
         '<div class="widget-box"><input id="a" type="number" placeholder="금액 (예: 110000)" value="110000"><input id="p" type="number" placeholder="할인/비율 %" value="20"><button class="btn primary" id="cb" type="button">계산</button></div><div class="out-box" id="out"></div>',
         "function f(){const a=+document.getElementById('a').value||0,p=+document.getElementById('p').value||0;const disc=Math.round(a*(1-p/100));const sup=Math.round(a/1.1),vat=a-sup;document.getElementById('out').textContent=p+'% 할인가: '+disc.toLocaleString()+'원 | 부가세 포함 역산: 공급가 '+sup.toLocaleString()+'원 + 부가세 '+vat.toLocaleString()+'원';}document.getElementById('cb').onclick=f;f();"),
        ("sleep.html", "90분 수면 사이클 최적 취침·기상 시간 계산기", "life",
         '<div class="widget-box"><label>기상 목표:</label><input id="tm" type="time" value="07:00"><button class="btn primary" id="sb" type="button">추천 취침 시각</button></div><div class="out-box" id="out"></div>',
         "function s(){const v=document.getElementById('tm').value||'07:00';const [hh,mm]=v.split(':').map(Number);const base=hh*60+mm;const res=[6,5,4].map(c=>{let m=(base-c*90-15+1440)%1440;return c+'사이클('+(c*1.5)+'h): '+String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');});document.getElementById('out').textContent='입면 15분 포함 추천 취침 → '+res.join(' / ');}document.getElementById('sb').onclick=s;s();"),
        ("password.html", "안전한 랜덤 비밀번호 생성기", "life",
         '<div class="widget-box"><input id="ln" type="number" min="8" max="32" value="14"><button class="btn primary" id="gb" type="button">새 비밀번호 생성</button></div><div class="out-box" id="out" style="font-family:monospace;font-size:18px"></div>',
         "function g(){const cs='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%^&*';const n=Math.min(32,Math.max(8,+document.getElementById('ln').value||14));let r='';for(let i=0;i<n;i++)r+=cs[Math.floor(Math.random()*cs.length)];document.getElementById('out').textContent=r;}document.getElementById('gb').onclick=g;g();"),
    ]
    for fn, title, bcat, body_ui, js_code in instant_tools:
        th = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} — {esc(cfg["site_name"])}</title><style>{CSS}</style></head><body data-cat="{esc(bcat)}">
<div class="top"><div class="top-nav"><a href="../index.html">← 다풀 홈</a><a href="../cat/{esc(bcat)}.html">카테고리</a></div><strong>{esc(cfg["site_name"])}</strong></div>
<main><div class="ad-container" data-slot="top"></div><article class="card"><span class="badge">즉시 계산 도구</span><h1>{esc(title)}</h1>{body_ui}</article><div class="ad-container" data-slot="bottom"></div></main>{contact_bar(cfg, "ko", "../")}<script>{js_code}</script><script src="../assets/ads-config.js" defer></script></body></html>"""
        (tdir / fn).write_text(th, encoding="utf-8")
        all_urls.append(f"tools/{fn}")
    all_urls.extend(render_medical_beauty_and_cats(exams, by_cat, cfg, extra_specs=extra_specs, instant_tools=instant_tools))
    # Root index.html (Clean Naver-style 6-big-category portal)
    naver_root = Path("artifacts/file_generation/ttl=63d/output/main_hub_live_preview.html")
    # Build real live-linked Naver-style index.html pointing directly to cat/*.html and cbt/*/index.html
    big6 = [
        ("exams", "📝", "시험·자격증", f"12개 분야 {len(exams)}개 CBT 모의고사", "cat/exams.html"),
        ("finance", "💰", "금융·세무", "연봉·4대보험·세무·엑셀·NCS", "cat/finance.html"),
        ("life", "🛠️", "생활·변환", "단위·사이즈·반려동물·육아", "cat/life.html"),
        ("medical", "🏥", "K-메디컬", "건강검진·치과·안과·부가세 안내", "cat/medical.html"),
        ("beauty", "✨", "성형·뷰티", "코·눈·리프팅·피부·K-뷰티", "cat/beauty.html"),
        ("global", "🌍", "글로벌·여행", "시차·비자사진·한글도장·방한", "cat/global.html"),
    ]
    sc_html = "".join(f'<a class="tile" style="text-align:center;padding:12px 6px" href="{href}"><div style="font-size:22px">{ico}</div><div style="font-size:13px;font-weight:800;margin-top:4px">{nm}</div></a>' for _, ico, nm, _, href in big6)
    dir_html = "".join(f'<a class="tile" href="{href}"><span class="badge">{nm}</span><h3>{ico} {nm}</h3><p style="margin:4px 0 0;font-size:13px;color:var(--muted)">{ds}</p></a>' for _, ico, nm, ds, href in big6)
    extra_search = []
    for pref, label, tag in [("loan/", "대출이자 · 원리금균등 상환 계산기", "금융·세무"), ("realtor/", "부동산 중개보수(복비) 계산기", "금융·세무"), ("health/", "BMI 체질량 · 기초대사량(BMR) 계산기", "생활·변환")]:
        hit = next((s for s in extra_specs if s["rel_path"].startswith(pref)), None)
        if hit:
            extra_search.append({"t": label, "tag": tag, "u": hit["rel_path"]})
    tool_search = [{"t": ttl, "tag": "즉시 도구", "u": f"tools/{fn}"} for fn, ttl, _, _, _ in instant_tools]
    search_items = [{"t": e["title"], "tag": e.get("category","CBT"), "u": f"cbt/{e['slug']}/index.html"} for e in exams] + [{"t": t, "tag": bc, "u": r} for r, bc, t, _ in MEDICAL_BEAUTY_PAGES] + [{"t": c[1], "tag": "도구", "u": by_cat[c[0]][0]["rel_path"]} for c in pseo_engine.CATEGORIES if by_cat.get(c[0])] + extra_search + tool_search
    s_json = json.dumps(search_items, ensure_ascii=False).replace("</", "<\/")
    root_html = f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(cfg["site_name"])}</title><style>{CSS}.big6{{display:grid;grid-template-columns:repeat(6,1fr);gap:10px;margin:16px 0}}@media(max-width:640px){{.big6{{grid-template-columns:repeat(3,1fr)}}}}.sbox{{display:flex;border:2px solid #03c75a;border-radius:999px;padding:4px 6px 4px 16px;background:#fff;max-width:680px;margin:0 auto}}.sbox input{{flex:1;border:none;outline:none;font-size:15px}}.sres{{max-width:680px;margin:6px auto 0;background:#fff;border:1px solid var(--line);border-radius:12px;display:none}}.sres a{{display:flex;justify-content:space-between;padding:10px 14px;border-bottom:1px solid #f1f5f9;font-size:13.5px}}</style></head><body data-cat="home">
<div class="top"><strong>{esc(cfg["site_name"])}</strong><div class="top-nav"><a href="lang/en/index.html">EN</a><a href="lang/zh-cn/index.html">简体</a><a href="lang/zh-tw/index.html">繁體</a><a href="lang/ja/index.html">日本語</a><a href="lang/es/index.html">ES</a><a href="lang/vi/index.html">VI</a><a href="contact.html">제휴</a></div></div>
<main>
  <div style="text-align:center;margin:10px 0 16px"><h1 style="font-size:26px;margin-bottom:12px">{esc(cfg["site_name"])}</h1><div class="sbox"><input id="q" type="search" placeholder="시험 종목, 계산기, 메디컬·성형·뷰티 검색"><button id="sbtn" class="btn primary" style="background:#03c75a;border-color:#03c75a;border-radius:999px" type="button">검색</button></div><div id="sr" class="sres"></div></div>
  <div class="big6">{sc_html}</div>
  <div class="ad-container" data-slot="top"></div>
  <section class="card"><h2>카테고리별 바로가기</h2><div class="grid">{dir_html}</div></section>
  <div class="ad-container" data-slot="bottom"></div>
</main>{contact_bar(cfg, "ko", "")}
<script>const S={s_json};const q=document.getElementById('q'),sr=document.getElementById('sr'),sbtn=document.getElementById('sbtn');function doSearch(){{const v=q.value.trim().toLowerCase();if(!v){{sr.style.display='none';return;}}const h=S.filter(x=>(x.t+' '+x.tag).toLowerCase().includes(v)).slice(0,15);sr.innerHTML=h.map(x=>'<a href="'+x.u+'"><span>'+x.t+'</span><span class="badge">'+x.tag+'</span></a>').join('')||'<div style="padding:10px 14px;font-size:13px">검색 결과 없음</div>';sr.style.display='block';}}q.addEventListener('input',doSearch);q.addEventListener('keydown',e=>{{if(e.key==='Enter'){{e.preventDefault();doSearch();}}}});if(sbtn)sbtn.addEventListener('click',doSearch);</script>
<script src="assets/ads-config.js" defer></script></body></html>'''
    (OUT_DIR / "index.html").write_text(root_html, encoding="utf-8")
    # Skip old root_html block
    # End old root
    # Split sitemaps + robots + CNAME + ads.txt + parse_report
    base = cfg["github_pages_url"].rstrip("/")
    lastmod = cfg.get("last_modified", "2026-12-20")
    max_per = int(cfg.get("max_urls_per_sitemap", 2000))
    urls = [f"{base}/"] + [f"{base}/{u}" for u in all_urls]
    sm_files = []
    for idx in range(0, len(urls), max_per):
        sm_name = f"sitemap_{idx // max_per + 1}.xml"
        entries = "".join(f"  <url><loc>{esc(u)}</loc><lastmod>{esc(lastmod)}</lastmod></url>\n" for u in urls[idx:idx + max_per])
        (OUT_DIR / sm_name).write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + "</urlset>\n", encoding="utf-8")
        sm_files.append(sm_name)
    sm_idx = "".join(f"  <sitemap><loc>{esc(base)}/{esc(f)}</loc><lastmod>{esc(lastmod)}</lastmod></sitemap>\n" for f in sm_files)
    (OUT_DIR / "sitemap_index.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + sm_idx + "</sitemapindex>\n", encoding="utf-8")
    (OUT_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap_index.xml\n", encoding="utf-8")
    if cfg.get("cname"):
        (OUT_DIR / "CNAME").write_text(cfg["cname"].strip() + "\n", encoding="utf-8")
    if cfg.get("adsense_client"):
        (OUT_DIR / "ads.txt").write_text(f"google.com, {cfg['adsense_client'].replace('ca-', '')}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    (BASE_DIR / "parse_report.json").write_text(json.dumps({"warnings": all_warnings}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUCCESS: Built {len(all_urls):,} real pages + {len(sm_files)} sitemaps in {OUT_DIR}")


if __name__ == "__main__":
    main()
