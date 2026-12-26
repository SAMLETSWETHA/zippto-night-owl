"""Run the SQL, print the 12 answers and save the dashboard data."""
import duckdb, pathlib
con = duckdb.connect()
for f in ["sql/01_clean.sql", "sql/02_model.sql"]:
    con.execute(pathlib.Path(f).read_text())
out = []
for q in pathlib.Path("sql/03_answers.sql").read_text().split(";"):
    if "SELECT" not in q: continue
    title = q.strip().splitlines()[0]
    res = con.sql(q).df().to_string(index=False)
    out.append(f"{title}\n{res}\n")
pathlib.Path("results/answers.txt").write_text("\n".join(out))
print("\n".join(out))
con.execute("COPY fact TO 'data/fact.parquet' (FORMAT parquet, COMPRESSION zstd)")
con.execute("COPY store_nights TO 'data/store_nights.parquet' (FORMAT parquet)")
con.execute("COPY experiment TO 'data/experiment.parquet' (FORMAT parquet)")
for t in ["raw_orders","deduped","no_test","fact","refunds"]:
    print(t, con.sql(f"SELECT COUNT(*) FROM {t}").fetchall()[0][0])
