# Zippto Night Owl 🌙

## The problem
Zippto, a 10-minute grocery app, started delivering from midnight to 4 AM in 4 cities, and gave a random half of users free delivery.
- The CFO thinks night orders **lose money**.
- The Growth team thinks they **build a habit**.

**Who is right?**

## The answer
- Night orders **lose Rs 21.52 each**. Day orders earn Rs 97.17.
- Free delivery raised night orders by 14.9%, but the **effect faded to zero** in 8 weeks.
- **Decision:** end free delivery, keep nights in Bengaluru and Mumbai, and test fewer night stores in Gurugram and Hyderabad.

## Architecture
```mermaid
flowchart LR
    A[Raw CSV files] --> B[Clean<br>DuckDB SQL]
    B --> C[Calculate margin<br>DuckDB SQL]
    C --> D[Cleaned data<br>Parquet files]
    D --> E[12 answers]
    D --> F[Experiment and forecast<br>Python]
    D --> G[Dashboard<br>Streamlit + Plotly]
    E --> H[Report and CFO memo<br>PDF]
    F --> H
    F --> G
    G --> I[Streamlit Community Cloud]
```

## How I solved it
| Step | What was done |
|---|---|
| 1. Clean | Removed 3,702 duplicate rows and test orders, converted UTC times to IST, fixed city spellings |
| 2. Margin | Revenue minus rider, packaging and night store cost, for each order |
| 3. Questions | Wrote SQL for the 12 business questions |
| 4. Experiment | Compared free delivery with normal delivery, and checked the result week by week |
| 5. Forecast | Estimated night orders for the next 4 weeks |
| 6. Dashboard | Built charts with filters and drill-down |
| 7. Report | Wrote the findings and a 1-page CFO memo |

## Tools used
- **DuckDB (SQL):** cleaning and calculations
- **Python** (pandas, NumPy, SciPy): experiment and forecast
- **Streamlit and Plotly:** dashboard
- **ReportLab:** PDF report
- **GitHub:** code storage
- **Streamlit Community Cloud:** deployment

## Deployment
The code is pushed to GitHub. Streamlit Community Cloud reads `requirements.txt` and runs `app.py`, giving a public link.

**Live dashboard:** https://zippto-night-owl-swetha.streamlit.app/
**Full report:** https://github.com/SAMLETSWETHA/zippto-night-owl/blob/main/REPORT.pdf
