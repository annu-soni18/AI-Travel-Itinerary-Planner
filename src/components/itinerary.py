import streamlit as st
import streamlit.components.v1 as components

def render_itinerary(itinerary: dict):
    if not itinerary:
        return

    days = itinerary.get("days", [])
    meta = itinerary.get("meta", {})

    # Header — this renders fine with st.markdown
    st.markdown(f"""
    <div class="itin-header">
        <div class="itin-label">Your itinerary</div>
        <div class="itin-route">{meta.get('source', '')} → {meta.get('destination', '')}</div>
        <div class="itin-meta">{meta.get('dates', '')}</div>
    </div>
    """, unsafe_allow_html=True)

    # Build ALL day cards as one single HTML string
    all_cards = ""
    for day in days:
        slots_html = ""
        for slot in day.get("slots", []):
            food = slot.get("food", "")
            food_html = ""
            if food and food.lower() != "none":
                food_html = f'<div class="slot-food">🍛 {food}</div>'

            slots_html += f"""<div class="slot-row">
                <div class="slot-time">{slot.get('time', '')}</div>
                <div class="slot-content">
                    <div class="slot-place">{slot.get('place', '')}</div>
                    <div class="slot-detail">{slot.get('detail', '')}</div>
                    {food_html}
                </div>
            </div>"""

        tip = day.get("tip", "")
        tip_html = f'<div class="local-tip">💡 {tip}</div>' if tip else ""

        all_cards += f"""<div class="day-card">
            <div class="day-label">Day {day.get('day_number', '')} · {day.get('date', '')}</div>
            <div class="day-title">{day.get('title', '')}</div>
            {slots_html}
            {tip_html}
        </div>"""

    # Read CSS to inject into the component
    try:
        with open("src/styles/global.css") as f:
            css = f.read()
    except Exception:
        css = ""

    # Render everything as a self-contained HTML component
    full_html = f"""<!DOCTYPE html>
<html>
<head>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;1,400&family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ background: transparent; font-family: 'Inter', sans-serif; color: #F2EDE4; }}
.day-card {{
    background: #171A22;
    border: 1px solid #252830;
    border-radius: 12px;
    padding: 1.6rem 1.8rem;
    margin-bottom: 1.2rem;
    position: relative;
    overflow: hidden;
}}
.day-card::before {{
    content: '';
    position: absolute;
    left: 0; top: 0; bottom: 0;
    width: 3px;
    background: #E8943A;
    opacity: 0.5;
}}
.day-label {{
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #E8943A;
    margin-bottom: 0.3rem;
}}
.day-title {{
    font-family: 'Playfair Display', serif;
    font-size: 1.15rem;
    font-weight: 700;
    color: #F2EDE4;
    margin-bottom: 1rem;
}}
.slot-row {{
    display: flex;
    gap: 1rem;
    margin-bottom: 0.9rem;
    align-items: flex-start;
}}
.slot-time {{
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #5C5850;
    min-width: 64px;
    padding-top: 2px;
}}
.slot-content {{ flex: 1; }}
.slot-place {{
    font-size: 0.92rem;
    font-weight: 500;
    color: #F2EDE4;
    margin-bottom: 0.15rem;
}}
.slot-detail {{
    font-size: 0.82rem;
    color: #6B6860;
    line-height: 1.5;
}}
.slot-food {{
    display: inline-block;
    font-size: 0.75rem;
    font-weight: 500;
    color: #E8943A;
    background: rgba(232,148,58,0.1);
    border-radius: 4px;
    padding: 0.1rem 0.5rem;
    margin-top: 0.3rem;
}}
.local-tip {{
    margin-top: 1rem;
    padding: 0.7rem 1rem;
    background: rgba(124,154,138,0.08);
    border-left: 2px solid #7C9A8A;
    border-radius: 0 6px 6px 0;
    font-size: 0.8rem;
    color: #7C9A8A;
    line-height: 1.5;
}}
</style>
</head>
<body>
{all_cards}
</body>
</html>"""

    # Calculate height based on number of days and slots
    total_slots = sum(len(d.get("slots", [])) for d in days)
    height = len(days) * 180 + total_slots * 90 + 100

    components.html(full_html, height=height, scrolling=False)