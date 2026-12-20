#!/usr/bin/env python3
"""
Global 7-Language SEO Engine (KO / EN / ZH-Hans / ZH-Hant / JA / ES / VI)
+ 3 Extra High-RPM Real Mathematical Engines (Loan/Interest, Real Estate Fee, BMI/BMR)
All inside ONE unified site (DaPool) with full hreflang SEO cross-linking.
"""
import html
from typing import Dict, List, Tuple

esc = lambda s: html.escape(str(s), quote=True)

LANGS = [
    ("ko", "ko", "", "한국어", "다풀 (DaPool)"),
    ("en", "en", "lang/en/", "English", "DaPool"),
    ("zh-cn", "zh-Hans", "lang/zh-cn/", "简体中文", "DaPool 达普"),
    ("zh-tw", "zh-Hant", "lang/zh-tw/", "繁體中文", "DaPool 達普"),
    ("ja", "ja", "lang/ja/", "日本語", "DaPool"),
    ("es", "es", "lang/es/", "Español", "DaPool"),
    ("vi", "vi", "lang/vi/", "Tiếng Việt", "DaPool"),
]

LANG_HOME_COPY: Dict[str, dict] = {
    "en": {
        "title": "DaPool — Free Exam CBT, Global Converters & 2026 Korea Medical/Beauty Guides",
        "h1": "Exams, Everyday Tools & Korea Guides in One Place",
        "sub": "Free Korean driving license CBT, world time zones, KR/US/EU/CN sizing, 50-country visa photo specs, Hangul stamp maker, and 2026 K-Medical & K-Beauty cost guides.",
        "cats": [
            ("Driving & TOPIK CBT", "Practice Korean driving license & TOPIK mock exams with instant grading.", "cbt-driving.html"),
            ("2026 K-Medical Guide", "Health checkup ($500-$1,500), dental implants, LASIK/SMILE & 2026 VAT update.", "medical.html"),
            ("2026 K-Beauty & Surgery", "Rhinoplasty, eye surgery, Ulthera/Thermage lifting & Rejuran cost/stay timelines.", "beauty.html"),
            ("Global Converters", "30-city time zones, KR/US/EU/CN shoe & clothing sizes, 50-country visa photos.", "tools.html"),
            ("Korea Travel & Tax-Free", "2026 Incheon Airport transit, T-money, general shopping tax refund & emergency info.", "travel.html"),
        ],
    },
    "zh-cn": {
        "title": "DaPool — 韩国驾照中文题库、跨境换算工具与2026赴韩医疗医美指南",
        "h1": "考试刷题、实用换算与赴韩医疗旅游一站式平台",
        "sub": "免费韩国驾照中文模拟考试、中韩欧美鞋码尺码换算、全球30城时差、50国签证照片尺寸、韩文印章生成及2026赴韩体检医美参考费用。",
        "cats": [
            ("韩国驾照中文 CBT", "依据韩国道路交通法整理的中文模拟考试，含即时判分与解析。", "cbt-driving.html"),
            ("2026 赴韩体检·牙科·眼科", "综合体检($500-$1,500)、种植牙、激光近视及2026医美退税政策变动。", "medical.html"),
            ("2026 韩国整形·皮肤科指南", "隆鼻、眼部、美版超声刀/热玛吉、丽珠兰参考价格与建议停留天数。", "beauty.html"),
            ("中韩跨境实用工具", "中韩鞋码服装尺码对照、全球时差、50国签证照片尺寸与韩文印章。", "tools.html"),
            ("2026 韩国自由行指南", "仁川机场交通、T-money卡、普通购物退税及紧急联系电话。", "travel.html"),
        ],
    },
    "zh-tw": {
        "title": "DaPool — 韓國駕照繁中題庫、跨境換算工具與2026赴韓醫美健檢指南",
        "h1": "免費題庫、生活換算與2026韓國醫美健檢一站搞定",
        "sub": "免註冊即用：韓國駕照筆試、台韓歐美鞋碼服飾換算、全球時差、50國護照簽證照規格、韓文印章與2026韓國健檢/醫美費用停留天數參考。",
        "cats": [
            ("韓國駕照筆試 CBT", "韓國道路交通法核心模擬考題，附即時批改與重點解析。", "cbt-driving.html"),
            ("2026 韓國健檢·牙科·眼科", "高階健檢($500-$1,500)、植牙、SMILE近視雷射與2026退稅新制說明。", "medical.html"),
            ("2026 韓國醫美·皮膚科攻略", "隆鼻、雙眼皮、音波/電波拉提、麗珠蘭費用區間與建議停留天數。", "beauty.html"),
            ("台韓常用換算工具", "韓國鞋碼與服飾尺碼換算、世界時差、簽證照片規格與韓文印章。", "tools.html"),
            ("2026 韓國自由行必備", "機場交通、氣候同行卡/T-money、一般購物退稅與緊急聯絡資訊。", "travel.html"),
        ],
    },
    "ja": {
        "title": "DaPool — 韓国美容・皮膚科・健診ガイド＆グローバル計算・変換ツール",
        "h1": "韓国美容・医療ガイドから実用計算・資格CBTまで一か所で",
        "sub": "2026年韓国美容皮膚科(ウルセラ・サーマクール・リジュラン)・整形費用目安、付加価値税還付終了情報、日韓サイズ変換、時差、パスポート写真規格。",
        "cats": [
            ("韓国運転免許・TOPIK CBT", "韓国交通法規・TOPIK対策の無料オンライン模擬試験。", "cbt-driving.html"),
            ("2026 韓国健康診断・歯科・眼科", "人間ドック($500-$1,500)・インプラント・SMILEレーシックと2026年VAT情報。", "medical.html"),
            ("2026 韓国美容皮膚科・整形ガイド", "鼻・目整形、ウルセラ/サーマクール、リジュランの費用目安と滞在日数。", "beauty.html"),
            ("日韓サイズ・時差・変換ツール", "靴・服サイズ変換、世界30都市時差、50か国ビザ写真規格、ハングル印鑑。", "tools.html"),
            ("2026 韓国旅行・免税ガイド", "仁川空港アクセス、T-money、一般ショッピング免税と緊急連絡先。", "travel.html"),
        ],
    },
    "es": {
        "title": "DaPool — Herramientas Globales, Conversores y Guía de Corea 2026",
        "h1": "Exámenes, Conversores Globales y Guías de Corea en Un Solo Sitio",
        "sub": "Conversor de tallas (KR/US/EU/CN), husos horarios de 30 ciudades, requisitos de fotos de visa de 50 países, sello coreano y guía médica/estética de Corea 2026.",
        "cats": [
            ("Examen de Conducir Corea (CBT)", "Práctica gratuita estilo examen oficial de tránsito coreano con explicaciones.", "cbt-driving.html"),
            ("Guía Médica Corea 2026", "Chequeos médicos ($500-$1,500), implantes dentales, LASIK y cambio de IVA 2026.", "medical.html"),
            ("Estética y K-Beauty 2026", "Rangos de precios y estancia para rinoplastia, Ulthera, Thermage y cuidado facial.", "beauty.html"),
            ("Conversores Globales", "Tallas de calzado y ropa, zona horaria mundial, fotos de pasaporte y unidades.", "tools.html"),
            ("Viaje a Corea 2026", "Transporte desde Incheon, tarjeta T-money, reembolso de impuestos y emergencias.", "travel.html"),
        ],
    },
    "vi": {
        "title": "DaPool — Thi Thử Bằng Lái Xe Hàn Quốc, Công Cụ Chuyển Đổi & Y Tế Hàn 2026",
        "h1": "Luyện Thi CBT, Công Cụ Tiện Ích & Cẩm Nang Hàn Quốc 2026",
        "sub": "Thi thử lý thuyết bằng lái xe Hàn Quốc, quy đổi size giày/quần áo Hàn-Mỹ-Âu-Trung, múi giờ 30 thành phố, ảnh hộ chiếu 50 quốc gia và cẩm nang y tế/thẩm mỹ 2026.",
        "cats": [
            ("Thi Thử Bằng Lái Xe Hàn Quốc", "Bộ đề trắc nghiệm luật giao thông Hàn Quốc chấm điểm tức thì kèm giải thích.", "cbt-driving.html"),
            ("Cẩm Nang Y Tế Hàn Quốc 2026", "Khám tổng quát ($500-$1,500), trồng răng Implant, mắt SMILE & quy định VAT 2026.", "medical.html"),
            ("Thẩm Mỹ & Da Liễu K-Beauty 2026", "Chi phí tham khảo và thời gian lưu trú cho nâng mũi, mắt, Ulthera, Rejuran.", "beauty.html"),
            ("Công Cụ Quy Đổi Toàn Cầu", "Quy đổi size giày/áo, múi giờ thế giới, kích thước ảnh visa 50 nước, tên tiếng Hàn.", "tools.html"),
            ("Du Lịch & Hoàn Thuế Hàn Quốc", "Di chuyển sân bay Incheon, thẻ T-money, hoàn thuế mua sắm và số khẩn cấp.", "travel.html"),
        ],
    },
}

