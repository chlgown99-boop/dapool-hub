# CLAUDE.md — DaPool AI Engineering Operating System
> Unified 2026 GitHub AI TOP 10 + Bonus 3 Governance (`gstack`, `mattpocock/skills`, `ECC`, `ponytail`, `claw-code`, `deepseek-harness`, `orca`, `graphify`, `awesome-design-md`, `karpathy-skills`, `VoiceStudio`, `autoresearch`, `HyperFrames`)

## 1. 4-Role Pre-Flight Review (`garrytan/gstack`)
모든 PR 및 코드 수정 전 아래 4개 역할을 순서대로 검증한다:
1. **Product / CEO**: 아임웹(`ai-insurance.co.kr/hub`) ↔ 다풀(`dapool-hub`) 간 도구 설명·링크가 100% 일치하는가? 애드센스 정책 및 SEO 품질 기준을 충족하는가?
2. **Designer**: `DESIGN.md` 컬러 토큰, `tabular-nums`, 모바일 1열 반응형, 빈 광고 박스 미노출 원칙을 지켰는가?
3. **Staff Engineer**: `karpathy-skills` 원칙에 따라 최소 단위(surgical) 수정만 적용했는가? Python 정적 계산식과 JS 클라이언트 계산식이 100% 동일한가?
4. **QA Lead**: `python3 build_all.py --stage 1 && python3 qa_harness.py`가 오류 0건으로 통과했는가?

## 2. Persistent Project Memory (`DietrichGebert/ponytail` + `affaan-m/ECC`)
- **배포 파이프라인**: `.github/workflows/main.yml`이 `main` 브랜치 push 시 자동 빌드 → `qa_harness.py` 검증 → GitHub Pages 배포.
- **Stage 확장 규칙**:
  - `--stage 1`: 애드센스 심사 통과용 핵심 페이지
  - `--stage 2`: 서치콘솔 색인 확장 (~2,500p)
  - `--stage 3`: 풀 스케일 10,600+p
- **공공 기출 투입**: `exams_pdf/<종목슬러그>/`에 PDF 또는 UTF-8 CSV 투입 시 자동 합산.
- **보호 규칙**:
  - `site_config.json`의 `contact_email`은 전 페이지 하단 연락처 단일 진실 공급원(SSOT).
  - 신규 도구/카테고리 추가 시 반드시 `site_graph.json`에 등록되고 `cat/*.html` 및 `index.html` 검색에 노출되어야 함(고아 페이지 금지).

## 3. Autonomous Verification Loop (`deepseek-harness` + `stablyai/orca` + `karpathy/autoresearch`)
- 코드를 수정할 때마다 반드시 아래 명령을 실행하고 `qa_report.json`이 `"status": "PASS"`인지 확인한다:
  ```bash
  python3 build_all.py --stage 1
  python3 qa_harness.py
  ```
- `qa_harness.py` 검증 항목:
  1. 내부 링크 전수 검사 (404 / 깨진 `href` 0건)
  2. 고아 페이지(Orphan Page) 검사 (`tools/*.html`, `cat/*.html`, `kmedical/*.html`, `beauty/*.html` 전부 연결 확인)
  3. 연봉 실수령액 Python 정적 표 vs JS 인터랙티브 계산식 100% 일치 여부 검증
  4. SEO 필수 메타(`title`, `robots.txt`, `sitemap_index.xml`) 및 `site_graph.json` 지식 그래프 갱신

## 4. 번들된 원본 AI 규칙 및 스킬 파일 (실제 원본 추출)
- `design-references/stripe-DESIGN.md`
- `design-references/mercury-DESIGN.md`
- `design-references/nerdwallet-DESIGN.md`
- `.cursor/rules/karpathy-guidelines.mdc`
- `.agents/skills/karpathy-guidelines/SKILL.md`
- `.cursor/rules/ponytail.mdc`
- `.agents/rules/ponytail.md`
- `.github/copilot-instructions.md`
- `.agents/skills/ecc-verification-loop/SKILL.md`
- `.agents/skills/ecc-frontend-patterns/SKILL.md`
- `.agents/skills/ecc-coding-standards/SKILL.md`
- `.agents/skills/gstack-plan-ceo-review/SKILL.md`
- `.agents/skills/gstack-plan-eng-review/SKILL.md`
- `.agents/skills/gstack-plan-design-review/SKILL.md`
- `.agents/skills/gstack-build-check/SKILL.md`
- `docs/claw-code-parity-harness.md`
