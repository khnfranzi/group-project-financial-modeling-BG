# Global Trend Guard Portfolio – interactive backtest

Streamlit app for our 2270 Financial Modeling group assignment (Nova School of Business and Economics).

**Live app:** https://mjg68wwkjkiyq5zkx9bcny.streamlit.app/  
**Group BG:** Franziska Magdalena Kuhn, Roland Kálosi, Mattis Jonah Karkmann, Inês Pedroso Rodrigues, Charlotta Sophie Schween, Gabor Vadoc

## What the app does

The portfolio holds five ETFs (SPY, EFA, EEM, IEF, GLD) at 20% each. At every month-end, an ETF is kept only if
its dividend-adjusted price is above its moving average; otherwise its 20% moves into short-term Treasuries (SHY).
The app compares the strategy with the same ETFs at fixed 20% weights (the static 20% portfolio) and with the
S&P 500 total return index.

Users can change the moving-average window (3 to 12 months), the trading costs (0 to 50 basis points), the start
year of the backtest and the display currency (USD or unhedged EUR). The app shows:

- headline measures and the full performance table, including both information ratios (course formula sheet and
  regression-based) and the tracking error,
- the growth of an initial investment chosen by the user, with the 2008 crisis, the COVID crash and 2022 marked,
- **Pick your retirement year**: the 24 months before a chosen retirement date for the strategy and both benchmarks,
- drawdowns, stress periods, sub-periods and a euro-investor view,
- the allocation over time and the current signals.

## Data architecture

The assignment requires the notebook to retrieve its data through an API. The notebook therefore downloads
month-end prices from Yahoo Finance with `yfinance` every time it runs. At the end of the documented run it also
saves these prices to `data/monthly_prices.csv` and the download date to `data/snapshot_info.json`. Both files are
stored in this repository and read by the app.

This keeps the app fast and independent of Yahoo Finance rate limits, and it guarantees that the app shows exactly
the numbers of the documented run, even if Yahoo Finance later revises adjusted prices. Whenever the notebook is
run again, it compares its fresh download with this snapshot and reports the largest difference. The snapshot is
not submitted with the notebook.

## Consistency with the notebook

`strategy.py` contains the data handling, backtest engine and performance measures. The notebook includes the same
functions word for word, so both calculate in exactly the same way. With the default settings (10 months, 10 bp,
start in 2006, USD) the app reproduces the numbers in the prospectus.

## Run locally

```bash
git clone https://github.com/khnfranzi/group-project-financial-modeling-BG.git
cd group-project-financial-modeling-BG
pip install -r requirements.txt
streamlit run app.py
```

## Deploy

On share.streamlit.io: Create app → repository `khnfranzi/group-project-financial-modeling-BG`, branch `main`,
main file `app.py`. Every change pushed to `main` is deployed automatically.

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit user interface |
| `strategy.py` | Shared calculations: signal, backtest engine, performance measures, EUR conversion |
| `data/monthly_prices.csv` | Month-end price snapshot written by the notebook |
| `data/snapshot_info.json` | Download date and versions of that snapshot |
| `requirements.txt` | Python dependencies |
| `.streamlit/config.toml` | Colour theme |

## Disclaimer

Academic project. All results are backtested and hypothetical and are not investment advice.
