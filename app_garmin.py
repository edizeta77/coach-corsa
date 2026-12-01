import os
import json
import math
import traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import streamlit as st
from garminconnect import Garmin
from google import genai

st.set_page_config(page_title="Il mio diario atletico", page_icon="🏃", layout="centered")

st.markdown("""
<style>
.stApp, .main, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background-color: #f8fafc !important;
    color: #0f172a !important;
    opacity: 1 !important;
}
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] strong,
[data-testid="stMarkdownContainer"] b,
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3,
[data-testid="stMarkdownContainer"] h4 {
    color: #0f172a !important;
    opacity: 1 !important;
}
[data-testid="stAlert"],
[data-testid="stAlert"] > div,
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
.stAlert,
.stAlert > div,
.stAlert p {
    background-color: #f1f5f9 !important;
    color: #0f172a !important;
    border-color: #cbd5e1 !important;
    opacity: 1 !important;
}
.hero-banner {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
    color: #ffffff !important;
    border-radius: 12px;
    padding: 18px 20px;
    margin-bottom: 16px;
    border: 1px solid #334155;
    border-left: 5px solid #14b8a6;
}
.hero-title {
    font-size: 22px;
    font-weight: 700;
    margin: 0;
    color: #ffffff !important;
}
.hero-sub {
    font-size: 13px;
    color: #cbd5e1 !important;
    margin-top: 4px;
}

/* Pulsanti principali (teatro/smeraldo professionale, testo bianco, senza rettangoli interni) */
div.stButton > button,
div[data-testid="stFormSubmitButton"] > button {
    width: 100%;
    border-radius: 10px;
    font-weight: 600;
    font-size: 14px;
    padding: 0.65rem 1.1rem;
    background-color: #0f766e !important;
    color: #ffffff !important;
    border: 1px solid #0d5e58 !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
    transition: background-color 0.15s ease, transform 0.1s ease;
    opacity: 1 !important;
}
div.stButton > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    background-color: #115e59 !important;
    border-color: #0f4c48 !important;
}
div.stButton > button *,
div[data-testid="stFormSubmitButton"] > button * {
    border: none !important;
    background: transparent !important;
    color: inherit !important;
    box-shadow: none !important;
    outline: none !important;
}

/* Pulsanti secondari (ardesia chiaro, testo scuro, senza rettangoli interni) */
div[data-testid="stButton"] button[kind="secondary"],
div.stButton > button[kind="secondary"] {
    background-color: #e2e8f0 !important;
    color: #0f172a !important;
    border: 1px solid #cbd5e1 !important;
}
div[data-testid="stButton"] button[kind="secondary"]:hover,
div.stButton > button[kind="secondary"]:hover {
    background-color: #cbd5e1 !important;
    border-color: #94a3b8 !important;
}
div[data-testid="stButton"] button[kind="secondary"] *,
div.stButton > button[kind="secondary"] * {
    border: none !important;
    background: transparent !important;
    color: #0f172a !important;
    box-shadow: none !important;
    outline: none !important;
}

.card-box {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0;
    border-left: 4px solid #0f766e;
    border-radius: 12px;
    padding: 14px 16px;
    margin-top: 12px;
    margin-bottom: 10px;
    color: #0f172a !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    opacity: 1 !important;
}
.card-box-slate {
    border-left-color: #475569;
}
.badge-info {
    background-color: #f1f5f9 !important;
    color: #0f172a !important;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #0f766e;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 500;
    font-size: 13.5px;
    margin-top: 8px;
    margin-bottom: 12px;
    opacity: 1 !important;
}
.box-analisi-testo {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px 18px;
    margin-top: 10px;
    margin-bottom: 14px;
    color: #0f172a !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    opacity: 1 !important;
}
.box-post-corsa {
    background-color: #f0fdfa !important;
    border: 1px solid #99f6e4;
    border-left: 4px solid #0f766e;
    border-radius: 12px;
    padding: 14px 16px;
    margin-top: 12px;
    margin-bottom: 12px;
    color: #0f172a !important;
    opacity: 1 !important;
}
</style>
""", unsafe_allow_html=True)


