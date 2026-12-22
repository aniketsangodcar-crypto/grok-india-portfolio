# Grok India Portfolio

Each month Grok picks up to 15 stocks from the Nifty 200. The portfolio is tracked daily with Rs 10 lakh of paper money against a Nifty 50 ETF. It never places real orders.

## Setup

1. Create a GitHub repo and upload everything here, including the hidden `.github` folder.
2. Get an API key at console.x.ai and add credit. A Grok or X Premium subscription is billed separately and is not an API key.
3. In the repo: Settings > Secrets and variables > Actions > New repository secret. Name it `XAI_API_KEY`. Never put the key in a file.
4. Optional Telegram alerts: add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` the same way.
5. Actions > portfolio > Run workflow. The first run queues picks; they are bought at the next session's open.
6. Settings > Pages > Deploy from a branch > `main`, folder `/docs`.

After that it runs at about 5:17 pm IST on weekdays and rebalances on the first run of each month.

## Method

1. Rank the Nifty 200 on momentum, trend, distance from high and volatility, and drop thinly traded stocks.
2. Send the top 40, plus current holdings, to Grok with fundamentals. Grok searches the web and picks.
3. Code enforces the limits: 10% per stock, 25% per sector, about 10% cash. Tickers outside the list are rejected.
4. If Grok fails, the old portfolio stays and the next run tries again.

## Limits

- Prices and fundamentals come from Yahoo Finance, which is unofficial and sometimes wrong or missing.
- Returns include an estimated 0.2% cost per side and dividends, but not tax. Monthly trading usually means short-term capital gains.
- Demergers and rights issues are not handled; check the page if a holding does something odd.
- `universe.csv` is a 70-stock fallback until the first successful NSE download replaces it.

Settings (capital, caps, cash, model) are at the top of `portfolio.py`. Tests: `python test_portfolio.py`.
