import os
import json
import math
import traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import streamlit as st
from garminconnect import Garmin
from google import genai

try:
    from fitatu_api import FitatuApiClient
    FITATU_LIB_DISPONIBILE = True
except Exception:
    FITATU_LIB_DISPONIBILE = False

st.set_page_config(page_title="Il mio diario atletico", page_icon="🏃", layout="centered")

st.markdown("""
<style>
.stApp {
    background-color: #f8fafc;
}
.hero-banner {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0f766e 100%);
    color: #ffffff;
    border-radius: 16px;
    padding: 20px 22px;
    margin-bottom: 16px;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.18);
    border-bottom: 4px solid #10b981;
}
.hero-title {
    font-size: 26px;
    font-weight: 800;
    letter-spacing: -0.5px;
    margin: 0;
    color: #ffffff;
}
.hero-sub {
    font-size: 13px;
    color: #cbd5e1;
    margin-top: 4px;
}
div.stButton > button {
    width: 100%;
    border-radius: 12px;
    font-weight: 700;
    font-size: 15px;
    padding: 0.7rem 1rem;
    border: none;
    transition: all 0.2s ease;
    box-shadow: 0 3px 8px rgba(0,0,0,0.12);
}
div.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(0,0,0,0.18);
}
div[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #16a34a 0%, #15803d 100%);
    color: white;
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    color: white;
}
.card-fitatu {
    background: linear-gradient(180deg, #ecfdf5 0%, #ffffff 100%);
    border: 1.5px solid #6ee7b7;
    border-left: 6px solid #059669;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(5, 150, 105, 0.08);
}
.card-huawei {
    background: linear-gradient(180deg, #fff1f2 0%, #ffffff 100%);
    border: 1.5px solid #fda4af;
    border-left: 6px solid #e11d48;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(225, 29, 72, 0.08);
}
.card-garmin {
    background: linear-gradient(180deg, #eff6ff 0%, #ffffff 100%);
    border: 1.5px solid #93c5fd;
    border-left: 6px solid #2563eb;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.08);
}
.card-notte {
    background: linear-gradient(180deg, #f5f3ff 0%, #ffffff 100%);
    border: 1.5px solid #c4b5fd;
    border-left: 6px solid #7c3aed;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(124, 58, 237, 0.08);
}
.badge-garmin {
    background: linear-gradient(90deg, #dbeafe 0%, #eff6ff 100%);
    color: #1e3a8a;
    border-left: 5px solid #2563eb;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 700;
    margin-bottom: 12px;
}
.badge-huawei {
    background: linear-gradient(90deg, #ffe4e6 0%, #fff1f2 100%);
    color: #881337;
    border-left: 5px solid #e11d48;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 700;
    margin-bottom: 12px;
}
.badge-notte {
    background: linear-gradient(90deg, #ede9fe 0%, #f5f3ff 100%);
    color: #4c1d95;
    border-left: 5px solid #7c3aed;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 700;
    margin-bottom: 12px;
}
.box-post-corsa {
    background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%);
    border: 1.5px solid #34d399;
    border-left: 6px solid #059669;
    border-radius: 14px;
    padding: 16px;
    margin-top: 12px;
    margin-bottom: 12px;
    color: #064e3b;
    box-shadow: 0 4px 12px rgba(5, 150, 105, 0.1);
}
div[data-testid="stFormSubmitButton"] button {
    width: 100%;
    border-radius: 12px;
    font-weight: 700;
    font-size: 15px;
    padding: 0.7rem 1rem;
    border: none;
    background: linear-gradient(135deg, #e11d48 0%, #be123c 100%) !important;
    color: white !important;
    box-shadow: 0 4px 10px rgba(225,29,72,0.28);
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
    pwd = st.text_input("Inserisci la password dell'app:", type="password")
    if st.button("Entra", type="primary"):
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

FITATU_EMAIL = st.secrets.get("FITATU_EMAIL", "")
FITATU_PASSWORD = st.secrets.get("FITATU_PASSWORD", "")

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"
TZ_ITALIA = ZoneInfo("Europe/Rome")
PARTENZA_TACHIMETRO_DEFAULT = 1900
FABBISOGNO_CENTRO_KCAL = 1600

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Frequenza corsa: Variabile in base al recupero fisico e allo stress.
- Regola calorica del contachilometri:
  * Il punto di partenza a sinistra (zona rossa) corrisponde alle calorie mangiate oggi su Fitatu (oppure 1900 kcal se su Fitatu non ci sono ancora pasti registrati o sono inferiori a 1600 kcal).
  * Il centro del contachilometri corrisponde a 1600 kcal (il fabbisogno quotidiano di equilibrio).
  * Fino a quando le calorie mangiate meno le calorie attive restano sopra 1600 kcal, la lancetta resta nella zona rossa a sinistra.
  * Quando le calorie attive superano lo scarto rispetto a 1600 kcal, si entra nella zona verde a destra: qui i numeri salgono progressivamente da 1600 verso 1700, 1800, 1900, 2000 (ogni punto oltre 1600 corrisponde alle calorie di deficit reale).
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
    f'<div class="hero-title">🏃 Il mio diario atletico</div>'
    f'<div class="hero-sub">Bilancio calorico, Fitatu, Huawei &amp; Garmin &bull; {now_header.strftime("%d/%m/%Y")} &bull; Ore {now_header.strftime("%H:%M")}</div>'
    f'</div>',
    unsafe_allow_html=True
)


def _estrai_num_fitatu(obj, chiavi):
    if isinstance(obj, dict):
        for k in chiavi:
            if k in obj and obj[k] is not None:
                try:
                    return float(obj[k])
                except Exception:
                    pass
        for v in obj.values():
            res = _estrai_num_fitatu(v, chiavi)
            if res is not None:
                return res
    elif isinstance(obj, list):
        for item in obj:
            res = _estrai_num_fitatu(item, chiavi)
            if res is not None:
                return res
    return None


def _chiama_metodo_fitatu(client_fitatu, nomi_metodi, data_str):
    for nome in nomi_metodi:
        fn = getattr(client_fitatu, nome, None)
        if callable(fn):
            for arg in (data_str, None):
                try:
                    return fn(arg) if arg is not None else fn()
                except TypeError:
                    continue
                except Exception:
                    break
    return None


def get_fitatu_today_data():
    risultato = {
        "attivo": False,
        "errore": None,
        "calorie_mangiate_kcal": 0,
        "carboidrati_g": "N/D",
        "proteine_g": "N/D",
        "grassi_g": "N/D",
        "calorie_attivita_fitatu_kcal": 0,
        "peso_fitatu_kg": None,
        "misure_fitatu": {}
    }
    if not FITATU_LIB_DISPONIBILE:
        risultato["errore"] = "Libreria fitatu-api non ancora installata in requirements.txt"
        return risultato
    if not FITATU_EMAIL or not FITATU_PASSWORD:
        risultato["errore"] = "Credenziali Fitatu non presenti nei Secrets"
        return risultato

    oggi_str = get_now_italia().date().isoformat()

    try:
        api = FitatuApiClient()
        if hasattr(api, "login"):
            try:
                api.login(FITATU_EMAIL, FITATU_PASSWORD)
            except TypeError:
                api.login(email=FITATU_EMAIL, password=FITATU_PASSWORD)

        dati_giorno = _chiama_metodo_fitatu(
            api,
            ("get_day", "get_daily_summary", "get_diary", "get_meal_plan", "get_summary"),
            oggi_str
        )
        peso_res = _chiama_metodo_fitatu(
            api,
            ("get_weight", "get_weights", "get_body_measurements", "get_measurements"),
            oggi_str
        )

        risultato["attivo"] = True
        if dati_giorno:
            cal_in = _estrai_num_fitatu(dati_giorno, ["kcal", "energy", "calories", "totalEnergy", "consumedCalories", "dietEnergy"])
            carb = _estrai_num_fitatu(dati_giorno, ["carbohydrate", "carbohydrates", "carbs"])
            prot = _estrai_num_fitatu(dati_giorno, ["protein", "proteins"])
            fat = _estrai_num_fitatu(dati_giorno, ["fat", "fats"])
            cal_act = _estrai_num_fitatu(dati_giorno, ["burnedCalories", "activityEnergy", "trainingEnergy", "activitiesCalories"])
            if cal_in is not None:
                risultato["calorie_mangiate_kcal"] = int(round(cal_in))
            if carb is not None:
                risultato["carboidrati_g"] = round(carb, 1)
            if prot is not None:
                risultato["proteine_g"] = round(prot, 1)
            if fat is not None:
                risultato["grassi_g"] = round(fat, 1)
            if cal_act is not None:
                risultato["calorie_attivita_fitatu_kcal"] = int(round(cal_act))
        if peso_res:
            p_val = _estrai_num_fitatu(peso_res, ["weight", "value", "mass"])
            if p_val and 40 <= p_val <= 160:
                risultato["peso_fitatu_kg"] = round(p_val, 1)
            add_v = _estrai_num_fitatu(peso_res, ["abdomen", "belly", "stomach"])
            vit_v = _estrai_num_fitatu(peso_res, ["waist"])
            col_v = _estrai_num_fitatu(peso_res, ["neck"])
            if add_v or vit_v or col_v:
                risultato["misure_fitatu"] = {
                    "addome_cm": round(add_v, 1) if add_v else None,
                    "vita_cm": round(vit_v, 1) if vit_v else None,
                    "collo_cm": round(col_v, 1) if col_v else None
                }
    except Exception as e:
        risultato["errore"] = str(e)

    return risultato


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


def aggiorna_analisi_con_misure():
    if st.session_state.get('dati_json_correnti'):
        try:
            dati_dict = json.loads(st.session_state['dati_json_correnti'])
            misure = carica_misure()
            dati_dict["peso_comunicato_stamattina_kg"] = misure[0].get("peso_kg") if misure else "N/D"
            dati_dict["misure_corporee_attuali"] = misure[0] if misure else "Nessuna misura registrata"
            dati_dict["storico_peso_e_misure_corporee"] = misure[:15]
            nuovo_json = json.dumps(dati_dict, ensure_ascii=False)
            st.session_state['dati_json_correnti'] = nuovo_json
            st.session_state['ultima_analisi'] = analyze_complete_day(nuovo_json)
        except Exception:
            pass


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


def calcola_stato_tachimetro(salute_dict, fitatu_dict=None):
    cal_attive_garmin_hw = int(to_float_sicuro(salute_dict.get("calorie_attive"), 0))
    cal_fitatu_attive = int(to_float_sicuro((fitatu_dict or {}).get("calorie_attivita_fitatu_kcal"), 0))
    cal_attive = max(cal_attive_garmin_hw, cal_fitatu_attive) if cal_attive_garmin_hw == 0 else cal_attive_garmin_hw

    cal_mangiate_fitatu = int(to_float_sicuro((fitatu_dict or {}).get("calorie_mangiate_kcal"), 0))
    if cal_mangiate_fitatu >= 1650:
        partenza_kcal = cal_mangiate_fitatu
        origine_partenza = f"Fitatu reale ({cal_mangiate_fitatu} kcal registrate)"
    else:
        partenza_kcal = PARTENZA_TACHIMETRO_DEFAULT
        origine_partenza = (
            f"Stima giornaliera {PARTENZA_TACHIMETRO_DEFAULT} kcal "
            f"(Fitatu finora: {cal_mangiate_fitatu} kcal)"
        )

    soglia_equilibrio = max(partenza_kcal - FABBISOGNO_CENTRO_KCAL, 1)

    if cal_attive <= soglia_equilibrio:
        valore_lancetta = partenza_kcal - cal_attive
        deficit_reale = cal_attive - soglia_equilibrio
        zona = "ROSSA (Sopra fabbisogno 1600)"
        dettaglio = (
            f"Zona rossa a {valore_lancetta} kcal (partenza {partenza_kcal} kcal): "
            f"mancano {abs(deficit_reale)} kcal attive per raggiungere il centro (1600)."
        )
    else:
        deficit_reale = cal_attive - soglia_equilibrio
        valore_lancetta = FABBISOGNO_CENTRO_KCAL + deficit_reale
        zona = "VERDE (Deficit attivo)"
        dettaglio = (
            f"Zona verde a {valore_lancetta} kcal: deficit reale attivo di {deficit_reale} kcal oltre il centro (1600)."
        )
    return {
        "partenza_sinistra_kcal": partenza_kcal,
        "origine_partenza": origine_partenza,
        "calorie_mangiate_fitatu_kcal": cal_mangiate_fitatu,
        "centro_fabbisogno_kcal": FABBISOGNO_CENTRO_KCAL,
        "calorie_attive_totali_kcal": cal_attive,
        "valore_attuale_lancetta_kcal": valore_lancetta,
        "deficit_calorico_reale_kcal": deficit_reale,
        "zona_tachimetro": zona,
        "spiegazione": dettaglio
    }


def get_clean_run_data(client, run_summary, all_runs, salute_override=None, fonte_attiva="Garmin", giornata_conclusa=False, fitatu_override=None):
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
    fitatu_oggi = fitatu_override if fitatu_override is not None else st.session_state.get('fitatu_oggi', {})
    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else fitatu_oggi.get("peso_fitatu_kg", "N/D")
    passi_7 = st.session_state.get('passi_7gg') or get_last_7_days_steps(client)

    pacchetto = {
        "fonte_salute_attiva": fonte_attiva,
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "dati_fitatu_oggi": fitatu_oggi,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "misure_corporee_attuali": misure[0] if misure else fitatu_oggi.get("misure_fitatu", "Nessuna misura registrata"),
        "data_odierna": now_it.date().isoformat(),
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "tachimetro_calorie": calcola_stato_tachimetro(dati_giornata, fitatu_oggi),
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
    return json.dumps(pacchetto, ensure_ascii=False)


def build_today
