"""Global Trend Guard Portfolio: interactive backtest. 2270 Financial Modeling, group BG."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import strategy as stg

# ------------------------------------------------------------------ group details (edit here)
GROUP = 'BG'
MEMBERS = ['Franziska Magdalena Kuhn', 'Roland Kálosi', 'Mattis Jonah Karkmann', 'Inês Pedroso Rodrigues', 'Charlotta Sophie Schween', 'Gabor Vadoc']
st.set_page_config(page_title='Global Trend Guard Portfolio', layout='wide')

NAVY, BLUE, ORANGE, AQUA = '#12213f', '#257de0', '#f47230', '#00b894'
INK, MUTED, LINE, TINT = '#191919', '#5f6368', '#dfe3e8', '#f3f6fa'
SERIES = {stg.STRAT: ('Strategy', BLUE), stg.STATIC: ('Static 20% portfolio', ORANGE),
          stg.SPXR: ('S&P 500 TR', AQUA)}
ASSET_COLORS = {'SPY': '#257de0', 'EFA': '#00b894', 'EEM': '#6a4ce2',
                'IEF': '#f2a600', 'GLD': '#ee7fac', 'SHY': '#c8c8c8'}
EVENTS = [('2007-11-30', '2009-02-28', '2008 crisis'), ('2020-01-31', '2020-03-31', 'COVID'),
          ('2021-12-31', '2022-12-31', '2022')]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Source+Serif+4:wght@500;600&family=Source+Sans+3:wght@400;600&display=swap');
html, body, [class*="css"], .stMarkdown, .stText {{ font-family: 'Source Sans 3', sans-serif; }}
#MainMenu, footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.2rem; max-width: 1180px; }}
h1, h2, h3, h4, h1 span, h2 span, h3 span, h4 span {{ font-family: 'Source Serif 4', Georgia, serif !important; color: {NAVY}; font-weight: 600 !important; }}
.mast {{ background: {NAVY}; color: #fff; padding: 26px 30px 22px 30px; margin-bottom: 18px; }}
.mast .kick {{ font-size: 12px; letter-spacing: .12em; text-transform: uppercase; color: #9fc3f2; }}
.mast h1, .mast h1 span {{ color: #fff !important; font-size: 34px; margin: 4px 0 6px 0; padding: 0; }}
.mast p {{ color: #dbe6f5; font-size: 16px; margin: 0; max-width: 760px; }}
.kpis {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; margin: 4px 0 14px 0; }}
@media (max-width: 1100px) {{ .kpis {{ grid-template-columns: repeat(3, 1fr); }} }}
@media (max-width: 640px) {{ .kpis {{ grid-template-columns: repeat(2, 1fr); }} .mast h1 {{ font-size: 26px; }} .kpi .v {{ font-size: 22px; }} }}
.kpi {{ background: {TINT}; border-top: 2px solid {BLUE}; padding: 10px 12px 9px 12px; }}
.kpi .l {{ font-size: 12px; color: {MUTED}; text-transform: uppercase; letter-spacing: .04em; white-space: nowrap; }}
.kpi .v {{ font-size: 26px; color: {NAVY}; line-height: 1.2; }}
.kpi .c {{ font-size: 12.5px; color: {MUTED}; }}
.note {{ border-left: 3px solid {BLUE}; padding: 8px 14px; background: #fff; color: {INK}; font-size: 16px; margin: 0 0 10px 0; }}
.tbl-wrap {{ overflow-x: auto; }}
table.pt {{ border-collapse: collapse; width: 100%; font-size: 14.5px; }}
table.pt, table.pt tr, table.pt th, table.pt td {{ border-left: 0 !important; border-right: 0 !important; border-top: 0 !important; }}
table.pt th {{ text-align: right; color: {NAVY}; font-weight: 600; border-bottom: 1.5px solid {NAVY}; padding: 6px 10px; white-space: nowrap; }}
table.pt th:first-child, table.pt td:first-child {{ text-align: left; }}
table.pt td {{ text-align: right; border-bottom: 1px solid {LINE}; padding: 5px 10px; white-space: nowrap; }}
table.pt tr.sec td {{ color: {NAVY}; font-weight: 600; border-bottom: 1.5px solid {NAVY}; padding-top: 14px; text-align: left; }}
table.pt tr.key td {{ background: {TINT}; }}
.money {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; margin: 6px 0 4px 0; }}
.money div {{ border-left: 3px solid {LINE}; padding: 4px 12px; }}
.money .v {{ font-size: 22px; color: {NAVY}; }}
.money .l {{ font-size: 13px; color: {MUTED}; }}
.foot {{ margin-top: 34px; padding-top: 10px; border-top: 1px solid {LINE}; color: {MUTED}; font-size: 13px; }}
div[data-baseweb="tab-list"] button p {{ font-size: 15px; }}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ data
DATA = Path(__file__).parent / 'data'


@st.cache_data
def load():
    monthly = stg.load_snapshot(DATA / 'monthly_prices.csv')
    info_file = DATA / 'snapshot_info.json'
    info = json.loads(info_file.read_text()) if info_file.exists() else {}
    return monthly, info


@st.cache_data
def run(window, tc_bp, start_year):
    res = stg.backtest(MONTHLY, window=window, tc=tc_bp / 10000, bt_start=f'{start_year}-01-31')
    return res, stg.perf_table(res['R'], res['rf'])


try:
    MONTHLY, INFO = load()
except FileNotFoundError:
    st.error('Data snapshot not found. Upload data/monthly_prices.csv from the notebook to the repository.')
    st.stop()

# ------------------------------------------------------------------ sidebar
st.sidebar.markdown('### Assumptions')
window = st.sidebar.slider('Moving-average window (months)', 3, 12, stg.SMA_WINDOW)
tc_bp = st.sidebar.slider('Trading costs (bp per unit of turnover)', 0, 50, int(stg.TC * 10000), step=5)
start_year = st.sidebar.selectbox('Backtest starts in January', list(range(2006, 2021)), index=0)
st.sidebar.markdown('### Display')
ccy = st.sidebar.radio('Currency for charts and amounts', ['USD', 'EUR (unhedged)'], horizontal=True)
eur = ccy.startswith('EUR')
sym = '€' if eur else '$'
amount = st.sidebar.number_input(f'Initial investment ({sym})', min_value=1000, max_value=10_000_000,
                                 value=100_000, step=10_000)
st.sidebar.caption('The defaults (10 months, 10 bp, 2006, USD) reproduce the numbers in our prospectus.')
st.sidebar.caption(f"Data: Yahoo Finance via yfinance, month-end prices Nov 2004 to Dec 2025, "
                   f"snapshot downloaded {INFO.get('downloaded', 'n/a')}.")

res, table = run(window, tc_bp, start_year)
R, rf = res['R'], res['rf']
Rc = res['R_eur'] if eur else R[[stg.STRAT, stg.STATIC, stg.SPXR]]      # series in the display currency
cols = [stg.STRAT, stg.STATIC, stg.SPXR]


def pct(v, d=1):
    return '–' if pd.isna(v) else f'{v:.{d}%}'


def num(v, d=2):
    return '–' if pd.isna(v) else f'{v:.{d}f}'


def money(v):
    return f'{sym}{v:,.0f}'


def style_fig(fig, height=400, yfmt=None):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=44, b=30), plot_bgcolor='white',
                      paper_bgcolor='white', font=dict(family='Source Sans 3, sans-serif', color=INK, size=13),
                      legend=dict(orientation='h', yanchor='top', y=-0.14, xanchor='left', x=0),
                      hovermode='x unified')
    fig.update_xaxes(showgrid=False, linecolor='#999', ticks='outside', tickcolor='#bbb')
    fig.update_yaxes(gridcolor='#ececec', zeroline=False, tickformat=yfmt)
    return fig


def add_events(fig, index):
    for a, b, label in EVENTS:
        if pd.Timestamp(b) < index[0]:
            continue
        fig.add_vrect(x0=max(pd.Timestamp(a), index[0]), x1=pd.Timestamp(b), fillcolor=NAVY, opacity=0.06, line_width=0,
                      annotation_text=label, annotation_position='top left',
                      annotation=dict(font_size=11, font_color=MUTED))
    return fig


# ------------------------------------------------------------------ header
st.markdown(f"""
<div class="mast"><div class="kick">Investor prospectus companion · Tactical asset allocation</div>
<h1>Global Trend Guard Portfolio</h1>
<p>Five global ETFs at 20% each. Every month-end, an ETF stays only if its price is above its {window}-month average;
otherwise its slice moves into short-term US Treasuries. Change the assumptions on the left and see what happens.</p></div>
""", unsafe_allow_html=True)

s, e, x = table[stg.STRAT], table[stg.STATIC], table[stg.SPXR]
kpis = [('Average return', pct(s['Average return p.a.']), f"Static: {pct(e['Average return p.a.'])}"),
        ('Volatility', pct(s['Volatility p.a.']), f"Static: {pct(e['Volatility p.a.'])}"),
        ('Sharpe ratio', num(s['Sharpe ratio']), f"Static: {num(e['Sharpe ratio'])}"),
        ('Max drawdown', pct(s['Max drawdown']), f"Static: {pct(e['Max drawdown'])}"),
        ('Information ratio', num(s['Information ratio vs Static 20% portfolio (formula sheet)']),
         f"vs static · TE {pct(s['Tracking error vs Static 20% portfolio'])}"),
        ('Alpha p.a.', pct(s['Alpha p.a. vs Static 20% portfolio']),
         f"vs static · t = {num(s['Alpha t-stat vs Static 20% portfolio'])}")]
st.markdown('<div class="kpis">' + ''.join(
    f'<div class="kpi"><div class="l">{l}</div><div class="v">{v}</div><div class="c">{c}</div></div>'
    for l, v, c in kpis) + '</div>', unsafe_allow_html=True)

# dynamic sentence in the display currency
mdd = {c: stg.max_drawdown(Rc[c]) for c in cols}
cagr = {c: (1 + Rc[c]).prod() ** (12 / len(Rc)) - 1 for c in cols}
gap = cagr[stg.STATIC] - cagr[stg.STRAT]
trade = (f'In exchange it grew {gap * 100:.1f} percentage points a year less than the static portfolio'
         if gap > 0 else f'It also grew {-gap * 100:.1f} percentage points a year more than the static portfolio')
st.markdown(f"""<div class="note">With a {window}-month moving average and {tc_bp} bp trading costs, the strategy's worst
loss from a peak was <b>{pct(mdd[stg.STRAT])}</b> in {ccy.split()[0]}, against {pct(mdd[stg.STATIC])} for the static
20% portfolio and {pct(mdd[stg.SPXR])} for the S&P 500. {trade} (CAGR {pct(cagr[stg.STRAT])} vs {pct(cagr[stg.STATIC])}).</div>""",
            unsafe_allow_html=True)
st.caption('Headline cards and the performance table are in USD, like the prospectus. Charts, amounts and the sentence '
           'above follow the currency chosen on the left.')

tab_perf, tab_ret, tab_risk, tab_alloc, tab_method = st.tabs(
    ['Performance', 'Pick your retirement year', 'Risk', 'Allocation', 'How it works'])

# ------------------------------------------------------------------ performance
with tab_perf:
    W = stg.wealth(Rc, res['start_date']) * amount
    fig = go.Figure()
    for c in cols:
        name, color = SERIES[c]
        fig.add_trace(go.Scatter(x=W.index, y=W[c], name=name, line=dict(color=color, width=2.6 if c == stg.STRAT else 1.8),
                                 hovertemplate=f'{sym}%{{y:,.0f}}'))
    style_fig(fig, 420, ',.0f')
    fig.update_layout(title=dict(text=f'Value of {money(amount)} invested at the end of {res["start_date"]:%B %Y}',
                                 x=0, font=dict(family='Source Serif 4, serif', size=17, color=NAVY)))
    add_events(fig, W.index)
    st.plotly_chart(fig, width='stretch')

    end = W.iloc[-1]
    st.markdown('<div class="money">' + ''.join(
        f'<div style="border-left-color:{SERIES[c][1]}"><div class="l">{SERIES[c][0]}</div><div class="v">{money(end[c])}</div></div>'
        for c in cols) + f'<div><div class="l">Strategy minus static portfolio</div><div class="v">{money(end[stg.STRAT] - end[stg.STATIC])}</div></div></div>',
        unsafe_allow_html=True)
    st.caption(f'Final values at {W.index[-1]:%B %Y}, after trading costs for the strategy and the static portfolio. '
               'Historical results do not guarantee future returns.')

    st.markdown('#### Performance measures (USD)')
    rows = [('Average return p.a.', 'Average return p.a.', pct), ('Volatility p.a.', 'Volatility p.a.', pct),
            ('Sharpe ratio', 'Sharpe ratio', num), ('CAGR', 'CAGR', pct), ('Max drawdown', 'Max drawdown', pct),
            ('Longest time under water', 'Longest time under water (months)', lambda v: f'{v:.0f} months')]
    html = '<div class="tbl-wrap"><table class="pt"><tr><th></th>' + ''.join(f'<th>{SERIES[c][0]}</th>' for c in cols) + '</tr>'
    for label, key, f in rows:
        html += f'<tr><td>{label}</td>' + ''.join(f'<td>{f(table.loc[key, c])}</td>' for c in cols) + '</tr>'
    for bench in ['Static 20% portfolio', 'S&P 500']:
        html += f'<tr class="sec"><td colspan="4">Strategy relative to the {bench}</td></tr>'
        for label, key, f, key_row in [('Alpha p.a.', f'Alpha p.a. vs {bench}', pct, False),
                                       ('Alpha t-stat', f'Alpha t-stat vs {bench}', num, False),
                                       ('Beta', f'Beta vs {bench}', num, False),
                                       ('Tracking error', f'Tracking error vs {bench}', pct, True),
                                       ('Information ratio (formula sheet)', f'Information ratio vs {bench} (formula sheet)', num, True),
                                       ('Information ratio (regression)', f'Information ratio vs {bench} (regression)', num, False)]:
            html += f'<tr class="{"key" if key_row else ""}"><td>{label}</td><td>{f(table.loc[key, stg.STRAT])}</td><td>–</td><td>–</td></tr>'
    html += (f'<tr class="sec"><td colspan="4">Implementation</td></tr><tr><td>Average annual turnover</td>'
             f'<td>{pct(12 * res["turnover_s"].mean(), 0)}</td><td>{pct(12 * res["turnover_e"].mean(), 0)}</td><td>–</td></tr>')
    html += '</table></div>'
    st.markdown(html, unsafe_allow_html=True)

    with st.expander('How we calculate these numbers'):
        st.markdown("""
