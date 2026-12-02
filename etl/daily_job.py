import logging
import os
import smtplib
import sys
import traceback
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text

import drop_next_file
import run_etl

ROOT = Path(__file__).resolve().parent.parent
load_dotenv()
engine = run_etl.engine
DROP_ALERT_PCT = 0.40   # alert if sales are 40% below the previous 7-day average


def money(x):
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def check_last_run():
    with engine.connect() as con:
        row = con.execute(text(
            "SELECT TOP 1 file_name, status, message FROM dw.etl_log ORDER BY log_id DESC")).first()
    if row and row.status == "FAILED":
        raise RuntimeError(f"ETL failed for {row.file_name}: {row.message}")


def get_report_data():
    kpis = pd.read_sql(text("SELECT TOP 8 * FROM dw.vw_daily_kpis ORDER BY full_date DESC"), engine)
    if kpis.empty:
        return None
    for col in ["total_sales", "total_profit", "avg_order_value"]:
        kpis[col] = kpis[col].astype(float)
    latest, history = kpis.iloc[0], kpis.iloc[1:]
    date_key = int(pd.Timestamp(latest["full_date"]).strftime("%Y%m%d"))
    top = pd.read_sql(text(
        "SELECT TOP 3 p.sub_category, SUM(f.sales) AS sales, SUM(f.profit) AS profit "
        "FROM dw.fact_sales f JOIN dw.dim_product p ON p.product_key = f.product_key "
        "WHERE f.order_date_key = :dk GROUP BY p.sub_category ORDER BY SUM(f.sales) DESC"),
        engine, params={"dk": date_key})
    top[["sales", "profit"]] = top[["sales", "profit"]].astype(float)

    alerts = []
    if not history.empty:
        avg7 = history["total_sales"].mean()
        if avg7 > 0 and latest["total_sales"] < avg7 * (1 - DROP_ALERT_PCT):
            pct = (1 - latest["total_sales"] / avg7) * 100
            alerts.append(f"Sales are {pct:.0f}% below the average of the previous {len(history)} order days.")
    if latest["total_profit"] < 0:
        alerts.append("Profit for the day is negative.")
    return {"latest": latest, "history": kpis, "top": top, "alerts": alerts}


def build_html(d):
    latest, history, top, alerts = d["latest"], d["history"], d["top"], d["alerts"]
    day = pd.Timestamp(latest["full_date"]).strftime("%d %b %Y")
    alert_html = ""
    if alerts:
        items = "".join(f"<li>{a}</li>" for a in alerts)
        alert_html = (f"<div style='background:#fde8e8;border:1px solid #d62828;padding:10px;"
                      f"margin:10px 0'><b>Alerts</b><ul>{items}</ul></div>")
    hist_rows = "".join(
        f"<tr><td>{pd.Timestamp(r.full_date).strftime('%d %b %Y')}</td><td align='right'>{money(r.total_sales)}</td>"
        f"<td align='right'>{money(r.total_profit)}</td><td align='right'>{r.orders}</td></tr>"
        for r in history.itertuples())
    top_rows = "".join(
        f"<tr><td>{r.sub_category}</td><td align='right'>{money(r.sales)}</td>"
        f"<td align='right'>{money(r.profit)}</td></tr>" for r in top.itertuples())
    return f"""<html><body style="font-family:Arial,sans-serif;color:#222">
<h2 style="color:#1F3A5F">Daily Sales Report - {day}</h2>
<p>Latest order date loaded into the warehouse.</p>{alert_html}
<table cellpadding="8" style="border-collapse:collapse"><tr>
<td style="background:#EEF4F7"><b>Sales</b><br>{money(latest['total_sales'])}</td>
<td style="background:#EEF4F7"><b>Profit</b><br>{money(latest['total_profit'])}</td>
<td style="background:#EEF4F7"><b>Orders</b><br>{latest['orders']}</td>
<td style="background:#EEF4F7"><b>Avg order value</b><br>{money(latest['avg_order_value'])}</td></tr></table>
<h3>Top sub-categories on {day}</h3>
<table border="1" cellpadding="6" style="border-collapse:collapse"><tr><th>Sub-category</th><th>Sales</th><th>Profit</th></tr>{top_rows}</table>
<h3>Last order days</h3>
<table border="1" cellpadding="6" style="border-collapse:collapse"><tr><th>Date</th><th>Sales</th><th>Profit</th><th>Orders</th></tr>{hist_rows}</table>
<p style="color:#777;font-size:12px">Generated automatically by the sales reporting pipeline.</p>
</body></html>"""


def send_email(subject, html):
    sender = os.getenv("EMAIL_SENDER")
    password = (os.getenv("EMAIL_APP_PASSWORD") or "").replace(" ", "")
    recipient = os.getenv("EMAIL_RECIPIENT")
    if not (sender and password and recipient):
        logging.info("Email settings not found in .env, report saved to file only")
        return False
    msg = MIMEMultipart("alternative")
    msg["Subject"], msg["From"], msg["To"] = subject, sender, recipient
    msg.attach(MIMEText(html, "html"))
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
        server.starttls()
        server.login(sender, password)
        server.sendmail(sender, [recipient], msg.as_string())
    logging.info("Email sent to %s", recipient)
    return True


def main():
    os.chdir(ROOT)
    Path("logs").mkdir(exist_ok=True)
    Path("reports").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler("logs/etl.log"), logging.StreamHandler()])
    try:
        new_file = drop_next_file.main()
        if new_file is None:
            logging.info("No new feed file today; reporting on the latest data already loaded")
        run_etl.main()
        check_last_run()
        data = get_report_data()
        if data is None:
            logging.warning("No data in the warehouse, nothing to report")
            return
        day = pd.Timestamp(data["latest"]["full_date"]).strftime("%Y-%m-%d")
        html = build_html(data)
        path = Path("reports") / f"daily_report_{day}.html"
        path.write_text(html, encoding="utf-8")
        logging.info("Report saved to %s", path)
        tag = " (ALERT)" if data["alerts"] else ""
        send_email(f"Daily Sales Report - {day}{tag}", html)
    except Exception:
        logging.exception("Daily job failed")
        try:
            send_email("Sales pipeline FAILED", f"<pre>{traceback.format_exc()}</pre>")
        except Exception:
            logging.exception("Could not send the failure email")
        sys.exit(1)


if __name__ == "__main__":
    main()
