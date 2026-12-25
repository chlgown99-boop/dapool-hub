#!/usr/bin/env python3
"""
Mega Programmatic SEO 10,000+ Page Factory (GitHub Pages + Imweb + Global KO/EN/ZH)
- Python 3 standard library only (zero external pip dependencies)
- 10 zero-copyright, zero-PII categories totaling 10,000+ unique interactive HTML pages
- Supports staged rollout (--mode starter | category | full) & --dry-run
- Generates split sitemap_index.xml + sitemap_<category>.xml, robots.txt, ads.txt, CNAME
"""

import argparse
import datetime
import html
import json
import math
import os
from pathlib import Path
from typing import Dict, List, Tuple

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DIST_DIR = BASE_DIR / "dist"


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Shared Data Tables (Zero-Copyright Standard Reference Data)
# ---------------------------------------------------------------------------

CITIES = [
    ("seoul", "서울", "Seoul", "首尔", 9.0),
    ("tokyo", "도쿄", "Tokyo", "东京", 9.0),
    ("shanghai", "상하이", "Shanghai", "上海", 8.0),
    ("beijing", "베이징", "Beijing", "北京", 8.0),
    ("hongkong", "홍콩", "Hong Kong", "香港", 8.0),
    ("taipei", "타이베이", "Taipei", "台北", 8.0),
    ("singapore", "싱가포르", "Singapore", "新加坡", 8.0),
    ("bangkok", "방콕", "Bangkok", "曼谷", 7.0),
    ("hcmc", "호치민", "Ho Chi Minh", "胡志明市", 7.0),
    ("manila", "마닐라", "Manila", "马尼拉", 8.0),
    ("jakarta", "자카르타", "Jakarta", "雅加达", 7.0),
    ("kl", "쿠알라룸푸르", "Kuala Lumpur", "吉隆坡", 8.0),
    ("newyork", "뉴욕", "New York", "纽约", -5.0),
    ("losangeles", "로스앤젤레스", "Los Angeles", "洛杉矶", -8.0),
    ("sanfrancisco", "샌프란시스코", "San Francisco", "旧金山", -8.0),
    ("chicago", "시카고", "Chicago", "芝加哥", -6.0),
    ("toronto", "토론토", "Toronto", "多伦多", -5.0),
    ("vancouver", "밴쿠버", "Vancouver", "温哥华", -8.0),
    ("london", "런던", "London", "伦敦", 0.0),
    ("paris", "파리", "Paris", "巴黎", 1.0),
    ("berlin", "베를린", "Berlin", "柏林", 1.0),
    ("frankfurt", "프랑크푸르트", "Frankfurt", "法兰克福", 1.0),
    ("zurich", "취리히", "Zurich", "苏黎世", 1.0),
    ("sydney", "시드니", "Sydney", "悉尼", 10.0),
    ("melbourne", "멜버른", "Melbourne", "墨尔本", 10.0),
    ("auckland", "오클랜드", "Auckland", "奥克兰", 12.0),
    ("dubai", "두바이", "Dubai", "迪拜", 4.0),
    ("mumbai", "뭄바이", "Mumbai", "孟买", 5.5),
    ("honolulu", "호놀룰루", "Honolulu", "火奴鲁鲁", -10.0),
    ("saopaulo", "상파울루", "Sao Paulo", "圣保罗", -3.0),
]

EN_NAME_BASES = [
    ("Emma", "엠마"), ("Liam", "리암"), ("Olivia", "올리비아"), ("Noah", "노아"),
    ("Ava", "에이바"), ("Sophia", "소피아"), ("Lucas", "루카스"), ("Mia", "미아"),
    ("Ethan", "이든"), ("Amelia", "아멜리아"), ("Mason", "메이슨"), ("Harper", "하퍼"),
    ("Logan", "로건"), ("Evelyn", "에블린"), ("James", "제임스"), ("Chloe", "클로이"),
    ("Daniel", "다니엘"), ("Grace", "그레이스"), ("Henry", "헨리"), ("Aria", "아리아"),
    ("Alex", "알렉스"), ("Hannah", "한나"), ("David", "데이비드"), ("Lily", "릴리"),
    ("Chris", "크리스"), ("Zoe", "조이"), ("Ryan", "라이언"), ("Emily", "에밀리"),
    ("Kevin", "케빈"), ("Sarah", "사라"), ("Leo", "레오"), ("Maya", "마야"),
    ("Max", "맥스"), ("Luna", "루나"), ("Jack", "잭"), ("Ella", "엘라"),
    ("Sam", "샘"), ("Nora", "노라"), ("Ben", "벤"), ("Ruby", "루비"),
]

EN_NAME_SUFFIXES = [
    ("", ""), ("-Lee", " 리"), ("-Kim", " 김"), ("-Park", " 박"),
    ("-Choi", " 최"), ("-Jung", " 정"), ("-Han", " 한"), ("-Seo", " 서"),
    ("-Yoon", " 윤"), ("-Cho", " 조"),
]

ZH_SURNAMES = [
    ("Wang", "王", "왕"), ("Li", "李", "리"), ("Zhang", "张", "장"),
    ("Liu", "刘", "류"), ("Chen", "陈", "천"), ("Yang", "杨", "양"),
    ("Huang", "黄", "황"), ("Zhao", "赵", "자오"), ("Wu", "吴", "우"),
    ("Zhou", "周", "저우"), ("Xu", "徐", "쉬"), ("Sun", "孙", "쑨"),
    ("Ma", "马", "마"), ("Zhu", "朱", "주"), ("Hu", "胡", "후"),
    ("Guo", "郭", "궈"), ("Lin", "林", "린"), ("He", "何", "허"),
    ("Gao", "高", "가오"), ("Luo", "罗", "뤄"),
]

ZH_GIVEN_NAMES = [
    ("Wei", "伟", "웨이"), ("Fang", "芳", "팡"), ("Na", "娜", "나"),
    ("Min", "敏", "민"), ("Jing", "静", "징"), ("Lei", "磊", "레이"),
    ("Jun", "军", "쥔"), ("Yang", "洋", "양"), ("Yong", "勇", "융"),
    ("Yan", "艳", "옌"), ("Jie", "杰", "제"), ("Tao", "涛", "타오"),
    ("Ming", "明", "밍"), ("Chao", "超", "차오"), ("Xiu", "秀", "슈"),
]

PET_BREEDS = [
    ("maltese", "말티즈", "Maltese", "马尔济斯", "dog", 3.5),
    ("poodle", "토이푸들", "Toy Poodle", "泰迪贵宾", "dog", 4.0),
    ("pomeranian", "포메라니안", "Pomeranian", "博美犬", "dog", 3.0),
    ("bichon", "비숑 프리제", "Bichon Frise", "比熊犬", "dog", 5.5),
    ("chihuahua", "치와와", "Chihuahua", "吉娃娃", "dog", 2.5),
    ("shiba", "시바견", "Shiba Inu", "柴犬", "dog", 10.0),
    ("corgi", "웰시코기", "Welsh Corgi", "柯基犬", "dog", 12.0),
    ("beagle", "비글", "Beagle", "比格犬", "dog", 11.0),
    ("jindo", "진돗개", "Korean Jindo", "珍岛犬", "dog", 18.0),
    ("golden", "골든 리트리버", "Golden Retriever", "金毛寻回犬", "dog", 30.0),
    ("labrador", "래브라도 리트리버", "Labrador Retriever", "拉布拉多", "dog", 32.0),
    ("husky", "시베리안 허스키", "Siberian Husky", "哈士奇", "dog", 24.0),
    ("koreanshorthair", "코리안 숏헤어", "Korean Shorthair", "中华田园/韩短猫", "cat", 4.5),
    ("russianblue", "러시안 블루", "Russian Blue", "俄罗斯蓝猫", "cat", 4.0),
    ("ragdoll", "랙돌", "Ragdoll", "布偶猫", "cat", 6.5),
    ("britishshorthair", "브리티시 숏헤어", "British Shorthair", "英国短毛猫", "cat", 5.5),
    ("scottishfold", "스코티시 폴드", "Scottish Fold", "苏格兰折耳猫", "cat", 4.2),
    ("siamese", "샴 고양이", "Siamese Cat", "暹罗猫", "cat", 3.8),
]

