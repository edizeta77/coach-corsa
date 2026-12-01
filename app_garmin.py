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
        else:
            st.error("Password errata.")
    return False


if not verifica_accesso():
    st.stop()

try:
    GARMIN_EMAIL = st.secrets["GARMIN_EMAIL"]
    GARMIN_PASSWORD = st.secrets["GARMIN_PASSWORD"]
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
except Exception as e:
    st.error(f"Manca una chiave nei Secrets di Streamlit Cloud: {e}")
    st.stop()

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"
TZ_ITALIA = ZoneInfo("Europe/Rome")
PARTENZA_TACHIMETRO_KCAL = 1900
FABBISOGNO_CENTRO_KCAL = 1600

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Frequenza corsa: Variabile in base al recupero fisico e allo stress.
- Regola calorica del contachilometri:
  * Lo zero (partenza a sinistra) corrisponde a 1900 kcal (il carico alimentare giornaliero).
  * Il centro del contachilometri corrisponde a 1600 kcal (il fabbisogno quotidiano di equilibrio).
  * Man mano che brucia calorie attive (da Huawei o Garmin), queste si sottraggono dai 1900 kcal.
  * Tra 1900 e 1600 (zona rossa) deve ancora smaltire il surplus sopra il fabbisogno.
  * Sotto 1600 (zona verde, verso 1400-1200-1000) e in deficit calorico reale e sta dimagrendo.