Everything is calculated from monthly returns between the start date and December 2025.

- **Average return and volatility** are annualised (×12 and ×√12). The **Sharpe ratio** uses returns above the 13-week US T-bill.
- **Alpha and beta** come from regressing the strategy's excess returns on the benchmark's (Lecture 3). Alpha is annualised, beta is not.
- **Information ratio (formula sheet)** is the average return difference to the benchmark divided by its volatility, the **tracking error**. It asks: did the strategy earn more than the benchmark, per unit of deviation from it?
- **Information ratio (regression)** is alpha divided by the volatility of the regression residuals. It first adjusts for the strategy's lower beta, so it can be positive even when the strategy earned less than the benchmark in plain return terms. That is exactly what happens here, which is why we show both.
- **Max drawdown** is the deepest fall from a previous peak; **time under water** is the longest stretch below a previous peak.
- The strategy and the static portfolio pay the same trading costs; the S&P 500 index has none.
""")

# ------------------------------------------------------------------ retirement year
with tab_ret:
    st.markdown('#### Pick your retirement year')
    st.markdown('A crash just before retirement hurts most, because there is little time left to recover before you '
                'start withdrawing money. This is called **sequence-of-returns risk**. Pick a year and see what the two '
                'years before retiring on 1 January would have looked like.')
    years = list(range(max(2008, start_year + 2), 2027))
    year = st.select_slider('Retirement on 1 January of', options=years, value=2009 if 2009 in years else years[0])
    rw = stg.retirement_window(Rc, year)
    c1, c2, c3 = st.columns(3)
    for col_, c in zip([c1, c2, c3], cols):
        col_.markdown(f"<div class='kpi' style='border-top-color:{SERIES[c][1]}'><div class='l'>{SERIES[c][0]}</div>"
                      f"<div class='v'>{pct(rw['cum'][c])}</div><div class='c'>worst fall {pct(rw['mdd'][c])} · "
                      f"{money(amount * (1 + rw['cum'][c]))} at retirement</div></div>", unsafe_allow_html=True)
    path = rw['path'] * amount
    fig = go.Figure()
    for c in cols:
        fig.add_trace(go.Scatter(x=path.index, y=path[c], name=SERIES[c][0], line=dict(color=SERIES[c][1], width=2.4 if c == stg.STRAT else 1.8),
                                 hovertemplate=f'{sym}%{{y:,.0f}}'))
    style_fig(fig, 340, ',.0f')
    fig.update_layout(title=dict(text=f'{money(amount)} over the 24 months before 1 January {year} ({ccy.split()[0]})', x=0,
                                 font=dict(family='Source Serif 4, serif', size=16, color=NAVY)))
    st.plotly_chart(fig, width='stretch')
    st.caption('Based on actual historical monthly returns after costs. It shows what happened in the past, not a promise '
               'that the strategy will protect a future retirement.')

# ------------------------------------------------------------------ risk
with tab_risk:
    Wd = stg.wealth(Rc, res['start_date'])
    dd = Wd / Wd.cummax() - 1
    fig = go.Figure()
    for c in cols:
        fig.add_trace(go.Scatter(x=dd.index, y=dd[c], name=SERIES[c][0], line=dict(color=SERIES[c][1], width=1.8),
                                 hovertemplate='%{y:.1%}'))
    style_fig(fig, 360, '.0%')
    fig.update_layout(title=dict(text=f'Drawdown from the previous peak ({ccy.split()[0]})', x=0,
                                 font=dict(family='Source Serif 4, serif', size=17, color=NAVY)))
    add_events(fig, dd.index)
    st.plotly_chart(fig, width='stretch')

    a1, a2 = st.columns(2)
    with a1:
        st.markdown('#### Stress periods')
        stress = stg.stress_table(Rc)
        stress = stress[[pd.Timestamp(stg.STRESS[k][0]) >= Rc.index[0] for k in stress.index]]
        if len(stress):
            st.dataframe(stress.rename(columns={c: SERIES[c][0] for c in cols}).style.format('{:.1%}'), width='stretch')
        else:
            st.caption('No stress period falls inside the selected sample.')
    with a2:
        st.markdown('#### Euro investor view')
        et = stg.eur_table(res['R_eur']).drop('Value of 1 at the end')
        st.dataframe(et.rename(columns={c: SERIES[c][0] for c in cols}).style.format('{:.1%}'), width='stretch')
        st.caption('Unhedged EUR returns. No Sharpe ratio or alpha in EUR: the data contain no euro risk-free rate.')

    st.markdown('#### Sub-periods (USD)')
    periods = {k: v for k, v in stg.SUBPERIODS.items() if pd.Timestamp(v[0]) >= R.index[0]}
    if periods:
        sub = stg.subperiod_table(R, rf, periods).reset_index()
        sub['Series'] = sub['Series'].map(lambda c: SERIES[c][0])
        st.dataframe(sub.style.format({'Average return p.a.': '{:.1%}', 'Volatility p.a.': '{:.1%}',
                                       'Sharpe ratio': '{:.2f}', 'Max drawdown': '{:.1%}'}),
                     width='stretch', hide_index=True)

# ------------------------------------------------------------------ allocation
with tab_alloc:
    held = res['held']
    fig = go.Figure()
    for a in stg.RISKY + [stg.CASH]:
        fig.add_trace(go.Scatter(x=held.index, y=held[a], name=a if a != 'SHY' else 'SHY (cash)', stackgroup='w',
                                 mode='lines', line=dict(width=0, shape='hv', color=ASSET_COLORS[a]),
                                 fillcolor=ASSET_COLORS[a], hovertemplate='%{y:.0%}'))
    style_fig(fig, 380, '.0%')
    fig.update_layout(title=dict(text='Weights held each month', x=0, font=dict(family='Source Serif 4, serif', size=17, color=NAVY)))
    fig.update_yaxes(range=[0, 1])
    st.plotly_chart(fig, width='stretch')
    b1, b2 = st.columns(2)
    with b1:
        st.markdown('#### Share of months held')
        share = held[stg.RISKY].gt(0).mean().rename('Months held').to_frame()
        share.loc['SHY (average weight)'] = held[stg.CASH].mean()
        st.dataframe(share.style.format('{:.0%}'), width='stretch')
    with b2:
        last = res['weights'].index[-1]
        st.markdown(f'#### Signal at {last:%d %B %Y}')
        sig = pd.DataFrame({'Price': res['prices'].loc[last, stg.RISKY], f'{window}-month average': res['sma'].loc[last, stg.RISKY]})
        sig['Next month'] = np.where(sig['Price'] > sig[f'{window}-month average'], 'hold (20%)', 'move to SHY')
        st.dataframe(sig.style.format({'Price': '{:.2f}', f'{window}-month average': '{:.2f}'}), width='stretch')

# ------------------------------------------------------------------ method
with tab_method:
    st.markdown(f"""