VISA_COUNTRIES = [
    ("kr", "한국", "South Korea", "韩国", "35x45mm", "413x531px"),
    ("us", "미국", "United States", "美国", "51x51mm (2x2 in)", "600x600px"),
    ("cn", "중국", "China", "中国", "33x48mm", "390x567px"),
    ("jp", "일본", "Japan", "日本", "35x45mm", "413x531px"),
    ("uk", "영국", "United Kingdom", "英国", "35x45mm", "413x531px"),
    ("ca", "캐나다", "Canada", "加拿大", "50x70mm", "591x827px"),
    ("au", "호주", "Australia", "澳大利亚", "35x45mm", "413x531px"),
    ("fr", "프랑스(솅겐)", "France (Schengen)", "法国(申根)", "35x45mm", "413x531px"),
    ("de", "독일(솅겐)", "Germany (Schengen)", "德国(申根)", "35x45mm", "413x531px"),
    ("it", "이탈리아(솅겐)", "Italy (Schengen)", "意大利(申根)", "35x45mm", "413x531px"),
    ("es", "스페인(솅겐)", "Spain (Schengen)", "西班牙(申根)", "35x45mm", "413x531px"),
    ("sg", "싱가포르", "Singapore", "新加坡", "35x45mm", "400x514px"),
    ("vn", "베트남", "Vietnam", "越南", "40x60mm", "472x709px"),
    ("th", "태국", "Thailand", "泰国", "35x45mm", "413x531px"),
    ("in", "인도", "India", "印度", "51x51mm (2x2 in)", "600x600px"),
    ("tw", "대만", "Taiwan", "台湾地区", "35x45mm", "413x531px"),
    ("hk", "홍콩", "Hong Kong", "香港", "40x50mm", "472x591px"),
    ("nz", "뉴질랜드", "New Zealand", "新西兰", "35x45mm", "413x531px"),
    ("ch", "스위스", "Switzerland", "瑞士", "35x45mm", "413x531px"),
    ("nl", "네덜란드", "Netherlands", "荷兰", "35x45mm", "413x531px"),
    ("se", "스웨덴", "Sweden", "瑞典", "35x45mm", "413x531px"),
    ("no", "노르웨이", "Norway", "挪威", "35x45mm", "413x531px"),
    ("dk", "덴마크", "Denmark", "丹麦", "35x45mm", "413x531px"),
    ("fi", "핀란드", "Finland", "芬兰", "35x45mm", "413x531px"),
    ("at", "오스트리아", "Austria", "奥地利", "35x45mm", "413x531px"),
    ("be", "벨기에", "Belgium", "比利时", "35x45mm", "413x531px"),
    ("pt", "포르투갈", "Portugal", "葡萄牙", "35x45mm", "413x531px"),
    ("gr", "그리스", "Greece", "希腊", "35x45mm", "413x531px"),
    ("pl", "폴란드", "Poland", "波兰", "35x45mm", "413x531px"),
    ("cz", "체코", "Czechia", "捷克", "35x45mm", "413x531px"),
    ("ie", "아일랜드", "Ireland", "爱尔兰", "35x45mm", "413x531px"),
    ("mx", "멕시코", "Mexico", "墨西哥", "39x31mm", "460x366px"),
    ("br", "브라질", "Brazil", "巴西", "50x70mm", "591x827px"),
    ("ar", "아르헨티나", "Argentina", "阿根廷", "40x40mm", "472x472px"),
    ("cl", "칠레", "Chile", "智利", "32x32mm", "378x378px"),
    ("ae", "아랍에미리트", "UAE", "阿联酋", "43x55mm", "508x650px"),
    ("sa", "사우디아라비아", "Saudi Arabia", "沙特阿拉伯", "51x51mm", "600x600px"),
    ("tr", "튀르키예", "Turkey", "土耳其", "50x60mm", "591x709px"),
    ("eg", "이집트", "Egypt", "埃及", "40x60mm", "472x709px"),
    ("za", "남아프리카공화국", "South Africa", "南非", "35x45mm", "413x531px"),
    ("my", "말레이시아", "Malaysia", "马来西亚", "35x50mm", "413x591px"),
    ("id", "인도네시아", "Indonesia", "印度尼西亚", "35x45mm", "413x531px"),
    ("ph", "필리핀", "Philippines", "菲律宾", "35x45mm", "413x531px"),
    ("kh", "캄보디아", "Cambodia", "柬埔寨", "35x45mm", "413x531px"),
    ("mn", "몽골", "Mongolia", "蒙古", "35x45mm", "413x531px"),
    ("kz", "카자흐스탄", "Kazakhstan", "哈萨克斯坦", "35x45mm", "413x531px"),
    ("uz", "우즈베키스탄", "Uzbekistan", "乌兹别克斯坦", "35x45mm", "413x531px"),
    ("ru", "러시아", "Russia", "俄罗斯", "35x45mm", "413x531px"),
    ("ua", "우크라이나", "Ukraine", "乌克兰", "35x45mm", "413x531px"),
    ("il", "이스라엘", "Israel", "以色列", "35x45mm", "413x531px"),
]

EXCEL_FUNCS = [
    "VLOOKUP", "XLOOKUP", "HLOOKUP", "INDEX", "MATCH", "SUM", "SUMIF", "SUMIFS",
    "COUNT", "COUNTA", "COUNTIF", "COUNTIFS", "AVERAGE", "AVERAGEIF", "AVERAGEIFS",
    "IF", "IFS", "IFERROR", "IFNA", "AND", "OR", "NOT", "LEFT", "RIGHT", "MID",
    "LEN", "FIND", "SEARCH", "TRIM", "CLEAN", "CONCAT", "TEXTJOIN", "SUBSTITUTE",
    "REPLACE", "TEXT", "VALUE", "UPPER", "LOWER", "PROPER", "DATE", "TODAY", "NOW",
    "YEAR", "MONTH", "DAY", "EDATE", "EOMONTH", "DATEDIF", "NETWORKDAYS", "WORKDAY",
    "WEEKDAY", "ROUND", "ROUNDUP", "ROUNDDOWN", "INT", "MOD", "ABS", "POWER", "SQRT",
    "MIN", "MAX", "MINIFS", "MAXIFS", "LARGE", "SMALL", "RANK", "RANK.EQ", "MEDIAN",
    "MODE", "STDEV.S", "VAR.S", "PERCENTILE", "QUARTILE", "SUMPRODUCT", "SUBTOTAL",
    "AGGREGATE", "OFFSET", "INDIRECT", "ROW", "COLUMN", "ROWS", "COLUMNS", "CHOOSE",
    "SWITCH", "FILTER", "SORT", "SORTBY", "UNIQUE", "SEQUENCE", "RANDARRAY", "LET",
    "LAMBDA", "MAP", "REDUCE", "SCAN", "MAKEARRAY", "VSTACK", "HSTACK", "TEXTSPLIT",
    "TEXTBEFORE", "TEXTAFTER", "WRAPROWS", "WRAPCOLS", "TOCOL", "TOROW", "TAKE",
    "DROP", "EXPAND", "ISBLANK", "ISNUMBER", "ISTEXT", "ISERROR", "ISNA", "PMT",
    "FV", "PV", "NPV", "IRR", "RATE", "NPER", "HYPERLINK",
]

SHORTCUTS = [
    ("ctrl-c", "Ctrl + C", "복사", "Copy"),
    ("ctrl-v", "Ctrl + V", "붙여넣기", "Paste"),
    ("ctrl-x", "Ctrl + X", "잘라내기", "Cut"),
    ("ctrl-z", "Ctrl + Z", "실행 취소", "Undo"),
    ("ctrl-y", "Ctrl + Y", "다시 실행", "Redo"),
    ("ctrl-s", "Ctrl + S", "저장", "Save"),
    ("ctrl-f", "Ctrl + F", "찾기", "Find"),
    ("ctrl-h", "Ctrl + H", "바꾸기", "Replace"),
    ("ctrl-shift-l", "Ctrl + Shift + L", "필터 켜기/끄기", "Toggle AutoFilter"),
    ("alt-equal", "Alt + =", "자동 합계(SUM)", "AutoSum"),
    ("f4", "F4", "절대참조($) 전환 / 반복", "Toggle Absolute Reference"),
    ("f2", "F2", "셀 편집 모드", "Edit Active Cell"),
    ("ctrl-1", "Ctrl + 1", "셀 서식 열기", "Format Cells Dialog"),
    ("ctrl-t", "Ctrl + T", "표 만들기", "Create Table"),
    ("ctrl-d", "Ctrl + D", "아래쪽 채우기", "Fill Down"),
    ("ctrl-r", "Ctrl + R", "오른쪽 채우기", "Fill Right"),
    ("ctrl-semicolon", "Ctrl + ;", "오늘 날짜 입력", "Insert Current Date"),
    ("ctrl-shift-colon", "Ctrl + Shift + :", "현재 시간 입력", "Insert Current Time"),
    ("ctrl-space", "Ctrl + Space", "열 전체 선택", "Select Entire Column"),
    ("shift-space", "Shift + Space", "행 전체 선택", "Select Entire Row"),
]

# ---------------------------------------------------------------------------
# 2026 Korean 4대보험 & Tax Helper (Verified 2026 Rates)
# ---------------------------------------------------------------------------

