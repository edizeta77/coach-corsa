import os
import json
import math
import traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import streamlit as st
from garminconnect import Garmin
from google import genai

st.set_page_config(page_title="Dietologo e Coach Corsa", layout="centered")

st.markdown("""
<style>
div.stButton > button {
    width: 100%;
    border-radius: 10px;
    font-weight: 700;
    font-size: 16px;
    padding: 0.65rem 1rem;
    border: none;
    transition: all 0.2s ease;
    box-shadow: 0 2px 6px rgba(0,0,0,0.12);
}
div.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 10px rgba(0,0,0,0.18);
}
div[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #16a34a 0%, #15803d 100%);
    color: white;
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    color: white;
}
.box-garmin {
    background-color: #eff6ff;
    border: 2px solid #2563eb;
    border-radius: 12px;
    padding: 14px;
    margin-bottom: 12px;
}
.box-huawei {
    background-color: #fff1f2;
    border: 2px solid #e11d48;
    border-radius: 12px;
    padding: 14px;
    margin-bottom: 12px;
}
.box-notte {
    background-color: #f5f3ff;
    border: 2px solid #7c3aed;
    border-radius: 12px;
    padding: 14px;
    margin-top: 12px;
    margin-bottom: 12px;
}
.badge-garmin {
    background-color: #dbeafe;
    color: #1e40af;
    border: 2px solid #2563eb;
    border-radius: 8px;
    padding: 8px 12px;
    font-weight: 700;
    margin-bottom: 10px;
}
.badge-huawei {
    background-color: #ffe4e6;
    color: #9f1239;
    border: 2px solid #e11d48;
    border-radius: 8px;
    padding: 8px 12px;
    font-weight: 700;
    margin-bottom: 10px;
}
.badge-notte {
    background-color: #ede9fe;
    color: #5b21b6;
    border: 2px solid #7c3aed;
    border-radius: 8px;
    padding: 8px 12px;
    font-weight: 700;
    margin-bottom: 10px;
}
.box-post-corsa {
    background-color: #ecfdf5;
    border: 2px solid #16a34a;
    border-radius: 12px;
    padding: 16px;
    margin-top: 12px;
    margin-bottom: 12px;
}
div[data-testid="stFormSubmitButton"] button {
    width: 100%;
    border-radius: 10px;
    font-weight: 700;
    font-size: 16px;
    padding: 0.65rem 1rem;
    border: none;
    background: linear-gradient(135deg, #e11d48 0%, #be123c 100%) !important;
    color: white !important;
    box-shadow: 0 2px 6px rgba(225,29,72,0.25);
}
</style>
""", unsafe_allow_html=True)


def verifica_accesso():
    if st.session_state.get("autenticato"):
        return True
    st.title("Accesso Riservato")
    pwd = st.text_input("Inserisci la password dell'app:", type="password")
    if st.button("Entra", type="primary"):
        if pwd == st.secrets["APP_PASSWORD"]:
            st.session_state["autenticato"] = True
            st.rerun()
