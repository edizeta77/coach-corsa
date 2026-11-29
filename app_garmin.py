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

# --- GESTIONE STORICO MISURE CORPOREE ---
def carica_misure():
    if "storico_misure_mem" in st.session_state:
        return st.session_state["storico_misure_mem"]
    if os.path.exists(MISURE_FILE):
        try:
            with open(MISURE_FILE, "r", encoding="utf-8") as f:
                dati = json.load(f)
                st.session_state["storico_misure_mem"] = dati
                return dati
        except Exception:
            return []
    return []

def calcola_massa_grassa(addome_cm, collo_cm, altezza_cm=166):
    try:
        diff = addome_cm - collo_cm
        if diff <= 0:
            return "N/D"
        bf = (
            495 / (
                1.0324
                - 0.19077 * math.log10(diff)
                + 0.15456 * math.log10(altezza_cm)
            )
            - 450
        )
        return round(bf, 1)
    except Exception:
        return "N/D"

def salva_misura(peso, addome, vita, collo):
    storico = carica_misure()
    massa_grassa = calcola_massa_grassa(addome, collo, 166)
    nuovo_record = {
        "data": date.today().isoformat(),
        "peso_kg": round(peso, 1),
        "addome_cm": round(addome, 1),
        "vita_cm": round(vita, 1),
        "collo_cm": round(collo, 1),
        "massa_grassa_stima_perc": massa_grassa
    }
    storico = [m for m in storico if m.get("data") != nuovo_record["data"]]
    storico.append(nuovo_record)
    storico.sort(key=lambda x: x["data"], reverse=True)
    st.session_state["storico_misure_mem"] = storico
    try:
        with open(MISURE_FILE, "w", encoding="utf-8") as f:
            json.dump(storico, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return storico

# --- SEZIONE MISURE CORPOREE NELL'INTERFACCIA ---
storico_misure = carica_misure()
ultima_misura = storico_misure[0] if storico_misure else {}

with st.expander("Misure Corporee (Peso, Addome, Vita, Collo)", expanded=False):
    c_m1, c_m2 = st.columns(2)
    with c_m1:
        in_peso = st.number_input(
            "Peso (kg)",
            min_value=40.0,
            max_value=150.0,
            value=float(ultima_misura.get("peso_kg", 77.0)),
            step=0.1
        )
        in_addome = st.number_input(
            "Addome / Ombelico (cm)",
            min_value=50.0,
            max_value=160.0,
            value=float(ultima_misura.get("addome_cm", 90.0)),
            step=0.5
        )
    with c_m2:
        in_vita = st.number_input(
            "Vita stretta (cm)",
            min_value=50.0,
            max_value=160.0,
            value=float(ultima_misura.get("vita_cm", 86.0)),
            step=0.5
        )
        in_collo = st.number_input(
            "Collo (cm)",
            min_value=25.0,
            max_value=60.0,
            value=float(ultima_misura.get("collo_cm", 39.0)),
            step=0.5
        )

    if st.button("Salva misure di oggi"):
        storico_misure = salva_misura(in_peso, in_addome, in_vita, in_collo)
        st.success("Misure salvate!")

    if storico_misure:
        st.markdown("**Storico misurazioni:**")
        st.table(storico_misure[:10])
        st.download_button(
            label="Scarica backup misure (misure.json)",
            data=json.dumps(storico_misure, indent=2, ensure_ascii=False),
            file_name="misure.json",
            mime="application/json"
        )

    file_caricato = st.file_uploader(
        "Ripristina backup misure (misure.json)", type=["json"]
    )
    if file_caricato is not None:
        try:
            dati_ripristinati = json.load(file_caricato)
            st.session_state["storico_misure_mem"] = dati_ripristinati
            storico_misure = dati_ripristinati
            st.success("Backup misure ripristinato con successo!")
        except Exception:
            st.error("File non valido.")

# --- GESTIONE CONNESSIONE GARMIN ---
@st.cache_resource
def get_garmin_client():
    client = Garmin(GARMIN_EMAIL, GARMIN_PASSWORD)
    if os.path.exists(SESSION_DIR):
        try:
            client.login(SESSION_DIR)
            return client
        except Exception:
            pass
    client.login()
    try:
        client.client.dump(SESSION_DIR)
    except Exception:
        pass
    return client

def get_recent_runs(client, limit=60):
    activities = client.get_activities(0, limit)
    out = []
    for act in activities:
        if act.get('activityType', {}).get('typeKey') == 'running':
            out.append(act)
    return out

def get_daily_wellness(client, data_str):
    dati = {"data": data_str}
    try:
        summary = client.get_user_summary(data_str)
        dati["passi_totali"] = summary.get("totalSteps", 0)
        dati["obiettivo_passi"] = summary.get("dailyStepGoal", 0)
        dati["calorie_attive"] = summary.get("activeKilocalories", 0)
        dati["fc_riposo_bpm"] = summary.get("restingHeartRate", "N/D")
        dati["stress_medio"] = summary.get("averageStressLevel", "N/D")
        dati["body_battery_max"] = summary.get("bodyBatteryHighestValue", "N/D")
        dati["body_battery_min"] = summary.get("bodyBatteryLowestValue", "N/D")
    except Exception:
        dati["passi_totali"] = "N/D"

    try:
        sleep = client.get_sleep_data(data_str)
        dto = sleep.get("dailySleepDTO", {})
        sec_sonno = dto.get("sleepTimeSeconds", 0)
        if sec_sonno and sec_sonno > 0:
            dati["ore_sonno_totali"] = round(sec_sonno / 3600, 1)
            dati["sonno_profondo_min"] = round(
