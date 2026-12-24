> **Moved.** This tool now lives in [wave-screener](https://github.com/aniketsangodcar-crypto/wave-screener/tree/main/tools/grok) and at https://aniketsangodcar-crypto.github.io/wave-screener/grok/. This repo is kept for its history.

# Grok India Portfolio

Each month Grok scores the Nifty 200 and builds a 15-asset Indian portfolio. It is tracked daily with Rs 10 lakh of paper money against a Nifty 50 ETF, and never places real orders.

## Setup

1. Create a GitHub repo and upload everything here, including the hidden `.github` folder.
2. Get an API key at console.x.ai and add credit. A Grok or X Premium subscription is billed separately and is not an API key.
3. In the repo: Settings > Secrets and variables > Actions > New repository secret. Name it `XAI_API_KEY`. Never put the key in a file.
4. Optional Telegram alerts: add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` the same way.
5. Actions > portfolio > Run workflow. The first run queues picks; they are bought at the next session's open.
6. Settings > Pages > Deploy from a branch > `main`, folder `/docs`.

After that it runs at about 5:17 pm IST on weekdays and rebalances on the first run of each month.

## Method

Adapted from the public [Grok Portfolio white paper](https://docs.google.com/document/d/1l6utK5e6FLsKHfFPPIKoZ1_pBpD9P8Qyd4OTbEWaugM/mobilebasic) (US). Not affiliated with its authors.

| Step | White paper (US) | This repo (India) |
|---|---|---|
| Macro | US news, 3-month events, forecasts | RBI, CPI, Budget, GST, FII/DII, USD/INR, crude, tariffs |
| Scoring | S&P 500, 1-100 for the next month | Nifty 200 stocks trading Rs 10 crore+ a day |
| Shortlist | Top 30 | Top 30, plus current holdings |
| Portfolio | 15 stocks or ETFs, one month, beat the S&P 500 | 15 stocks or listed Indian ETFs, one month, beat the Nifty 50 |
| Excluded | Short, leveraged, volatility ETFs | Same, plus overseas ETFs |
| Inflation hedge | TIPS ETFs | Gold ETF |

Added here, not in the white paper: 10% cap per asset, 25% per sector, about 10% cash, low churn, and red-flag checks (SEBI action, pledging, auditor exits, ASM/GSM). Code enforces the caps and the ticker list. The red-flag checks rely on Grok's web search.

If any step fails, the old portfolio stays and the next run tries again.

## Limits

- Prices and fundamentals come from Yahoo Finance and headlines from Google News. Both are unofficial and can be wrong or missing.
- Returns include an estimated 0.2% cost per side and dividends, but not tax. Monthly trading usually means short-term capital gains.
- Demergers and rights issues are not handled; check the page if a holding does something odd.
- `universe.csv` is a 70-stock fallback until the first successful NSE download replaces it.

Settings (capital, caps, cash, model) are at the top of `portfolio.py`. Tests: `python test_portfolio.py`.
