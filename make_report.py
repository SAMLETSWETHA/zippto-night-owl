import pandas as pd, pathlib, re
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import *
from xml.sax.saxutils import escape

def md_table(df):
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|"*len(df.columns)] +
                     ["| " + " | ".join(map(str, r)) + " |" for r in df.astype(str).values.tolist()])
m = pd.read_csv("results/margin_hour_city.csv")
e = pd.read_csv("results/experiment.csv")
et = pd.DataFrame({"Metric": e.metric, "Free": e.free.round(3), "Control": e.control.round(3),
    "Difference": e["diff"].round(3), "95% CI": [f"{a:.3f} to {b:.3f}" for a, b in zip(e.ci_low, e.ci_high)],
    "p": ["<0.001" if p < .001 else f"{p:.3f}" for p in e.p]})
n = pd.read_csv("results/novelty.csv")
f = pd.read_csv("results/forecast.csv")
ft = f.pivot(index="week", columns="city", values="forecast").reset_index()
text = pathlib.Path("report_template.md").read_text()
text = (text.replace("{MARGIN_TABLE}", md_table(m))
 .replace("{EXPERIMENT_TABLE}", md_table(et))
 .replace("{NOVELTY}", ", ".join(f"week {w}: {l:.1f}%" for w, l in zip(n.week, n.lift_pct)))
 .replace("{FORECAST}", md_table(ft))
 .replace("{SQL}", pathlib.Path("sql/03_answers.sql").read_text().strip()))
# put each query in the answer table
qs = [q.strip() for q in pathlib.Path("sql/03_answers.sql").read_text().split(";") if "SELECT" in q]
lines, num = text.splitlines(), 0
for i, l in enumerate(lines):
    if l.startswith("| # |"): lines[i] = l + " Query |"
    elif l == "|---|---|---|": 
        if lines[i-1].startswith("| # |"): lines[i] = "|---|---|---|---|"
    elif num < 12 and re.match(r"\| \d+ \|", l):
        sql = " ".join(x for x in qs[num].splitlines() if not x.startswith("--")).replace("|", " ")
        lines[i] = l + " " + " ".join(sql.split()) + " |"; num += 1
text = "\n".join(lines).split("## Queries")[0]
assert num == 12
pathlib.Path("REPORT.md").write_text(text)

S = getSampleStyleSheet(); body = S["BodyText"]; body.fontSize = 9.5; body.leading = 12.5
small = S["BodyText"].clone("small", fontSize=7.5, leading=9)
def fmt(s): return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(s)).replace("`", "")
story, table, code, inside = [], [], [], False
def flush():
    if not table: return
    n = len(table[0]); W = 515
    widths = [26, 85, 110, 294] if table[0][0] == "#" else ([170, 100, 245] if table[0][0] == "Issue" else
             ([175, 55, 55, 60, 120, 50] if table[0][0] == "Metric" else [W/n]*n))
    t = Table([[Paragraph(fmt(c), small) for c in r] for r in table], colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, colors.grey), ("BACKGROUND", (0,0), (-1,0), colors.lightgrey), ("VALIGN", (0,0), (-1,-1), "TOP")]))
    story.extend([t, Spacer(1, 8)]); table.clear()
for line in text.splitlines():
    if line.startswith("```"):
        if inside: story.append(Preformatted("\n".join(code), S["Code"].clone("c", fontSize=6.5, leading=8), maxLineLength=110))
        inside = not inside; continue
    if inside: code.append(line); continue
    if line.startswith("|"):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if set("".join(cells)) != {"-"}: table.append(cells)
        continue
    flush()
    if line.startswith("# "): story.append(Paragraph(fmt(line[2:]), S["Title"]))
    elif line.startswith("## "): story.append(Paragraph(fmt(line[3:]), S["Heading2"]))
    elif line == "---PAGEBREAK---": story.append(PageBreak())
    elif line.startswith("- "): story.append(Paragraph(fmt(line[2:]), body, bulletText="•"))
    elif line: story.extend([Paragraph(fmt(line), body), Spacer(1, 4)])
flush()
SimpleDocTemplate("REPORT.pdf", pagesize=A4, leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36).build(story)
