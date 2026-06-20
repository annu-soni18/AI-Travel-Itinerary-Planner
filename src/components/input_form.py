import streamlit as st
from src.utils.airport_resolver import resolve_airport
from src.utils.station_resolver import resolve_station
from src.graph.travel_graph import run_travel_graph
from datetime import date, timedelta

def render_input_form():
    # form-card styling via CSS container

    # ── Row 1: Source + Destination ──
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        source_city = st.text_input("From", placeholder="e.g. Patna, Bihar", key="source_city")
    with col2:
        destination = st.text_input("To", placeholder="e.g. Goa", key="destination")

    # ── Transport mode ──
    st.markdown('<div class="form-section-label">How do you want to travel?</div>', unsafe_allow_html=True)
    TRANSPORT_OPTIONS = ["✈ Flight", "🚆 Train", "🚌 Bus"]
    TRANSPORT_MODE_MAP = {
        "✈ Flight": "flight",
        "🚆 Train":  "train",
        "🚌 Bus":    "bus",
    }
    transport_mode = st.radio(
        label="transport_mode_radio",
        options=TRANSPORT_OPTIONS,
        horizontal=True,
        label_visibility="collapsed",
        key="transport_mode"
    )
    mode = TRANSPORT_MODE_MAP.get(transport_mode, "flight")

    # ── Airport / Station resolution ──
    if source_city and len(source_city) > 2:
        if mode == "flight":
            airport_info = resolve_airport(source_city)
            if airport_info:
                st.markdown(f"""
                <div class="airport-confirm">
                    ✦ Nearest airport: <strong>{airport_info['name']} ({airport_info['code']})</strong>
                    — {airport_info['distance_km']} km from {source_city}.
                    {airport_info['note']}
                </div>
                """, unsafe_allow_html=True)
        elif mode == "train":
            station_info = resolve_station(source_city)
            if station_info:
                st.markdown(f"""
                <div class="airport-confirm">
                    ✦ Nearest station: <strong>{station_info['name']} ({station_info['code']})</strong>
                    — {station_info['distance_km']} km from {source_city}.
                    {station_info['note']}
                </div>
                """, unsafe_allow_html=True)

    # ── Dates + Travellers ──
    st.markdown('<div class="form-section-label">Trip details</div>', unsafe_allow_html=True)
    col3, col4, col5 = st.columns(3, gap="medium")
    with col3:
        today = date.today()
        travel_start = st.date_input("Departure date", value=today + timedelta(days=7), key="travel_start")
    with col4:
        travel_end = st.date_input("Return date", value=today + timedelta(days=10), key="travel_end")
    with col5:
        num_travelers = st.number_input("Travellers", min_value=1, max_value=10, value=1, key="num_travelers")

    # ── Budget ──
    st.markdown('<div class="form-section-label">Total budget (₹)</div>', unsafe_allow_html=True)
    col6, _ = st.columns([1, 2])
    with col6:
        budget = st.number_input(
            label="budget_input",
            min_value=1000,
            max_value=500000,
            value=15000,
            step=500,
            label_visibility="collapsed",
            key="budget"
        )

    # ── Travel style ──
    st.markdown('<div class="form-section-label">Travel style</div>', unsafe_allow_html=True)
    travel_style = st.radio(
        label="travel_style_radio",
        options=["Budget", "Mid-range", "Comfort"],
        horizontal=True,
        label_visibility="collapsed",
        key="travel_style"
    )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Submit ──
    submit = st.button("Plan my trip →", key="submit_btn", use_container_width=True)

    # end form

    if submit:
        if not source_city or not destination:
            st.error("Please enter both origin and destination.")
            return
        if travel_end <= travel_start:
            st.error("Return date must be after departure date.")
            return

        # ── Scope check: this planner covers Indian destinations only ──
        dest_airport = resolve_airport(destination)
        dest_station = resolve_station(destination)
        if not dest_airport and not dest_station:
            st.error(
                f"'{destination}' isn't recognized as an Indian destination. "
                "Pathwise currently covers travel within India — try a city like "
                "Goa, Jaipur, Manali, Kashmir, or Kerala."
            )
            return

        with st.spinner(""):
            st.markdown('<div class="loading-wrap"><div class="loading-label">Planning your trip, finding real prices…</div></div>', unsafe_allow_html=True)
            result = run_travel_graph({
                "source_city": source_city,
                "destination": destination,
                "transport_mode": mode,
                "travel_start": str(travel_start),
                "travel_end": str(travel_end),
                "num_travelers": num_travelers,
                "budget": budget,
                "travel_style": travel_style.lower(),
            })

        if result:
            st.session_state.itinerary = result.get("itinerary")
            st.session_state.trip_meta = result.get("meta")
            st.rerun()
        else:
            st.error("Something went wrong while planning your trip. Please try again.")