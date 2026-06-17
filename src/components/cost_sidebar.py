import streamlit as st
import streamlit.components.v1 as components

def render_cost_sidebar(meta: dict):
    if not meta:
        return

    costs      = meta.get("costs", {})
    budget     = meta.get("budget", 0)
    total      = meta.get("total_cost", 0)
    eval_scores = meta.get("eval_scores", {})

    pct      = min(round((total / budget) * 100), 100) if budget else 0
    over     = total > budget
    bar_color = "#D85A3A" if over else "#E8943A"

    icons  = {
        "transport": "✈" if meta.get("transport_mode") == "flight" else "🚆",
        "hotel": "🏨", "food": "🍽", "activities": "🎭", "misc": "🧾"
    }
    labels = {
        "transport": "Flight" if meta.get("transport_mode") == "flight" else "Train",
        "hotel":      f"Hotel ({meta.get('nights', '')}n)",
        "food":       "Food",
        "activities": "Activities",
        "misc":       "Misc",
    }

    cost_rows_html = ""
    for key, label in labels.items():
        val = costs.get(key)
        if val is not None:
            cost_rows_html += f"""
            <div class="cost-row">
                <span class="cost-label">{icons.get(key,'')} {label}</span>
                <span class="cost-value">₹{val:,}</span>
            </div>"""

    eval_html = ""
    if eval_scores:
        rows = ""
        for metric, score in eval_scores.items():
            color = "#7C9A8A" if score >= 0.7 else "#D85A3A"
            rows += f"""
            <div class="eval-row">
                <span class="eval-name">{metric.replace('_',' ').capitalize()}</span>
                <span class="eval-score" style="color:{color}">{score:.2f}</span>
            </div>"""
        eval_html = f"""
        <div class="eval-section">
            <div class="section-label">Eval scores</div>
            {rows}
        </div>"""

    html = f"""<!DOCTYPE html>
<html>
<head>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:transparent;font-family:'Inter',sans-serif;color:#F2EDE4}}
.card{{background:#171A22;border:1px solid #252830;border-radius:12px;padding:1.4rem}}
.section-label{{font-size:0.65rem;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#3A3830;margin-bottom:1rem}}
.cost-row{{display:flex;justify-content:space-between;align-items:center;padding:0.5rem 0;border-bottom:1px solid #1E2028;font-size:0.85rem}}
.cost-row:last-of-type{{border-bottom:none}}
.cost-label{{color:#6B6860}}
.cost-value{{color:#F2EDE4;font-weight:500;font-variant-numeric:tabular-nums}}
.total-row{{display:flex;justify-content:space-between;align-items:center;margin-top:1rem;padding-top:1rem;border-top:1px solid #E8943A}}
.total-label{{font-size:0.75rem;font-weight:600;text-transform:uppercase;letter-spacing:.06em;color:#F2EDE4}}
.total-value{{font-family:'Playfair Display',serif;font-size:1.6rem;font-weight:700;color:#E8943A}}
.bar-wrap{{margin-top:1.1rem}}
.bar-meta{{display:flex;justify-content:space-between;font-size:0.7rem;color:#3A3830;margin-bottom:4px}}
.bar-bg{{height:4px;background:#1E2028;border-radius:2px;overflow:hidden}}
.bar-fill{{height:4px;border-radius:2px;background:{bar_color};width:{pct}%}}
.eval-section{{margin-top:1.2rem;padding-top:1rem;border-top:1px solid #1E2028}}
.eval-row{{display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:0.45rem}}
.eval-name{{color:#6B6860}}
.eval-score{{font-weight:600}}
</style>
</head>
<body>
<div class="card">
    <div class="section-label">Cost breakdown</div>
    {cost_rows_html}
    <div class="total-row">
        <span class="total-label">Total</span>
        <span class="total-value">₹{total:,}</span>
    </div>
    <div class="bar-wrap">
        <div class="bar-meta"><span>Used</span><span>₹{budget:,} budget</span></div>
        <div class="bar-bg"><div class="bar-fill"></div></div>
    </div>
    {eval_html}
</div>
</body>
</html>"""

    components.html(html, height=320 + len(eval_scores) * 30, scrolling=False)