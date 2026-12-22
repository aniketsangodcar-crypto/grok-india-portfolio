"""Offline tests with made-up prices and a fake Grok reply."""
import json, os, sys, tempfile
from pathlib import Path
from unittest import mock
import numpy as np, pandas as pd
import portfolio as P

tmp = Path(tempfile.mkdtemp()); P.STATE, P.PAGE = tmp/"data/state.json", tmp/"docs/index.html"
days = pd.bdate_range("2025-01-01", "2026-12-22"); rng = np.random.default_rng(1)
uni = {f"S{i}.NS": (f"Co {i}", f"Sec{i%6}") for i in range(60)}

def frame(p0=500):
    c = p0*np.exp(np.cumsum(rng.normal(.0005, .015, len(days))))
    return pd.DataFrame({"Open": c*.999, "Close": c, "Volume": 5e6, "Dividends": 0.0, "Stock Splits": 0.0}, index=days)
full = {t: frame() for t in [*uni, *P.ETFS]}
upto = lambda n: {t: d.iloc[:n].copy() for t, d in full.items()}

sent = {}
class Resp:
    ok = True
    def __init__(s, body): s.b = body
    def json(s): return s.b
calls = []
def post(url, **k):
    sent.update(url=url, **k); b = k["json"]; name = b["text"]["format"]["name"]; calls.append((name, "tools" in b))
    q = b["input"][1]["content"]
    if name == "macro":
        a = dict(summary="s", report="r", events=[dict(date="d", event="e", why_it_matters="w")],
                 forecasts=[dict(item="Repo", next_month="1", next_quarter="2", market_expects="3")])
    elif name == "scores":
        cs = json.loads(q.split("COMPANIES: ")[1]); assert len(cs) <= P.BATCH and "prices" in cs[0]
        a = dict(scores=[dict(ticker=c["ticker"], news="n", financials="f", valuation="v", outlook="o", score=30+int(c["ticker"][1:-3])) for c in cs]
                 + [dict(ticker="FAKE.NS", news="", financials="", valuation="", outlook="", score=100)])
    else:
        c = json.loads(q.split("STOCKS: ")[1].split("\nETFS: ")[0]); etf = json.loads(q.split("\nETFS: ")[1]); assert len(c) >= 30 and etf
        assert min(x["score"] for x in c[:30]) == 60      # exactly the 30 best of 60
        w = dict(thesis="<script>x</script>", edge="e", risk="r")
        a = dict(portfolio_view="ok", picks=[dict(ticker="FAKE.NS", weight_pct=50, **w), dict(ticker="GOLDBEES", weight_pct=5, **w)] +
                 [dict(ticker=x["ticker"], weight_pct=40 if n == 0 else 5, **w) for n, x in enumerate(c[:14])])
    return Resp({"output": [{"type": "web_search_call"}, {"type": "message", "content": [{"type": "output_text", "text": json.dumps(a)}]}]})

def run(n, poster=post, key="xai-k", args=()):
    env = {"XAI_API_KEY": key} if key else {}
    with mock.patch.object(P, "universe", lambda: uni), mock.patch.object(P, "prices", lambda _: upto(n)), \
         mock.patch.object(P, "fundamentals", lambda t: {"beta": 1}), mock.patch.object(P.requests, "get", lambda *a, **k: type("G", (), dict(ok=True, status_code=200, json=lambda s: {"data": []}))()), mock.patch.object(P, "headlines", lambda c: ["h"]), mock.patch.object(P.time, "sleep", lambda x: None), mock.patch.object(P.requests, "post", poster), \
         mock.patch.dict(os.environ, env, clear=True), mock.patch.object(sys, "argv", ["p", *args]):
        try: P.main()
        except SystemExit as e: code = e.code
    return code, json.loads(P.STATE.read_text())

N = len(days)
# no key: fails loudly, still saves
code, s = run(N-30, key=None); assert code == 1 and "XAI_API_KEY" in s["error"] and s["cash"] == P.CAPITAL
code, s = run(N-30, key="XAI_API_KEY=xai-k"); assert code == 1 and "does not look like" in s["error"]
# picks are queued, nothing bought on the same day
code, s = run(N-30); assert code == 0 and s["pending"] and not s["holdings"] and s["error"] is None
w = s["pending"]["picks"]; assert "FAKE.NS" not in w and len(w) == 15 and w["GOLDBEES.NS"]["sector"] == "Gold"
assert calls == [("macro", True)] + [("scores", False)]*6 + [("portfolio", True)] and len(s["scores"]) == 30
assert max(p["weight"] for p in w.values()) <= P.MAX_WEIGHT+1e-6 and sum(p["weight"] for p in w.values()) <= .9+1e-6
sec = {}
for p in w.values(): sec[p["sector"]] = sec.get(p["sector"], 0)+p["weight"]
assert max(sec.values()) <= P.MAX_SECTOR+1e-6
# rerun same day changes nothing
assert run(N-30)[1] == s
# next session: filled at open, whole shares, cash positive, value reconciles
code, s = run(N-29); d = days[N-30]
assert not s["pending"] and s["cash"] > 0 and len(s["holdings"]) == 15
assert all(abs(t["price"]-full[t["ticker"]].at[d, "Open"]) < .01 and t["date"] == str(d.date()) for t in s["trades"])
spent = sum(t["shares"]*full[t["ticker"]].at[d, "Open"]*(1+P.COST) for t in s["trades"])
assert abs(P.CAPITAL-spent-s["cash"]) < 1
assert abs(s["bench"]/P.CAPITAL - full[P.BENCH].at[d, "Close"]/full[P.BENCH].at[d, "Open"]) < 1e-9
# split + dividend + several missed days replay
t = next(iter(s["holdings"])); sh, cash = s["holdings"][t]["shares"], s["cash"]
full[t].loc[days[N-28], "Stock Splits"] = 2.0; full[t].loc[days[N-27], "Dividends"] = 3.0
code, s2 = run(N-26)
assert s2["holdings"][t]["shares"] == sh*2 and abs(s2["cash"]-cash-sh*2*3) < 1e-6
assert len(s2["history"]) == len(s["history"])+3
# month change with Grok down: old portfolio kept, error shown, then recovers
bad = lambda *a, **k: type("R", (), dict(ok=False, status_code=500, text="down"))()
code, s3 = run(N-5, bad); assert code == 1 and set(s3["holdings"]) == set(s2["holdings"]) and "500" in s3["error"]
code, s4 = run(N-4); assert code == 0 and s4["pending"] and s4["last_rebalance"].startswith("2026-12")
code, s5 = run(N); assert not s5["pending"] and s5["cash"] >= 0
v = sum(x["shares"]*x["last"] for x in s5["holdings"].values())+s5["cash"]; assert abs(v-s5["history"][-1]["value"]) < .02
assert "<script>" not in P.PAGE.read_text()
assert sent["url"].endswith("/v1/responses")
# most scoring batches failing keeps the old portfolio
def half(url, **k):
    if k["json"]["text"]["format"]["name"] == "scores" and "S0.NS" in k["json"]["input"][1]["content"]+"": return bad()
    if k["json"]["text"]["format"]["name"] == "scores" and "S15.NS" in k["json"]["input"][1]["content"]: return bad()
    return post(url, **k)
code, s6 = run(N, half, args=("--rebalance",)); assert code == 1 and "scored only 40 of 60" in s6["error"] and not s6["pending"] and s6["holdings"] == s5["holdings"]
print("all passed", P.PAGE)
