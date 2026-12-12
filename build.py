"""Creates SYNTHETIC ticketing data, loads SQLite, runs the SQL, writes dashboard.html."""
import sqlite3, re, json
import numpy as np, pandas as pd
rng = np.random.default_rng(42)

games = pd.DataFrame({"game_id": range(1, 10),
    "opponent": [f"Opponent {c}" for c in "ABCDEFGHI"],
    "day": ["Sun","Sun","Thu","Sun","Mon","Sun","Sun","Sat","Sun"],
    "demand": [1.02,.88,.82,.95,1.00,.75,.90,1.08,.80]})
sections = pd.DataFrame({"section_id": [1,2,3,4],
    "section_name": ["Upper","Corner","Sideline","Club"],
    "capacity": [2400,1600,1200,400], "base_price": [55,85,140,260]})
n = 6000
customers = pd.DataFrame({"customer_id": range(1, n+1),
    "email": [f"fan{i}@example.com" if rng.random() < .88 else None for i in range(1, n+1)],
    "zip_code": [str(rng.integers(46001, 46999)) if rng.random() < .93 else None for _ in range(n)]})
weight = rng.pareto(1.5, n) + .2
weight /= weight.sum()

rows = []
for g in games.itertuples():
    for s in sections.itertuples():
        fill = min(1, g.demand * rng.normal(.93, .06))
        left = int(s.capacity * fill)
        price = round(s.base_price * (g.demand ** 1.5), 2)
        while left > 0:
            q = min(left, int(rng.choice([1,2,3,4], p=[.1,.55,.1,.25])))
            rows.append((len(rows)+1, g.game_id, s.section_id, int(rng.choice(n, p=weight))+1, q, price))
            left -= q
sales = pd.DataFrame(rows, columns=["sale_id","game_id","section_id","customer_id","quantity","unit_price"])
customers = customers[customers.customer_id.isin(sales.customer_id)]

db = sqlite3.connect("data/ticketing.db")
for name, df in [("games", games.drop(columns="demand")), ("sections", sections),
                 ("customers", customers), ("sales", sales)]:
    df.to_sql(name, db, index=False, if_exists="replace")
    df.to_csv(f"data/{name}.csv", index=False)

res = {}
for block in open("sql/analysis.sql").read().split("-- name: ")[1:]:
    name, query = block.split("\n", 1)
    res[name] = pd.read_sql(query, db)
    res[name].to_csv(f"results/{name}.csv", index=False)

def table(df): return '<div class="w">' + df.to_html(index=False, border=0) + "</div>"
def bars(df, label, value, suffix=""):
    m = df[value].max()
    return "".join(f'<div class="r"><span>{a}</span><i style="width:{45*v/m:.1f}%"></i><b>{v:,}{suffix}</b></div>'
                   for a, v in zip(df[label], df[value]))
k = res["kpi_summary"].iloc[0]; p = res["pricing_opportunities"]; q = res["data_completeness"].iloc[0]
cards = [("Tickets sold", f"{int(k.tickets_sold):,}"), ("Revenue", f"${k.revenue/1e6:.2f}M"),
         ("Avg ticket price", f"${k.avg_ticket_price:.2f}"), ("Email completeness", f"{q.email_pct}%")]
html = f"""<!doctype html><html><head><meta charset="utf-8"><title>Ticketing Dashboard (Synthetic Data)</title>
<meta name="claude:search" content="A ticket sales dashboard for a simulated football season using synthetic data. It shows revenue, sell-through by game, buyer segments and pricing opportunities.">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<style>:root{{color-scheme:light;--bg:#f4f6f9;--c:#fff;--t:#14213d;--a:#1d5fbf;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}
@media(prefers-color-scheme:dark){{:root:not([data-theme=light]){{color-scheme:dark;--bg:#0f141c;--c:#19212d;--t:#e8edf5;--a:#6ea8ff}}}}
:root[data-theme=dark]{{color-scheme:dark;--bg:#0f141c;--c:#19212d;--t:#e8edf5;--a:#6ea8ff}}
body{{margin:0;padding:1rem;background:var(--bg);color:var(--t);font-family:system-ui,sans-serif}}main{{max-width:52rem;margin:auto}}
section,.k div{{background:var(--c);border-radius:8px;padding:1rem;margin-bottom:1rem}}.k{{display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:1rem}}.k b{{display:block;font-size:1.5rem}}
.r{{display:flex;align-items:center;gap:.5rem;margin:.3rem 0;font-size:.85rem}}.r span{{width:9rem}}.r i{{height:.9rem;background:var(--a)}}
.w{{overflow-x:auto}}table{{width:100%;border-collapse:collapse;font-size:.85rem}}td,th{{padding:.3rem;text-align:left}}</style></head><body><main>
<h1>Ticketing Dashboard</h1><p>Synthetic data for a portfolio project. Not Colts or NFL data.</p>
<div class="k">{''.join(f'<div>{a}<b>{b}</b></div>' for a,b in cards)}</div>
<section><h2>Sell-through by game</h2>{bars(res["sell_through_by_game"],"opponent","sell_through_pct","%")}</section>
<section><h2>Revenue share by buyer segment</h2>{bars(res["customer_segments"],"segment","revenue_share_pct","%")}</section>
<section><h2>Highest sell-through: price test candidates</h2>{table(p.head(6))}</section>
<section><h2>Lowest sell-through: offer candidates</h2>{table(p.tail(6))}</section></main></body></html>"""
open("dashboard.html","w").write(html)
for name in ["kpi_summary","customer_segments","data_completeness","sell_through_by_game"]:
    print(res[name].to_string(index=False))
print(p.recommendation.value_counts())
