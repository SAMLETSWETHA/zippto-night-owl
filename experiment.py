"""Experiment readout. Unit of randomisation and analysis = customer. All assigned customers are kept."""
import duckdb, numpy as np, pandas as pd
from scipy import stats

q = duckdb.sql
fact = "'data/fact.parquet'"
u = q(f"""
SELECT e.customer_id, e.experiment_group AS g, c.city, c.signup_date,
  COUNT(f.order_id) FILTER (f.since_launch AND f.is_night) AS night_orders,
  COALESCE(SUM(f.gmv) FILTER (f.since_launch AND f.is_night),0) AS night_gmv,
  COALESCE(SUM(f.margin) FILTER (f.since_launch AND f.is_night),0) AS night_margin,
  COUNT(f.order_id) FILTER (f.since_launch AND NOT f.is_night) AS day_orders,
  COUNT(f.order_id) FILTER (f.since_launch) AS all_orders,
  COALESCE(SUM(f.margin) FILTER (f.since_launch),0) AS all_margin,
  COALESCE(SUM(f.margin+f.store_cost) FILTER (f.since_launch),0) AS all_margin_ex_store,
  COUNT(f.order_id) FILTER (NOT f.since_launch) AS pre_orders,
  COALESCE(SUM(f.gmv) FILTER (NOT f.since_launch),0) AS pre_gmv
FROM 'data/experiment.parquet' e
JOIN read_csv('data/customers.csv') c USING (customer_id)
LEFT JOIN {fact} f USING (customer_id)
GROUP BY ALL ORDER BY customer_id""").df()
u["converted"] = (u.night_orders > 0).astype(int)
T, C = u[u.g == "free_delivery"], u[u.g == "control"]

def diff(metric, t, c):
    """Difference in means with Welch 95% CI and p-value."""
    a, b = t.astype(float), c.astype(float)
    d = a.mean() - b.mean()
    se = np.sqrt(a.var()/len(a) + b.var()/len(b))
    return dict(metric=metric, free=a.mean(), control=b.mean(), diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/abs(b.mean()), p=stats.ttest_ind(a, b, equal_var=False).pvalue)

def ratio(metric, num, den):
    """Per-order metric (e.g. AOV). Delta method, because orders from one customer are not independent."""
    r = []
    for x in (T, C):
        y, n = x[num].to_numpy(float), x[den].to_numpy(float)
        m = y.sum()/n.sum()
        r.append((m, np.var(y - m*n, ddof=1)/(len(x)*n.mean()**2)))
    d = r[0][0]-r[1][0]; se = np.sqrt(r[0][1]+r[1][1])
    return dict(metric=metric, free=r[0][0], control=r[1][0], diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/abs(r[1][0]), p=2*stats.norm.sf(abs(d/se)))

res = [diff("Night conversion (share of users)", T.converted, C.converted),
       diff("Night orders per user", T.night_orders, C.night_orders),
       ratio("Night AOV (Rs)", "night_gmv", "night_orders"),
       ratio("Night margin per order (Rs)", "night_margin", "night_orders"),
       diff("Night margin per user (Rs)", T.night_margin, C.night_margin),
       diff("Day orders per user", T.day_orders, C.day_orders),
       diff("All orders per user", T.all_orders, C.all_orders),
       diff("All-hours margin per user (Rs)", T.all_margin, C.all_margin),
       diff("All-hours margin per user, before store cost (Rs)", T.all_margin_ex_store, C.all_margin_ex_store)]
res = pd.DataFrame(res); res.to_csv("results/experiment.csv", index=False)

# Randomisation checks (nothing here can be affected by the treatment)
bal = [diff("Pre-launch orders per user", T.pre_orders, C.pre_orders),
       diff("Pre-launch GMV per user", T.pre_gmv, C.pre_gmv)]
bal = pd.DataFrame(bal); bal.to_csv("results/balance.csv", index=False)
srm = stats.chisquare([len(T), len(C)]).pvalue
city_p = stats.chi2_contingency(pd.crosstab(u.city, u.g)).pvalue
signup_p = stats.ks_2samp(pd.to_datetime(T.signup_date).astype("int64"), pd.to_datetime(C.signup_date).astype("int64")).pvalue

# Novelty: lift in night orders per user, week by week
w = q(f"""SELECT week, customer_id, COUNT(*) n FROM {fact}
          WHERE since_launch AND is_night GROUP BY ALL""").df()
rows = []
for wk, x in w.groupby("week"):
    m = u[["customer_id", "g"]].merge(x, how="left").fillna({"n": 0})
    r = diff(f"week {wk}", m.n[m.g == "free_delivery"], m.n[m.g == "control"]); r["week"] = wk
    rows.append(r)
wk = pd.DataFrame(rows); wk.to_csv("results/novelty.csv", index=False)
slope = stats.linregress(wk.week, wk.lift_pct)

print(res.round(4).to_string(index=False)); print(bal.round(4).to_string(index=False))
print(f"users free={len(T)} control={len(C)} SRM p={srm:.3f} city p={city_p:.3f} signup p={signup_p:.3f}")
print(wk[["week","free","control","lift_pct","ci_low","ci_high"]].round(4).to_string(index=False))
print(f"lift trend: {slope.slope:.2f} points per week, p={slope.pvalue:.3f}")
