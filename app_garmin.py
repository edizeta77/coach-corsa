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
DEFICIT_FILE = "deficit_giornaliero.json"
TZ_ITALIA = ZoneInfo("Europe/Rome")
FABBISOGNO_CENTRO_KCAL = 1600
DEFICIT_DEFAULT_KCAL = 400
ALTEZZA_CM = 166.0

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Frequenza corsa: Variabile in base al recupero fisico e allo stress.
- Fonte dati attivita e salute: Garmin Connect e dati manuali/smartwatch Huawei (peso, misure, calorie e stress).
- Preferenze alimentari: Non mangia carne bianca (pollo, tacchino, coniglio).
"""


def to_float_sicuro(valore, default=None):
    try:
        if valore is None or valore == "" or valore == "N/D":
            return default
        val = float(valore)
        if math.isnan(val) or math.isinf(val):
            return default
        return val
    except Exception:
        return default


def to_int_sicuro(valore, default=0):
    val = to_float_sicuro(valore, None)
    if val is None:
        return default
    return int(round(val))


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
    f'<div class="hero-sub">Garmin &amp; Huawei • {now_header.strftime("%d/%m/%Y")} • Ore {now_header.strftime("%H:%M")}</div>'
    f'</div>',
    unsafe_allow_html=True
)


def carica_deficit():
    if "deficit_mem" in st.session_state and st.session_state["deficit_mem"] is not None:
        return to_int_sicuro(st.session_state["deficit_mem"], DEFICIT_DEFAULT_KCAL)
    if os.path.exists(DEFICIT_FILE):
        try:
            with open(DEFICIT_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
                if isinstance(raw, dict) and raw.get("deficit_kcal") is not None:
                    val = to_int_sicuro(raw.get("deficit_kcal"), DEFICIT_DEFAULT_KCAL)
                    st.session_state["deficit_mem"] = val
                    return val
        except Exception:
            pass
    st.session_state["deficit_mem"] = DEFICIT_DEFAULT_KCAL
    return DEFICIT_DEFAULT_KCAL


def salva_deficit(deficit_kcal):
    val = to_int_sicuro(deficit_kcal, DEFICIT_DEFAULT_KCAL)
    st.session_state["deficit_mem"] = val
    try:
        with open(DEFICIT_FILE, "w", encoding="utf-8") as f:
            json.dump({"deficit_kcal": val}, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return val


def normalizza_dati_huawei(dati, oggi_it):
    if not isinstance(dati, dict) or dati.get("data") != oggi_it:
        return {"data": oggi_it, "calorie_huawei": None, "stress_huawei": None}
    cal = to_int_sicuro(dati.get("calorie_huawei"), None)
    stress = to_int_sicuro(dati.get("stress_huawei"), None)
    return {
        "data": oggi_it,
        "calorie_huawei": cal,
        "stress_huawei": stress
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
        "calorie_huawei": int(calorie) if calorie is not None else None,
        "stress_huawei": int(stress) if stress is not None else None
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


def applica_deficit_a_pacchetto(dati_dict, deficit_kcal):
    dati_dict["deficit_calorico_target_kcal"] = int(deficit_kcal)
    bilancio = dati_dict.get("bilancio_garmin")
    if isinstance(bilancio, dict):
        bilancio["deficit_calorico_target_kcal"] = int(deficit_kcal)
        dati_dict["bilancio_garmin"] = bilancio
    return dati_dict


def sincronizza_json_locale_veloce():
    if st.session_state.get('dati_json_correnti'):
        try:
            dati_dict = json.loads(st.session_state['dati_json_correnti'])
            misure = carica_misure()
            dati_dict["peso_comunicato_stamattina_kg"] = misure[0].get("peso_kg") if misure else "N/D"
            dati_dict["misure_corporee_attuali"] = misure[0] if misure else "Nessuna misura registrata"
            dati_dict["storico_peso_e_misure_corporee"] = misure[:15]
            dati_dict = applica_dati_huawei_a_pacchetto(dati_dict, carica_dati_huawei())
            dati_dict = applica_deficit_a_pacchetto(dati_dict, carica_deficit())
            st.session_state['dati_json_correnti'] = json.dumps(dati_dict, ensure_ascii=False)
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
        return True, "Inviato anche a Garmin Connect."
    except Exception as e:
        return False, f"Salvato nell'app, ma errore invio Garmin: {e}"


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


def calcola_massa_grassa(addome_cm, collo_cm, altezza_cm=ALTEZZA_CM):
    """Stima antropometrica US Navy per uomo (misure in cm convertite in pollici)."""
    try:
        add_val = to_float_sicuro(addome_cm, None)
        col_val = to_float_sicuro(collo_cm, None)
        alt_val = to_float_sicuro(altezza_cm, None)
        if add_val is None or col_val is None or alt_val is None:
            return None
        if add_val <= col_val or col_val <= 15.0 or alt_val <= 100.0:
            return None
        diff_in = (add_val - col_val) / 2.54
        alt_in = alt_val / 2.54
        if diff_in <= 0 or alt_in <= 0:
            return None
        bf = 495.0 / (1.0324 - 0.19077 * math.log10(diff_in) + 0.15456 * math.log10(alt_in)) - 450.0
        if bf < 3.0 or bf > 60.0:
            return None
        return round(bf, 1)
    except Exception:
        return None


def salva_registrazione_corporea(peso, addome=None, vita=None, collo=None, registra_cm=False, invia_garmin=True):
    storico = carica_misure()
    oggi_it = get_now_italia().date().isoformat()
    precedente = storico[0] if storico and isinstance(storico[0], dict) else {}

    addome_val = to_float_sicuro(addome, None) if registra_cm else to_float_sicuro(precedente.get("addome_cm"), None)
    vita_val = to_float_sicuro(vita, None) if registra_cm else to_float_sicuro(precedente.get("vita_cm"), None)
    collo_val = to_float_sicuro(collo, None) if registra_cm else to_float_sicuro(precedente.get("collo_cm"), None)

    if registra_cm:
        data_cm = oggi_it if (addome_val is not None or vita_val is not None or collo_val is not None) else precedente.get("data_rilevazione_cm")
    else:
        data_cm = precedente.get("data_rilevazione_cm")

    massa_grassa = calcola_massa_grassa(addome_val, collo_val, ALTEZZA_CM)

    nuovo_record = {
        "data": oggi_it,
        "peso_kg": round(float(peso), 2),
        "addome_cm": round(addome_val, 1) if addome_val is not None else None,
        "vita_cm": round(vita_val, 1) if vita_val is not None else None,
        "collo_cm": round(collo_val, 1) if collo_val is not None else None,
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

    if invia_garmin:
        bf_da_inviare = massa_grassa if (registra_cm and massa_grassa is not None) else None
        ok_garmin, msg_garmin = invia_peso_a_garmin(round(float(peso), 2), bf_da_inviare)
    else:
        ok_garmin, msg_garmin = True, "Salvato per Garmin e Huawei."
    return storico, ok_garmin, msg_garmin


def get_recent_runs(client, max_activities=150):
    activities = client.get_activities(0, max_activities)
    out = []
    for act in activities:
        if isinstance(act, dict) and act.get('activityType', {}).get('typeKey') == 'running':
            out.append(act)
    return out


def get_daily_wellness(client, data_str):
    dati = {"data": data_str, "fonte_dati": "Garmin Connect"}
    try:
        summary = client.get_user_summary(data_str)
        dati["passi_totali"] = to_int_sicuro(summary.get("totalSteps"), 0)
        dati["obiettivo_passi"] = to_int_sicuro(summary.get("dailyStepGoal"), 0)
        dati["calorie_attive"] = to_int_sicuro(summary.get("activeKilocalories"), 0)
        dati["calorie_totali_giorno"] = to_int_sicuro(summary.get("totalKilocalories"), 0)
        dati["fc_riposo_bpm"] = summary.get("restingHeartRate") if summary.get("restingHeartRate") is not None else "N/D"
        dati["stress_medio_giorno"] = summary.get("averageStressLevel") if summary.get("averageStressLevel") is not None else "N/D"
        dati["stress_max_giorno"] = summary.get("maxStressLevel") if summary.get("maxStressLevel") is not None else "N/D"
        dati["body_battery_attuale"] = summary.get("bodyBatteryMostRecentValue") if summary.get("bodyBatteryMostRecentValue") is not None else "N/D"
        dati["body_battery_max"] = summary.get("bodyBatteryHighestValue") if summary.get("bodyBatteryHighestValue") is not None else "N/D"
        dati["body_battery_min"] = summary.get("bodyBatteryLowestValue") if summary.get("bodyBatteryLowestValue") is not None else "N/D"
    except Exception:
        dati["passi_totali"] = "N/D"

    try:
        sleep = client.get_sleep_data(data_str)
        dto = sleep.get("dailySleepDTO") or {}
        sec_sonno = to_float_sicuro(dto.get("sleepTimeSeconds"), 0)
        if sec_sonno and sec_sonno > 0:
            dati["ore_sonno_totali"] = round(sec_sonno / 3600.0, 1)
            dati["sonno_profondo_min"] = to_int_sicuro((to_float_sicuro(dto.get("deepSleepSeconds"), 0)) / 60.0, 0)
            dati["sonno_leggero_min"] = to_int_sicuro((to_float_sicuro(dto.get("lightSleepSeconds"), 0)) / 60.0, 0)
            dati["sonno_rem_min"] = to_int_sicuro((to_float_sicuro(dto.get("remSleepSeconds"), 0)) / 60.0, 0)
            dati["minuti_sveglio_notte"] = to_int_sicuro((to_float_sicuro(dto.get("awakeSleepSeconds"), 0)) / 60.0, 0)
            dati["stress_medio_durante_sonno"] = dto.get("avgSleepStress") if dto.get("avgSleepStress") is not None else "N/D"
            scores = dto.get("sleepScores") or {}
            overall = scores.get("overall") or {}
            dati["punteggio_sonno"] = overall.get("value") if overall.get("value") is not None else "N/D"
        if "bodyBatteryChange" in sleep:
            dati["ricarica_body_battery_notte"] = sleep.get("bodyBatteryChange") if sleep.get("bodyBatteryChange") is not None else "N/D"
    except Exception:
        pass

    try:
        hrv = client.get_hrv_data(data_str)
        if hrv and isinstance(hrv.get("hrvSummary"), dict):
            hs = hrv["hrvSummary"]
            dati["hrv_media_notte"] = hs.get("lastNightAvg") if hs.get("lastNightAvg") is not None else "N/D"
            dati["hrv_stato"] = hs.get("status") if hs.get("status") is not None else "N/D"
    except Exception:
        pass

    try:
        tr = client.get_training_readiness(data_str)
        if tr and isinstance(tr, list) and len(tr) > 0 and isinstance(tr[0], dict):
            dati["prontezza_allenamento_score"] = tr[0].get("score") if tr[0].get("score") is not None else "N/D"
            dati["prontezza_livello"] = tr[0].get("level") if tr[0].get("level") is not None else "N/D"
            dati["tempo_recupero_ore_garmin"] = tr[0].get("recoveryTime") if tr[0].get("recoveryTime") is not None else "N/D"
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
                "passi": to_int_sicuro(s.get("totalSteps"), 0),
                "calorie_attive": to_int_sicuro(s.get("activeKilocalories"), 0),
                "fc_riposo": s.get("restingHeartRate") if s.get("restingHeartRate") is not None else "N/D",
                "stress": s.get("averageStressLevel") if s.get("averageStressLevel") is not None else "N/D"
            })
        except Exception:
            pass
    return storico


def format_passo(vel_ms):
    vel = to_float_sicuro(vel_ms, 0.0)
    if vel and vel > 0:
        min_tot = (1000.0 / vel) / 60.0
        minuti = int(min_tot)
        secondi = int((min_tot - minuti) * 60)
        return f"{minuti}:{secondi:02d} min/km"
    return "N/D"


def build_monthly_summary(all_runs):
    mesi = {}
    for r in all_runs:
        mese = (r.get('startTimeLocal') or '')[:7]
        if not mese:
            continue
        if mese not in mesi:
            mesi[mese] = {
                "mese": mese,
                "numero_corse": 0,
                "km_totali": 0.0,
                "minuti_totali": 0.0,
                "calorie_totali": 0,
                "somma_fc": 0.0,
                "conteggio_fc": 0,
                "somma_vel": 0.0,
                "conteggio_vel": 0
            }
        m = mesi[mese]
        m["numero_corse"] += 1
        m["km_totali"] += to_float_sicuro(r.get('distance'), 0.0) / 1000.0
        m["minuti_totali"] += to_float_sicuro(r.get('duration'), 0.0) / 60.0
        m["calorie_totali"] += to_int_sicuro(r.get('calories'), 0)

        fc = to_float_sicuro(r.get('averageHR'), 0.0)
        if fc and fc > 0:
            m["somma_fc"] += fc
            m["conteggio_fc"] += 1

        vel = to_float_sicuro(r.get('averageSpeed'), 0.0)
        if vel and vel > 0:
            m["somma_vel"] += vel
            m["conteggio_vel"] += 1

    riepilogo_mensile = []
    for mese in sorted(mesi.keys(), reverse=True):
        m = mesi[mese]
        fc_media = round(m["somma_fc"] / m["conteggio_fc"]) if m["conteggio_fc"] > 0 else "N/D"
        vel_media = m["somma_vel"] / m["conteggio_vel"] if m["conteggio_vel"] > 0 else 0.0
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
    start_local = run_summary.get('startTimeLocal') or ''
    return {
        "nome": run_summary.get('activityName') or 'Corsa',
        "data": start_local[:10],
        "ora_inizio": start_local[11:16],
        "distanza_km": round(to_float_sicuro(run_summary.get('distance'), 0.0) / 1000.0, 2),
        "durata_minuti": round(to_float_sicuro(run_summary.get('duration'), 0.0) / 60.0, 1),
        "passo_medio": format_passo(run_summary.get('averageSpeed')),
        "fc_media_bpm": run_summary.get('averageHR') if run_summary.get('averageHR') is not None else "N/D",
        "fc_max_bpm": run_summary.get('maxHR') if run_summary.get('maxHR') is not None else "N/D",
        "calorie_corsa": run_summary.get('calories') if run_summary.get('calories') is not None else "N/D",
        "cadenza_media": to_int_sicuro(run_summary.get('averageRunningCadenceInStepsPerMinute'), 0),
        "impatto_aerobico": run_summary.get('aerobicTrainingEffect') if run_summary.get('aerobicTrainingEffect') is not None else "N/D",
        "impatto_anaerobico": run_summary.get('anaerobicTrainingEffect') if run_summary.get('anaerobicTrainingEffect') is not None else "N/D",
        "dislivello_m": to_int_sicuro(run_summary.get('elevationGain'), 0)
    }


def get_yesterday_context(client, recent_runs=None, data_riferimento_str=None):
    base_date = datetime.fromisoformat(data_riferimento_str).date() if data_riferimento_str else get_now_italia().date()
    ieri_str = (base_date - timedelta(days=1)).isoformat()
    cache_key = f"cache_ieri_{ieri_str}"
    if st.session_state.get("cache_ieri_key") == cache_key and st.session_state.get("cache_ieri_obj"):
        return st.session_state["cache_ieri_obj"]

    corsa_ieri = "Nessuna corsa in quel giorno"
    if recent_runs:
        for r in recent_runs:
            if (r.get('startTimeLocal') or '').startswith(ieri_str):
                corsa_ieri = estrai_riepilogo_corsa_singola(r)
                break
    risultato = {
        "data_ieri": ieri_str,
        "salute_passi_stress_ieri": get_daily_wellness(client, ieri_str),
        "corsa_effettuata_ieri": corsa_ieri
    }
    st.session_state["cache_ieri_key"] = cache_key
    st.session_state["cache_ieri_obj"] = risultato
    return risultato


def calcola_stato_garmin(salute_dict):
    cal_attive = to_int_sicuro((salute_dict or {}).get("calorie_attive"), 0)
    passi = to_int_sicuro((salute_dict or {}).get("passi_totali"), 0)
    return {
        "centro_fabbisogno_kcal": FABBISOGNO_CENTRO_KCAL,
        "deficit_calorico_target_kcal": carica_deficit(),
        "calorie_attive_garmin_kcal": cal_attive,
        "passi_garmin": passi,
        "fonte": "Garmin Connect"
    }


def get_clean_run_data(client, run_summary, all_runs, salute_override=None, giornata_conclusa=False):
    now_it = get_now_italia()
    oggi_str = now_it.date().isoformat()
    ora_str, fascia_str = get_fascia_oraria_info(now_it)
    act_id = run_summary.get('activityId')
    start_local = run_summary.get('startTimeLocal') or ''
    data_corsa = start_local[:10] or oggi_str
    is_oggi = (data_corsa == oggi_str)

    parziali_puliti = []
    zone_pulite = []
    if act_id:
        try:
            splits_raw = client.get_activity_splits(act_id) or {}
            for idx, lap in enumerate(splits_raw.get('lapDTOs') or [], 1):
                if isinstance(lap, dict):
                    parziali_puliti.append({
                        "km": idx,
                        "distanza_m": to_int_sicuro(lap.get('distance'), 0),
                        "passo": format_passo(lap.get('averageSpeed')),
                        "fc_media": lap.get('averageHR') if lap.get('averageHR') is not None else "N/D",
                        "cadenza": to_int_sicuro(lap.get('averageRunCadence'), 0)
                    })
        except Exception:
            pass

        try:
            zone_raw = client.get_activity_hr_in_timezones(act_id) or []
            for z in zone_raw:
                if isinstance(z, dict):
                    zone_pulite.append({
                        "zona": z.get('zoneNumber'),
                        "minuti": round(to_float_sicuro(z.get('secsInZone'), 0.0) / 60.0, 1)
                    })
        except Exception:
            pass

    dati_giornata = salute_override if salute_override else get_daily_wellness(client, data_corsa)
    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"
    passi_7 = st.session_state.get('passi_7gg') if is_oggi else []

    pacchetto = {
        "fonte_salute_attiva": "Garmin Connect + Huawei",
        "deficit_calorico_target_kcal": carica_deficit(),
        "giornata_conclusa_vado_a_letto": giornata_conclusa if is_oggi else False,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "misure_corporee_attuali": misure[0] if misure else "Nessuna misura registrata",
        "data_odierna": oggi_str,
        "data_attivita_analizzata": data_corsa,
        "ora_attuale_italia": ora_str if is_oggi else (start_local[11:16] or "N/D"),
        "fascia_pasto_attuale": fascia_str if is_oggi else "ATTIVITA STORICA (NON OGGI)",
        "bilancio_garmin": calcola_stato_garmin(dati_giornata),
        "corsa_effettuata": estrai_riepilogo_corsa_singola(run_summary),
        "ha_corso_oggi": is_oggi,
        "parziali_km": parziali_puliti,
        "zone_cardiache_minuti": zone_pulite,
        "dati_giornata_analizzata": dati_giornata,
        "contesto_giorno_precedente": get_yesterday_context(client, all_runs, data_riferimento_str=data_corsa),
        "ultimi_7_giorni_passi_e_stress": passi_7,
        "confronto_mensile_corse": build_monthly_summary(all_runs) if all_runs else [],
        "storico_peso_e_misure_corporee": misure[:15]
    }
    if is_oggi:
        applica_dati_huawei_a_pacchetto(pacchetto, carica_dati_huawei())
    return json.dumps(pacchetto, ensure_ascii=False)


def build_today_smart_json(client, salute_oggi, passi_7gg, ultime_corse, giornata_conclusa=False):
    now_it = get_now_italia()
    oggi_str = now_it.date().isoformat()
    ora_str, fascia_str = get_fascia_oraria_info(now_it)

    corsa_di_oggi = None
    if ultime_corse:
        for r in ultime_corse:
            if (r.get('startTimeLocal') or '').startswith(oggi_str):
                corsa_di_oggi = r
                break

    if corsa_di_oggi is not None:
        return get_clean_run_data(
            client, corsa_di_oggi, ultime_corse,
            salute_override=salute_oggi,
            giornata_conclusa=giornata_conclusa
        ), True

    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"

    pacchetto = {
        "fonte_salute_attiva": "Garmin Connect + Huawei",
        "deficit_calorico_target_kcal": carica_deficit(),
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
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, ultime_corse, data_riferimento_str=oggi_str),
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "storico_peso_e_misure_corporee": misure[:15]
    }
    applica_dati_huawei_a_pacchetto(pacchetto, carica_dati_huawei())
    return json.dumps(pacchetto, ensure_ascii=False), False


def call_gemini_with_fallback(prompt):
    client_ai = genai.Client(api_key=GEMINI_API_KEY)
    modelli = [
        "gemini-2.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash"
    ]
    errori = []

    for nome_modello in modelli:
        try:
            response = client_ai.models.generate_content(model=nome_modello, contents=prompt)
            if response and getattr(response, "text", None):
                return response.text
        except Exception as e:
            errori.append(f"{nome_modello}: {e}")
            continue

    try:
        for m in client_ai.models.list():
            nome_m = getattr(m, "name", "") or ""
            nome_pulito = nome_m.replace("models/", "")
            if (
                "gemini" in nome_pulito.lower()
                and "flash" in nome_pulito.lower()
                and "tts" not in nome_pulito.lower()
                and "image" not in nome_pulito.lower()
                and "embedding" not in nome_pulito.lower()
                and nome_pulito not in modelli
            ):
                try:
                    response = client_ai.models.generate_content(model=nome_pulito, contents=prompt)
                    if response and getattr(response, "text", None):
                        return response.text
                except Exception as e:
                    errori.append(f"{nome_pulito}: {e}")
    except Exception as e:
        errori.append(f"list_models: {e}")

    dettaglio_err = " | ".join(errori[-2:]) if errori else "Nessuna risposta"
    return f"Analisi non disponibile al momento. ({dettaglio_err})"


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
        colore.upper(), ("#475569
