# AI-HUB V2 운영 매뉴얼 (아임웹 `/hub` + GitHub Pages 자동화)

## 1. 아키텍처 핵심 (왜 이 구조가 최선인가)
- **아임웹 (`ai-insurance.co.kr/hub`)**: `imweb_hub_widget.html`만 `[코드 위젯]`에 붙이는 **깔끔한 입구** (이중 헤더·푸터·가짜 광고 박스 없음).
- **GitHub Pages (`hub.ai-insurance.co.kr`)**: **공공 기출 CBT + 문항별 개별 SEO 페이지 + 10개 카테고리 10,600+ 실계산 페이지 + 애드센스 필수 신뢰 페이지(`about`, `privacy`, `contact`)**를 무료로 호스팅.
- **무코딩 자동 배포**: GitHub 웹 화면에서 `exams_pdf/` 폴더에 새 기출 PDF를 드래그&드롭 업로드하면 `.github/workflows/main.yml`이 자동으로 Python을 실행해 CBT·문항 페이지·사이트맵을 갱신합니다.

## 2. 애드센스 통과 & 트래픽 3단계 확장 전략
구글 스팸/저품질 필터를 피하기 위해 한 번에 1만 개를 올리지 않고 단계별로 확장합니다.
1. **Stage 1 (애드센스 심사 통과용, ~180p)**: `python3 build_all.py --stage 1`
   - 운전면허(한·영·중) + 공무원 기출 CBT + 10개 카테고리 핵심 페이지 + K-의료 + `about/privacy/contact` 포함.
2. **Stage 2 (검색 색인 확장, ~2,500p)**: `python3 build_all.py --stage 2`
   - 구글 서치콘솔 색인률이 안정되면 `.github/workflows/main.yml`의 `--stage 1`을 `--stage 2`로 변경.
3. **Stage 3 (풀 스케일 10,600+p + 무제한 기출 문항)**: `python3 build_all.py --stage 3`
   - 10,634개 기능 매트릭스 + `exams_pdf/`에 넣은 모든 공공 기출 문항별 독립 페이지 자동 생성.

## 3. 페이지별 광고 & 연락처 이메일 관리
- **연락처 이메일**: `site_config.json`의 `contact_email`만 바꾸면 모든 페이지 하단 1줄 연락처(`광고·제휴 및 오류 제보`)와 `contact.html`에 일괄 반영됩니다.
- **광고 제어**: `adsense_client`가 비어 있으면 화면에 빈 회색 박스가 **절대 표시되지 않습니다**. 애드센스 승인 후 `github_site/assets/ads-config.js` 파일 딱 1개만 수정해 올리면 전체 페이지(상단/중간/하단)에 즉시 광고가 뜹니다.

## 4. 합법 무료 공공 기출 PDF 공식 다운로드 링크
- **도로교통공단 운전면허 학과시험 문제은행 (한국어)**: https://www.safedriving.or.kr/subExamBoard/selectSubExamBoardKorList.do
- **도로교통공단 운전면허 학과시험 문제은행 (영어·중국어)**: https://www.safedriving.or.kr/notice/rerBankEngList.do?menuCode=MN-PO-1152
- **인사혁신처 국가공무원 기출문제·정답**: https://gongmuwon.gosi.kr/oprut/EvmArPrblmCransGdLst.do
  - 2단 편집 시험지는 파일명 끝에 `_2col`을 붙이고(예: `2026_9급_행정법_2col.pdf`), 별도 정답표가 있으면 같은 이름의 `.csv` (`number,answer,explanation`)를 함께 `exams_pdf/`에 넣으세요.

## 5. 2026 AI TOP 10 + Bonus 3 자동화 거버넌스 (V3 업그레이드)
- **`DESIGN.md`** (`awesome-design-md` + `karpathy-skills`): Obsidian Fintech Pro 컬러 토큰, `tabular-nums`, 반응형 및 무블로트 원칙.
- **`CLAUDE.md`** (`gstack` + `mattpocock/skills` + `ECC` + `ponytail` + `claw-code`): 4역할 사전 리뷰, 영구 프로젝트 메모리, 최소 수정 규율.
- **`qa_harness.py`** (`deepseek-harness` + `orca` + `graphify` + `autoresearch`): GitHub Actions 배포 직전 깨진 링크·고아 페이지·연봉 계산식 일치 여부를 자동 검증하고 `site_graph.json` 및 `qa_report.json`을 생성.
- **VoiceStudio & HyperFrames**: 가이드 페이지 내 한국어 음성 브리핑(`🔊 음성 브리핑`) 및 원클릭 카톡 공유(`📋 카톡 공유 복사`) 내장.