def verifica_accesso():
    if st.session_state.get("autenticato"):
        return True
    st.markdown(
        '<div class="hero-banner"><div class="hero-title">Il mio diario atletico</div>'
        '<div class="hero-sub">Accesso riservato</div></div>',
        unsafe_allow_html=True
    )
    with st.form("form_login", clear_on_submit=False):
        pwd = st.text_input("Inserisci la password dell'app:", type="password")
        invia_login = st.form_submit_button("Entra", type="primary")
    if invia_login:
        app_pwd = st.secrets.get("APP_PASSWORD", "")
        if app_pwd and pwd == app_pwd:
            st.session_state["autenticato"] = True
            st.rerun()
        else:
            st.error("Password errata o non configurata nei Secrets.")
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
HUAWEI_FILE = "huawei_manuale.json"
TZ_ITALIA = ZoneInfo("Europe/Rome")
FABBISOGNO_CENTRO_KCAL = 1600

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Frequenza corsa: Variabile in base al recupero fisico e allo stress.
- Fonte dati attivita e salute: Garmin Connect e inserimento manuale Huawei (calorie e stress).
- Preferenze alimentari: Non mangia carne bianca (pollo, tacchino, coniglio).
"""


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


now_header = get_now_italia()
st.markdown(
    f'<div class="hero-banner">'
    f'<div class="hero-title">Il mio diario atletico</div>'
    f'<div class="hero-sub">Garmin Connect &amp; Huawei Manuale • {now_header.strftime("%d/%m/%Y")} • Ore {now_header.strftime("%H:%M")}</div>'
    f'</div>',
    unsafe_allow_html=True
)


def normalizza_dati_huawei(dati, oggi_it):
    if not isinstance(dati, dict) or dati.get("data") != oggi_it:
        return {"data": oggi_it, "calorie_huawei": None, "stress_huawei": None}
    calorie_hw = dati.get("calorie_huawei")
    if calorie_hw is None and dati.get("passi_huawei") is not None:
        calorie_hw = dati.get("passi_huawei")
    return {
        "data": oggi_it,
        "calorie_huawei": calorie_hw,
        "stress_huawei": dati.get("stress_huawei")
    }


def carica_dati_huawei():
    oggi_it = get_now_italia().date().isoformat()
    if "huawei_dati_mem" in st.session_state and isinstance(st.session_state["huawei_dati_mem"], dict):
        dati = normalizza_dati_huawei(st.session_state["huawei_dati_mem"], oggi_it)
        if dati["calorie_huawei"] is not None or dati["stress_huawei"] is not None:
            return dati
    if os.path.exists(HUAWEI_FILE):
        try:
            with open(HUAWEI_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
                dati = normalizza_dati_huawei(raw, oggi_it)
                st.session_state["huawei_dati_mem"] = dati
                return dati
        except Exception:
            pass
    return {"data": oggi_it, "calorie_huawei": None, "stress_huawei": None}


def salva_dati_huawei(calorie, stress):
    oggi_it = get_now_italia().date().isoformat()
    dati = {
        "data": oggi_it,
        "calorie_huawei": int(calorie),
        "stress_huawei": int(stress)
    }
    st.session_state["huawei_dati_mem"] = dati
    try:
        with open(HUAWEI_FILE, "w", encoding="utf-8") as f:
            json.dump(dati, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return dati


def applica_dati_huawei_a_pacchetto(dati_dict, huawei_dati):
    if not isinstance(huawei_dati, dict):
        return dati_dict
    calorie_hw = huawei_dati.get("calorie_huawei")
    stress_hw = huawei_dati.get("stress_huawei")
    if calorie_hw is not None or stress_hw is not None:
        dati_dict["dati_huawei_manuali"] = huawei_dati
        salute = dati_dict.get("dati_giornata_analizzata")
        if not isinstance(salute, dict):
            salute = {}
        if calorie_hw is not None:
            salute["calorie_huawei_manuali_kcal"] = int(calorie_hw)
        if stress_hw is not None:
            salute["stress_huawei_manuale"] = int(stress_hw)
        dati_dict["dati_giornata_analizzata"] = salute
    return dati_dict


def aggiorna_analisi_con_dati_locali():
    if st.session_state.get('dati_json_correnti'):
        try:
            dati_dict = json.loads(st.session_state['dati_json_correnti'])
            misure = carica_misure()
            dati_dict["peso_comunicato_stamattina_kg"] = misure[0].get("peso_kg") if misure else "N/D"
            dati_dict["misure_corporee_attuali"] = misure[0] if misure else "Nessuna misura registrata"
            dati_dict["storico_peso_e_misure_corporee"] = misure[:15]
            dati_dict = applica_dati_huawei_a_pacchetto(dati_dict, carica_dati_huawei())
            nuovo_json = json.dumps(dati_dict, ensure_ascii=False)
            st.session_state['dati_json_correnti'] = nuovo_json
            st.session_state['ultima_analisi'] = analyze_complete_day(nuovo_json)
        except Exception:
            pass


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
        client.garth.dump(SESSION_DIR)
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
        return True, "Peso segnato su Garmin Connect."
    except Exception as e:
        return False, f"Salvato nell'app, ma errore invio a Garmin Connect: {e}"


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
    if st.session_state.get("cache_ieri_data") == ieri_str and st.session_state.get("cache_ieri_obj"):
        return st.session_state["cache_ieri_obj"]

    corsa_ieri = "Nessuna corsa ieri"
    if recent_runs:
        for r in recent_runs:
            if r.get('startTimeLocal', '').startswith(ieri_str):
                corsa_ieri = estrai_riepilogo_corsa_singola(r)
                break
    risultato = {
        "data_ieri": ieri_str,
        "salute_passi_stress_ieri": get_daily_wellness(client, ieri_str),
        "corsa_effettuata_ieri": corsa_ieri
    }
    st.session_state["cache_ieri_data"] = ieri_str
    st.session_state["cache_ieri_obj"] = risultato
    return risultato


def calcola_stato_garmin(salute_dict):
    cal_attive = int(to_float_sicuro((salute_dict or {}).get("calorie_attive"), 0))
    passi = int(to_float_sicuro((salute_dict or {}).get("passi_totali"), 0))
    return {
        "centro_fabbisogno_kcal": FABBISOGNO_CENTRO_KCAL,
        "calorie_attive_garmin_kcal": cal_attive,
        "passi_garmin": passi,
        "fonte": "Garmin Connect"
    }


def get_clean_run_data(client, run_summary, all_runs, salute_override=None, giornata_conclusa=False):
    now_it = get_now_italia()
    ora_str, fascia_str = get_fascia_oraria_info(now_it)
    act_id = run_summary.get('activityId')
    data_corsa = run_summary.get('startTimeLocal', '')[:10]
    is_oggi = (data_corsa == now_it.date().isoformat())

    parziali_puliti = []
    zone_pulite = []
    if act_id:
        try:
            splits_raw = client.get_activity_splits(act_id)
            for idx, lap in enumerate(splits_raw.get('lapDTOs', []), 1):
                parziali_puliti.append({
                    "km": idx,
                    "distanza_m": round(lap.get('distance', 0)),
                    "passo": format_passo(lap.get('averageSpeed', 0)),
                    "fc_media": lap.get('averageHR', 'N/D'),
                    "cadenza": round(lap.get('averageRunCadence', 0))
                })
        except Exception:
            pass

        try:
            zone_raw = client.get_activity_hr_in_timezones(act_id)
            for z in zone_raw:
                zone_pulite.append({
                    "zona": z.get('zoneNumber'),
                    "minuti": round(z.get('secsInZone', 0) / 60, 1)
                })
        except Exception:
            pass

    dati_giornata = salute_override if salute_override else get_daily_wellness(client, data_corsa)
    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"
    passi_7 = st.session_state.get('passi_7gg') or get_last_7_days_steps(client)

    pacchetto = {
        "fonte_salute_attiva": "Garmin Connect",
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "misure_corporee_attuali": misure[0] if misure else "Nessuna misura registrata",
        "data_odierna": now_it.date().isoformat(),
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "bilancio_garmin": calcola_stato_garmin(dati_giornata),
        "corsa_effettuata": estrai_riepilogo_corsa_singola(run_summary),
        "ha_corso_oggi": is_oggi,
        "parziali_km": parziali_puliti,
        "zone_cardiache_minuti": zone_pulite,
        "dati_giornata_analizzata": dati_giornata,
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, all_runs),
        "ultimi_7_giorni_passi_e_stress": passi_7,
        "confronto_mensile_corse": build_monthly_summary(all_runs) if all_runs else [],
        "storico_peso_e_misure_corporee": misure[:15]
    }
    applica_dati_huawei_a_pacchetto(pacchetto, carica_dati_huawei())
    return json.dumps(pacchetto, ensure_ascii=False)


def build_today_smart_json(client, salute_oggi, passi_7gg, ultime_3_corse, giornata_conclusa=False):
    now_it = get_now_italia()
    oggi_str = now_it.date().isoformat()
    ora_str, fascia_str = get_fascia_oraria_info(now_it)

    corsa_di_oggi = None
    if ultime_3_corse:
        for r in ultime_3_corse:
            if r.get('startTimeLocal', '').startswith(oggi_str):
                corsa_di_oggi = r
                break

    if corsa_di_oggi is not None:
        return get_clean_run_data(
            client, corsa_di_oggi, ultime_3_corse,
            salute_override=salute_oggi,
            giornata_conclusa=giornata_conclusa
        ), True

    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"

    pacchetto = {
        "fonte_salute_attiva": "Garmin Connect",
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "misure_corporee_attuali": misure[0] if misure else "Nessuna misura registrata",
        "data_odierna": oggi_str,
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "bilancio_garmin": calcola_stato_garmin(salute_oggi),
        "corsa_effettuata": "Nessuna corsa registrata oggi",
        "ha_corso_oggi": False,
        "dati_giornata_analizzata": salute_oggi,
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, ultime_3_corse),
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "storico_peso_e_misure_corporee": misure[:15]
    }
    applica_dati_huawei_a_pacchetto(pacchetto, carica_dati_huawei())
    return json.dumps(pacchetto, ensure_ascii=False), False


def call_gemini_with_fallback(prompt):
    client_ai = genai.Client(api_key=GEMINI_API_KEY)
    modelli = [
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-2.0-flash",
        "gemini-3-flash-preview"
    ]
    errori = []
    for nome_modello in modelli:
        try:
            response = client_ai.models.generate_content(model=nome_modello, contents=prompt)
            if response and response.text:
                return response.text
        except Exception as e:
            errori.append(f"{nome_modello}: {e}")
            continue

    try:
        for m in client_ai.models.list():
            nome_m = getattr(m, "name", "") or ""
            metodi = getattr(m, "supported_actions", None) or getattr(m, "supported_generation_methods", None) or []
            if (
                "gemini" in nome_m.lower()
                and "flash" in nome_m.lower()
                and "tts" not in nome_m.lower()
                and "image" not in nome_m.lower()
            ):
                if not metodi or "generateContent" in metodi:
                    try:
                        response = client_ai.models.generate_content(model=nome_m, contents=prompt)
                        if response and response.text:
                            return response.text
                    except Exception as e:
                        errori.append(f"{nome_m}: {e}")
    except Exception as e:
        errori.append(f"list_models: {e}")

    dettaglio_err = " | ".join(errori[-2:]) if errori else "Nessuna risposta"
    return f"Server Google occupati. Riprova tra poco. ({dettaglio_err})"


def render_led(titolo, colore, descrizione):
    mappa = {
        "VERDE": ("#0f766e", "#99f6e4", "#ffffff"),
        "GIALLO": ("#b45309", "#fde68a", "#ffffff"),
        "ROSSO": ("#b91c1c", "#fecaca", "#ffffff")
    }
    luce, bordo, sfondo = mappa.get(colore.upper(), ("#475569", "#cbd5e1", "#ffffff"))
    box = (
        f'<div style="background-color:{sfondo};border:1px solid {bordo};border-radius:12px;'
        f'padding:14px;display:flex;align-items:center;gap:12px;height:100%;opacity:1;">'
        f'<div style="width:16px;height:16px;min-width:16px;'
        f'border-radius:50%;background-color:{luce};">'
        f'</div><div><b style="color:#0f172a;font-size:14px;">{titolo}</b><br>'
        f'<span style="font-size:12.5px;color:#334155;">{descrizione}</span></div></div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def render_batteria_stress(colore, descrizione):
    mappa = {
        "VERDE": ("#0f766e", "#99f6e4", "#ffffff", "100%", "100%"),
        "GIALLO": ("#b45309", "#fde68a", "#ffffff", "55%", "55%"),
        "ROSSO": ("#b91c1c", "#fecaca", "#ffffff", "20%", "20%")
    }
    luce, bordo, sfondo, livello, perc_txt = mappa.get(
        colore.upper(), ("#475569", "#cbd5e1", "#ffffff", "55%", "55%")
    )
    box = (
        f'<div style="background-color:{sfondo};border:1px solid {bordo};border-radius:12px;'
        f'padding:14px;height:100%;opacity:1;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">'
        f'<b style="color:#0f172a;font-size:14px;">Batteria Stress</b>'
        f'<span style="font-size:12px;font-weight:700;color:{luce};">{perc_txt}</span></div>'
        f'<div style="display:flex;align-items:center;margin-bottom:8px;">'
        f'<div style="width:100%;height:18px;border:1.5px solid #475569;border-radius:5px;padding:2px;background-color:#f8fafc;">'
        f'<div style="width:{livello};height:100%;background-color:{luce};border-radius:2px;"></div></div>'
        f'<div style="width:4px;height:8px;background-color:#475569;border-radius:0 2px 2px 0;margin-left:1px;"></div></div>'
        f'<span style="font-size:12.5px;color:#334155;">{descrizione}</span></div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def estrai_led_e_testo(risposta_grezza):
    led_dim = "GIALLO"
    led_all = "GIALLO"
    term_stress = "GIALLO"
    box_post_corsa = ""
    righe_pulite = []
    for riga in risposta_grezza.splitlines():
        riga_up = riga.strip().upper()
        if riga_up.startswith("LED_DIMAGRIMENTO:"):
            val = riga_up.split(":", 1)[1].strip()
            led_dim = "VERDE" if "VERDE" in val else ("ROSSO" if "ROSSO" in val else "GIALLO")
        elif riga_up.startswith("LED_ALLENAMENTO:"):
            val = riga_up.split(":", 1)[1].strip()
            led_all = "VERDE" if "VERDE" in val else ("ROSSO" if "ROSSO" in val else "GIALLO")
        elif riga_up.startswith("TERMOMETRO_STRESS:"):
            val = riga_up.split(":", 1)[1].strip()
            term_stress = "VERDE" if "VERDE" in val else ("ROSSO" if "ROSSO" in val else "GIALLO")
        elif riga_up.startswith("CONSIGLIO_POST_CORSA:"):
            box_post_corsa = riga.split(":", 1)[1].strip()
        else:
            righe_pulite.append(riga)
    return led_dim, led_all, term_stress, box_post_corsa, "\n".join(righe_pulite).strip()


def analyze_complete_day(dati_json):
    try:
        dati_dict = json.loads(dati_json)
        is_notte = bool(dati_dict.get("giornata_conclusa_vado_a_letto", False))
    except Exception:
        is_notte = False

    regole_comportamento = (
        "Agisci esplicitamente come un esperto dietologo sportivo e coach di corsa.\n"
        "REGOLA ASSOLUTA DI CARATTERE: NON ASSECONDARE MAI L'ATLETA. Sii schietto, diretto, onesto e oggettivo: niente complimenti gratuiti, niente giri di parole o pacche sulle spalle se i numeri non lo meritano.\n"
        "Usa un linguaggio semplice e concreto, evitando termini medici o tecnici.\n"
        "FONTE DATI: Usa i dati di Garmin Connect, i dati inseriti manualmente da Huawei (calorie e stress, se presenti) e le misure corporee registrate.\n"
        "PESO E MISURE CORPOREE: Controlla sempre 'peso_comunicato_stamattina_kg', 'misure_corporee_attuali' e 'storico_peso_e_misure_corporee'.\n"
    )

    if is_notte:
        prompt = (
            f"{regole_comportamento}\n"
            f"Profilo atleta:\n{PROFILO_UTENTE}\n\n"
            f"Dati completi della giornata appena conclusa:\n{dati_json}\n\n"
            "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
            "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
            "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
            "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
            "CONSIGLIO_POST_CORSA: NESSUNO\n\n"
            "Scrivi l'analisi serale seguendo questi 4 punti:\n"
            "1. **Resoconto Totale e Schietto della Giornata:**\n"
            "2. **Previsione Peso di Domattina (In Kg Esatti):**\n"
            "3. **Recupero Notturno:**\n"
            "4. **Piano per Domani (Corsa o Riposo):**"
        )
        return call_gemini_with_fallback(prompt)

    prompt = (
        f"{regole_comportamento}\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n\n"
        f"Dati completi:\n{dati_json}\n\n"
        "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
        "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
        "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
        "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
        "CONSIGLIO_POST_CORSA: [Se ha_corso_oggi e True, scrivi qui in 2 frasi cosa mangiare subito dopo la corsa appena terminata; altrimenti scrivi NESSUNO]\n\n"
        "Scrivi l'analisi seguendo questi 4 punti:\n"
        "1. **Attivita Garmin / Huawei, Calorie e Stato di Oggi:**\n"
        "2. **Peso Mattutino, Misure Corporee e Bilancio di Ieri:**\n"
        "3. **Cosa Mangiare (Pranzo o Cena) e Obiettivo Movimento:**\n"
        "4. **Prossima Corsa (Quando e Ritmo):**"
    )
    return call_gemini_with_fallback(prompt)


def ask_followup(dati_json, prima_analisi, domanda):
    prompt = (
        "Agisci come un esperto dietologo sportivo e coach di corsa.\n"
        "REGOLA FONDAMENTALE: Non assecondare mai l'atleta. Sii diretto, schietto e concreto, senza termini tecnici.\n"
        f"Atleta:\n{PROFILO_UTENTE}\n"
        f"Dati completi:\n{dati_json}\n"
        f"Analisi precedente:\n{prima_analisi}\n"
        f"Domanda dell'atleta: {domanda}"
    )
    return call_gemini_with_fallback(prompt)


def esegui_scarico_e_analisi_oggi():
    garmin = get_garmin_client()
    oggi_it = get_now_italia().date().isoformat()
    salute_oggi = get_daily_wellness(garmin, oggi_it)
    passi_7gg = get_last_7_days_steps(garmin)
    ultime_3_corse = get_recent_runs(garmin, limit=3)

    dati_oggi_json, corsa_oggi_trovata = build_today_smart_json(
        garmin, salute_oggi, passi_7gg, ultime_3_corse,
        giornata_conclusa=False
    )

    st.session_state['giornata_conclusa'] = False
    st.session_state['salute_oggi'] = salute_oggi
    st.session_state['passi_7gg'] = passi_7gg
    st.session_state['ultime_3_corse'] = ultime_3_corse
    st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
    st.session_state['dati_json_correnti'] = dati_oggi_json
    st.session_state['ultima_analisi'] = analyze_complete_day(dati_oggi_json)
    st.session_state['risposta_domanda'] = None
    st.session_state['auto_caricato_oggi'] = True


def avvia_app():
    try:
        if not st.session_state.get('auto_caricato_oggi'):
            st.session_state['auto_caricato_oggi'] = True
            with st.spinner("Accesso effettuato! Scarico dati da Garmin Connect..."):
                try:
                    esegui_scarico_e_analisi_oggi()
                except Exception as e:
                    st.error(f"Errore nello scarico automatico iniziale: {e}")

        if (
            st.session_state.get('dati_json_correnti')
            and str(st.session_state.get('ultima_analisi', '')).startswith("Server Google")
            and not st.session_state.get('auto_retry_ai')
        ):
            st.session_state['auto_retry_ai'] = True
            with st.spinner("Rigenero l'analisi..."):
                st.session_state['ultima_analisi'] = analyze_complete_day(st.session_state['dati_json_correnti'])

        storico_misure = carica_misure()
        ultima_misura = storico_misure[0] if storico_misure and isinstance(storico_misure[0], dict) else {}
        peso_default = ultima_misura.get("peso_kg") or 77.0
        peso_att_label = f"{peso_default} kg"
        addome_att_label = f"{ultima_misura.get('addome_cm')} cm" if ultima_misura.get('addome_cm') else "N/D"

        huawei_oggi = carica_dati_huawei()
        calorie_hw_default = int(huawei_oggi.get("calorie_huawei") or 0)
        stress_hw_default = int(huawei_oggi.get("stress_huawei") or 30)

        # 1. PESO SU GARMIN CONNECT
        st.markdown(
            '<div class="card-box">'
            '<div style="font-weight:700;font-size:15px;color:#0f172a;">1. Peso su Garmin Connect</div>'
            '<div style="font-size:13px;color:#334155;margin-top:2px;">Inserisci il peso di oggi e invialo direttamente a Garmin Connect.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        col_p1, col_p2 = st.columns([1, 1])
        with col_p1:
            peso_rapido = st.number_input(
                "Peso (kg)",
                min_value=40.0,
                max_value=150.0,
                value=to_float_sicuro(peso_default, 77.0),
                step=0.1,
                key="input_peso_garmin_diretto"
            )
        with col_p2:
            st.markdown("<div style='height:26px;'></div>", unsafe_allow_html=True)
            if st.button("Segna su Garmin Connect", type="primary", key="btn_segna_peso_garmin"):
                with st.spinner("Invio del peso a Garmin Connect..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(peso_rapido, aggiorna_cm=False)
                    aggiorna_analisi_con_dati_locali()
                    if ok_g:
                        st.success(f"Peso {round(peso_rapido, 1)} kg salvato. {msg_g}")
                    else:
                        st.warning(msg_g)

        with st.expander(f"Misure corporee e storico (Ultimo: {peso_att_label} • Addome: {addome_att_label})", expanded=False):
            in_peso = st.number_input(
                "Peso (kg)",
                min_value=40.0,
                max_value=150.0,
                value=to_float_sicuro(peso_default, 77.0),
                step=0.1
            )
            if st.button("Salva solo Peso (App + Garmin Connect)", type="primary"):
                with st.spinner("Salvataggio peso e aggiornamento analisi coach..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(in_peso, aggiorna_cm=False)
                    aggiorna_analisi_con_dati_locali()
                    st.success(f"Peso di oggi ({round(in_peso, 1)} kg) salvato.")
                    if ok_g:
                        st.info(msg_g)
                    else:
                        st.warning(msg_g)

            st.markdown("---")
            st.caption("Compila i centimetri solo nei giorni in cui prendi le misure:")
            c_m1, c_m2, c_m3 = st.columns(3)
            with c_m1:
                in_addome = st.number_input(
                    "Addome (cm)", min_value=50.0, max_value=160.0,
                    value=to_float_sicuro(ultima_misura.get("addome_cm"), 90.0), step=0.5
                )
            with c_m2:
                in_vita = st.number_input(
                    "Vita (cm)", min_value=50.0, max_value=160.0,
                    value=to_float_sicuro(ultima_misura.get("vita_cm"), 86.0), step=0.5
                )
            with c_m3:
                in_collo = st.number_input(
                    "Collo (cm)", min_value=25.0, max_value=60.0,
                    value=to_float_sicuro(ultima_misura.get("collo_cm"), 39.0), step=0.5
                )

            if st.button("Salva Peso + Nuove Misure (App + Garmin Connect)", type="primary"):
                with st.spinner("Salvataggio misure e aggiornamento analisi coach..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(
                        in_peso, in_addome, in_vita, in_collo, aggiorna_cm=True
                    )
                    aggiorna_analisi_con_dati_locali()
                    st.success("Peso e nuove misure salvati.")
                    if ok_g:
                        st.info(msg_g)
                    else:
                        st.warning(msg_g)

            if storico_misure:
                if len(storico_misure) >= 2:
                    st.markdown("**Andamento Peso (kg) e Addome (cm):**")
                    dati_grafico = {}
                    for m in sorted(storico_misure, key=lambda x: x.get("data", "")):
                        d_g = m.get("data", "")
                        if d_g:
                            dati_grafico[d_g] = {
                                "Peso (kg)": m.get("peso_kg"),
                                "Addome (cm)": m.get("addome_cm")
                            }
                    if dati_grafico:
                        st.line_chart(dati_grafico)

                st.markdown("**Storico peso e misure (ultimi 10):**")
                st.dataframe(storico_misure[:10], use_container_width=True)
                st.download_button(
                    label="Scarica backup misure (misure.json)",
                    data=json.dumps(storico_misure, indent=2, ensure_ascii=False),
                    file_name="misure.json",
                    mime="application/json"
                )

            file_caricato = st.file_uploader("Ripristina backup (misure.json)", type=["json"])
            if file_caricato is not None:
                try:
                    dati_ripristinati = json.load(file_caricato)
                    if isinstance(dati_ripristinati, list):
                        st.session_state["storico_misure_mem"] = dati_ripristinati
                        storico_misure = dati_ripristinati
                        aggiorna_analisi_con_dati_locali()
                        st.success("Backup ripristinato.")
                    else:
                        st.error("Il file deve contenere una lista di misurazioni.")
                except Exception:
                    st.error("File non valido.")

        # 2. SCHERMATA HUAWEI (CALORIE SMARTWATCH E STRESS)
        st.markdown(
            '<div class="card-box">'
            '<div style="font-weight:700;font-size:15px;color:#0f172a;">2. Huawei — Calorie Smartwatch e Stress</div>'
            '<div style="font-size:13px;color:#334155;margin-top:2px;">Inserisci manualmente le calorie conteggiate dallo smartwatch e il livello di stress.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        with st.form("form_huawei_manuale", clear_on_submit=False):
            c_hw1, c_hw2 = st.columns(2)
            with c_hw1:
                in_calorie_huawei = st.number_input(
                    "Calorie Huawei (kcal)",
                    min_value=0,
                    max_value=15000,
                    value=calorie_hw_default,
                    step=10,
                    key="input_calorie_huawei_manuale"
                )
            with c_hw2:
                in_stress_huawei = st.number_input(
                    "Stress Huawei (1-100)",
                    min_value=1,
                    max_value=100,
                    value=stress_hw_default,
                    step=1,
                    key="input_stress_huawei_manuale"
                )
            salva_hw = st.form_submit_button("Salva Calorie e Stress Huawei", type="primary")
        if salva_hw:
            with st.spinner("Salvataggio dati Huawei e aggiornamento analisi..."):
                salva_dati_huawei(in_calorie_huawei, in_stress_huawei)
                aggiorna_analisi_con_dati_locali()
                st.success(f"Salvati dati Huawei: {int(in_calorie_huawei)} kcal • Stress {int(in_stress_huawei)}.")

        # 3. SCHERMATA GARMIN CONNECT
        st.markdown(
            '<div class="card-box">'
            '<div style="font-weight:700;font-size:15px;color:#0f172a;">3. Garmin Connect — Dati di Oggi e Storico Corse</div>'
            '<div style="font-size:13px;color:#334155;margin-top:2px;">Aggiorna i dati giornalieri da Garmin oppure apri l\'archivio delle uscite.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("Scarica Corsa / Dati Oggi", type="primary"):
                with st.spinner("Scarico dati aggiornati da Garmin Connect..."):
                    try:
                        esegui_scarico_e_analisi_oggi()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Errore di connessione: {e}")

        with col_btn2:
            if st.button("Archivio Storico Corse Garmin", type="secondary"):
                with st.spinner("Scarico lo storico completo delle corse da Garmin..."):
                    try:
                        garmin = get_garmin_client()
                        runs_scaricate = get_recent_runs(garmin, limit=60)
                        st.session_state['runs'] = runs_scaricate
                        st.success(f"Trovate {len(runs_scaricate)} corse recenti.")
                    except Exception as e:
                        st.error(f"Errore scarico corse: {e}")

        if st.session_state.get('salute_oggi'):
            s_oggi = st.session_state['salute_oggi']
            now_it = get_now_italia()
            oggi_str_display = now_it.date().isoformat()
            ora_attuale_str = now_it.strftime("%H:%M")
            ha_corso = st.session_state.get('corsa_oggi_trovata', False)
            cal_att = int(to_float_sicuro(s_oggi.get("calorie_attive"), 0))
            passi_att = int(to_float_sicuro(s_oggi.get("passi_totali"), 0))
            hw_curr = carica_dati_huawei()
            hw_txt = ""
            if hw_curr.get("calorie_huawei") is not None or hw_curr.get("stress_huawei") is not None:
                hw_txt = (
                    f" • Huawei: {hw_curr.get('calorie_huawei', 'N/D')} kcal / "
                    f"stress {hw_curr.get('stress_huawei', 'N/D')}"
                )
            riepilogo_txt = (
                f"Oggi {oggi_str_display} — Ore {ora_attuale_str} • "
                f"Passi Garmin: {passi_att} • "
                f"Calorie attive Garmin: {cal_att} kcal{hw_txt} • "
                f"Corsa oggi: {'Si (Garmin)' if ha_corso else 'No'}"
            )
            st.markdown(f'<div class="badge-info">{riepilogo_txt}</div>', unsafe_allow_html=True)

        if st.session_state.get('runs'):
            st.markdown("---")
            st.markdown("### Archivio Corse Garmin")
            runs = st.session_state['runs']

            with st.expander("Vedi tabella confronto mensile"):
                st.dataframe(build_monthly_summary(runs), use_container_width=True)

            run_options = {}
            for r in runs:
                d_str = r['startTimeLocal'][:10]
                km = round(r['distance'] / 1000, 2)
                run_options[f"{d_str} - {r['activityName']} ({km} km)"] = r

            selected_label = st.selectbox("Seleziona una corsa da analizzare:", list(run_options.keys()))
            selected_run = run_options[selected_label]

            passo_display = format_passo(selected_run.get('averageSpeed', 0)).replace(" min", "")
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Distanza", f"{round(selected_run['distance']/1000, 2)} km")
            col2.metric("Passo Medio", passo_display)
            col3.metric("FC Media", f"{selected_run.get('averageHR', 'N/D')} bpm")
            col4.metric("Calorie", f"{selected_run.get('calories', 'N/D')} kcal")

            if st.button("Analizza questa corsa selezionata", type="secondary"):
                with st.spinner("Analisi della corsa e della giornata in corso..."):
                    garmin = get_garmin_client()
                    dati_json = get_clean_run_data(
                        garmin, selected_run, runs,
                        giornata_conclusa=False
                    )
                    st.session_state['dati_json_correnti'] = dati_json
                    st.session_state['ultima_analisi'] = analyze_complete_day(dati_json)
                    st.session_state['risposta_domanda'] = None
                    st.rerun()

        # 4. CHIUSURA DELLA GIORNATA
        st.markdown(
            '<div class="card-box card-box-slate">'
            '<div style="font-weight:700;font-size:15px;color:#0f172a;">4. Chiusura della Giornata</div>'
            '<div style="font-size:13px;color:#334155;margin-top:2px;">Chiudi la giornata con i dati raccolti e calcola il peso previsto per domattina.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        if st.button("Giornata Conclusa: Vado a Letto (Prevedi Peso Domani)", type="secondary"):
            with st.spinner("Chiudo la giornata e calcolo il peso previsto per domattina..."):
                try:
                    garmin = get_garmin_client()
                    s_oggi = st.session_state.get('salute_oggi')
                    if not s_oggi:
                        oggi_it = get_now_italia().date().isoformat()
                        s_oggi = get_daily_wellness(garmin, oggi_it)
                    passi_7gg = st.session_state.get('passi_7gg') or get_last_7_days_steps(garmin)
                    ultime_3_corse = st.session_state.get('ultime_3_corse') or get_recent_runs(garmin, limit=3)

                    dati_notte_json, corsa_oggi_trovata = build_today_smart_json(
                        garmin, s_oggi, passi_7gg, ultime_3_corse,
                        giornata_conclusa=True
                    )
                    st.session_state['giornata_conclusa'] = True
                    st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
                    st.session_state['dati_json_correnti'] = dati_notte_json
                    st.session_state['ultima_analisi'] = analyze_complete_day(dati_notte_json)
                    st.session_state['risposta_domanda'] = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Errore nella chiusura serale: {e}")

        # 5. INDICATORI (DIMAGRIMENTO, ALLENAMENTO, BATTERIA STRESS) E ANALISI
        if st.session_state.get('ultima_analisi'):
            st.markdown("---")
            is_notte_curr = st.session_state.get('giornata_conclusa', False)

            if is_notte_curr:
                st.markdown(
                    '<div class="badge-info">Giornata conclusa: Resoconto Finale e Previsione Peso Domattina</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    '<div class="badge-info">5. Indicatori e Analisi del Dietologo Sportivo &amp; Coach</div>',
                    unsafe_allow_html=True
                )

            led_dim, led_all, term_stress, box_post_corsa, testo = estrai_led_e_testo(st.session_state['ultima_analisi'])

            testi_dim = {
                "VERDE": "Assetto buono per dimagrire",
                "GIALLO": "Giornata in corso / nella media",
                "ROSSO": "Stress alto o eccesso calorico"
            }
            testi_all = {
                "VERDE": "Recupero / stimolo ottimo",
                "GIALLO": "Recupero in corso / medio",
                "ROSSO": "Recupero allungato / fatica"
            }
            testi_stress = {
                "VERDE": "Carica piena: nessuno stress",
                "GIALLO": "A meta / non comunicato",
                "ROSSO": "In riserva: stress alto"
            }

            c1, c2, c3 = st.columns(3)
            with c1:
                render_led("Dimagrimento", led_dim, testi_dim[led_dim])
            with c2:
                render_led("Allenamento", led_all, testi_all[led_all])
            with c3:
                render_batteria_stress(term_stress, testi_stress[term_stress])

            if box_post_corsa and box_post_corsa.upper() != "NESSUNO":
                st.markdown(
                    f'<div class="box-post-corsa"><b>Cosa Mangiare Subito Dopo la Corsa di Oggi:</b><br>{box_post_corsa}</div>',
                    unsafe_allow_html=True
                )

            st.markdown('<div class="box-analisi-testo">', unsafe_allow_html=True)
            st.markdown(testo)
            st.markdown('</div>', unsafe_allow_html=True)

        if st.session_state.get('salute_oggi') or st.session_state.get('runs'):
            st.markdown("---")
            st.markdown("### Chiedi al tuo Dietologo Sportivo & Coach")
            domanda = st.text_input("Fai una domanda su Garmin, Huawei, peso, misure, calorie, stress o corsa:")
            if st.button("Invia domanda al Coach", type="primary"):
                if domanda.strip():
                    with st.spinner("Risposta in corso..."):
                        dati_json = st.session_state.get('dati_json_correnti', '')
                        analisi_prec = st.session_state.get('ultima_analisi', 'Nessuna')
                        risp = ask_followup(dati_json, analisi_prec, domanda)
                        st.session_state['risposta_domanda'] = risp
                else:
                    st.warning("Scrivi prima una domanda.")

            if st.session_state.get('risposta_domanda'):
                st.markdown("#### Risposta")
                st.markdown('<div class="box-analisi-testo">', unsafe_allow_html=True)
                st.markdown(st.session_state['risposta_domanda'])
                st.markdown('</div>', unsafe_allow_html=True)

    except Exception as e:
        st.error(f"Errore imprevisto nell'app: {e}")
        st.code(traceback.format_exc())


avvia_app()