- Preferenze alimentari: Non mangia carne bianca (pollo, tacchino, coniglio).
"""

st.title("Dietologo e Coach Corsa")


def to_float_sicuro(valore, default):
    try:
        if valore is None or valore == "" or valore == "N/D":
            return float(default)
        return float(valore)
    except Exception:
        return float(default)


def get_now_italia():
    return datetime.now(TZ_ITALIA)


def get_fascia_oraria_info(ora_dt):
    ora = ora_dt.hour
    minuti = ora_dt.minute
    ora_str = ora_dt.strftime("%H:%M")
    minuti_totali = ora * 60 + minuti
    if minuti_totali < 14 * 60 + 30:
        return ora_str, "PRIMA DELLE 14:30 -> CONSIGLIA COSA MANGIARE A PRANZO OGGI"
    elif minuti_totali < 20 * 60:
        return ora_str, "TRA LE 14:30 E LE 20:00 -> CONSIGLIA COSA MANGIARE A CENA STASERA"
    else:
        return ora_str, "DOPO LE 20:00 -> SERATA"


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
    if "storico_misure_mem" in st.session_state and isinstance(st.session_state["storico_misure_mem"], list):
        return st.session_state["storico_misure_mem"]
    if os.path.exists(MISURE_FILE):
        try:
            with open(MISURE_FILE, "r", encoding="utf-8") as f:
                dati = json.load(f)
                if isinstance(dati, list):
                    st.session_state["storico_misure_mem"] = dati
                    return dati
        except Exception:
            return []
    return []


def calcola_massa_grassa(addome_cm, collo_cm, altezza_cm=166):
    try:
        diff = float(addome_cm) - float(collo_cm)
        if diff <= 0:
            return "N/D"
        bf = 495 / (1.0324 - 0.19077 * math.log10(diff) + 0.15456 * math.log10(altezza_cm)) - 450
        return round(bf, 1)
    except Exception:
        return "N/D"


def salva_registrazione_corporea(peso, addome=None, vita=None, collo=None, aggiorna_cm=False):
    storico = carica_misure()
    oggi_it = get_now_italia().date().isoformat()
    precedente = storico[0] if storico and isinstance(storico[0], dict) else {}

    if aggiorna_cm and addome is not None and vita is not None and collo is not None:
        addome_val = round(float(addome), 1)
        vita_val = round(float(vita), 1)
        collo_val = round(float(collo), 1)
        data_cm = oggi_it
    else:
        addome_val = to_float_sicuro(precedente.get("addome_cm"), 90.0)
        vita_val = to_float_sicuro(precedente.get("vita_cm"), 86.0)
        collo_val = to_float_sicuro(precedente.get("collo_cm"), 39.0)
        data_cm = precedente.get("data_rilevazione_cm", precedente.get("data", oggi_it))

    massa_grassa = calcola_massa_grassa(addome_val, collo_val, 166)
    nuovo_record = {
        "data": oggi_it,
        "peso_kg": round(float(peso), 1),
        "addome_cm": addome_val,
        "vita_cm": vita_val,
        "collo_cm": collo_val,
        "massa_grassa_stima_perc": massa_grassa,
        "data_rilevazione_cm": data_cm
    }
    storico = [m for m in storico if isinstance(m, dict) and m.get("data") != oggi_it]
    storico.append(nuovo_record)
    storico.sort(key=lambda x: x.get("data", ""), reverse=True)
    st.session_state["storico_misure_mem"] = storico
    try:
        with open(MISURE_FILE, "w", encoding="utf-8") as f:
            json.dump(storico, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

    bf_da_inviare = massa_grassa if aggiorna_cm else None
    ok_garmin, msg_garmin = invia_peso_a_garmin(round(float(peso), 1), bf_da_inviare)
    return storico, ok_garmin, msg_garmin


def get_recent_runs(client, limit=60):
    activities = client.get_activities(0, limit)
    out = []
    for act in activities:
        if act.get('activityType', {}).get('typeKey') == 'running':
            out.append(act)
    return out


def get_daily_wellness(client, data_str):
    dati = {"data": data_str, "fonte_dati": "Garmin Connect"}
    try:
        summary = client.get_user_summary(data_str)
        dati["passi_totali"] = summary.get("totalSteps", 0)
        dati["obiettivo_passi"] = summary.get("dailyStepGoal", 0)
        dati["calorie_attive"] = summary.get("activeKilocalories", 0)
        dati["calorie_totali_giorno"] = summary.get("totalKilocalories", 0)
        dati["fc_riposo_bpm"] = summary.get("restingHeartRate", "N/D")
        dati["stress_medio_giorno"] = summary.get("averageStressLevel", "N/D")
        dati["stress_max_giorno"] = summary.get("maxStressLevel", "N/D")
        dati["body_battery_attuale"] = summary.get("bodyBatteryMostRecentValue", "N/D")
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
            dati["sonno_profondo_min"] = round((dto.get("deepSleepSeconds", 0) or 0) / 60)
            dati["sonno_leggero_min"] = round((dto.get("lightSleepSeconds", 0) or 0) / 60)
            dati["sonno_rem_min"] = round((dto.get("remSleepSeconds", 0) or 0) / 60)
            dati["minuti_sveglio_notte"] = round((dto.get("awakeSleepSeconds", 0) or 0) / 60)
            dati["stress_medio_durante_sonno"] = dto.get("avgSleepStress", "N/D")
            scores = dto.get("sleepScores", {})
            overall = scores.get("overall", {})
            dati["punteggio_sonno"] = overall.get("value", "N/D")
        if "bodyBatteryChange" in sleep:
            dati["ricarica_body_battery_notte"] = sleep.get("bodyBatteryChange", "N/D")
    except Exception:
        pass

    try:
        hrv = client.get_hrv_data(data_str)
        if hrv and "hrvSummary" in hrv:
            hs = hrv["hrvSummary"]
            dati["hrv_media_notte"] = hs.get("lastNightAvg", "N/D")
            dati["hrv_stato"] = hs.get("status", "N/D")
    except Exception:
        pass

    try:
        tr = client.get_training_readiness(data_str)
        if tr and isinstance(tr, list) and len(tr) > 0:
            dati["prontezza_allenamento_score"] = tr[0].get("score", "N/D")
            dati["prontezza_livello"] = tr[0].get("level", "N/D")
            dati["tempo_recupero_ore_garmin"] = tr[0].get("recoveryTime", "N/D")
    except Exception:
        pass

    return dati


def get_last_7_days_steps(client):
    oggi = get_now_italia().date()
    storico = []
    for i in range(7):
        giorno = (oggi - timedelta(days=i)).isoformat()
        try:
            s = client.get_user_summary(giorno)
            storico.append({
                "data": giorno,
                "passi": s.get("totalSteps", 0),
                "calorie_attive": s.get("activeKilocalories", 0),
                "fc_riposo": s.get("restingHeartRate", "N/D"),
                "stress": s.get("averageStressLevel", "N/D")
            })
        except Exception:
            pass
    return storico


def format_passo(vel_ms):
    if vel_ms and vel_ms > 0:
        min_tot = (1000 / vel_ms) / 60
        minuti = int(min_tot)
        secondi = int((min_tot - minuti) * 60)
        return f"{minuti}:{secondi:02d} min/km"
    return "N/D"


def build_monthly_summary(all_runs):
    mesi = {}
    for r in all_runs:
        mese = r.get('startTimeLocal', '')[:7]
        if not mese:
            continue
        if mese not in mesi:
            mesi[mese] = {
                "mese": mese,
                "numero_corse": 0,
                "km_totali": 0.0,
                "minuti_totali": 0.0,
                "calorie_totali": 0,
                "somma_fc": 0,
                "conteggio_fc": 0,
                "somma_vel": 0.0,
                "conteggio_vel": 0
            }
        m = mesi[mese]
        m["numero_corse"] += 1
        m["km_totali"] += r.get('distance', 0) / 1000.0
        m["minuti_totali"] += r.get('duration', 0) / 60.0
        m["calorie_totali"] += r.get('calories', 0) or 0

        fc = r.get('averageHR')
        if fc and fc > 0:
            m["somma_fc"] += fc
            m["conteggio_fc"] += 1

        vel = r.get('averageSpeed')
        if vel and vel > 0:
            m["somma_vel"] += vel
            m["conteggio_vel"] += 1

    riepilogo_mensile = []
    for mese in sorted(mesi.keys(), reverse=True):
        m = mesi[mese]
        fc_media = round(m["somma_fc"] / m["conteggio_fc"]) if m["conteggio_fc"] > 0 else "N/D"
        vel_media = m["somma_vel"] / m["conteggio_vel"] if m["conteggio_vel"] > 0 else 0
        riepilogo_mensile.append({
            "Mese": mese,
            "Uscite": m["numero_corse"],
            "Km Totali": round(m["km_totali"], 1),
            "Minuti Totali": round(m["minuti_totali"]),
            "Passo Medio": format_passo(vel_media).replace(" min", ""),
            "FC Media (bpm)": fc_media,
            "Calorie Corse": m["calorie_totali"]
        })
    return riepilogo_mensile


def estrai_riepilogo_corsa_singola(run_summary):
    return {
        "nome": run_summary.get('activityName', 'Corsa'),
        "data": run_summary.get('startTimeLocal', '')[:10],
        "ora_inizio": run_summary.get('startTimeLocal', '')[11:16],
        "distanza_km": round(run_summary.get('distance', 0) / 1000, 2),
        "durata_minuti": round(run_summary.get('duration', 0) / 60, 1),
        "passo_medio": format_passo(run_summary.get('averageSpeed', 0)),
        "fc_media_bpm": run_summary.get('averageHR', 'N/D'),
        "fc_max_bpm": run_summary.get('maxHR', 'N/D'),
        "calorie_corsa": run_summary.get('calories', 'N/D'),
        "cadenza_media": round(run_summary.get('averageRunningCadenceInStepsPerMinute', 0)),
        "impatto_aerobico": run_summary.get('aerobicTrainingEffect', 'N/D'),
        "impatto_anaerobico": run_summary.get('anaerobicTrainingEffect', 'N/D'),
        "dislivello_m": round(run_summary.get('elevationGain', 0))
    }


def get_yesterday_context(client, recent_runs=None):
    ieri_str = (get_now_italia().date() - timedelta(days=1)).isoformat()
    corsa_ieri = "Nessuna corsa ieri"
    if recent_runs:
        for r in recent_runs:
            if r.get('startTimeLocal', '').startswith(ieri_str):
                corsa_ieri = estrai_riepilogo_corsa_singola(r)
                break
    return {
        "data_ieri": ieri_str,
        "salute_passi_stress_ieri": get_daily_wellness(client, ieri_str),
        "corsa_effettuata_ieri": corsa_ieri
    }


def calcola_stato_tachimetro(salute_dict):
    cal_attive = int(to_float_sicuro(salute_dict.get("calorie_attive"), 0))
    valore_attuale = PARTENZA_TACHIMETRO_KCAL - cal_attive
    deficit_reale = FABBISOGNO_CENTRO_KCAL - valore_attuale
    if deficit_reale >= 0:
        zona = "VERDE (Deficit attivo)"
        dettaglio = f"Sei nella zona verde a {valore_attuale} kcal: deficit reale di {deficit_reale} kcal sotto il fabbisogno di 1600 kcal."
    else:
        zona = "ROSSA (Sopra fabbisogno
