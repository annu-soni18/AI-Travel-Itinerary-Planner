from dotenv import load_dotenv
load_dotenv()

import streamlit as st
from src.components.hero import render_hero
from src.components.input_form import render_input_form
from src.components.itinerary import render_itinerary
from src.components.cost_sidebar import render_cost_sidebar

st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="✈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Load global styles
with open("src/styles/global.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Session state defaults
if "itinerary" not in st.session_state:
    st.session_state.itinerary = None
if "trip_meta" not in st.session_state:
    st.session_state.trip_meta = None
if "generating" not in st.session_state:
    st.session_state.generating = False

# Hero section
render_hero()

# If no itinerary yet, show input form
if st.session_state.itinerary is None:
    render_input_form()
else:
    col_main, col_sidebar = st.columns([2, 1], gap="large")
    with col_main:
        render_itinerary(st.session_state.itinerary)
    with col_sidebar:
        render_cost_sidebar(st.session_state.trip_meta)
    st.markdown('<div class="reset-wrap">', unsafe_allow_html=True)
    if st.button("Plan another trip", key="reset_btn"):
        st.session_state.itinerary = None
        st.session_state.trip_meta = None
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)