"""4-week night-demand forecast per city: straight-line trend on the 8 full weeks since launch."""
import duckdb, numpy as np, pandas as pd
d = duckdb.sql("""SELECT city, week, COUNT(*) orders FROM 'data/fact.parquet'
                  WHERE since_launch AND is_night GROUP BY ALL ORDER BY ALL""").df()
rows = []
for city, x in d.groupby("city"):
    slope, icpt = np.polyfit(x.week, x.orders, 1)
    sd = np.std(x.orders - (slope*x.week + icpt), ddof=2)
    for w in range(17, 21):
        p = slope*w + icpt
        rows.append((city, w, round(p), round(p-1.96*sd), round(p+1.96*sd)))
f = pd.DataFrame(rows, columns=["city","week","forecast","low","high"])
f.to_csv("results/forecast.csv", index=False); print(f.to_string(index=False))
