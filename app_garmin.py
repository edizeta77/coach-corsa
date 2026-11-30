import os
import json
import math
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import streamlit as st
from garminconnect import Garmin
from google import genai

st.set_page_config(page_title="Dietologo e Coach Corsa", layout="centered")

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

GARMIN_EMAIL = st.secrets["GARMIN_EMAIL"]
GARMIN_PASSWORD = st.secrets["GARMIN_PASSWORD"]
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"
TZ_ITALIA = ZoneInfo("Europe/Rome")

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Preferenze alimentari: Non mangia carne bianca (pollo, tacchino, coniglio).
"""

st.title("Dietologo e Coach Corsa - Garmin + Gemini")

def get_now_italia():
    return datetime.now(TZ_ITALIA)

def get_fascia_oraria_info(ora_dt):
    ora = ora_dt.hour
    ora_str = ora_dt.strftime("%H:%M")
    if ora < 12:
        return ora_str, "MATTINA (giornata appena iniziata, mancano ancora molte ore a sera)"
    elif ora < 15:
        return ora_str, "PRANZO / PRIMO POMERIGGIO (giornata a meta, ancora in corso)"
    elif ora < 19:
        return ora_str, "POMERIGGIO (giornata ancora in corso, manca la serata)"
    else:
        return ora_str, "SERA / FINE GIORNATA (bilancio quasi definitivo della giornata)"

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

def invia_peso_a_garmin(peso_kg, massa_grassa_perc=None):
    try:
        client = get_garmin_client()
        now_it = get_now_italia()
        timestamp_str = now_it.strftime("%Y-%m-%dT%H:%M:%S")
        if isinstance(massa_grassa_perc, (int, float)):
            client.add_body_composition(
                timestamp=timestamp_str,
                weight=float(peso_kg),
                percent_fat=float(massa_grassa_perc)
            )
        else:
            client.add_weigh_in(
                weight=float(peso_kg),
                unitKey="kg",
                timestamp=timestamp_str
            )
        return True, "Sincronizzato anche su Garmin Connect!"
    except Exception as e:
        return False, f"Salvato nell'app, ma errore invio a Garmin: {e}"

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
        bf = 495 / (1.0324 - 0.19077 * math.log10(diff) + 0.15456 * math.log10(altezza_cm)) - 450
        return round(bf, 1)
    except Exception:
        return "N/D"

def salva_registrazione_corporea(peso, addome=None, vita=None, collo=None, aggiorna_cm=False):
    storico = carica_misure()
    oggi_it = get_now_italia().date().isoformat()
    precedente = storico[0] if storico else {}

    if aggiorna_cm and addome is not None and vita is not None and collo is not None:
        addome_val = round(addome, 1)
        vita_val = round(vita, 1)
        collo_val = round(collo, 1)
        data_cm = oggi_it
    else:
        addome_val = precedente.get("addome_cm", 90.0)
        vita_val = precedente.get("vita_cm", 86.0)
        collo_val = precedente.get("collo_cm", 39.0)
        data_cm = precedente.get("data_rilevazione_cm", precedente.get("data", oggi_it))

    massa_grassa = calcola_massa_grassa(addome_val, collo_val, 166)
    nuovo_record = {
        "data": oggi_it,
        "peso_kg": round(peso, 1),
        "addome_cm": addome_val,
        "vita_cm": vita_val,
        "collo_cm": collo_val,
        "massa_grassa_stima_perc": massa_grassa,
        "data_rilevazione_cm": data_cm
    }
    storico = [m for m in storico if m.get("data") != oggi_it]
    storico.append(nuovo_record)
    storico.sort(key=lambda x: x["data"], reverse=True)
    st.session_state["storico_misure_mem"] = storico
    try:
        with open(MISURE_FILE, "w", encoding="utf-8") as f:
            json.dump(storico, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

    bf_da_inviare = massa_grassa if aggiorna_cm else None
    ok_garmin, msg_garmin = invia_peso_a_garmin(round(peso, 1), bf_da_inviare)
    return storico, ok_garmin, msg_garmin
