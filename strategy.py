"""Global Trend Guard Portfolio: shared data handling, backtest engine and performance measures.

The notebook (Global_Trend_Guard_Backtest.ipynb) contains these functions word for word,
so the app and the notebook always calculate in exactly the same way.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

# ------------------------------------------------------------------ assumptions
RISKY = ['SPY', 'EFA', 'EEM', 'IEF', 'GLD']
CASH = 'SHY'
SPX = '^SP500TR'          # S&P 500 total return index (secondary benchmark)
RF_TICKER = '^IRX'        # 13-week T-bill yield, % p.a.
FX = 'EURUSD=X'           # US dollars per euro, for the euro-investor view
EQUITY = ['SPY', 'EFA', 'EEM']
ALL_TICKERS = RISKY + [CASH, SPX, RF_TICKER, FX]

BASE_WEIGHT = 1 / len(RISKY)   # 20% per risky ETF
SMA_WINDOW = 10                # months
TC = 0.0010                    # 10 bp per unit of turnover

DATA_START = '2004-11-01'
DATA_END = '2026-01-01'        # yfinance 'end' is exclusive -> includes 31 Dec 2025
BT_START = '2006-01-31'
BT_END = '2025-12-31'

STRAT, GROSS, STATIC, SPXR = 'Strategy (net)', 'Strategy (gross)', 'Static 20% portfolio (net)', 'S&P 500 TR'

STRESS = {'Financial crisis (Nov 2007 to Feb 2009)': ('2007-11-30', '2009-02-28'),
          'COVID crash (Feb to Mar 2020)': ('2020-02-29', '2020-03-31'),
          'Rate shock (Jan to Dec 2022)': ('2022-01-31', '2022-12-31')}

SUBPERIODS = {'Full sample 2006-2025': ('2006-01-31', '2025-12-31'),
              '2006-2015': ('2006-01-31', '2015-12-31'),
              '2016-2025': ('2016-01-31', '2025-12-31'),
              'Financial crisis Nov 2007-Feb 2009': ('2007-11-30', '2009-02-28'),
              'COVID crash and recovery Feb 2020-Dec 2021': ('2020-02-29', '2021-12-31')}


# ------------------------------------------------------------------ data
def download_monthly(tickers=ALL_TICKERS, start=DATA_START, end=DATA_END, retries=3):
    """Daily adjusted closes from Yahoo Finance (yfinance API), sampled at each month-end."""
    import yfinance as yf
    missing = tickers
    for attempt in range(1, retries + 1):
        data = yf.download(tickers, start=start, end=end, interval='1d',
                           auto_adjust=True, progress=False)
        close = data['Close']
        missing = [t for t in tickers if t not in close.columns or close[t].dropna().empty]
        if not missing:
            if close.index.tz is not None:
                close.index = close.index.tz_localize(None)
            return close[tickers].resample('ME').last()   # last available close of each month
        print(f'Attempt {attempt}: no data for {missing}, retrying ...')
    raise RuntimeError(f'Yahoo Finance returned no data for {missing}. Re-run the cell.')


def load_snapshot(path_or_url):
    """Month-end price snapshot saved by the notebook (used by the app and the data-version check)."""
    return pd.read_csv(path_or_url, index_col=0, parse_dates=True)


def prepare(monthly):
    prices = monthly[RISKY + [CASH]]
    rets = prices.pct_change()                      # simple returns
    spx_rets = monthly[SPX].pct_change()
    rf = (monthly[RF_TICKER] / 100 / 12).shift(1)   # yield known at the end of the previous month
    fx = monthly[FX]                                # USD per EUR
    return prices, rets, spx_rets, rf, fx


# ------------------------------------------------------------------ strategy
def target_weights(prices, window=SMA_WINDOW, base_weight=BASE_WEIGHT):
    """Weights decided at each month-end, using only prices up to that month-end."""
    px = prices[RISKY]
    sma = px.rolling(window).mean()
    signal = (px > sma).astype(float).where(sma.notna())   # NaN during the SMA warm-up
    w = signal * base_weight
    w[CASH] = 1 - w.sum(axis=1, min_count=len(RISKY))
    return w, signal, sma


def static_weights(index):
    """Primary benchmark: the same five ETFs at fixed 20% weights, no signal."""
    w = pd.DataFrame(BASE_WEIGHT, index=index, columns=RISKY)
    w[CASH] = 0.0
    return w


def run_backtest(w_target, rets, tc=TC):
    """Monthly backtest. Weights decided at month-end t earn the return of month t+1."""
    r = rets.loc[w_target.index, w_target.columns]
    w_held = w_target.shift(1)                                   # held during month t
    gross = (w_held * r).sum(axis=1, min_count=1)
    w_drift = w_held * (1 + r)
    w_drift = w_drift.div(w_drift.sum(axis=1), axis=0)           # weights just before rebalancing
    turnover = (w_target - w_drift).abs().sum(axis=1)
    cost = tc * turnover
    out = pd.DataFrame({'gross': gross, 'turnover': turnover, 'cost': cost})
    out['net'] = out['gross'] - out['cost']
    return out.iloc[1:]                                          # drop the set-up month


def backtest(monthly, window=SMA_WINDOW, tc=TC, bt_start=BT_START, bt_end=BT_END):
    """Full backtest: strategy, static 20% portfolio and S&P 500, in USD and in EUR."""
    prices, rets, spx_rets, rf, fx = prepare(monthly)
    dec_start = (pd.Timestamp(bt_start) - pd.offsets.MonthEnd(1)).strftime('%Y-%m-%d')
    w, signal, sma = target_weights(prices, window)
    w = w.loc[dec_start:bt_end]
    if w.isna().any().any():
        raise ValueError('Not enough price history for this window and start date.')
    bt_s = run_backtest(w, rets, tc)
    bt_e = run_backtest(static_weights(w.index), rets, tc)
    R = pd.DataFrame({STRAT: bt_s['net'], GROSS: bt_s['gross'],
                      STATIC: bt_e['net'], SPXR: spx_rets}).loc[bt_start:bt_end]
    R_eur = usd_to_eur(R[[STRAT, STATIC, SPXR]], fx)
    return {'R': R, 'R_eur': R_eur, 'rf': rf.loc[R.index], 'weights': w,
            'held': w.shift(1).loc[bt_start:bt_end], 'signal': signal, 'sma': sma,
            'prices': prices, 'turnover_s': bt_s['turnover'], 'turnover_e': bt_e['turnover'],
            'start_date': w.index[0]}


# ------------------------------------------------------------------ currency
def usd_to_eur(R, fx):
    """Unhedged EUR returns: (1 + r_USD) x FX(t-1) / FX(t) - 1, with FX in USD per EUR."""
    ratio = (fx.shift(1) / fx).reindex(R.index)
    return (1 + R).mul(ratio, axis=0) - 1


# ------------------------------------------------------------------ measures
def wealth(R, start_date):
    """Value of 1 invested at start_date (all series start at 1)."""
    start = pd.DataFrame(0.0, index=[start_date], columns=R.columns)
    return (1 + pd.concat([start, R])).cumprod()


def max_drawdown(r):
    """Largest fall from a previous peak, as a negative number (e.g. -0.134)."""
    v = (1 + r).cumprod()
    hwm = v.cummax().clip(lower=1.0)          # the starting value of 1 counts as a peak
    return (v / hwm - 1).min()


def time_under_water(r):
    """Longest number of consecutive months below a previous peak."""
    v = (1 + r).cumprod()
    hwm = v.cummax().clip(lower=1.0)
    under = (v < hwm * (1 - 1e-12)).astype(int)
    runs = under.groupby((under == 0).cumsum()).sum()
    return int(runs.max())


def regression_stats(r, bench, rf):
    """Lecture 3 regression: r - rf = alpha + beta (r_b - rf) + e."""
    ex, exb = r - rf, bench - rf
    model = sm.OLS(ex, sm.add_constant(exb)).fit()
    a, b = model.params.iloc[0], model.params.iloc[1]
    resid_sd = np.sqrt(model.mse_resid)
    return {'alpha': 12 * a, 'alpha_t': model.tvalues.iloc[0], 'beta': b,
            'IR_reg': (12 * a) / (np.sqrt(12) * resid_sd)}


def active_stats(r, bench):
    """Formula sheet: IR = E(R - Rb) / sd(R - Rb); tracking error = sd(R - Rb), both annualised."""
    diff = r - bench
    te = np.sqrt(12) * diff.std()
    return {'active': 12 * diff.mean(), 'TE': te, 'IR': 12 * diff.mean() / te}


def basic_stats(r, rf):
    ex = r - rf
    return {'Average return p.a.': 12 * r.mean(),
            'Volatility p.a.': np.sqrt(12) * r.std(),
            'Sharpe ratio': 12 * ex.mean() / (np.sqrt(12) * ex.std()),
            'CAGR': (1 + r).prod() ** (12 / len(r)) - 1,
            'Max drawdown': max_drawdown(r),
            'Longest time under water (months)': time_under_water(r)}


def perf_table(R, rf, strategy_cols=(STRAT, GROSS), benchmarks=None):
    """All required measures. Relative measures only for the strategy columns."""
    if benchmarks is None:
        benchmarks = {'Static 20% portfolio': STATIC, 'S&P 500': SPXR}
    rows = {}
    for col in R.columns:
        d = basic_stats(R[col], rf)
        for label, bcol in benchmarks.items():
            if col not in strategy_cols:
                continue
            s = regression_stats(R[col], R[bcol], rf)
            a = active_stats(R[col], R[bcol])
            d[f'Alpha p.a. vs {label}'] = s['alpha']
            d[f'Alpha t-stat vs {label}'] = s['alpha_t']
            d[f'Beta vs {label}'] = s['beta']
            d[f'Tracking error vs {label}'] = a['TE']
            d[f'Information ratio vs {label} (formula sheet)'] = a['IR']
            d[f'Information ratio vs {label} (regression)'] = s['IR_reg']
        rows[col] = d
    return pd.DataFrame(rows)


def eur_table(R_eur):
    """Euro view: no Sharpe ratio or alpha, because there is no euro risk-free rate in the data."""
    return pd.DataFrame({c: {'Average return p.a.': 12 * R_eur[c].mean(),
                             'Volatility p.a.': np.sqrt(12) * R_eur[c].std(),
                             'CAGR': (1 + R_eur[c]).prod() ** (12 / len(R_eur)) - 1,
                             'Max drawdown': max_drawdown(R_eur[c]),
                             'Value of 1 at the end': (1 + R_eur[c]).prod()} for c in R_eur.columns})


def subperiod_table(R, rf, periods=SUBPERIODS, cols=(STRAT, STATIC, SPXR)):
    """Return, volatility, Sharpe ratio and maximum drawdown in each sub-period."""
    out = {}
    for name, (a, b) in periods.items():
        for c in cols:
            r, f = R.loc[a:b, c], rf.loc[a:b]
            s = basic_stats(r, f)
            out[(name, c)] = {k: s[k] for k in ['Average return p.a.', 'Volatility p.a.',
                                                'Sharpe ratio', 'Max drawdown']}
    t = pd.DataFrame(out).T
    t.index.names = ['Period', 'Series']
    return t


def stress_table(R, cols=(STRAT, STATIC, SPXR), periods=STRESS):
    """Cumulative return over each stress period."""
    return pd.DataFrame({k: (1 + R.loc[a:b, list(cols)]).prod() - 1
                         for k, (a, b) in periods.items()}).T


def retirement_window(R, year, cols=(STRAT, STATIC, SPXR)):
    """The 24 months before retiring on 1 January of `year`: cumulative return and worst drawdown."""
    r = R.loc[f'{year - 2}-01-01':f'{year - 1}-12-31', list(cols)]
    if len(r) < 24:
        raise ValueError('Retirement year outside the available sample.')
    return {'path': (1 + r).cumprod(), 'cum': (1 + r).prod() - 1,
            'mdd': r.apply(max_drawdown)}
