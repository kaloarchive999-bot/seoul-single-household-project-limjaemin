"""같은 1인가구, 같은 어려움일까? — Streamlit 앱.
실행: streamlit run app.py
5개 화면으로 동작합니다.
- 01 어디에 사는가: 서울 25개 구 거주 분포
- 02 시계열 변화: 동일 문항 비교 2022 → 2024
- 03 5개 권역 비교: 시점 비교 + 문항별 비교
- 04 전국 분포: 2024년 17개 시도
- 05 참고 통계: 도시 결합하지 않는 공표값
원본은 0/null/평균으로 대체하지 않습니다.
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from shapely.geometry import shape

import core

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"

NAV = ['01 어디에 사는가', '02 시계열 변화', '03 5개 권역 비교', '04 전국 분포', '05 참고 통계']
TIMESERIES_COLORS = {'2022년': '#C8A84B', '2024년': '#373D70'}
REGION_DIFF_LABELS = {
    'annual_income_만원': '연간 가구 총소득 평균 (만원)',
    'debt_burden_pct': '부채상환 부담 · 약간+매우 부담 (%)',
    'unmet_medical_pct': '미충족 의료 경험률 (%)',
    'satisfaction_score': '주거·소득·건강 전반 만족도 (점)'}
REGION_DIFF_COLORS = {
    'annual_income_만원': '#2563eb',
    'debt_burden_pct': '#b04730',
    'unmet_medical_pct': '#7c3aed',
    'satisfaction_score': '#059669'}


def _csv_upload() -> "object | None":
    return st.sidebar.file_uploader('검토한 CSV 원본', type=['csv'], key='up_csv')


def _pdf_upload() -> "object | None":
    return st.sidebar.file_uploader('검토한 PDF 원본', type=['pdf'], key='up_pdf')


def _source_bytes(upload, fallback_name):
    if upload is not None:
        return upload.getvalue()
    path = DATA / fallback_name
    if not path.exists():
        raise core.DataError(f"기본 파일 {fallback_name}이 없습니다. 사이드바에서 검토한 원본을 업로드하거나 data/에 두세요.")
    return path.read_bytes()


def chart(fig, key=None):
    fig.update_layout(font=dict(family='Arial, sans-serif'),
                      paper_bgcolor='rgba(0,0,0,0)',
                      plot_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig, width='stretch', key=key, config={'displaylogo': False})


def info(text):
    st.info(text)


def main():
    st.set_page_config(page_title='같은 1인가구, 같은 어려움일까?', page_icon='🏠', layout='wide')
    st.markdown('''<style>
    .block-container{padding-top:2rem;max-width:1480px}
    h1{letter-spacing:-.045em} h2,h3{letter-spacing:-.025em}
    [data-testid="stMetric"]{border:1px solid rgba(128,128,128,.25);padding:16px;border-radius:12px}
    div[data-testid="stSidebar"] .block-container{padding-top:1rem}
    </style>''', unsafe_allow_html=True)
    st.caption('서울 1인가구 · 거주 규모와 시간·권역별 시선으로 구분해서 읽는 데이터 대시보드')
    st.title('같은 1인가구, 같은 어려움일까?')
    st.write('같은 가구 형태여도 연령·시점·권역에 따라 분포와 어려운 점이 다를 수 있습니다. **관측된 응답만 비교합니다.**')

    with st.sidebar:
        st.header('분석 설정')
        page = st.radio('화면', NAV)
        with st.expander('원본 파일 재선택'):
            csv_upload = _csv_upload()
            pdf_upload = _pdf_upload()
        st.caption('기본 파일은 data/에서 읽고, 업로드 시 검토 원본으로 갈음. SHA-256 일치 여부만 확인.')

    try:
        manifest = core.verify_manifest()
        csv_bytes = _source_bytes(csv_upload, 'source.csv')
        pdf_bytes = _source_bytes(pdf_upload, 'source.pdf')
        frame, _, _ = core.load_csv(csv_bytes)
        totals, shares = core.load_pdf(pdf_bytes)
        times = core.load_timeseries()
        regions_diff = core.load_region_difficulty()
        if page == '01 어디에 사는가':
            render_seoul(frame)
        elif page == '02 시계열 변화':
            render_timeseries(times)
        elif page == '03 5개 권역 비교':
            render_regional(regions_diff)
        elif page == '04 전국 분포':
            render_national(totals, shares)
        else:
            render_context()
    except (core.DataError, OSError, ValueError, KeyError, IndexError) as exc:
        st.error(f'분석 중단 — {exc}')
        st.info('원본을 수정하거나 누락값을 0/null로 대체하지 않았습니다. 파일/구조를 확인하세요.')
        st.stop()

    st.divider()
       st.caption('출처: 서울시 1인가구(연령별) CSV · 국가데이터처 2025 통계로 보는 1인가구 · 서울연구원(2024) 서울복지실태조사. 관측값과 분석용 파생값을 구분합니다.')

    with st.expander('검증·해석 기준'):
        st.write('원본 바이트 보존. 결측/이상치는 오류로 중단하며 0/null/평균으로 대체하지 않습니다.')
        st.write('복지실태조사 화면은 5개 권역 단위까지만 인용합니다. 25구 환원·자치구별 난이도는 의도적으로 만들지 않습니다.')
        st.write('시계열은 동일 문항·동일 척도의 시점 비교만 다루며 절대 수준은 2024 값을 그대로 인용합니다.')
        st.write('권역 비교 화면은 조사 응답 전체 가구 기준이며 1인가구만의 값이 아닙니다. 소득은 2023년, 나머지는 2024년 기준입니다.')
        st.write(f"CSV SHA-256: {core.CSV_SHA}\nPDF SHA-256: {core.PDF_SHA}")
        st.json(manifest)
        st.download_button('CSV 원본 그대로 다운로드', csv_bytes, core.CSV_NAME, 'text/csv', key='raw_csv')
        st.download_button('PDF 원본 그대로 다운로드', pdf_bytes, core.PDF_NAME, 'application/pdf', key='raw_pdf')
        st.download_button('시계열 JSON', core.asset_path('timeseries.json').read_bytes(), 'timeseries.json', 'application/json')
        st.download_button('권역 시점 비교 JSON', core.asset_path('region_difficulty.json').read_bytes(), 'region_difficulty.json', 'application/json')


def render_seoul(frame):
    st.subheader('01 · 어디에 어떤 연령의 1인가구가 사는가')
    info('서울 25개 구 · CSV 머리글 2025년. 60대=60~69세입니다. 원은 지역별 합계이며 실제 가구 주소나 경제적 취약가구 위치가 아닙니다.')
    with st.sidebar:
        ages = st.multiselect('연령대 · 다중 선택', list(core.GROUPS),
                              default=['20대', '30대', '40대', '50대', '60대'], key='seoul_ages')
        sex = st.radio('성별', ['계', '남자', '여자'], horizontal=True, key='seoul_sex')
        metric = st.radio('표시 지표', ['가구 수', '구내 선택연령 비중'], key='seoul_metric')
    if not ages:
        st.warning('왼쪽에서 연령대를 하나 이상 선택하세요.'); return
    grouped = core.group_seoul(frame, sex)
    selected = core.select_seoul(grouped, ages)
    value = '선택연령_가구수' if metric == '가구 수' else '구내_선택연령비중_pct'
    count = int(selected['선택연령_가구수'].sum())
    total = int(selected['합계'].sum())
    leaders = selected.loc[selected['선택연령_가구수'].eq(selected['선택연령_가구수'].max()), '자치구'].tolist()
    a, b, c = st.columns(3)
    a.metric('선택 연령 1인가구', f'{count:,} 가구')
    b.metric('동일 성별 전체 1인가구 중', f'{count / total * 100:.2f}%')
    c.metric('선택 연령 가구 수 최다', ', '.join(leaders))
    st.caption(f"선택: {', '.join(ages)} · 성별 {sex} · 제외 연령 {total - count:,}가구는 원본에 보존")
    left, right = st.columns([1.2, 1])
    with left:
        chart(core.bubble_map(selected, '자치구', value, 'seoul',
                              f'선택 연령 합산 · {metric}', '가구' if metric == '가구 수' else '%'))
        st.caption('원 면적 ∝ 표시 지표. 한 구에 점 하나이며 선택한 연령의 정확한 합계입니다.')
    with right:
        if metric == '가구 수':
            long = grouped.melt(id_vars=['자치구', '성별', '합계'], value_vars=ages,
                                var_name='연령대', value_name='가구수')
            order = selected.sort_values(['선택연령_가구수', '자치구'], ascending=[True, True])['자치구'].tolist()
            fig = px.bar(long, x='가구수', y='자치구', color='연령대', orientation='h',
                         color_discrete_map=core.COLORS,
                         category_orders={'자치구': order[::-1], '연령대': ages},
                         title='25개 구 전체 · 연령별 가구 수')
        else:
            order = selected.sort_values([value, '자치구'], ascending=[True, True])['자치구'].tolist()
            fig = px.bar(selected.sort_values(value), x=value, y='자치구', orientation='h',
                         category_orders={'자치구': order[::-1]},
                         title='25개 구 전체 · 구내 선택연령 비중')
        fig.update_layout(height=580, margin=dict(l=0, r=0, t=50, b=0))
        chart(fig, key='seoul_melt')
    st.caption('구내 선택연령 비중의 분모는 해당 구·동일 성별 전체 연령 1인가구입니다. 일반가구 대비·인구 대비·면적당 밀도가 아닙니다.')
    st.dataframe(selected.sort_values('선택연령_가구수', ascending=False), hide_index=True, width='stretch')
    st.download_button('선택 결과 CSV', selected.to_csv(index=False).encode('utf-8-sig'),
                       '서울_선택연령_집계.csv', 'text/csv', key='dl_seoul_selected')
    with st.expander('모든 연령대 집계'):
        st.dataframe(grouped, hide_index=True, width='stretch')
        st.download_button('전체 집계 CSV', grouped.to_csv(index=False).encode('utf-8-sig'),
                           '서울_전체연령_집계.csv', 'text/csv', key='dl_seoul_all')
    st.warning('경제적 어려움 가구 위치/수는 표시하지 않습니다. 자치구×연령×경제지표의 교차자료가 없습니다.')


def render_timeseries(times):
    st.subheader('02 · 시계열 변화 · 2022 → 2024')
    info('동일 문항·동일 척도의 시점 비교. twgt 가중 추정치. 절대 수준은 2024 값을 그대로 유지합니다.')
    rows = times['indicators']
    df = pd.DataFrame(rows)
    long = df.melt(id_vars=['id', 'name', 'scope', 'page_in_pdf'],
                   value_vars=['value_2022', 'value_2024'],
                   var_name='연도', value_name='값')
    long['연도'] = long['연도'].map({'value_2022': '2022년', 'value_2024': '2024년'})
    name_order = [r['name'] for r in rows]
    fig = px.bar(long, x='값', y='name', color='연도', orientation='h', barmode='group',
                 category_orders={'name': name_order, '연도': ['2022년', '2024년']},
                 color_discrete_map=TIMESERIES_COLORS,
                 custom_data=['scope', 'page_in_pdf'],
                 labels={'name': '', '값': '추정치 (%)'})
    fig.update_traces(hovertemplate='<b>%{y}</b><br>값: %{x:.1f}%<br>범위: %{customdata[0]}<br>%{customdata[1]}<extra></extra>')
    fig.update_layout(height=520, legend_title_text='', bargap=0.45)
    chart(fig, key='ts_main')
    table = df[['name', 'scope', 'value_2022', 'value_2024', 'delta', 'page_in_pdf']].copy()
    table.columns = ['지표', '정의·범위', '2022년', '2024년', 'Δ (%p)', 'PDF 쪽']
    table['해석 노트'] = table['Δ (%p)'].apply(
        lambda v: '감소' if v < 0 else '증가' if v > 0 else '변화 없음')
    st.dataframe(table, hide_index=True, width='stretch')
    st.download_button('시계열 표 CSV', table.to_csv(index=False).encode('utf-8-sig'),
                       '시계열_2022_2024.csv', 'text/csv', key='dl_ts')
    st.caption('시점·척도가 다른 비율은 추세로 직접 연결하지 않습니다. 출처: 「2024 서울복지실태조사」 결론편 p262-267 + 「2022 서울복지실태조사」 동일 문항 비교.')
    st.warning('개선 흐름이지만 절대 수준 — 외로움 46.6% / 1인가구 외로움 2024년 48.2% — 여전히 남아 있습니다. "해결"로 읽지 않습니다.')


def render_regional(regions_diff):
    st.subheader('03 · 5개 권역 비교 · 조사 응답 전체 가구 기준')
    info('공개 조사자료는 5개 권역까지만 제공합니다. 권역 값을 25개 자치구에 복사하거나 자치구별 취약가구 수로 역산하지 않습니다.')
    rows = regions_diff['regions']
    snap, metric_view = st.tabs(['시점 비교 · 4개 지표', '참고 — 동일 출처 데이터'])
    with snap:
        info('대상: 서울복지실태조사 응답 전체 가구(표본 합 3,004) — 1인가구만의 값이 아닙니다. '
             '연간 총소득은 2023년, 나머지 지표는 2024년 기준입니다. '
             '지표마다 응답 대상(분모)이 다를 수 있고 권역별 표본 차이가 커서, 권역 순위는 매기지 않습니다.')
        df = pd.DataFrame(rows)
        c = st.columns(5)
        for col, row in zip(c, rows):
            col.metric(row['name'], f"{int(row['annual_income_만원']):,} 만원",
                       help=f"표본 {int(row['sample']):,} · {row['share_pct']}% 자료 · 소득 2023년 기준")
        table = df.rename(columns={
            'name': '권역', 'sample': '표본', 'share_pct': '표본비중(%)',
            'annual_income_만원': '연 가구 총소득(만원, 2023)',
            'debt_burden_pct': '부채 부담(%)',
            'unmet_medical_pct': '미충족 의료(%)',
            'satisfaction_score': '만족도(점)'})
        st.dataframe(table, hide_index=True, width='stretch')
        st.download_button('권역 시점 비교 CSV',
                           table.to_csv(index=False).encode('utf-8-sig'),
                           '권역_시점비교.csv', 'text/csv', key='dl_region_csv')
        ind_keys = ['annual_income_만원', 'debt_burden_pct',
                    'unmet_medical_pct', 'satisfaction_score']
        titles = {
            'annual_income_만원': '연간 가구 총소득 평균 (만원 · 2023)',
            'debt_burden_pct': '부채상환 부담 · 약간+매우 (%)',
            'unmet_medical_pct': '미충족 의료 경험률 (%)',
            'satisfaction_score': '전반 만족도 (점)'}
        order = [r['name'] for r in rows]
        chart_cols = st.columns(2)
        for i, k in enumerate(ind_keys):
            f = px.bar(df, x='name', y=k, text=k,
                       category_orders={'name': order},
                       color_discrete_sequence=[REGION_DIFF_COLORS[k]])
            f.update_traces(textposition='outside')
            f.update_layout(title=titles[k], height=340, showlegend=False,
                            xaxis_title='', yaxis_title='',
                            margin=dict(l=0, r=0, t=50, b=0))
            with chart_cols[i % 2]:
                chart(f, key=f'region_{k}')
        st.warning('5개 권역까지만 공개 — 25구 환원은 의도적으로 만들지 않습니다. 본 화면은 시점 비교이며 취약가구 분포가 아닙니다.')
    with metric_view:
        info('출처와 정의 — 시점 비교에 사용한 출처 쪽수입니다.')
        st.markdown(
            '- 표본 / 표본비중: 「2024 서울복지실태조사」 p65\n'
            '- 연간 가구 총소득 평균: 「2024 서울복지실태조사」 p93 (2023년 소득)\n'
            '- 부채상환 부담(전체 기준): 「2024 서울복지실태조사」 p102 표3-42\n'
            '- 미충족 의료 경험률: 「2024 서울복지실태조사」 p137\n'
            '- 만족도 총점: 「2024 서울복지실태조사」 p232')
        st.caption('시점 비교는 결론편·본편의 5개 권역 단위 공개 추정치입니다. 자치구 환원이나 인과 추정은 의도적으로 만들지 않았습니다.')


def render_national(totals, shares):
    st.subheader('04 · 전국 1인가구 분포 · 2024년')
    info('PDF 인쇄 46~47쪽 / PDF 51~52페이지 표 3-1. 서울 CSV(2025년)와 합치지 않습니다.')
    view = st.radio('표시 지표', ['전체 연령 가구 수', '연령별 전국 내 지역 분포'], horizontal=True)
    if view == '전체 연령 가구 수':
        st.metric('전국 1인가구 · 원문 반올림값', '8,045 천 가구')
        st.caption('연령 필터를 적용하지 않는 전체 값입니다. 천 가구 단위를 가구 단위 정확수로 바꾸지 않습니다.')
        plot = totals.iloc[1:].copy()
        plot['1인가구_천가구'] = plot['1인가구_천가구'].str.replace(',', '', regex=False).astype(int)
        chart(core.bubble_map(plot, '지역', '1인가구_천가구', 'provinces',
                              '전국 1인가구 · 전체 연령 · 2024', '천 가구'))
        st.dataframe(totals, hide_index=True, width='stretch')
        st.download_button('전국 전체 연령 CSV',
                           totals.to_csv(index=False).encode('utf-8-sig'),
                           '전국_전체연령.csv', 'text/csv', key='dl_national_all')
    else:
        with st.sidebar:
            ages = st.multiselect('PDF 연령구간 · 다중 선택',
                                  core.NATIONAL_AGES,
                                  default=core.NATIONAL_AGES[:5], key='nat_ages')
        if not ages:
            st.warning('연령구간을 하나 이상 선택하세요.'); return
        st.warning('29세 이하는 20세 미만을 포함하므로 20대가 아닙니다. 연령별 분모가 달라 합산하거나 가구 수로 역산하지 않습니다.')
        vmax = max(float(v) for _ in ages for v in shares.iloc[1:][_]) if ages else 0
        cols = st.columns(2)
        for i, age in enumerate(ages):
            plot = shares.iloc[1:][['지역', age]].copy()
            plot[age] = plot[age].astype(float)
            with cols[i % 2]:
                chart(core.bubble_map(plot, '지역', age, 'provinces',
                                      f'{age} · 전국 내 지역 분포 (%)', '%', vmax),
                      key=f'national_{age}')
        st.dataframe(shares[['지역'] + ages], hide_index=True, width='stretch')
        st.download_button('전국 연령별 분포 CSV',
                           shares[['지역'] + ages].to_csv(index=False).encode('utf-8-sig'),
                           '전국_연령별분포.csv', 'text/csv', key='dl_national_share')
    st.caption('원문 반올림 유지. 시군구/개별 가구의 위치나 경제적 취약도는 알 수 없습니다.')


def render_context():
    st.subheader('05 · 참고 통계 — 도시 결합하지 않는 공표값')
    st.error('서울 CSV와 전국 PDF만으로는 어느 지역·어느 연령의 경제적 어려움 가구가 많은가를 산출할 수 없습니다.')
    facts = pd.DataFrame([
        ['연간 소득', '2024', '전국 1인가구', '3,423', '만 원',
         '인쇄 22·62쪽 / PDF 27·67페이지', '가계금융복지조사'],
        ['연소득 3천만 원 미만 비중', '2024', '전국 1인가구', '53.6', '%',
         '인쇄 23쪽 / PDF 28페이지 본문', '가계금융복지조사'],
        ['급히 큰돈을 빌릴 때 도움받을 사람 있음', '2025',
         '1인가구에 속한 13세 이상 응답자', '45.6', '%',
         '인쇄 33·67쪽 / PDF 38·72페이지', '사회조사'],
        ['평소 자주 또는 가끔 외롭다고 응답', '2025',
         '1인가구에 속한 13세 이상 응답자', '48.9', '%',
         '인쇄 33·67쪽 / PDF 38·72페이지', '사회조사'],
    ], columns=['지표', '기준연도', '대상', '공표값', '단위', 'PDF 근거', '원통계'])
    st.dataframe(facts, hide_index=True, width='stretch')
    st.download_button('참고 통계 CSV', facts.to_csv(index=False).encode('utf-8-sig'),
                       '전국_참고지표.csv', 'text/csv', key='dl_facts')
    st.warning('"큰돈을 빌릴 때 도움받을 사람 있음"은 빈곤율/경제적 어려움 경험률이 아닙니다. 외로움도 경제적 취약도의 대용 지표가 아닙니다. 가구 수 환산에 곱하지 않습니다.')
    st.caption('이 표의 외로움 48.9%(사회조사 2025, 13세 이상)는 02 시계열 화면의 1인가구 외로움 48.2%(복지실태조사 2024, UCLA 척도)와 조사·연도·문항이 달라 서로 비교하거나 합치지 않습니다. 조사 종류와 연도가 다른 공표값이므로 나란히 놓고 순위나 추세로 읽지 않습니다. 53.6%는 본문 공표값 그대로입니다.')
    st.markdown('### 목표 분석을 완성하려면')
    st.write('정의가 명확한 "1인가구 × 경제상태" 교차자료가 필요합니다. 기준연도·지역코드·연령구간·대상 정의가 모두 같은 자료가 없어서, 이 프로젝트는 서울 거주 분포(자치구), 복지 어려움(5개 권역), 전국 공표값을 따로 읽습니다.')



if __name__ == '__main__':
    main()