LOCALIZED_DRIVING_QS: Dict[str, List[dict]] = {
    "en": [
        {"number": 1, "question": "What is the default legal speed limit in a Korean School Zone?", "choices": ["20 km/h", "30 km/h", "50 km/h", "60 km/h"], "answer": 2, "explanation": "Default speed limit in Korean School Zones is 30 km/h."},
        {"number": 2, "question": "At what BAC level is a Korean driver's license revoked on a first offense?", "choices": ["0.03%", "0.05%", "0.08%", "0.10%"], "answer": 3, "explanation": "BAC 0.08% or higher triggers immediate revocation."},
        {"number": 3, "question": "Who has priority at a roundabout in Korea?", "choices": ["Circulating vehicles inside the roundabout", "Entering vehicles", "Trucks", "Faster cars"], "answer": 1, "explanation": "Vehicles already circulating have right-of-way."},
        {"number": 4, "question": "How much must you slow down when rain makes the road wet?", "choices": ["10%", "20%", "30%", "50%"], "answer": 2, "explanation": "Reduce maximum speed by 20% on wet roads."},
        {"number": 5, "question": "How much must you slow down when visibility drops to 100m or less?", "choices": ["20%", "30%", "50%", "70%"], "answer": 3, "explanation": "Reduce maximum speed by 50% when visibility is 100m or less."},
    ],
    "zh-cn": [
        {"number": 1, "question": "韩国儿童保护区（学校区域）默认限速是多少？", "choices": ["20公里/小时", "30公里/小时", "50公里/小时", "60公里/小时"], "answer": 2, "explanation": "韩国儿童保护区默认最高限速为30公里/小时。"},
        {"number": 2, "question": "在韩国酒驾初犯直接吊销驾照的血液酒精浓度是？", "choices": ["0.03%", "0.05%", "0.08%", "0.10%"], "answer": 3, "explanation": "血液酒精浓度0.08%以上直接吊销驾照。"},
        {"number": 3, "question": "进入环岛时哪方车辆享有优先权？", "choices": ["环岛内正在行驶的车辆", "准备驶入的车辆", "大型货车", "车速快的车辆"], "answer": 1, "explanation": "环岛内已旋转行驶的车辆优先。"},
        {"number": 4, "question": "下雨路面湿滑时应按最高限速减速多少？", "choices": ["10%", "20%", "30%", "50%"], "answer": 2, "explanation": "雨天路面湿滑须减速20%。"},
        {"number": 5, "question": "暴雨大雾能见度不足100米时须减速多少？", "choices": ["20%", "30%", "50%", "70%"], "answer": 3, "explanation": "能见度100米以内或结冰路面须减速50%。"},
    ],
    "zh-tw": [
        {"number": 1, "question": "韓國兒童保護區（學區）法定預設最高限速是多少？", "choices": ["時速20公里", "時速30公里", "時速50公里", "時速60公里"], "answer": 2, "explanation": "韓國兒童保護區預設最高限速為時速30公里以下。"},
        {"number": 2, "question": "在韓國酒駕初犯直接吊銷駕照的血液酒精濃度標準是？", "choices": ["0.03%以上", "0.05%以上", "0.08%以上", "0.10%以上"], "answer": 3, "explanation": "血液酒精濃度達0.08%以上即直接吊銷駕照。"},
        {"number": 3, "question": "行經圓環時哪一方車輛擁有優先通行權？", "choices": ["已在圓環內行駛的車輛", "準備進入圓環的車輛", "大型貨車", "車速較快的車輛"], "answer": 1, "explanation": "已在圓環內繞行之車輛享有優先權。"},
        {"number": 4, "question": "下雨造成路面濕滑時須比最高速限減速多少？", "choices": ["10%", "20%", "30%", "50%"], "answer": 2, "explanation": "雨天路面濕滑須減速20%行駛。"},
        {"number": 5, "question": "暴雨濃霧導致能見度100公尺以內時須減速多少？", "choices": ["20%", "30%", "50%", "70%"], "answer": 3, "explanation": "能見度100公尺以內或路面結冰須減速50%。"},
    ],
    "ja": [
        {"number": 1, "question": "韓国のスクールゾーン（児童保護区域）の基本制限速度は？", "choices": ["時速20km以下", "時速30km以下", "時速50km以下", "時速60km以下"], "answer": 2, "explanation": "韓国の児童保護区域は原則時速30km以下です。"},
        {"number": 2, "question": "韓国で飲酒運転の免許取消基準となる血中アルコール濃度は？", "choices": ["0.03%以上", "0.05%以上", "0.08%以上", "0.10%以上"], "answer": 3, "explanation": "0.03〜0.08%未満は免許停止、0.08%以上は免許取消です。"},
        {"number": 3, "question": "ラウンドアバウト（環状交差点）で優先権がある車両は？", "choices": ["すでに環道内を走行中の車両", "これから進入する車両", "大型トラック", "速度が速い車両"], "answer": 1, "explanation": "環道内を走行している車両が優先です。"},
        {"number": 4, "question": "雨で路面が濡れている場合の法定減速基準は？", "choices": ["10%減速", "20%減速", "30%減速", "50%減速"], "answer": 2, "explanation": "雨天で路面が濡れている時は最高速度の20%減速が必要です。"},
        {"number": 5, "question": "豪雨や霧で視界が100m以内の場合の法定減速基準は？", "choices": ["20%減速", "30%減速", "50%減速", "70%減速"], "answer": 3, "explanation": "視界100m以内または凍結路面では50%減速が義務です。"},
    ],
    "es": [
        {"number": 1, "question": "¿Cuál es el límite de velocidad estándar en una zona escolar en Corea?", "choices": ["20 km/h", "30 km/h", "50 km/h", "60 km/h"], "answer": 2, "explanation": "El límite legal estándar en zonas escolares coreanas es de 30 km/h."},
        {"number": 2, "question": "¿Con qué nivel de alcohol en sangre se revoca la licencia en Corea en la primera infracción?", "choices": ["0.03%", "0.05%", "0.08%", "0.10%"], "answer": 3, "explanation": "Un nivel de 0.08% o superior conlleva revocación inmediata."},
        {"number": 3, "question": "¿Quién tiene prioridad en una rotonda en Corea?", "choices": ["Los vehículos que ya circulan dentro", "Los vehículos que entran", "Los camiones", "Los vehículos más rápidos"], "answer": 1, "explanation": "Los vehículos que ya circulan en la rotonda tienen prioridad."},
        {"number": 4, "question": "¿Cuánto debe reducir la velocidad cuando la lluvia moja el pavimento?", "choices": ["10%", "20%", "30%", "50%"], "answer": 2, "explanation": "Se debe reducir la velocidad máxima en un 20% con pavimento mojado."},
        {"number": 5, "question": "¿Cuánto debe reducir la velocidad si la visibilidad es de 100 metros o menos?", "choices": ["20%", "30%", "50%", "70%"], "answer": 3, "explanation": "Con visibilidad de 100 m o menos, reduzca la velocidad máxima en un 50%."},
    ],
    "vi": [
        {"number": 1, "question": "Tốc độ giới hạn mặc định tại khu vực bảo vệ trẻ em (School Zone) ở Hàn Quốc là bao nhiêu?", "choices": ["20 km/h", "30 km/h", "50 km/h", "60 km/h"], "answer": 2, "explanation": "Luật giao thông Hàn Quốc quy định tốc độ mặc định tại School Zone là dưới 30 km/h."},
        {"number": 2, "question": "Nồng độ cồn trong máu bao nhiêu sẽ bị thu hồi bằng lái ngay lần vi phạm đầu tiên tại Hàn Quốc?", "choices": ["0.03% trở lên", "0.05% trở lên", "0.08% trở lên", "0.10% trở lên"], "answer": 3, "explanation": "Từ 0.03% đến dưới 0.08% bị đình chỉ, từ 0.08% trở lên bị thu hồi bằng lái."},
        {"number": 3, "question": "Tại vòng xuyến (bùng binh) ở Hàn Quốc, xe nào được quyền ưu tiên?", "choices": ["Xe đang lưu thông trong vòng xuyến", "Xe chuẩn bị đi vào vòng xuyến", "Xe tải lớn", "Xe chạy nhanh hơn"], "answer": 1, "explanation": "Xe đang di chuyển bên trong vòng xuyến luôn có quyền ưu tiên."},
        {"number": 4, "question": "Khi trời mưa làm ướt mặt đường, cần giảm bao nhiêu phần trăm tốc độ tối đa?", "choices": ["10%", "20%", "30%", "50%"], "answer": 2, "explanation": "Khi đường ướt do mưa, phải giảm 20% so với tốc độ tối đa."},
        {"number": 5, "question": "Khi mưa bão hoặc sương mù làm tầm nhìn dưới 100m, cần giảm bao nhiêu phần trăm tốc độ?", "choices": ["20%", "30%", "50%", "70%"], "answer": 3, "explanation": "Tầm nhìn dưới 100m hoặc đường đóng băng bắt buộc giảm 50% tốc độ tối đa."},
    ],
}


