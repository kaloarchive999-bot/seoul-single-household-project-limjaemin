# 같은 1인가구, 같은 어려움일까?

서울의 1인가구 거주 분포와 시간·권역별 시선을 묶은 데이터 대시보드. PDF 원문과 「2024 서울복지실태조사」의 5개 권역 단위 공개값을 사용합니다.

## 화면 (5개)

- **01 어디에 사는가** — 자치구별 연령 필터 합계 + 구내 비중
- **02 시계열 변화** — 동일 문항 비교 2022 → 2024 (twgt 가중 추정치)
- **03 5개 권역 비교** — 시점 비교(총소득·부채 부담·미충족 의료·만족도) + 데이터 출처 쪽수
- **04 전국 분포** — 2024년 17개 시도, PDF 원문 공표 (천 가구, 반올림)
- **05 참고 통계** — 도시 단위 우울감 경험률 + 가구금융·사회조사 공표값 (1인가구 우울 지표 아님)

## 핵심 원칙

- 원본 데이터는 0/null/평균으로 대체하지 않습니다.
- 원본 바이트 그대로 보존합니다. SHA-256으로 매니페스트 검증.
- 시점·척도가 다른 비율을 추세로 직접 연결하지 않습니다.
- 5개 권역까지만 공개. 25개 자치구 환원은 의도적으로 만들지 않습니다.
- n<30, 1인가구 subset 등은 탐색적 해석 권고.
- 유의성·인과효과·신뢰구간은 산출하지 않습니다.

## VSCode에서 실행

`streamlit_app/` 폴더를 VSCode에서 그대로 프로젝트로 엽니다.

- 권장 확장: `ms-python.python` (`.vscode/extensions.json` 참고)
- Run and Debug 패널에서 `Streamlit · app.py` 실행 또는 통합 터미널에서 직접 실행

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

기본 포트 8501, `localhost:8501`에서 확인하세요. Python 3.12에서 검증했습니다.

## 폴더 구조

```
streamlit_app/
  app.py
  core.py
  data/
    source.csv
    source.pdf
    seoul_2020.json
    provinces_2020.json
    depression.csv
    timeseries.json
    region_difficulty.json
    data_manifest.json
  requirements.txt
  README.md
  배포안내.txt
  .vscode/
    launch.json
    extensions.json
```

## 새 데이터 출처 (쪽수)

- 시계열 화면 — 「2024 서울복지실태조사」 결론편 p262-267
- 권역 시점 비교 — 「2024 서울복지실태조사」 p65 / p93 / p102 / p137 / p232

## 주의

- 본 앱은 발표 보조 도구이며 단정·인과 해석 도구가 아닙니다.
- 5개 권역까지만 인용, 25구 환원 의도적 회피.
- 우울감 CSV는 전체 주민 지표 — 1인가구 비율이나 가구수 환산에 쓰지 않습니다.
- 지도는 SGIS 기반 2020 참고 경계 — 행정경계 변동은 반영하지 않습니다.
- `https://github.com/statgarten/maps` 참고.

## 배포 (선택)

ZIP과 사용자 본인 GitHub 환경의 push가 필요합니다. Agent의 Computer에서 git push는 환경상 거절됩니다.