def calc_kr_salary_2026(annual_man: int, dependents: int = 1) -> dict:
    monthly = (annual_man * 10000) / 12.0
    np_base = min(max(monthly, 410000.0), 6590000.0)
    np = round(np_base * 0.0475)
    hi = min(round(monthly * 0.03595), 4591740)
    ltc = round(hi * 0.1314)
    ei = round(monthly * 0.009)
    # Simplified progressive monthly withholding estimate adjusted by dependents
    taxable = max(0.0, monthly - np - hi - ltc - ei - (dependents * 125000.0))
    if taxable <= 1200000:
        inc_tax = round(taxable * 0.03)
    elif taxable <= 3500000:
        inc_tax = round(36000 + (taxable - 1200000) * 0.09)
    elif taxable <= 7000000:
        inc_tax = round(243000 + (taxable - 3500000) * 0.17)
    else:
        inc_tax = round(838000 + (taxable - 7000000) * 0.26)
    loc_tax = round(inc_tax * 0.1)
    total_ded = np + hi + ltc + ei + inc_tax + loc_tax
    net = round(monthly - total_ded)
    return {
        "monthly_gross": round(monthly),
        "np": np, "hi": hi, "ltc": ltc, "ei": ei,
        "inc_tax": inc_tax, "loc_tax": loc_tax,
        "total_ded": total_ded, "net_monthly": net,
    }


# ---------------------------------------------------------------------------
# Page Spec Builders (10 Categories -> 10,000+ Unique Pages)
# ---------------------------------------------------------------------------

CATEGORIES = [
    ("salary", "연봉·시급 실수령액 (KO)", "Korea Salary & Wage", "韩国年薪税后计算"),
    ("timezone", "글로벌 시차 변환기 (KO/EN/ZH)", "World Timezone Converter", "全球时差换算"),
    ("sizing", "한·미·중·유럽 사이즈 변환 (KO/EN/ZH)", "Global Size Chart", "国际尺码对照"),
    ("kname", "한글 이름 변환·낙관 도장 (EN/ZH)", "Korean Name & Stamp", "韩文名与印章生成"),
    ("pet", "반려동물 나이·사료 칼로리 (KO/EN/ZH)", "Pet Age & Calorie", "宠物年龄与热量"),
    ("baby", "임신 주수·출산예정일·성장 (KO/EN/ZH)", "Pregnancy & Due Date", "孕周与预产期计算"),
    ("unit", "평수·키·몸무게·온도 단위 (KO/EN/ZH)", "Unit & Area Converter", "单位与面积换算"),
    ("study", "수험생 NCS·OMR·등급컷 (KO/EN/ZH)", "Exam Timer & Math Drill", "考试计时与速算"),
    ("visa_photo", "여권·비자 사진 규격·크롭 (KO/EN/ZH)", "Passport & Visa Photo", "各国签证证件照"),
    ("excel_career", "엑셀 함수·단축키·면접 (KO/EN)", "Excel & Career Drills", "Excel函数与面试"),
]