def build_extra_high_rpm_pages(stage: int) -> List[dict]:
    """3 high-RPM mathematical pSEO engines: Loan/Interest (600p), Real Estate Fee (500p), BMI/BMR (500p)."""
    specs: List[dict] = []
    # 1. Loan & Interest (원리금균등 월상환액)
    principals = [1000, 2000, 3000, 5000, 7000, 10000, 15000, 20000, 30000, 40000, 50000, 70000, 80000, 100000]  # 만원
    rates = [3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0]
    years_list = [3, 5, 10, 20, 30]
    loan_all = []
    for p in principals:
        for r in rates:
            for y in years_list:
                m_r = (r / 100.0) / 12.0
                n = y * 12
                pmt = (p * 10000) * (m_r * (1 + m_r) ** n) / ((1 + m_r) ** n - 1)
                tot_int = pmt * n - (p * 10000)
                loan_all.append({
                    "rel_path": f"loan/p{p}-r{str(r).replace('.','_')}-y{y}.html",
                    "cat": "finance",
                    "title": f"대출 {p:,}만 원 연 {r}% {y}년 원리금균등 월 상환액 계산",
                    "kpi_val": f"월 {round(pmt):,}원",
                    "kpi_sub": f"총 이자 약 {round(tot_int):,}원 · 총 상환액 {round(pmt * n):,}원",
                    "rows": [("대출 원금", f"{p:,}만 원"), ("연 이자율", f"{r}%"), ("상환 기간", f"{y}년 ({n}개월)"), ("월 원리금균등 상환액", f"{round(pmt):,}원"), ("총 이자 합계", f"{round(tot_int):,}원")],
                })
    specs.extend(loan_all[:15 if stage == 1 else (200 if stage == 2 else 600)])

    # 2. Real Estate Brokerage Fee (법정 상한 중개보수)
    re_all = []
    for kind, label in [("sale", "매매"), ("rent", "전세·임대")]:
        for amt in range(5000, 205000, 1000):  # 5천만 ~ 20억 (만원)
            if kind == "sale":
                if amt < 5000:
                    rate, cap = 0.6, 25
                elif amt < 20000:
                    rate, cap = 0.5, 80
                elif amt < 90000:
                    rate, cap = 0.4, None
                elif amt < 120000:
                    rate, cap = 0.5, None
                elif amt < 150000:
                    rate, cap = 0.6, None
                else:
                    rate, cap = 0.7, None
            else:
                if amt < 5000:
                    rate, cap = 0.5, 20
                elif amt < 10000:
                    rate, cap = 0.4, 30
                elif amt < 60000:
                    rate, cap = 0.3, None
                elif amt < 120000:
                    rate, cap = 0.4, None
                elif amt < 150000:
                    rate, cap = 0.5, None
                else:
                    rate, cap = 0.6, None
            fee = amt * rate / 100.0
            if cap is not None:
                fee = min(fee, cap)
            vat = fee * 0.1
            re_all.append({
                "rel_path": f"realestate/{kind}-{amt}.html",
                "cat": "finance",
                "title": f"주택 {label} {amt/10000:.1f}억 ({amt:,}만 원) 부동산 중개보수(복비) 상한 계산",
                "kpi_val": f"최대 {round(fee * 10000):,}원",
                "kpi_sub": f"상한요율 {rate}% · 부가세(10%) 별도 약 {round(vat * 10000):,}원",
                "rows": [("거래 유형", f"주택 {label}"), ("거래 금액", f"{amt:,}만 원"), ("법정 상한요율", f"{rate}%"), ("중개보수 상한액", f"{round(fee * 10000):,}원"), ("부가세 포함(10%)", f"{round((fee + vat) * 10000):,}원")],
            })
    specs.extend(re_all[:15 if stage == 1 else (200 if stage == 2 else 400)])

    # 3. BMI & BMR (Mifflin-St Jeor)
    bmi_all = []
    for h in range(150, 192, 2):
        for w in range(42, 108, 3):
            bmi = w / ((h / 100.0) ** 2)
            grade = "저체중" if bmi < 18.5 else ("정상" if bmi < 23 else ("과체중" if bmi < 25 else "비만"))
            bmr_m = round(10 * w + 6.25 * h - 5 * 30 + 5)
            bmr_f = round(10 * w + 6.25 * h - 5 * 30 - 161)
            bmi_all.append({
                "rel_path": f"health/bmi-h{h}-w{w}.html",
                "cat": "life",
                "title": f"키 {h}cm 몸무게 {w}kg BMI 비만도 및 기초대사량 계산",
                "kpi_val": f"BMI {bmi:.1f} ({grade})",
                "kpi_sub": f"30세 기준 기초대사량 남성 {bmr_m:,}kcal / 여성 {bmr_f:,}kcal",
                "rows": [("신장 / 체중", f"{h}cm / {w}kg"), ("BMI 지수", f"{bmi:.1f}"), ("대한비만학회 기준", grade), ("기초대사량(남, 30세)", f"{bmr_m:,} kcal/일"), ("기초대사량(여, 30세)", f"{bmr_f:,} kcal/일")],
            })
    specs.extend(bmi_all[:15 if stage == 1 else (200 if stage == 2 else 500)])
    return specs


