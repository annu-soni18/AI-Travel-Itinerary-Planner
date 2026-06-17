import streamlit as st

def render_hero():
    st.markdown("""
    <div class="hero">
        <div class="hero-headline">Plan your trip,<br><em>every detail.</em></div>
    </div>
    """, unsafe_allow_html=True)