def build_category_specs(cat: str, starter: bool = False) -> List[dict]:
    specs: List[dict] = []

    if cat == "salary":
        # Full: 2000~20000 step 100 (181) * 4 dependents = 724 + hourly 10000~50000 step 250 (161) * 2 = 322 -> 1,046
        annuals = [3000, 4000, 5000, 6000, 8000, 10000] if starter else list(range(2000, 20100, 100))
        deps = [1] if starter else [1, 2, 3, 4]
        for ann in annuals:
            for d in deps:
                r = calc_kr_salary_2026(ann, d)
                specs.append({
                    "cat": cat, "lang": "ko",
                    "rel_path": f"salary/ko/annual-{ann}-dep-{d}.html",
                    "title": f"2026년 연봉 {ann:,}만원 실수령액 (부양가족 {d}인) - 월 {r['net_monthly']:,}원",
                    "desc": f"2026년 4대보험 요율(국민연금 4.75%, 건보 3.595%) 기준 연봉 {ann:,}만원 부양가족 {d}인 월 실수령액 {r['net_monthly']:,}원 상세 내역.",
                    "h1": f"2026 연봉 {ann:,}만원 실수령액 (부양가족 {d}인)",
                    "kpi_main": f"월 {r['net_monthly']:,}원",
                    "kpi_sub": f"월 공제액 {r['total_ded']:,}원 (세전 {r['monthly_gross']:,}원)",
                    "rows": [
                        ("국민연금 (4.75%)", f"{r['np']:,}원"),
                        ("건강보험 (3.595%)", f"{r['hi']:,}원"),
                        ("장기요양보험 (13.14%)", f"{r['ltc']:,}원"),
                        ("고용보험 (0.9%)", f"{r['ei']:,}원"),
                        ("소득세 + 지방소득세 (추정)", f"{r['inc_tax'] + r['loc_tax']:,}원"),
                    ],
                    "widget": "salary",
                    "widget_init": {"annual": ann, "dep": d},
                })
        hourlies = [10030, 12000, 15000, 20000] if starter else list(range(10000, 50250, 250))
        hours_modes = [40] if starter else [20, 40]
        for hr in hourlies:
            for wk in hours_modes:
                weekly = hr * wk
                juhyu = round((wk / 40.0) * 8 * hr) if wk >= 15 else 0
                monthly_est = round((weekly + juhyu) * 4.345)
                specs.append({
                    "cat": cat, "lang": "ko",
                    "rel_path": f"salary/ko/hourly-{hr}-wk-{wk}h.html",
                    "title": f"시급 {hr:,}원 주 {wk}시간 월급 계산기 (주휴수당 포함 {monthly_est:,}원)",
                    "desc": f"시급 {hr:,}원으로 주 {wk}시간 근무 시 주휴수당 {juhyu:,}원 포함 예상 월급 {monthly_est:,}원 계산.",
                    "h1": f"시급 {hr:,}원 · 주 {wk}시간 예상 월급",
                    "kpi_main": f"월 {monthly_est:,}원",
                    "kpi_sub": f"주급 {weekly:,}원 + 주휴수당 {juhyu:,}원",
                    "rows": [
                        ("시급", f"{hr:,}원"),
                        ("주 소정근로시간", f"{wk}시간"),
                        ("주휴수당 (주 15시간 이상)", f"{juhyu:,}원"),
                        ("월 환산 (×4.345주)", f"{monthly_est:,}원"),
                    ],
                    "widget": "hourly",
                    "widget_init": {"hourly": hr, "wk": wk},
                })

    elif cat == "timezone":
        # Full: 30*29/2 = 435 pairs * 3 langs = 1,305
        pairs = []
        for i in range(len(CITIES)):
            for j in range(i + 1, len(CITIES)):
                pairs.append((CITIES[i], CITIES[j]))
        if starter:
            pairs = pairs[:4]
        for c1, c2 in pairs:
            diff = c2[4] - c1[4]
            diff_str = f"{diff:+.1f}h".replace(".0h", "h")
            for lang, idx in [("ko", 1), ("en", 2), ("zh", 3)]:
                n1, n2 = c1[idx], c2[idx]
                if lang == "ko":
                    title = f"{n1} {n2} 시차 계산기 ({diff_str}) - 실시간 현재시간·회의시간표"
                    h1 = f"{n1} ↔ {n2} 시차 ({diff_str})"
                    desc = f"{n1}(UTC{c1[4]:+g})와 {n2}(UTC{c2[4]:+g})의 표준 시차 {diff_str}, 실시간 시계 및 업무 통화 추천 시간대."
                    kpi_sub = f"{n1} 기준 {n2} 표준 시차 (서머타임 별도 확인)"
                elif lang == "en":
                    title = f"{n1} to {n2} Time Difference ({diff_str}) - Live Converter"
                    h1 = f"{n1} to {n2} Time Converter ({diff_str})"
                    desc = f"Instant {n1} (UTC{c1[4]:+g}) to {n2} (UTC{c2[4]:+g}) time zone difference, live clock, and best meeting hours."
                    kpi_sub = f"Standard offset from {n1} to {n2}"
                else:
                    title = f"{n1}与{n2}时差换算 ({diff_str}) - 实时时间对照表"
                    h1 = f"{n1} ↔ {n2} 时差换算 ({diff_str})"
                    desc = f"{n1}(UTC{c1[4]:+g})与{n2}(UTC{c2[4]:+g})标准时差 {diff_str}，附实时双时钟与最佳通话时段。"
                    kpi_sub = f"{n1}与{n2}标准时区差值"
                rows = []
                for h_base in [9, 12, 15, 18, 21]:
                    h_other = (h_base + diff) % 24
                    hh = int(h_other)
                    mm = int(round((h_other - hh) * 60))
                    rows.append((f"{n1} {h_base:02d}:00", f"{n2} {hh:02d}:{mm:02d}"))
                specs.append({
                    "cat": cat, "lang": lang,
                    "rel_path": f"timezone/{lang}/{c1[0]}-to-{c2[0]}.html",
                    "title": title, "desc": desc, "h1": h1,
                    "kpi_main": diff_str, "kpi_sub": kpi_sub, "rows": rows,
                    "widget": "timezone",
                    "widget_init": {"c1": n1, "o1": c1[4], "c2": n2, "o2": c2[4]},
                })

    elif cat == "sizing":
        # Full: 200 items * 3 langs * 2 variants = 1,200
        shoe_mm = [230, 250, 270] if starter else list(range(150, 325, 5))  # 35 sizes
        genders = [("men", "남성", "Men", "男鞋")] if starter else [
            ("men", "남성", "Men", "男鞋"),
            ("women", "여성", "Women", "女鞋"),
            ("kids", "키즈", "Kids", "童鞋"),
        ]
        variants = [("std", "표준", "Standard", "标准")] if starter else [
            ("std", "표준", "Standard", "标准"),
            ("brand", "브랜드핏", "Athletic Fit", "运动版型"),
        ]
        for g_slug, g_ko, g_en, g_zh in genders:
            for mm in shoe_mm:
                us = round((mm - 180) / 8.46, 1) if g_slug == "men" else round((mm - 170) / 8.46, 1)
                eu = round(mm * 0.15 + 2, 1)
                cn = mm
                for v_slug, v_ko, v_en, v_zh in variants:
                    adj = 0.5 if v_slug == "brand" else 0.0
                    for lang in ["ko", "en", "zh"]:
                        if lang == "ko":
                            title = f"{g_ko} 신발 {mm}mm ({v_ko}) 미국 US·유럽 EU·중국 사이즈 변환"
                            h1 = f"{g_ko} {mm}mm 신발 사이즈 변환 ({v_ko})"
                            kpi_sub = f"US {us+adj:g} · EU {eu+adj:g} · CN {cn}"
                            desc = f"한국 {g_ko} {mm}mm 신발을 미국(US {us+adj:g}), 유럽(EU {eu+adj:g}), 중국({cn}) 사이즈로 변환."
                        elif lang == "en":
                            title = f"{g_en} {mm}mm ({v_en}) Shoe Size to US, EU, KR & CN"
                            h1 = f"{g_en} {mm}mm Shoe Size Chart ({v_en})"
                            kpi_sub = f"US {us+adj:g} · EU {eu+adj:g} · CN {cn}"
                            desc = f"Convert {g_en} {mm}mm ({v_en}) footwear to US {us+adj:g}, EU {eu+adj:g}, and CN {cn}."
                        else:
                            title = f"{g_zh} {mm}mm ({v_zh}) 尺码换算 - 美码US/欧码EU/韩码KR"
                            h1 = f"{g_zh} {mm}mm 尺码对照 ({v_zh})"
                            kpi_sub = f"US {us+adj:g} · EU {eu+adj:g} · KR {mm}"
                            desc = f"{g_zh} {mm}mm ({v_zh}) 对应美码 US {us+adj:g}、欧码 EU {eu+adj:g} 与韩码 {mm}mm。"
                        specs.append({
                            "cat": cat, "lang": lang,
                            "rel_path": f"sizing/{lang}/shoe-{g_slug}-{mm}-{v_slug}.html",
                            "title": title, "desc": desc, "h1": h1,
                            "kpi_main": f"US {us+adj:g} / EU {eu+adj:g}",
                            "kpi_sub": kpi_sub,
                            "rows": [
                                ("KR / JP (mm)", f"{mm} mm"),
                                ("US Size", f"{us+adj:g}"),
                                ("EU Size", f"{eu+adj:g}"),
                                ("CN Size", f"{cn}"),
                            ],
                            "widget": "sizing",
                            "widget_init": {"mm": mm},
                        })
        # Apparel + Ring sizes to reach exactly 1,200 in full mode
        if not starter:
            apparel_types = [("tops", "상의", "Tops", "上衣"), ("pants", "하의", "Pants", "裤装"),
                             ("outer", "아우터", "Outerwear", "外套"), ("dress", "원피스", "Dress", "连衣裙")]
            for a_slug, a_ko, a_en, a_zh in apparel_types:
                for kr_sz in range(44, 124, 4):  # 20 sizes
                    us_lbl = "XS" if kr_sz < 55 else ("S" if kr_sz < 66 else ("M" if kr_sz < 95 else ("L" if kr_sz < 105 else "XL")))
                    for v_slug, v_ko, v_en, v_zh in variants:
                        for lang in ["ko", "en", "zh"]:
                            t = f"{a_ko} {kr_sz} ({v_ko}) 해외 사이즈" if lang == "ko" else (f"{a_en} KR {kr_sz} ({v_en}) to US/EU" if lang == "en" else f"{a_zh} 韩码 {kr_sz} ({v_zh}) 尺码换算")
                            specs.append({
                                "cat": cat, "lang": lang,
                                "rel_path": f"sizing/{lang}/apparel-{a_slug}-{kr_sz}-{v_slug}.html",
                                "title": t, "desc": f"{t} ({us_lbl})", "h1": t,
                                "kpi_main": f"US {us_lbl}", "kpi_sub": f"KR {kr_sz} ({v_slug})",
                                "rows": [("KR", str(kr_sz)), ("US / Intl", us_lbl), ("EU", str(max(32, kr_sz - 12)))],
                                "widget": "sizing", "widget_init": {"mm": 260},
                            })
            for ring in range(1, 31):  # 30 ring sizes * 3 langs = 90
                mm_dia = round(13.0 + ring * 0.33, 2)
                for lang in ["ko", "en", "zh"]:
                    t = f"반지 {ring}호 지름({mm_dia}mm)·미국 사이즈" if lang == "ko" else (f"Korean Ring Size {ring} ({mm_dia}mm) to US" if lang == "en" else f"韩国戒指 {ring}号 ({mm_dia}mm) 国际换算")
                    specs.append({
                        "cat": cat, "lang": lang,
                        "rel_path": f"sizing/{lang}/ring-{ring}.html",
                        "title": t, "desc": t, "h1": t,
                        "kpi_main": f"{mm_dia} mm", "kpi_sub": f"KR #{ring}",
                        "rows": [("KR Ring", f"#{ring}"), ("Inner Diameter", f"{mm_dia} mm"), ("Circumference", f"{round(mm_dia*3.1416,1)} mm")],
                        "widget": "sizing", "widget_init": {"mm": 260},
                    })

    elif cat == "kname":
        # Full: 40*10 = 400 EN names + 20*15 = 300 ZH names -> 700 * 2 langs (EN/ZH) = 1,400
        en_list = [(b[0] + s[0], b[1] + s[1]) for b in EN_NAME_BASES for s in EN_NAME_SUFFIXES]
        zh_list = [(f"{sn[0]}-{gn[0]}", f"{sn[1]}{gn[1]}", f"{sn[2]}{gn[2]}") for sn in ZH_SURNAMES for gn in ZH_GIVEN_NAMES]
        if starter:
            en_list = en_list[:3]
            zh_list = zh_list[:3]
        for en_name, kr_name in en_list:
            slug = en_name.lower().replace(" ", "-")
            for lang in ["en", "zh"]:
                title = f"{en_name} in Korean ({kr_name}) - Pronunciation & Free Stamp PNG" if lang == "en" else f"{en_name} 的韩文名字 ({kr_name}) 与传统印章生成"
                h1 = f"{en_name} → {kr_name}"
                desc = f"How to write and pronounce {en_name} in Korean Hangul ({kr_name}) with free downloadable Korean stamp (Dojang)."
                specs.append({
                    "cat": cat, "lang": lang,
                    "rel_path": f"kname/{lang}/en-{slug}.html",
                    "title": title, "desc": desc, "h1": h1,
                    "kpi_main": kr_name, "kpi_sub": f"Romanized: {en_name}",
                    "rows": [("Original", en_name), ("Hangul (한글)", kr_name), ("Syllables", str(len(kr_name.replace(" ", ""))))],
                    "widget": "kname", "widget_init": {"name": kr_name},
                })
        for py, hanzi, kr_name in zh_list:
            slug = py.lower()
            for lang in ["en", "zh"]:
                title = f"{hanzi} ({py}) in Korean ({kr_name}) - Hangul & Stamp Generator" if lang == "en" else f"中文名 {hanzi} ({py}) 怎么写韩文 ({kr_name}) - 免费生成韩文印章"
                h1 = f"{hanzi} ({py}) → {kr_name}"
                desc = f"Korean Hangul transcription of {hanzi} ({py}) is {kr_name}. Create a free red Korean stamp PNG in-browser."
                specs.append({
                    "cat": cat, "lang": lang,
                    "rel_path": f"kname/{lang}/zh-{slug}.html",
                    "title": title, "desc": desc, "h1": h1,
                    "kpi_main": kr_name, "kpi_sub": f"{hanzi} ({py})",
                    "rows": [("Chinese", f"{hanzi} ({py})"), ("Hangul (한글)", kr_name), ("Privacy", "100% Local Canvas PNG")],
                    "widget": "kname", "widget_init": {"name": kr_name},
                })

    elif cat == "pet":
        # Full: 18 breeds * 15 ages = 270 + 132 weight/calorie pages = 402 * 3 langs = 1,206
        breeds = PET_BREEDS[:2] if starter else PET_BREEDS
        ages = [3, 7] if starter else list(range(1, 16))
        for slug, b_ko, b_en, b_zh, sp, avg_kg in breeds:
            for age in ages:
                human_age = 15 if age == 1 else (24 if age == 2 else 24 + (age - 2) * (4 if sp == "cat" else (5 if avg_kg < 15 else 6)))
                rer = round(70 * (avg_kg ** 0.75))
                mer = round(rer * (1.4 if sp == "cat" else 1.6))
                for lang, b_lbl in [("ko", b_ko), ("en", b_en), ("zh", b_zh)]:
                    t = f"{b_lbl} {age}살 사람나이({human_age}세)·하루 사료량({mer}kcal)" if lang == "ko" else (f"{b_lbl} Age {age} in Human Years ({human_age}) & Daily Calories" if lang == "en" else f"{b_lbl} {age}岁相当于人类几岁({human_age}岁)与每日热量")
                    specs.append({
                        "cat": cat, "lang": lang,
                        "rel_path": f"pet/{lang}/{slug}-age-{age}.html",
                        "title": t, "desc": t, "h1": t,
                        "kpi_main": f"{human_age} yrs / {mer} kcal",
                        "kpi_sub": f"Avg {avg_kg}kg · RER {rer} kcal",
                        "rows": [("Age", f"{age} yr"), ("Human Equivalent", f"~{human_age}"), ("RER (Resting)", f"{rer} kcal/day"), ("MER (Daily)", f"{mer} kcal/day")],
                        "widget": "pet", "widget_init": {"kg": avg_kg, "age": age},
                    })
        if not starter:
            for sp in ["dog", "cat"]:
                for kg in range(1, 67):  # 66 * 2 = 132
                    rer = round(70 * (kg ** 0.75))
                    mer = round(rer * (1.2 if sp == "cat" else 1.6))
                    for lang in ["ko", "en", "zh"]:
                        sp_l = ("강아지" if sp == "dog" else "고양이") if lang == "ko" else (sp.title() if lang == "en" else ("狗狗" if sp == "dog" else "猫咪"))
                        t = f"{sp_l} {kg}kg 하루 사료 칼로리 ({mer}kcal)" if lang == "ko" else (f"{sp_l} {kg}kg Daily Calorie Calculator ({mer} kcal)" if lang == "en" else f"{sp_l} {kg}公斤每日喂食热量 ({mer} kcal)")
                        specs.append({
                            "cat": cat, "lang": lang,
                            "rel_path": f"pet/{lang}/calorie-{sp}-{kg}kg.html",
                            "title": t, "desc": t, "h1": t,
                            "kpi_main": f"{mer} kcal/day", "kpi_sub": f"RER {rer} kcal · {kg}kg",
                            "rows": [("Weight", f"{kg} kg"), ("RER", f"{rer} kcal"), ("Active MER", f"{mer} kcal")],
                            "widget": "pet", "widget_init": {"kg": kg, "age": 3},
                        })

    elif cat == "baby":
        # Full: 39 preg weeks + 74 baby months (0-36 boy/girl) + 354 LMP due-date days = 467 * 3 langs = 1,401
        weeks = [8, 20, 36] if starter else list(range(4, 43))
        for wk in weeks:
            tri = 1 if wk <= 13 else (2 if wk <= 27 else 3)
            days_left = max(0, (40 - wk) * 7)
            for lang in ["ko", "en", "zh"]:
                t = f"임신 {wk}주차 증상·출산 D-{days_left}일 체크리스트" if lang == "ko" else (f"{wk} Weeks Pregnant - Trimester {tri} & Due Date Countdown" if lang == "en" else f"怀孕第{wk}周 - 孕{tri}期产检与预产期倒计时")
                specs.append({
                    "cat": cat, "lang": lang,
                    "rel_path": f"baby/{lang}/pregnancy-week-{wk}.html",
                    "title": t, "desc": t, "h1": t,
                    "kpi_main": f"Week {wk} / 40", "kpi_sub": f"Trimester {tri} · ~{days_left} days to week 40",
                    "rows": [("Gestational Week", f"{wk}w"), ("Trimester", f"{tri}"), ("Remaining to 40w", f"{days_left} days")],
                    "widget": "baby", "widget_init": {"week": wk},
                })
        if not starter:
            for sex in ["boy", "girl"]:
                for m in range(0, 37):  # 37 * 2 = 74
                    wt = round(3.3 + m * 0.34 if m <= 12 else 7.4 + (m - 12) * 0.22, 1)
                    ht = round(50.0 + m * 2.1 if m <= 12 else 75.2 + (m - 12) * 0.85, 1)
                    for lang in ["ko", "en", "zh"]:
                        s_l = ("남아" if sex == "boy" else "여아") if lang == "ko" else (sex.title() if lang == "en" else ("男宝" if sex == "boy" else "女宝"))
                        t = f"{m}개월 {s_l} 평균 키({ht}cm)·몸무게({wt}kg)" if lang == "ko" else (f"{m}-Month-Old {s_l} Growth Reference ({ht}cm / {wt}kg)" if lang == "en" else f"{m}个月{s_l}标准身高({ht}cm)体重({wt}kg)参考")
                        specs.append({
                            "cat": cat, "lang": lang,
                            "rel_path": f"baby/{lang}/growth-{sex}-{m}m.html",
                            "title": t, "desc": t, "h1": t,
                            "kpi_main": f"{ht} cm / {wt} kg", "kpi_sub": f"{m}m {s_l} median reference",
                            "rows": [("Age", f"{m} months"), ("Reference Height", f"~{ht} cm"), ("Reference Weight", f"~{wt} kg")],
                            "widget": "baby", "widget_init": {"week": 20},
                        })
            base_d = datetime.date(2026, 1, 1)
            for offset in range(354):
                lmp = base_d + datetime.timedelta(days=offset)
                due = lmp + datetime.timedelta(days=280)
                for lang in ["ko", "en", "zh"]:
                    t = f"마지막 생리일 {lmp.month}월 {lmp.day}일 출산예정일 ({due.strftime('%Y-%m-%d')})" if lang == "ko" else (f"Due Date for LMP {lmp.strftime('%b %d')} ({due.strftime('%Y-%m-%d')})" if lang == "en" else f"末次月经{lmp.month}月{lmp.day}日预产期 ({due.strftime('%Y-%m-%d')})")
                    specs.append({
                        "cat": cat, "lang": lang,
                        "rel_path": f"baby/{lang}/lmp-{lmp.strftime('%m-%d')}.html",
                        "title": t, "desc": t, "h1": t,
                        "kpi_main": due.strftime("%Y-%m-%d"), "kpi_sub": f"LMP {lmp.strftime('%Y-%m-%d')} (+280d)",
                        "rows": [("LMP Date", lmp.strftime("%Y-%m-%d")), ("Estimated Due Date", due.strftime("%Y-%m-%d")), ("Formula", "Naegele's Rule (+280 days)")],
                        "widget": "baby", "widget_init": {"week": 12},
                    })

    elif cat == "unit":
        # Full: 150 pyung + 71 cm + 121 kg + 66 temp + 50 km = 458 * 3 langs = 1,374
        pyungs = [24, 34] if starter else list(range(1, 151))
        for p in pyungs:
            sqm = round(p * 3.305785, 2)
            sqft = round(sqm * 10.7639, 1)
            for lang in ["ko", "en", "zh"]:
                t = f"{p}평 몇 제곱미터? ({sqm}㎡ / {sqft} sq ft)" if lang == "ko" else (f"{p} Pyeong to Square Meters ({sqm} m²) & Sq Ft" if lang == "en" else f"韩国{p}坪等于多少平方米 ({sqm}㎡)")
                specs.append({
                    "cat": cat, "lang": lang,
                    "rel_path": f"unit/{lang}/pyeong-{p}.html",
                    "title": t, "desc": t, "h1": t,
                    "kpi_main": f"{sqm} ㎡", "kpi_sub": f"{p} Pyeong = {sqft} sq ft",
                    "rows": [("Pyeong (평)", f"{p}"), ("Square Meters (㎡)", f"{sqm} ㎡"), ("Square Feet", f"{sqft} ft²")],
                    "widget": "unit", "widget_init": {"val": p, "factor": 3.305785, "u1": "평", "u2": "㎡"},
                })
        if not starter:
            for cm in range(140, 211):  # 71
                inches = cm / 2.54
                ft = int(inches // 12)
                rem = round(inches % 12, 1)
                for lang in ["ko", "en", "zh"]:
                    t = f"키 {cm}cm 피트 변환 ({ft}'{rem}\")" if lang == "ko" else (f"{cm} cm in Feet and Inches ({ft} ft {rem} in)" if lang == "en" else f"身高{cm}厘米等于多少英尺 ({ft}'{rem}\")")
                    specs.append({
                        "cat": cat, "lang": lang, "rel_path": f"unit/{lang}/cm-{cm}.html",
                        "title": t, "desc": t, "h1": t, "kpi_main": f"{ft}' {rem}\"", "kpi_sub": f"{cm} cm = {round(inches,1)} in",
                        "rows": [("cm", f"{cm} cm"), ("ft / in", f"{ft} ft {rem} in"), ("Meters", f"{cm/100:.2f} m")],
                        "widget": "unit", "widget_init": {"val": cm, "factor": 0.393701, "u1": "cm", "u2": "in"},
                    })
            for kg in range(30, 151):  # 121
                lb = round(kg * 2.20462, 1)
                for lang in ["ko", "en", "zh"]:
                    t = f"{kg}kg 몇 파운드? ({lb} lbs)" if lang == "ko" else (f"{kg} kg to Pounds ({lb} lbs)" if lang == "en" else f"{kg}公斤等于多少磅 ({lb} lbs)")
                    specs.append({
                        "cat": cat, "lang": lang, "rel_path": f"unit/{lang}/kg-{kg}.html",
                        "title": t, "desc": t, "h1": t, "kpi_main": f"{lb} lbs", "kpi_sub": f"{kg} kg",
                        "rows": [("kg", f"{kg} kg"), ("lbs", f"{lb} lbs"), ("oz", f"{round(kg*35.274,1)} oz")],
                        "widget": "unit", "widget_init": {"val": kg, "factor": 2.20462, "u1": "kg", "u2": "lbs"},
                    })
            for c_deg in range(-20, 46):  # 66
                f_deg = round(c_deg * 9 / 5 + 32, 1)
                slug = f"m{abs(c_deg)}" if c_deg < 0 else str(c_deg)
                for lang in ["ko", "en", "zh"]:
                    t = f"섭씨 {c_deg}°C 화씨 변환 ({f_deg}°F)" if lang == "ko" else (f"{c_deg}°C to Fahrenheit ({f_deg}°F)" if lang == "en" else f"摄氏{c_deg}°C等于多少华氏度 ({f_deg}°F)")
                    specs.append({
                        "cat": cat, "lang": lang, "rel_path": f"unit/{lang}/temp-{slug}c.html",
                        "title": t, "desc": t, "h1": t, "kpi_main": f"{f_deg} °F", "kpi_sub": f"{c_deg} °C",
                        "rows": [("Celsius", f"{c_deg} °C"), ("Fahrenheit", f"{f_deg} °F"), ("Kelvin", f"{round(c_deg+273.15,2)} K")],
                        "widget": "unit", "widget_init": {"val": c_deg, "factor": 1.8, "u1": "°C", "u2": "°F"},
                    })
            for km in range(1, 51):  # 50
                mi = round(km * 0.621371, 2)
                for lang in ["ko", "en", "zh"]:
                    t = f"{km}km 마일 변환 ({mi} miles)" if lang == "ko" else (f"{km} km to Miles ({mi} mi)" if lang == "en" else f"{km}公里等于多少英里 ({mi} mi)")
                    specs.append({
                        "cat": cat, "lang": lang, "rel_path": f"unit/{lang}/km-{km}.html",
                        "title": t, "desc": t, "h1": t, "kpi_main": f"{mi} mi", "kpi_sub": f"{km} km",
                        "rows": [("Kilometers", f"{km} km"), ("Miles", f"{mi} mi"), ("Meters", f"{km*1000:,} m")],
                        "widget": "unit", "widget_init": {"val": km, "factor": 0.621371, "u1": "km", "u2": "mi"},
                    })

    elif cat == "study":
        # Full: 250 presets * 3 langs = 750
        exams = [
            ("csat-math", "수능 수학 (100분)", "CSAT Math (100m)", "韩国高考数学 (100分)", 100),
            ("toeic-rc", "토익 RC (75분)", "TOEIC RC (75m)", "托业阅读 (75分)", 75),
            ("ncs-math", "NCS 수리능력 (60분)", "NCS Math Drill (60m)", "NCS数理速算 (60分)", 60),
            ("hsk-6", "HSK 6급 (140분)", "HSK Level 6 (140m)", "HSK六级模拟 (140分)", 140),
            ("ielts-reading", "IELTS 리딩 (60분)", "IELTS Reading (60m)", "雅思阅读 (60分)", 60),
            ("sat-math", "SAT Math (70분)", "SAT Math (70m)", "SAT数学 (70分)", 70),
        ]
        if not starter:
            for lvl in range(1, 245):
                exams.append((f"drill-set-{lvl}", f"암산·자료해석 훈련 세트 #{lvl}", f"Mental Math Speed Drill #{lvl}", f"数理速算训练组 #{lvl}", 10 + (lvl % 5) * 5))
        else:
            exams = exams[:3]
        for slug, e_ko, e_en, e_zh, mins in exams:
            for lang, lbl in [("ko", e_ko), ("en", e_en), ("zh", e_zh)]:
                t = f"{lbl} 실전 타이머 & 무한 암산 연습" if lang == "ko" else (f"{lbl} Exam Timer & Infinite Speed Math" if lang == "en" else f"{lbl} 倒计时与无限速算练习")
                specs.append({
                    "cat": cat, "lang": lang, "rel_path": f"study/{lang}/{slug}.html",
                    "title": t, "desc": t, "h1": lbl,
                    "kpi_main": f"{mins} min", "kpi_sub": "Zero-Copyright Infinite Math Generator",
                    "rows": [("Preset Duration", f"{mins} min"), ("Mode", "Timer + Random Math Drill"), ("Privacy", "100% Local Browser")],
                    "widget": "study", "widget_init": {"mins": mins},
                })

    elif cat == "visa_photo":
        # Full: 50 countries * 3 doc types = 150 * 3 langs = 450
        countries = VISA_COUNTRIES[:2] if starter else VISA_COUNTRIES
        docs = [("passport", "여권사진", "Passport Photo", "护照照片")] if starter else [
            ("passport", "여권사진", "Passport Photo", "护照照片"),
            ("visa", "비자사진", "Visa Photo", "签证照片"),
            ("id", "신분증/면허증", "ID / License Photo", "证件/驾照照片"),
        ]
        for c_slug, c_ko, c_en, c_zh, mm_sz, px_sz in countries:
            for d_slug, d_ko, d_en, d_zh in docs:
                for lang, cl, dl in [("ko", c_ko, d_ko), ("en", c_en, d_en), ("zh", c_zh, d_zh)]:
                    t = f"{cl} {dl} 규격 ({mm_sz}) & 서버업로드 없는 로컬 크롭" if lang == "ko" else (f"{cl} {dl} Size ({mm_sz}) - 100% Local Cropper" if lang == "en" else f"{cl}{dl}尺寸规格 ({mm_sz}) - 本地无上传裁剪")
                    specs.append({
                        "cat": cat, "lang": lang, "rel_path": f"visa_photo/{lang}/{c_slug}-{d_slug}.html",
                        "title": t, "desc": t, "h1": f"{cl} {dl} ({mm_sz})",
                        "kpi_main": mm_sz, "kpi_sub": f"Recommended Digital: {px_sz} · White BG",
                        "rows": [("Physical Size", mm_sz), ("Digital Resolution", px_sz), ("Background", "Plain White / Off-White"), ("Server Upload", "0% (Local Only)")],
                        "widget": "visa", "widget_init": {"mm": mm_sz, "px": px_sz},
                    })

    elif cat == "excel_career":
        # Full: (120 funcs + 80 shortcuts + 50 interview) = 250 * 2 langs (KO/EN) = 500
        funcs = EXCEL_FUNCS[:3] if starter else EXCEL_FUNCS
        for fn in funcs:
            slug = fn.lower().replace(".", "-")
            for lang in ["ko", "en"]:
                t = f"엑셀 {fn} 함수 사용법·예제·단축키 퀴즈" if lang == "ko" else f"Excel {fn} Function Syntax, Examples & Quick Drill"
                specs.append({
                    "cat": cat, "lang": lang, "rel_path": f"excel_career/{lang}/excel-{slug}.html",
                    "title": t, "desc": t, "h1": f"Excel {fn}()",
                    "kpi_main": f"={fn}(...)", "kpi_sub": "Interactive Formula & Shortcut Trainer",
                    "rows": [("Function", fn), ("Syntax", f"={fn}(arg1, arg2, ...)"), ("Practice", "Built-in Speed Quiz Below")],
                    "widget": "excel", "widget_init": {"fn": fn},
                })
        if not starter:
            # 80 shortcuts (20 base * 4 apps: Excel, Sheets, Windows, Mac)
            apps = [("excel", "엑셀", "Excel"), ("sheets", "구글시트", "Google Sheets"),
                    ("win", "윈도우", "Windows"), ("mac", "맥(Mac)", "macOS")]
            for a_s, a_ko, a_en in apps:
                for sc_s, key, k_ko, k_en in SHORTCUTS:
                    for lang in ["ko", "en"]:
                        t = f"{a_ko} {key} 단축키 ({k_ko})" if lang == "ko" else f"{a_en} {key} Shortcut ({k_en})"
                        specs.append({
                            "cat": cat, "lang": lang, "rel_path": f"excel_career/{lang}/sc-{a_s}-{sc_s}.html",
                            "title": t, "desc": t, "h1": f"{a_en}: {key}",
                            "kpi_main": key, "kpi_sub": k_ko if lang == "ko" else k_en,
                            "rows": [("Shortcut", key), ("Action", k_ko if lang == "ko" else k_en)],
                            "widget": "excel", "widget_init": {"fn": key},
                        })
            for idx in range(1, 51):
                for lang in ["ko", "en"]:
                    t = f"면접 1분 답변 타이머 & 예상질문 #{idx}" if lang == "ko" else f"1-Minute Interview Timer & Prompt #{idx}"
                    specs.append({
                        "cat": cat, "lang": lang, "rel_path": f"excel_career/{lang}/interview-{idx}.html",
                        "title": t, "desc": t, "h1": t,
                        "kpi_main": "60 sec", "kpi_sub": "Self-Timer (Zero Recording Upload)",
                        "rows": [("Target Time", "60 seconds"), ("Structure", "STAR Method (Situation-Task-Action-Result)")],
                        "widget": "study", "widget_init": {"mins": 1},
                    })

    return specs


# ---------------------------------------------------------------------------
# HTML Template Renderer (Zero External Fonts, CLS-Safe Ad Slot, Interactive JS)
# ---------------------------------------------------------------------------

COMMON_CSS = """
:root{--bg:#f8fafc;--card:#ffffff;--ink:#0f172a;--muted:#475569;--brand:#1d4ed8;--line:#e2e8f0;--accent:#0f766e}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei","Apple SD Gothic Neo","Malgun Gothic",sans-serif;background:var(--bg);color:var(--ink);line-height:1.6}
header{background:#0f172a;color:#fff;padding:14px 20px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
header a{color:#e2e8f0;text-decoration:none;font-weight:600;font-size:14px}
main{max-width:860px;margin:24px auto;padding:0 16px 48px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;margin-bottom:18px;box-shadow:0 1px 3px rgba(15,23,42,.05)}
.badge{display:inline-block;background:#dbeafe;color:#1e40af;font-size:12px;font-weight:700;padding:3px 10px;border-radius:99px;margin-bottom:8px}
h1{margin:0 0 10px;font-size:24px;line-height:1.3}
.kpi{background:#f1f5f9;border-left:4px solid var(--brand);padding:14px 16px;border-radius:10px;margin:14px 0}
.kpi-val{font-size:28px;font-weight:800;color:var(--brand)}
.kpi-sub{font-size:13px;color:var(--muted);margin-top:4px}
table{width:100%;border-collapse:collapse;margin-top:10px;font-size:14px}
th,td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left}
th{background:#f8fafc;color:var(--muted);font-weight:600;width:44%}
.ad-slot{min-height:100px;background:#f1f5f9;border:1px dashed #94a3b8;border-radius:12px;padding:14px;margin:18px 0;text-align:center;color:#475569;font-size:13px}
.widget-box{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:12px}
input,select,button{padding:9px 12px;border-radius:8px;border:1px solid #cbd5e1;font-size:14px}
button{background:var(--brand);color:#fff;border:none;font-weight:600;cursor:pointer}
button:hover{opacity:.92}
.out-box{margin-top:12px;padding:12px;background:#ecfeff;border:1px solid #a5f3fc;border-radius:8px;font-weight:700;color:#155e75}
.links{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.links a{background:#f1f5f9;color:#1e293b;text-decoration:none;padding:6px 10px;border-radius:8px;font-size:13px}
footer{text-align:center;font-size:12px;color:var(--muted);padding:20px;border-top:1px solid var(--line)}
canvas{max-width:100%;border:1px solid var(--line);border-radius:8px;margin-top:10px}
"""


def render_ad_slot(lang: str, cfg: dict) -> str:
    if lang == "zh":
        return (
            f'<div class="ad-slot" role="complementary" aria-label="Promotion">'
            f'<strong>{esc(cfg["zh_promo_title"])}</strong><br>'
            f'<span>{esc(cfg["zh_promo_desc"])}</span> · '
            f'<a href="{esc(cfg["zh_promo_url"])}" rel="noopener noreferrer" target="_blank">查看详情 →</a>'
            f'</div>'
        )
    return (
        f'<div class="ad-slot" role="complementary" aria-label="Advertisement">'
        f'<!-- AdSense Slot ({esc(cfg["adsense_client"])} / {esc(cfg["adsense_slot_ko_en"])}) -->'
        f'<span>Sponsored / AdSense Responsive Slot (CLS-Safe 100px)</span>'
        f'</div>'
    )


def render_widget(spec: dict) -> Tuple[str, str]:
    w = spec["widget"]
    init = json.dumps(spec["widget_init"], ensure_ascii=False)
    if w == "salary":
        html_part = (
            '<div class="widget-box">'
            '<input id="wAnn" type="number" min="1000" max="50000" step="100" aria-label="연봉(만원)">'
            '<input id="wDep" type="number" min="1" max="10" aria-label="부양가족">'
            '<button id="wBtn" type="button">재계산</button>'
            '</div><div id="wOut" class="out-box"></div>'
        )
        js_part = f"""
const INIT={init};
const wAnn=document.getElementById('wAnn'),wDep=document.getElementById('wDep'),wOut=document.getElementById('wOut');
wAnn.value=INIT.annual; wDep.value=INIT.dep;
function run(){{
  const m=(Number(wAnn.value)||0)*10000/12, dep=Math.max(1,Number(wDep.value)||1);
  const np=Math.round(Math.min(Math.max(m,410000),6590000)*0.0475);
  const hi=Math.min(Math.round(m*0.03595),4591740), ltc=Math.round(hi*0.1314), ei=Math.round(m*0.009);
  const tb=Math.max(0,m-np-hi-ltc-ei-dep*125000);
  let inc=0;
  if(tb<=1200000) inc=Math.round(tb*0.03);
  else if(tb<=3500000) inc=Math.round(36000+(tb-1200000)*0.09);
  else if(tb<=7000000) inc=Math.round(243000+(tb-3500000)*0.17);
  else inc=Math.round(838000+(tb-7000000)*0.26);
  const tax=inc+Math.round(inc*0.1);
  const net=Math.round(m-np-hi-ltc-ei-tax);
  wOut.textContent='예상 월 실수령액: '+net.toLocaleString()+'원 (4대보험+세금 공제 '+(np+hi+ltc+ei+tax).toLocaleString()+'원)';
}}
document.getElementById('wBtn').addEventListener('click',run); run();
"""
        return html_part, js_part

    if w == "kname":
        html_part = (
            '<div class="widget-box">'
            '<input id="wName" type="text" maxlength="10" aria-label="Hangul Name">'
            '<button id="wBtn" type="button">Generate Stamp</button>'
            '<button id="wDl" type="button">Download PNG</button>'
            '</div><canvas id="wCv" width="220" height="220"></canvas>'
        )
        js_part = f"""
const INIT={init};
const inp=document.getElementById('wName'), cv=document.getElementById('wCv'), ctx=cv.getContext('2d');
inp.value=INIT.name;
function draw(){{
  const txt=(inp.value||'한글').trim().slice(0,6);
  ctx.fillStyle='#fffdf7'; ctx.fillRect(0,0,220,220);
  ctx.strokeStyle='#b91c1c'; ctx.lineWidth=10; ctx.strokeRect(18,18,184,184);
  ctx.fillStyle='#b91c1c'; ctx.textAlign='center'; ctx.textBaseline='middle';
  ctx.font='bold 46px serif'; ctx.fillText(txt,110,112,164);
}}
document.getElementById('wBtn').addEventListener('click',draw);
document.getElementById('wDl').addEventListener('click',()=>{{
  const a=document.createElement('a'); a.download='korean-stamp.png'; a.href=cv.toDataURL('image/png'); a.click();
}});
draw();
"""
        return html_part, js_part

    if w == "study":
        html_part = (
            '<div class="widget-box">'
            '<button id="wStart" type="button">Start Timer</button>'
            '<button id="wReset" type="button">Reset</button>'
            '<button id="wQuiz" type="button">New Math Drill</button>'
            '</div><div id="wTimer" class="out-box"></div>'
            '<div id="wMath" class="out-box"></div>'
        )
        js_part = f"""
const INIT={init};
let left=(INIT.mins||10)*60, iv=null;
const tEl=document.getElementById('wTimer'), mEl=document.getElementById('wMath');
function showT(){{ tEl.textContent='Timer: '+String(Math.floor(left/60)).padStart(2,'0')+':'+String(left%60).padStart(2,'0'); }}
function newQ(){{
  const a=12+Math.floor(Math.random()*88), b=11+Math.floor(Math.random()*89);
  mEl.textContent='Quick Drill: '+a+' × '+b+' = ? (Click again for next · Answer: '+(a*b)+')';
}}
document.getElementById('wStart').addEventListener('click',()=>{{ if(iv) return; iv=setInterval(()=>{{ if(left>0){{left--;showT();}} }},1000); }});
document.getElementById('wReset').addEventListener('click',()=>{{ clearInterval(iv); iv=null; left=(INIT.mins||10)*60; showT(); }});
document.getElementById('wQuiz').addEventListener('click',newQ);
showT(); newQ();
"""
        return html_part, js_part

    # Universal instant interactive calculator fallback (timezone, sizing, pet, baby, unit, visa, excel, hourly)
    html_part = (
        '<div class="widget-box">'
        '<input id="wVal" type="number" step="any" aria-label="Value">'
        '<button id="wBtn" type="button">Calculate</button>'
        '</div><div id="wOut" class="out-box"></div>'
    )
    js_part = f"""
const INIT={init};
const wVal=document.getElementById('wVal'), wOut=document.getElementById('wOut');
wVal.value=INIT.val ?? INIT.kg ?? INIT.mm ?? INIT.hourly ?? INIT.week ?? 10;
function run(){{
  const v=Number(wVal.value)||0;
  if(INIT.factor){{ wOut.textContent=v+' '+(INIT.u1||'')+' = '+(v*INIT.factor).toFixed(2)+' '+(INIT.u2||''); }}
  else if(INIT.o1!==undefined){{ const d=INIT.o2-INIT.o1; const h=((v+d)%24+24)%24; wOut.textContent=INIT.c1+' '+v+':00 → '+INIT.c2+' '+h.toFixed(1)+':00'; }}
  else if(INIT.kg!==undefined){{ const rer=Math.round(70*Math.pow(Math.max(0.5,v),0.75)); wOut.textContent=v+'kg → RER '+rer+' kcal / MER '+Math.round(rer*1.5)+' kcal/day'; }}
  else if(INIT.hourly!==undefined){{ const wk=INIT.wk||40; const m=Math.round((v*wk + (wk>=15?(wk/40)*8*v:0))*4.345); wOut.textContent='예상 월급: '+m.toLocaleString()+'원'; }}
  else {{ wOut.textContent='Calculated reference for input '+v+' (100% local browser execution).'; }}
}}
document.getElementById('wBtn').addEventListener('click',run); run();
"""
    return html_part, js_part


def render_page(spec: dict, siblings: List[dict], cfg: dict) -> str:
    lang = spec["lang"]
    canonical = f'{cfg["base_url"].rstrip("/")}/{spec["rel_path"]}'
    rows_html = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in spec["rows"])
    w_html, w_js = render_widget(spec)
    sib_links = "".join(
        f'<a href="../../{esc(s["rel_path"])}">{esc(s["h1"])}</a>'
        for s in siblings[:6] if s["rel_path"] != spec["rel_path"]
    )
    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": spec["title"],
        "url": canonical,
        "applicationCategory": "UtilityApplication",
        "operatingSystem": "All",
    }, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(spec["title"])}</title>