def hreflang_tags(base_url: str, page_suffix: str) -> str:
    tags = []
    for code, hl, prefix, _, _ in LANGS:
        href = f"{base_url}/{prefix}{page_suffix}".replace("//", "/").replace("https:/", "https://").replace("http:/", "http://")
        tags.append(f'<link rel="alternate" hreflang="{hl}" href="{esc(href)}">')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="{esc(base_url)}/lang/en/{esc(page_suffix)}">')
    return "\n".join(tags)


def render_7lang_pages(out_dir, base_url: str, css: str, contact_bar_fn, cfg: dict) -> List[str]:
    """Generates full 6 international language hubs + localized K-Medical, K-Beauty, Tools, Travel & Driving CBT."""
    rels: List[str] = []
    lang_nav = " ".join(f'<a href="../../{p}index.html">{lbl}</a>' for _, _, p, lbl, _ in LANGS)

    for code, hl, prefix, lbl, brand in LANGS:
        if code == "ko":
            continue
        cp = LANG_HOME_COPY[code]
        ldir = out_dir / prefix
        ldir.mkdir(parents=True, exist_ok=True)
        hl_idx = hreflang_tags(base_url, "index.html")
        cards = "".join(f'<a class="tile" href="{esc(href)}"><span class="badge">{esc(lbl)}</span><h3>{esc(t)}</h3><p style="font-size:13px;color:var(--muted)">{esc(d)}</p></a>' for t, d, href in cp["cats"])
        idx_html = f"""<!DOCTYPE html><html lang="{esc(hl)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(cp["title"])}</title>{hl_idx}<style>{css}</style></head><body data-cat="global">
<div class="top"><strong>{esc(brand)}</strong><div class="top-nav">{lang_nav}</div></div>
<main><div class="ad-container" data-slot="top"></div>
<section class="card"><span class="badge">{esc(lbl)}</span><h1>{esc(cp["h1"])}</h1><p style="color:var(--muted)">{esc(cp["sub"])}</p><div class="grid">{cards}</div></section>
<div class="ad-container" data-slot="bottom"></div></main>{contact_bar_fn(cfg, "en" if code not in ("zh-cn", "zh-tw") else "zh", "../../")}<script src="../../assets/ads-config.js" defer></script></body></html>"""
        (ldir / "index.html").write_text(idx_html, encoding="utf-8")
        rels.append(f"{prefix}index.html")

        # Sub-pages: medical.html, beauty.html, tools.html, travel.html
        sub_defs = [
            ("medical.html", "medical", cp["cats"][1][0], cp["cats"][1][1], [("Health Checkup", "$500–$1,500 (1–2 days)"), ("Dental Implant", "$800–$1,500/tooth (5–7 days)"), ("2026 VAT Policy", "Foreign cosmetic medical 10% VAT refund ended Dec 31, 2025")]),
            ("beauty.html", "beauty", cp["cats"][2][0], cp["cats"][2][1], [("Dermatology / Ulthera / Rejuran", "$100–$3,500 (3–5 days)"), ("Primary Rhinoplasty", "$3,000–$7,000 (7–14 days)"), ("Eye Surgery", "5–7 days stitch removal timeline")]),
            ("tools.html", "global", cp["cats"][3][0], cp["cats"][3][1], [("30-City Time Zones", "../../timezone/"), ("KR/US/EU/CN Sizing", "../../sizing/"), ("50-Country Visa Photos", "../../visa_photo/"), ("Hangul Name & Stamp", "../../kname/")]),
            ("travel.html", "global", cp["cats"][4][0], cp["cats"][4][1], [("Airport Transit", "AREX Express / Limousine Bus to Seoul"), ("Transit Card", "T-money / Climate Card"), ("General Shopping Tax-Free", "Passport required at participating stores (cosmetic medical VAT refund ended 2025.12.31)")]),
        ]
        for fname, bcat, stitle, sdesc, rows in sub_defs:
            hl_sub = hreflang_tags(base_url, fname)
            tr_html = "".join(
                f'<tr><th>{esc(k)}</th><td>' + (f'<a href="{esc(v)}" style="color:var(--brand);font-weight:700">Open Tool →</a>' if v.startswith("../../") else esc(v)) + '</td></tr>'
                for k, v in rows
            )
            sh = f"""<!DOCTYPE html><html lang="{esc(hl)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(stitle)} — {esc(brand)}</title>{hl_sub}<style>{css}</style></head><body data-cat="{esc(bcat)}">
<div class="top"><div class="top-nav"><a href="index.html">← {esc(brand)} ({esc(lbl)})</a><a href="../../index.html">KR Home</a></div></div>
<main><div class="ad-container" data-slot="top"></div>
<article class="card"><span class="badge">{esc(lbl)}</span><h1>{esc(stitle)}</h1><p>{esc(sdesc)}</p><table>{tr_html}</table></article>
<div class="ad-container" data-slot="bottom"></div></main>{contact_bar_fn(cfg, "en" if code not in ("zh-cn", "zh-tw") else "zh", "../../")}<script src="../../assets/ads-config.js" defer></script></body></html>"""
            (ldir / fname).write_text(sh, encoding="utf-8")
            rels.append(f"{prefix}{fname}")

        # Localized interactive Driving License CBT page
        dqs = LOCALIZED_DRIVING_QS[code]
        import json
        q_json = json.dumps(dqs, ensure_ascii=False).replace("</", "<\\/")
        cbt_h = f"""<!DOCTYPE html><html lang="{esc(hl)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(cp["cats"][0][0])} — {esc(brand)}</title>{hreflang_tags(base_url, "cbt-driving.html")}<style>{css}</style></head><body data-cat="exams">
<div class="top"><div class="top-nav"><a href="index.html">← {esc(brand)} ({esc(lbl)})</a></div><span class="badge" id="sc">0 / {len(dqs)}</span></div>
<main><div class="ad-container" data-slot="top"></div>
<article class="card"><span class="badge">CBT · {esc(lbl)}</span><h1>{esc(cp["cats"][0][0])}</h1><div id="qb"></div><div class="bar" style="margin-top:12px"><button class="btn" id="pb" type="button">←</button><button class="btn primary" id="nb" type="button">→</button></div></article>
<div class="ad-container" data-slot="bottom"></div></main>{contact_bar_fn(cfg, "en" if code not in ("zh-cn", "zh-tw") else "zh", "../../")}
<script>const QS={q_json};let i=0,pk={{}};function r(){{const q=QS[i],b=document.getElementById('qb');const p=pk[q.number];const ok=Object.keys(pk).filter(k=>pk[k]===QS.find(x=>x.number==k).answer).length;document.getElementById('sc').textContent=ok+' / '+QS.length;b.innerHTML='<p style="font-weight:700">'+q.number+'. '+q.question+'</p><div id="os"></div>'+(p?'<div class="exp">'+q.explanation+'</div>':'');const os=document.getElementById('os');q.choices.forEach((c,ix)=>{{const bt=document.createElement('button');bt.className='opt'+(p?(ix+1===q.answer?' ok':(ix+1===p?' ng':'')):'');bt.textContent=(ix+1)+'. '+c;bt.onclick=()=>{{pk[q.number]=ix+1;r();}};os.appendChild(bt);}});}}document.getElementById('pb').onclick=()=>{{if(i>0){{i--;r();}}}};document.getElementById('nb').onclick=()=>{{if(i<QS.length-1){{i++;r();}}}};r();</script>
<script src="../../assets/ads-config.js" defer></script></body></html>"""
        (ldir / "cbt-driving.html").write_text(cbt_h, encoding="utf-8")
        rels.append(f"{prefix}cbt-driving.html")
    return rels