**Who it is for.** Euro-based investors roughly 5 to 15 years from retirement who still want growth but cannot afford a
deep loss shortly before they start drawing on their savings.

**What it holds.** SPY (US equities), EFA (developed markets outside North America), EEM (emerging markets),
IEF (7 to 10 year US Treasuries) and GLD (gold), with SHY (1 to 3 year Treasuries) as the cash position. The backtest uses
these US-listed ETFs. A European retail investor would implement the same exposures with UCITS funds and, for gold, an
ETC; see the prospectus.

**The rule.** On the last trading day of each month, each ETF gets 20% if its dividend-adjusted price is above its
{window}-month moving average and 0% otherwise. Whatever is not invested goes into SHY. Weights are set with month-end
prices and earn the next month's return, so no decision uses information that was not yet available.

**Data.** Month-end prices from Yahoo Finance (yfinance), saved by our notebook on {INFO.get('downloaded', 'n/a')}.
The app reads this snapshot, so it shows exactly the numbers of the documented run. The notebook downloads the data
through the API itself and checks that it still matches the snapshot.
""")

st.markdown(f"<div class='foot'>Group {GROUP} · {' · '.join(MEMBERS)}<br>2270 Financial Modeling, Nova School of Business "
            "and Economics · Academic project; backtested, hypothetical results; not investment advice.</div>",
            unsafe_allow_html=True)
