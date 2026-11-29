import os
import json
import math
from datetime import date, timedelta
import streamlit as st
from garminconnect import Garmin
from google import genai

st.set_page_config(page_title="Dietologo e Coach Corsa", layout="centered")

# --- BLOCCO DI SICUREZZA ALL'INGRESSO ---
def verifica_accesso():
    if st.session_state.get("autenticato"):
        return True
    st.title("Accesso Riservato")
    pwd = st.text_input("Inserisci la password dell'app:", type="password")
    if st.button("Entra"):
        if pwd == st.secrets["APP_PASSWORD"]:
            st.session_state["autenticato"] = True
            st.rerun()
        else:
            st.error("Password errata.")
    return False

if not verifica_accesso():
    st.stop()

# --- LETTURA CREDENZIALI DALLA CASSAFORTE DI STREAMLIT CLOUD ---
GARMIN_EMAIL = st.secrets["GARMIN_EMAIL"]
GARMIN_PASSWORD = st.secrets["GARMIN_PASSWORD"]
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Preferenze alimentari: Non mangia carne bianca (pollo, tacchino, coniglio).
"""

st.title("Dietologo e Coach Corsa - Garmin + Gemini")