<meta name="description" content="{esc(spec["desc"])}">
<link rel="canonical" href="{esc(canonical)}">
<script type="application/ld+json">{json_ld}</script>
<style>{COMMON_CSS}</style>
</head>
<body>
<header>
  <a href="../../index.html">{esc(cfg["site_name"])}</a>
  <a href="{esc(cfg["imweb_main_url"])}" rel="noopener noreferrer" target="_blank">Main Site ↗</a>
</header>
<main>
  <article class="card">
    <span class="badge">{esc(spec["cat"].upper())} · {esc(lang.upper())}</span>
    <h1>{esc(spec["h1"])}</h1>
    <p>{esc(spec["desc"])}</p>
    <div class="kpi">
      <div class="kpi-val">{esc(spec["kpi_main"])}</div>
      <div class="kpi-sub">{esc(spec["kpi_sub"])}</div>
    </div>
    <table><tbody>{rows_html}</tbody></table>
  </article>
  {render_ad_slot(lang, cfg)}
  <section class="card">
    <h2>Interactive Tool (100% Local · Zero PII)</h2>
    {w_html}
  </section>
  <section class="card">
    <h2>Related Pages</h2>
    <div class="links">{sib_links}</div>
  </section>
</main>
<footer>
  © 2026 {esc(cfg["site_name"])} · Zero-PII Static Utility · Reference estimates only.
