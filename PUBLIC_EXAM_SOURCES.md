# 공공 기출문제(공공누리 제1유형) 대량 투입 가이드

`exams_pdf/<종목슬러그>/` 폴더에 아래 공식 무료 기출 PDF 또는 CSV를 넣은 뒤 GitHub에 올리면 자동 빌드·합산됩니다.

1. **운전면허 학과시험 (한국어 1,000문항)**: https://www.safedriving.or.kr/subExamBoard/selectSubExamBoardKorList.do → `exams_pdf/driver-ko/`
2. **운전면허 외국어 (영어·중국어·베트남어 3,000+문항)**: https://www.safedriving.or.kr/notice/rerBankEngList.do?menuCode=MN-PO-1152 → `exams_pdf/driver-en/`, `exams_pdf/driver-zh/`
3. **국가공무원 9·7·5급 (인사혁신처 최근 10년치)**: https://gongmuwon.gosi.kr/oprut/EvmArPrblmCransGdLst.do → `exams_pdf/gov9-admin-law/` 등
4. **아임웹 CNAME 연결 가이드**: https://imweb.me/faq/72628 (`hub` → `<GitHubID>.github.io`)
5. **GitHub Pages 배포 가이드**: https://docs.github.com/ko/pages/quickstart

## CSV 일괄 투입 양식
`exams_pdf/BULK_TEMPLATE.csv` 형식으로 엑셀에서 저장(UTF-8 CSV) 후 원하는 종목 폴더에 넣으면 수천 문항도 즉시 CBT로 변환됩니다.
