# DESIGN.md — DaPool × 보험올케어 통합 디자인 시스템
> Powered by `VoltAgent/awesome-design-md` + `andrej-karpathy-skills` (Zero-Bloat Minimalism)

## 1. 브랜드 컬러 토큰
- **Obsidian Primary**: `#0B1120` (다크 헤더·포털 내비게이션)
- **Workspace Alabaster**: `#F6F8FB` (메인 배경)
- **Card Surface**: `#FFFFFF` (`1px solid #E5EAF2`, `border-radius: 14px`)
- **Primary Action Blue**: `#2563EB` (핵심 CTA, 링크, 활성 필터)
- **Portal Emerald**: `#059669` / `#03C75A` (다풀 검색·공유 강조)
- **Warning Amber**: `#D97706` (안내·주의 배지)
- **Danger Red**: `#DC2626` (오류·공제 강조)

## 2. 타이포그래피 & 수치 규율
- Font Stack: `'Pretendard', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif`
- **필수 규칙**: 모든 금액(KRW), 4대보험 요율, 문항 수, 날짜, 비율에 `font-variant-numeric: tabular-nums` 적용.
- 본문 최소 크기: `14px` 이상, 행간 `1.6`, 대비비 WCAG AA(4.5:1) 이상 준수.

## 3. 레이아웃 & 컴포넌트 원칙
- **Zero Bloat**: 외부 무거운 JS 프레임워크 금지. 순수 정적 HTML + 경량 인라인 CSS/JS로 100ms 이내 초기 렌더링 유지.
- **Responsive Grid**: Desktop 3열(`repeat(3, 1fr)`), Tablet 2열, Mobile 1열 자동 전환. 가로 스크롤 `0px`.
- **광고 슬롯 원칙**: `adsense_client`가 비어 있을 때 빈 회색 박스 절대 미노출 (`ads-config.js` 중앙 제어).
- **모션 & 음성 (HyperFrames + VoiceStudio)**: 페이지 내 핵심 요약 음성 듣기(Web Speech API) 및 원클릭 카카오톡 공유 카드 지원.