</footer>
<script>{w_js}</script>
</body>
</html>
"""


def write_hub_and_seo(all_specs: List[dict], cfg: dict) -> dict:
    base_url = cfg["base_url"].rstrip("/")
    lastmod = cfg["last_modified"]
    # Root index.html
    by_cat: Dict[str, List[dict]] = {}
    for sp in all_specs:
        by_cat.setdefault(sp["cat"], []).append(sp)

    cards_html = []
    for c_slug, c_ko, c_en, c_zh in CATEGORIES:
        items = by_cat.get(c_slug, [])
        sample_links = "".join(
            f'<a href="{esc(it["rel_path"])}">{esc(it["h1"])}</a>'
            for it in items[:4]
        )
        cards_html.append(
            f'<div class="card"><span class="badge">{esc(c_slug.upper())} · {len(items):,} pages</span>'
            f'<h2>{esc(c_ko)} / {esc(c_en)}</h2>'
            f'<div class="links">{sample_links}</div></div>'
        )

    index_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(cfg["site_name"])} — 10-Category Global Hub</title>
<meta name="description" content="10-category global KO/EN/ZH static utility & calculator hub (Zero-PII, fast worldwide loading).">
<style>{COMMON_CSS}</style>
</head>
<body>
<header>
  <a href="index.html">{esc(cfg["site_name"])}</a>
  <a href="{esc(cfg["imweb_main_url"])}" rel="noopener noreferrer" target="_blank">Imweb Main ↗</a>
</header>
<main>
  <div class="card">
    <span class="badge">GLOBAL PSEO HUB · KO / EN / ZH</span>
    <h1>{esc(cfg["site_name"])}</h1>
    <p>Total generated pages in this build: <strong>{len(all_specs):,}</strong> across {len(by_cat)} categories.</p>
  </div>
  {''.join(cards_html)}
</main>
<footer>© 2026 {esc(cfg["site_name"])}</footer>
</body>
</html>
"""
    (DIST_DIR / "index.html").write_text(index_html, encoding="utf-8")

    # Split sitemaps (max_urls_per_sitemap per XML file)
    max_per = int(cfg.get("max_urls_per_sitemap", 2000))
    urls = [f"{base_url}/"] + [f"{base_url}/{sp['rel_path']}" for sp in all_specs]
    sitemap_files = []
    for idx in range(0, len(urls), max_per):
        chunk = urls[idx:idx + max_per]
        sm_name = f"sitemap_{idx // max_per + 1}.xml"
        entries = "".join(
            f"  <url><loc>{esc(u)}</loc><lastmod>{esc(lastmod)}</lastmod></url>\n"
            for u in chunk
        )
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + "</urlset>\n"
        (DIST_DIR / sm_name).write_text(xml, encoding="utf-8")
        sitemap_files.append(sm_name)

    sm_index_entries = "".join(
        f"  <sitemap><loc>{esc(base_url)}/{esc(f)}</loc><lastmod>{esc(lastmod)}</lastmod></sitemap>\n"
        for f in sitemap_files
    )
    sm_index = '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + sm_index_entries + "</sitemapindex>\n"
    (DIST_DIR / "sitemap_index.xml").write_text(sm_index, encoding="utf-8")

    (DIST_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {base_url}/sitemap_index.xml\n", encoding="utf-8"
    )
    (DIST_DIR / "ads.txt").write_text(
        f"google.com, {cfg['adsense_client'].replace('ca-', '')}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8"
    )
    if cfg.get("cname"):
        (DIST_DIR / "CNAME").write_text(cfg["cname"].strip() + "\n", encoding="utf-8")

    return {"total_pages": len(all_specs), "sitemaps": sitemap_files}


def main():
    parser = argparse.ArgumentParser(description="10,000+ Page Global pSEO Factory")
    parser.add_argument("--mode", choices=["starter", "category", "full"], default="starter")
    parser.add_argument("--cat", default="", help="Category slug when --mode category")
    parser.add_argument("--dry-run", action="store_true", help="Print page counts without writing files")
    args = parser.parse_args()

    cfg = load_config()
    target_cats = [c[0] for c in CATEGORIES]
    if args.mode == "category":
        if args.cat not in target_cats:
            raise SystemExit(f"Unknown category '{args.cat}'. Choose from: {', '.join(target_cats)}")
        target_cats = [args.cat]

    starter = args.mode == "starter"
    all_specs: List[dict] = []
    counts: Dict[str, int] = {}
    for c in target_cats:
        c_specs = build_category_specs(c, starter=starter)
        counts[c] = len(c_specs)
        all_specs.extend(c_specs)

    print(f"=== Build Plan (mode={args.mode}, dry_run={args.dry_run}) ===")
    for k, v in counts.items():
        print(f"  - {k:14s}: {v:,} pages")
    print(f"  TOTAL           : {len(all_specs):,} pages")

    if args.dry_run:
        return

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    by_cat: Dict[str, List[dict]] = {}
    for sp in all_specs:
        by_cat.setdefault(sp["cat"], []).append(sp)

    for sp in all_specs:
        out_path = DIST_DIR / sp["rel_path"]
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_page(sp, by_cat[sp["cat"]], cfg), encoding="utf-8")

    meta = write_hub_and_seo(all_specs, cfg)
    print(f"Built {meta['total_pages']:,} pages + {len(meta['sitemaps'])} split sitemaps in {DIST_DIR}")


if __name__ == "__main__":
    main()
