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
    import fitatu_api as fitatu_pkg
    from fitatu_api import FitatuApiClient
    FITATU_LIB_DISPONIBILE = True
except Exception:
    fitatu_pkg = None
    FitatuApiClient = None
    FITATU_LIB_DISPONIBILE = False

st.set_page_config(page_title="Il mio diario atletico", page_icon="🏃", layout="centered")

st.markdown("""
<style>
.stApp, .main, [data-testid="stAppViewContainer"] {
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
.hero-banner {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 60%, #0f766e 100%);
    color: #ffffff !important;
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
    color: #ffffff !important;
}
.hero-sub {
    font-size: 13px;
    color: #e2e8f0 !important;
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
    opacity: 1 !important;
}
div.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(0,0,0,0.18);
}
div[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #16a34a 0%, #15803d 100%);
    color: #ffffff !important;
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    color: #ffffff !important;
}
.card-fitatu {
    background: #ffffff !important;
    border: 1.5px solid #6ee7b7;
    border-left: 6px solid #059669;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    color: #0f172a !important;
    opacity: 1 !important;
    box-shadow: 0 4px 12px rgba(5, 150, 105, 0.08);
}
.card-huawei {
    background: #ffffff !important;
    border: 1.5px solid #fda4af;
    border-left: 6px solid #e11d48;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    color: #0f172a !important;
    opacity: 1 !important;
    box-shadow: 0 4px 12px rgba(225, 29, 72, 0.08);
}
.card-garmin {
    background: #ffffff !important;
    border: 1.5px solid #93c5fd;
    border-left: 6px solid #2563eb;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    color: #0f172a !important;
    opacity: 1 !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.08);
}
.card-notte {
    background: #ffffff !important;
    border: 1.5px solid #c4b5fd;
    border-left: 6px solid #7c3aed;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 10px;
    margin-bottom: 10px;
    color: #0f172a !important;
    opacity: 1 !important;
    box-shadow: 0 4px 12px rgba(124, 58, 237, 0.08);
}
.badge-garmin {
    background: #dbeafe !important;
    color: #1e3a8a !important;
    border-left: 5px solid #2563eb;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 700;
    margin-bottom: 12px;
    opacity: 1 !important;
}
.badge-huawei {
    background: #ffe4e6 !important;
    color: #881337 !important;
    border-left: 5px solid #e11d48;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 700;
    margin-bottom: 12px;
    opacity: 1 !important;
}
.badge-notte {
    background: #ede9fe !important;
    color: #4c1d95 !important;
    border-left: 5px solid #7c3aed;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 700;
    margin-bottom: 12px;
    opacity: 1 !important;
}
.box-analisi-testo {
    background: #ffffff !important;
    border: 1.5px solid #cbd5e1;
    border-radius: 14px;
    padding: 16px 18px;
    margin-top: 10px;
    margin-bottom: 14px;
    color: #0f172a !important;
    opacity: 1 !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
}
.box-post-corsa {
    background: #dcfce7 !important;
    border: 1.5px solid #34d399;
    border-left: 6px solid #059669;
    border-radius: 14px;
    padding: 16px;
    margin-top: 12px;
    margin-bottom: 12px;
    color: #064e3b !important;
    opacity: 1 !important;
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
    color: #ffffff !important;
    opacity: 1 !important;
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


def _chiama_metodo_fitatu(target_obj, nomi_metodi, data_str):
    if target_obj is None:
        return None
    for nome in nomi_metodi:
        fn = getattr(target_obj, nome, None)
        if callable(fn):
            for arg in (data_str, None):
                try:
                    return fn(arg) if arg is not None else fn()
                except TypeError:
                    continue
                except Exception:
                    break
    return None


def _crea_client_fitatu_060():
    auth_obj = None
    if fitatu_pkg is not None:
        for attr_name in dir(fitatu_pkg):
            if "auth" in attr_name.lower():
                cls = getattr(fitatu_pkg, attr_name)
                if callable(cls):
                    for tentativo in (
                        lambda c=cls: c(FITATU_EMAIL, FITATU_PASSWORD),
                        lambda c=cls: c(email=FITATU_EMAIL, password=FITATU_PASSWORD),
                        lambda c=cls: c(username=FITATU_EMAIL, password=FITATU_PASSWORD),
                        lambda c=cls: c(),
                    ):
                        try:
                            auth_obj = tentativo()
                            break
                        except TypeError:
                            continue
                if auth_obj is not None:
                    break

    if auth_obj is not None:
        for nome_login in ("login", "authenticate", "sign_in"):
            fn = getattr(auth_obj, nome_login, None)
            if callable(fn):
                for tentativo in (
                    lambda f=fn: f(FITATU_EMAIL, FITATU_PASSWORD),
                    lambda f=fn: f(email=FITATU_EMAIL, password=FITATU_PASSWORD),
                    lambda f=fn: f(),
                ):
                    try:
                        tentativo()
                        break
                    except TypeError:
                        continue
        return FitatuApiClient(auth_obj)

    return FitatuApiClient(None)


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
    if not FITATU_LIB_DISPONIBILE or FitatuApiClient is None:
        risultato["errore"] = "Libreria fitatu-api non disponibile nell'ambiente"
        return risultato
    if not FITATU_EMAIL or not FITATU_PASSWORD:
        risultato["errore"] = "Credenziali Fitatu non presenti nei Secrets"
        return risultato

    oggi_str = get_now_italia().date().isoformat()

    try:
        api = _crea_client_fitatu_060()
        planner = getattr(api, "planner", api)
        measurements = getattr(api, "measurements", api)

        dati_giorno = _chiama_metodo_fitatu(
            planner,
            ("get_day", "get_daily_summary", "get_diary", "get_meal_plan", "get_summary"),
            oggi_str
        )
        if dati_giorno is None and planner is not api:
            dati_giorno = _chiama_metodo_fitatu(
                api,
                ("get_day", "get_daily_summary", "get_diary", "get_meal_plan", "get_summary"),
                oggi_str
            )

        peso_res = _chiama_metodo_fitatu(
            measurements,
            ("get_weight_history", "get_body_measurements", "get_measurement_history", "get_weight", "get_weights"),
            oggi_str
        )
        if peso_res is None and measurements is not api:
            peso_res = _chiama_metodo_fitatu(
                api,
                ("get_weight_history", "get_body_measurements", "get_measurement_history", "get_weight", "get_weights"),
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


def build_today_smart_json(client, salute_oggi, passi_7gg, ultime_3_corse, fonte_attiva="Garmin", giornata_conclusa=False, fitatu_override=None):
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
            salute_override=salute_oggi, fonte_attiva=fonte_attiva,
            giornata_conclusa=giornata_conclusa, fitatu_override=fitatu_override
        ), True

    fitatu_oggi = fitatu_override if fitatu_override is not None else st.session_state.get('fitatu_oggi', {})
    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else fitatu_oggi.get("peso_fitatu_kg", "N/D")

    pacchetto = {
        "fonte_salute_attiva": fonte_attiva,
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "dati_fitatu_oggi": fitatu_oggi,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "misure_corporee_attuali": misure[0] if misure else fitatu_oggi.get("misure_fitatu", "Nessuna misura registrata"),
        "data_odierna": oggi_str,
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "tachimetro_calorie": calcola_stato_tachimetro(salute_oggi, fitatu_oggi),
        "corsa_effettuata": "Nessuna corsa registrata oggi",
        "ha_corso_oggi": False,
        "dati_giornata_analizzata": salute_oggi,
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, ultime_3_corse),
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "storico_peso_e_misure_corporee": misure[:15]
    }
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
        "VERDE": ("#22c55e", "#166534", "#f0fdf4"),
        "GIALLO": ("#eab308", "#854d0e", "#fefce8"),
        "ROSSO": ("#ef4444", "#991b1b", "#fef2f2")
    }
    luce, bordo, sfondo = mappa.get(colore.upper(), ("#9ca3af", "#4b5563", "#f9fafb"))
    box = (
        f'<div style="background:{sfondo};border:1.5px solid {bordo};border-radius:14px;'
        f'padding:14px;display:flex;align-items:center;gap:12px;height:100%;opacity:1;'
        f'box-shadow:0 3px 10px rgba(0,0,0,0.06);">'
        f'<div style="width:24px;height:24px;min-width:24px;'
        f'border-radius:50%;background:{luce};box-shadow:0 0 12px {luce};">'
        f'</div><div><b style="color:#0f172a;font-size:14px;">{titolo}</b><br>'
        f'<span style="font-size:12.5px;color:#1e293b;">{descrizione}</span></div></div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def render_batteria_stress(colore, descrizione):
    mappa = {
        "VERDE": ("#22c55e", "#166534", "#f0fdf4", "100%", "100%"),
        "GIALLO": ("#eab308", "#854d0e", "#fefce8", "55%", "55%"),
        "ROSSO": ("#ef4444", "#991b1b", "#fef2f2", "18%", "18%")
    }
    luce, bordo, sfondo, livello, perc_txt = mappa.get(
        colore.upper(), ("#9ca3af", "#4b5563", "#f9fafb", "55%", "55%")
    )
    box = (
        f'<div style="background:{sfondo};border:1.5px solid {bordo};border-radius:14px;'
        f'padding:14px;height:100%;opacity:1;box-shadow:0 3px 10px rgba(0,0,0,0.06);">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">'
        f'<b style="color:#0f172a;font-size:14px;">Batteria Stress</b>'
        f'<span style="font-size:12px;font-weight:800;color:{bordo};">{perc_txt}</span></div>'
        f'<div style="display:flex;align-items:center;margin-bottom:8px;">'
        f'<div style="width:100%;height:20px;border:2px solid {bordo};border-radius:6px;padding:2px;background:#ffffff;">'
        f'<div style="width:{livello};height:100%;background:{luce};border-radius:3px;"></div></div>'
        f'<div style="width:4px;height:10px;background:{bordo};border-radius:0 2px 2px 0;margin-left:1px;"></div></div>'
        f'<span style="font-size:12.5px;color:#1e293b;">{descrizione}</span></div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def render_tachimetro_calorie(dati_json_str):
    cal_attive = 0
    partenza_kcal = PARTENZA_TACHIMETRO_DEFAULT
    fonte = "Garmin"
    ha_corso = False
    cal_fitatu_in = 0
    try:
        dati = json.loads(dati_json_str) if dati_json_str else {}
        fonte = dati.get("fonte_salute_attiva", "Garmin")
        tach = dati.get("tachimetro_calorie", {})
        cal_attive = int(to_float_sicuro(tach.get("calorie_attive_totali_kcal"), 0))
        partenza_kcal = int(to_float_sicuro(tach.get("partenza_sinistra_kcal"), PARTENZA_TACHIMETRO_DEFAULT))
        cal_fitatu_in = int(to_float_sicuro(tach.get("calorie_mangiate_fitatu_kcal"), 0))
        corsa = dati.get("corsa_effettuata", "")
        ha_corso = isinstance(corsa, dict)
    except Exception:
        pass

    soglia_eq = max(partenza_kcal - FABBISOGNO_CENTRO_KCAL, 1)
    if cal_attive <= soglia_eq:
        valore_display = partenza_kcal - cal_attive
        deficit_reale = cal_attive - soglia_eq
        frazione = cal_attive / float(soglia_eq)
        angolo_deg = -90.0 + (frazione * 90.0)
    else:
        deficit_reale = cal_attive - soglia_eq
        valore_display = FABBISOGNO_CENTRO_KCAL + deficit_reale
        frazione_verde = min(deficit_reale / 400.0, 1.0)
        angolo_deg = 0.0 + (frazione_verde * 90.0)

    rad = math.radians(angolo_deg)
    nx = round(160.0 + 90.0 * math.sin(rad), 1)
    ny = round(155.0 - 90.0 * math.cos(rad), 1)

    if deficit_reale >= 0:
        bordo = "#16a34a"
        colore_stato = "#15803d"
        pill_bg = "#dcfce7"
        stato_txt = f"ZONA VERDE &bull; Deficit reale: {deficit_reale} kcal"
    else:
        bordo = "#dc2626"
        colore_stato = "#b91c1c"
        pill_bg = "#fee2e2"
        stato_txt = f"ZONA ROSSA &bull; Mancano {abs(deficit_reale)} kcal al centro (1600)"

    etichetta_corsa = " + CORSA" if ha_corso else ""
    etichetta_fitatu = f" + FITATU ({cal_fitatu_in} KCAL)" if cal_fitatu_in > 0 else ""
    mid_rosso = int(round((partenza_kcal + FABBISOGNO_CENTRO_KCAL) / 2))

    svg_html = (
        f'<div style="border:2px solid {bordo};border-radius:18px;padding:16px 14px;'
        f'background:#ffffff;text-align:center;opacity:1;'
        f'box-shadow:0 8px 22px rgba(15, 23, 42, 0.09);">'
        f'<div style="font-weight:800;font-size:14px;margin-bottom:6px;color:#0f172a;letter-spacing:0.2px;">'
        f'CONTACHILOMETRI CALORIE &bull; {fonte.upper()}{etichetta_corsa}{etichetta_fitatu}'
        f'</div>'
        f'<svg viewBox="0 0 320 185" style="width:100%;max-width:350px;height:auto;display:block;margin:0 auto;">'
        f'<defs>'
        f'<linearGradient id="gradRossoSfumato" x1="0%" y1="100%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="#991b1b" />'
        f'<stop offset="50%" stop-color="#ef4444" />'
        f'<stop offset="100%" stop-color="#fca5a5" />'
        f'</linearGradient>'
        f'<linearGradient id="gradVerdeSfumato" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="#86efac" />'
        f'<stop offset="50%" stop-color="#22c55e" />'
        f'<stop offset="100%" stop-color="#15803d" />'
        f'</linearGradient>'
        f'</defs>'
        f'<path d="M 32 155 A 128 128 0 0 1 288 155" fill="none" stroke="#e2e8f0" stroke-width="32" stroke-linecap="butt" />'
        f'<path d="M 45 155 A 115 115 0 0 1 160 40" fill="none" stroke="url(#gradRossoSfumato)" stroke-width="26" stroke-linecap="butt" />'
        f'<path d="M 160 40 A 115 115 0 0 1 275 155" fill="none" stroke="url(#gradVerdeSfumato)" stroke-width="26" stroke-linecap="butt" />'
        f'<line x1="160" y1="22" x2="160" y2="55" stroke="#0f172a" stroke-width="3.5" />'
        f'<line x1="78" y1="73" x2="90" y2="85" stroke="#ffffff" stroke-width="2.5" />'
        f'<line x1="199" y1="61" x2="209" y2="37" stroke="#ffffff" stroke-width="2" />'
        f'<line x1="232" y1="83" x2="250" y2="65" stroke="#ffffff" stroke-width="2.5" />'
        f'<line x1="254" y1="116" x2="278" y2="106" stroke="#ffffff" stroke-width="2" />'
        f'<text x="16" y="160" font-size="11.5" font-weight="800" fill="#991b1b" text-anchor="middle">{partenza_kcal}</text>'
        f'<text x="58" y="60" font-size="11" font-weight="800" fill="#dc2626" text-anchor="middle">{mid_rosso}</text>'
        f'<text x="160" y="16" font-size="13" font-weight="900" fill="#0f172a" text-anchor="middle">1600</text>'
        f'<text x="215" y="29" font-size="10.5" font-weight="800" fill="#16a34a" text-anchor="middle">1700</text>'
        f'<text x="261" y="59" font-size="10.5" font-weight="800" fill="#16a34a" text-anchor="middle">1800</text>'
        f'<text x="292" y="105" font-size="10.5" font-weight="800" fill="#15803d" text-anchor="middle">1900</text>'
        f'<text x="304" y="160" font-size="11.5" font-weight="800" fill="#14532d" text-anchor="middle">2000</text>'
        f'<line x1="160" y1="155" x2="{nx}" y2="{ny}" stroke="#0f172a" stroke-width="4.5" stroke-linecap="round" />'
        f'<circle cx="160" cy="155" r="10" fill="#0f172a" />'
        f'<circle cx="160" cy="155" r="4.5" fill="#f8fafc" />'
        f'</svg>'
        f'<div style="font-size:21px;font-weight:900;color:{colore_stato};margin-top:-2px;">'
        f'{valore_display} kcal <span style="font-size:13px;font-weight:600;color:#334155;">({cal_attive} kcal attive)</span>'
        f'</div>'
        f'<div style="display:inline-block;background:{pill_bg};color:{colore_stato};'
        f'font-size:12.5px;font-weight:800;padding:5px 14px;border-radius:999px;margin-top:6px;">'
        f'{stato_txt}'
        f'</div>'
        f'</div>'
    )
    st.markdown(svg_html, unsafe_allow_html=True)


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
        "REGOLA ASSOLUTA DI CARATTERE: NON ASSECONDARE MAI L'ATLETA. Sii schietto, diretto, onesto e oggettivo: niente complimenti gratuiti, niente giri di parole o pacche sulle spalle se i numeri non lo meritano. Se ha mangiato troppo su Fitatu, se si e mosso poco o se il deficit non basta, diglielo chiaramente in faccia e indica cosa correggere.\n"
        "Usa un linguaggio semplice e concreto, evitando termini medici o tecnici.\n"
        "DATI FITATU E BILANCIO: Controlla sempre 'dati_fitatu_oggi' (calorie mangiate oggi su Fitatu, carboidrati, proteine, grassi) insieme al contachilometri.\n"
        "PESO E MISURE CORPOREE: Controlla sempre 'peso_comunicato_stamattina_kg', 'misure_corporee_attuali' e 'storico_peso_e_misure_corporee' (addome_cm, vita_cm, collo_cm, massa_grassa_stima_perc). Analizzane sempre l'andamento reale senza ignorarli mai.\n"
    )

    if is_notte:
        prompt = (
            f"{regole_comportamento}\n"
            f"Profilo atleta:\n{PROFILO_UTENTE}\n\n"
            f"Dati completi della giornata appena conclusa:\n{dati_json}\n\n"
            "ATTENZIONE: L'ATLETA HA APPENA CHIUSO LA GIORNATA ('GIORNATA CONCLUSA - VADO A LETTO').\n"
            "Fai il bilancio definitivo guardando 'dati_fitatu_oggi', 'tachimetro_calorie' (partenza a sinistra, centro 1600 kcal equilibrio, salita verde a destra), il peso di stamattina e le misure corporee, e PREVEDI CON PRECISIONE IL PESO DI DOMATTINA.\n"
            "Ricorda che circa 7000 kcal di deficit = 1 kg di grasso reale, ma sulla bilancia del mattino seguente influiscono i liquidi (se oggi ha corso o avuto stress alto avra +0.2 / +0.4 kg di ritenzione temporanea; se e stato rilassato e idratato vedra il calo subito).\n\n"
            "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
            "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
            "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
            "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
            "CONSIGLIO_POST_CORSA: NESSUNO\n\n"
            "Subito dopo, scrivi l'analisi serale seguendo rigorosamente questi 4 punti:\n"
            "1. **Resoconto Totale e Schietto della Giornata:** Riassumi calorie mangiate su Fitatu, calorie attive bruciate, posizione finale sul contachilometri, eventuale corsa, stress e stato di peso e misure corporee.\n"
            "2. **Previsione Peso di Domattina (In Kg Esatti):** Partendo dal peso di stamattina ('peso_comunicato_stamattina_kg'), indica in kg esatti quanto pesera domattina (distinguendo la variazione reale di grasso dovuta al bilancio calorico di oggi dall'oscillazione attesa sulla bilancia per liquidi/glicogeno/stress).\n"
            "3. **Recupero Notturno:** Indica senza giri di parole cosa deve fare stanotte per recuperare bene.\n"
            "4. **Piano per Domani (Corsa o Riposo):** Stabilisci se domani deve correre o recuperare, con passo (min/km) e battiti (bpm)."
        )
        return call_gemini_with_fallback(prompt)

    prompt = (
        f"{regole_comportamento}\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n\n"
        f"Dati completi:\n{dati_json}\n\n"
        "REGOLE OBBLIGATORIE DI ANALISI:\n"
        "1. CONTACHILOMETRI CALORIE E FITATU: Guarda 'tachimetro_calorie' e 'dati_fitatu_oggi'. Spiega quante calorie ha gia registrato su Fitatu oggi, quante ne ha bruciate attivamente e a che punto esatto si trova la lancetta rispetto al centro di equilibrio (1600 kcal).\n"
        "2. FOCUS SULLA GIORNATA DI OGGI IN TEMPO REALE: Analizza 'dati_giornata_analizzata' ('fonte_salute_attiva') + eventuale 'corsa_effettuata' oggi in rapporto all'ora attuale ('ora_attuale_italia'). Se lo stress e 'Non comunicato', non inventarlo.\n"
        "3. PESO MATTUTINO E MISURE CORPOREE: Analizza sempre 'peso_comunicato_stamattina_kg', 'misure_corporee_attuali' (addome, vita, collo, massa grassa stimata) e lo storico collegandoli al movimento di ieri.\n"
        "4. REGOLA PASTI PER FASCIA ORARIA:\n"
        "   - Guarda 'fascia_pasto_attuale' e cosa ha gia mangiato oggi su Fitatu ('dati_fitatu_oggi').\n"
        "   - Se e PRIMA DELLE 14:30: consiglia cosa mangiare a PRANZO OGGI (con grammi/porzioni indicative) restando dentro il bilancio giornaliero e senza mai carne bianca.\n"
        "   - Se e TRA LE 14:30 E LE 20:00: consiglia cosa mangiare a CENA STASERA in base a quanto ha gia mangiato su Fitatu oggi, senza mai carne bianca.\n"
        "   - Se 'ha_corso_oggi' e True: compila la quarta riga iniziale CONSIGLIO_POST_CORSA con un consiglio immediato su cosa mangiare subito dopo la corsa appena fatta (mai carne bianca). Se False, scrivi CONSIGLIO_POST_CORSA: NESSUNO.\n\n"
        "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
        "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
        "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
        "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
        "CONSIGLIO_POST_CORSA: [Se ha_corso_oggi e True, scrivi qui in 2 frasi cosa mangiare subito dopo la corsa appena terminata; altrimenti scrivi NESSUNO]\n\n"
        "Subito dopo, scrivi l'analisi seguendo rigorosamente questi 4 punti:\n"
        "1. **Contachilometri Calorie, Fitatu e Stato di Oggi:** Indica l'ora attuale, le calorie mangiate su Fitatu, le calorie attive bruciate, la posizione attuale sul quadrante e l'eventuale corsa di oggi.\n"
        "2. **Peso Mattutino, Misure Corporee e Bilancio di Ieri:** Valuta in modo schietto l'andamento di peso e circonferenze (addome/vita) rispetto ai giorni scorsi e al movimento di ieri.\n"
        "3. **Cosa Mangiare (Pranzo o Cena) e Obiettivo Movimento:** In base a 'fascia_pasto_attuale' e ai macro gia registrati su Fitatu proponi un menu preciso senza carne bianca + quante calorie attive bruciare ancora oggi per entrare o salire nella zona verde.\n"
        "4. **Prossima Corsa (Quando e Ritmo):** Indica quando fare la prossima corsa basandoti sul recupero fisico, con passo (min/km) e battiti (bpm)."
    )
    return call_gemini_with_fallback(prompt)


def ask_followup(dati_json, prima_analisi, domanda):
    prompt = (
        "Agisci come un esperto dietologo sportivo e coach di corsa.\n"
        "REGOLA FONDAMENTALE: Non assecondare mai l'atleta. Sii diretto, schietto e concreto, senza termini tecnici.\n"
        f"Atleta:\n{PROFILO_UTENTE}\n"
        "Tieni conto dei dati reali registrati su Fitatu, del contachilometri calorico, del divieto di carne bianca, del peso mattutino e delle misure corporee registrate.\n"
        f"Dati completi:\n{dati_json}\n"
        f"Analisi precedente:\n{prima_analisi}\n"
        f"Domanda dell'atleta: {domanda}"
    )
    return call_gemini_with_fallback(prompt)


def esegui_scarico_e_analisi_oggi():
    garmin = get_garmin_client()
    fitatu_oggi = get_fitatu_today_data()
    oggi_it = get_now_italia().date().isoformat()
    salute_oggi = get_daily_wellness(garmin, oggi_it)
    passi_7gg = get_last_7_days_steps(garmin)
    ultime_3_corse = get_recent_runs(garmin, limit=3)

    if fitatu_oggi.get("peso_fitatu_kg") and not carica_misure():
        m_fit = fitatu_oggi.get("misure_fitatu") or {}
        if m_fit.get("addome_cm") and m_fit.get("vita_cm") and m_fit.get("collo_cm"):
            salva_registrazione_corporea(
                fitatu_oggi["peso_fitatu_kg"],
                m_fit["addome_cm"], m_fit["vita_cm"], m_fit["collo_cm"],
                aggiorna_cm=True
            )

    dati_oggi_json, corsa_oggi_trovata = build_today_smart_json(
        garmin, salute_oggi, passi_7gg, ultime_3_corse,
        fonte_attiva="Garmin", giornata_conclusa=False, fitatu_override=fitatu_oggi
    )

    st.session_state['fitatu_oggi'] = fitatu_oggi
    st.session_state['fonte_attiva'] = "Garmin"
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
            with st.spinner("Accesso effettuato! Scarico dati da Fitatu e Garmin Connect..."):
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

        render_tachimetro_calorie(st.session_state.get('dati_json_correnti', ''))

        fit_corr = st.session_state.get('fitatu_oggi', {})
        if fit_corr.get("attivo"):
            cal_f = fit_corr.get("calorie_mangiate_kcal", 0)
            c_g = fit_corr.get("carboidrati_g", "N/D")
            p_g = fit_corr.get("proteine_g", "N/D")
            g_g = fit_corr.get("grassi_g", "N/D")
            st.markdown(
                f'<div class="card-fitatu">'
                f'<div style="font-weight:800;font-size:15px;color:#065f46;">🥗 FITATU COLLEGATO (Dati Alimentari di Oggi)</div>'
                f'<div style="font-size:13px;color:#0f172a;margin-top:4px;">'
                f'<b>Calorie registrate oggi:</b> {cal_f} kcal &bull; '
                f'<b>Carbo:</b> {c_g}g &bull; <b>Prot:</b> {p_g}g &bull; <b>Grassi:</b> {g_g}g'
                f'</div></div>',
                unsafe_allow_html=True
            )
        else:
            msg_fit_err = fit_corr.get("errore") or "In attesa di configurazione nei Secrets"
            st.markdown(
                f'<div class="card-fitatu">'
                f'<div style="font-weight:800;font-size:15px;color:#065f46;">🥗 FITATU (Stato Collegamento)</div>'
                f'<div style="font-size:13px;color:#1e293b;margin-top:2px;">{msg_fit_err}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

        if st.button("Aggiorna Pasti e Dati da Fitatu + Garmin", type="primary"):
            with st.spinner("Scarico pasti aggiornati da Fitatu e dati da Garmin Connect..."):
                try:
                    esegui_scarico_e_analisi_oggi()
                    st.rerun()
                except Exception as e:
                    st.error(f"Errore aggiornamento Fitatu/Garmin: {e}")

        st.markdown(
            '<div class="card-huawei">'
            '<div style="font-weight:800;font-size:15px;color:#9f1239;">🔴 1. HUAWEI WATCH FIT 4 PRO (Passi e Calorie Attive)</div>'
            '<div style="font-size:13px;color:#1e293b;margin-top:2px;">Inserisci il totale calorie attive di oggi letto su Huawei Health: le unisco a Fitatu e alle eventuali corse Garmin.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        with st.form("form_huawei_manuale"):
            s_corr = st.session_state.get('salute_oggi', {})
            h_c1, h_c2 = st.columns(2)
            with h_c1:
                hw_calorie = st.number_input(
                    "Calorie attive Huawei (kcal)",
                    min_value=0,
                    max_value=4000,
                    value=int(to_float_sicuro(s_corr.get("calorie_attive"), 300)),
                    step=10
                )
            with h_c2:
                hw_passi = st.number_input(
                    "Passi di oggi (facoltativo)",
                    min_value=0,
                    max_value=60000,
                    value=0,
                    step=250
                )

            usa_stress_hw = st.checkbox("Comunica anche lo stress medio Huawei di oggi", value=False)
            hw_stress = st.number_input(
                "Stress medio Huawei (1-99)",
                min_value=1,
                max_value=99,
                value=35,
                step=1
            )

            invia_huawei = st.form_submit_button("Aggiorna con Dati Huawei Fit 4 Pro")
            if invia_huawei:
                with st.spinner("Aggiorno contachilometri e analisi con dati Huawei + Fitatu..."):
                    try:
                        garmin = get_garmin_client()
                        fitatu_oggi = get_fitatu_today_data()
                        oggi_it = get_now_italia().date().isoformat()
                        passi_7gg = st.session_state.get('passi_7gg') or get_last_7_days_steps(garmin)
                        ultime_3_corse = st.session_state.get('ultime_3_corse') or get_recent_runs(garmin, limit=3)

                        cal_corsa_garmin = 0
                        for r in ultime_3_corse:
                            if r.get('startTimeLocal', '').startswith(oggi_it):
                                c_val = r.get('calories', 0)
                                if isinstance(c_val, (int, float)):
                                    cal_corsa_garmin = int(c_val)
                                break

                        cal_tot_attive = int(hw_calorie) + cal_corsa_garmin
                        stress_val = int(hw_stress) if usa_stress_hw else "Non comunicato"
                        passi_val = int(hw_passi) if hw_passi > 0 else "Non comunicati"

                        salute_huawei = {
                            "data": oggi_it,
                            "fonte_dati": "Huawei Watch Fit 4 Pro (Manuale)",
                            "calorie_attive": cal_tot_attive,
                            "dettaglio_calorie": f"{int(hw_calorie)} kcal Huawei + {cal_corsa_garmin} kcal corsa Garmin",
                            "passi_totali": passi_val,
                            "stress_medio_giorno": stress_val
                        }
                        dati_oggi_json, corsa_oggi_trovata = build_today_smart_json(
                            garmin, salute_huawei, passi_7gg, ultime_3_corse,
                            fonte_attiva="Huawei", giornata_conclusa=False, fitatu_override=fitatu_oggi
                        )
                        st.session_state['fitatu_oggi'] = fitatu_oggi
                        st.session_state['fonte_attiva'] = "Huawei"
                        st.session_state['giornata_conclusa'] = False
                        st.session_state['salute_oggi'] = salute_huawei
                        st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
                        st.session_state['dati_json_correnti'] = dati_oggi_json
                        st.session_state['ultima_analisi'] = analyze_complete_day(dati_oggi_json)
                        st.session_state['risposta_domanda'] = None
                        st.rerun()
                    except Exception as e:
                        st.error(f"Errore elaborazione dati Huawei: {e}")

        storico_misure = carica_misure()
        ultima_misura = storico_misure[0] if storico_misure and isinstance(storico_misure[0], dict) else {}
        peso_default = ultima_misura.get("peso_kg") or fit_corr.get("peso_fitatu_kg") or 77.0
        peso_att_label = f"{peso_default} kg"
        addome_att_label = f"{ultima_misura.get('addome_cm')} cm" if ultima_misura.get('addome_cm') else "N/D"

        with st.expander(f"⚖️ 2. Peso Mattutino e Misure Corporee (Ultimo: {peso_att_label} | Addome: {addome_att_label})", expanded=False):
            in_peso = st.number_input(
                "Peso di stamattina (kg)",
                min_value=40.0,
                max_value=150.0,
                value=to_float_sicuro(peso_default, 77.0),
                step=0.1
            )
            if st.button("Salva solo Peso di oggi (App + Garmin)", type="primary"):
                with st.spinner("Salvataggio peso e aggiornamento analisi coach..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(in_peso, aggiorna_cm=False)
                    aggiorna_analisi_con_misure()
                    st.success(f"Peso di oggi ({round(in_peso, 1)} kg) salvato!")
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

            if st.button("Salva Peso + Nuove Misure (App + Garmin)", type="primary"):
                with st.spinner("Salvataggio misure e aggiornamento analisi coach..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(
                        in_peso, in_addome, in_vita, in_collo, aggiorna_cm=True
                    )
                    aggiorna_analisi_con_misure()
                    st.success("Peso e nuove misure salvati!")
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
                    label="Scarica backup misure sul telefono (misure.json)",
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
                        aggiorna_analisi_con_misure()
                        st.success("Backup ripristinato con successo!")
                    else:
                        st.error("Il file deve contenere una lista di misurazioni.")
                except Exception:
                    st.error("File non valido.")

        st.markdown(
            '<div class="card-garmin">'
            '<div style="font-weight:800;font-size:15px;color:#1e40af;">🔵 3. GARMIN CONNECT (Quando Corri e Storico Corse)</div>'
            '<div style="font-size:13px;color:#1e293b;margin-top:2px;">Scarica l\'ultima corsa registrata con Garmin o apri l\'archivio delle tue uscite.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("Scarica Corsa / Dati Garmin Oggi", type="primary"):
                with st.spinner("Scarico dati aggiornati da Garmin Connect e Fitatu..."):
                    try:
                        esegui_scarico_e_analisi_oggi()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Errore di connessione Garmin: {e}")

        with col_btn2:
            if st.button("Archivio Storico Corse Garmin", type="secondary"):
                with st.spinner("Scarico lo storico completo delle corse da Garmin..."):
                    try:
                        garmin = get_garmin_client()
                        runs_scaricate = get_recent_runs(garmin, limit=60)
                        st.session_state['runs'] = runs_scaricate
                        st.success(f"Trovate {len(runs_scaricate)} corse recenti!")
                    except Exception as e:
                        st.error(f"Errore scarico corse: {e}")

        st.markdown(
            '<div class="card-notte">'
            '<div style="font-weight:800;font-size:15px;color:#5b21b6;">🌙 4. FINE GIORNATA (Prima di Andare a Letto)</div>'
            '<div style="font-size:13px;color:#1e293b;margin-top:2px;">Sincronizza i pasti finali da Fitatu, chiudi il bilancio calorico di oggi e calcola il peso previsto per domattina.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        if st.button("Giornata Conclusa: Vado a Letto (Prevedi Peso Domani)", type="secondary"):
            with st.spinner("Sincronizzo Fitatu, chiudo la giornata e calcolo il peso previsto per domattina..."):
                try:
                    garmin = get_garmin_client()
                    fitatu_finale = get_fitatu_today_data()
                    fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
                    s_oggi = st.session_state.get('salute_oggi')
                    if not s_oggi:
                        oggi_it = get_now_italia().date().isoformat()
                        s_oggi = get_daily_wellness(garmin, oggi_it)
                    passi_7gg = st.session_state.get('passi_7gg') or get_last_7_days_steps(garmin)
                    ultime_3_corse = st.session_state.get('ultime_3_corse') or get_recent_runs(garmin, limit=3)

                    dati_notte_json, corsa_oggi_trovata = build_today_smart_json(
                        garmin, s_oggi, passi_7gg, ultime_3_corse,
                        fonte_attiva=fonte_curr, giornata_conclusa=True, fitatu_override=fitatu_finale
                    )
                    st.session_state['fitatu_oggi'] = fitatu_finale
                    st.session_state['giornata_conclusa'] = True
                    st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
                    st.session_state['dati_json_correnti'] = dati_notte_json
                    st.session_state['ultima_analisi'] = analyze_complete_day(dati_notte_json)
                    st.session_state['risposta_domanda'] = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Errore nella chiusura serale: {e}")

        if st.session_state.get('salute_oggi'):
            st.markdown("")
            s_oggi = st.session_state['salute_oggi']
            fit_oggi = st.session_state.get('fitatu_oggi', {})
            fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
            now_it = get_now_italia()
            oggi_str_display = now_it.date().isoformat()
            ora_attuale_str = now_it.strftime("%H:%M")
            ha_corso = st.session_state.get('corsa_oggi_trovata', False)
            tach = calcola_stato_tachimetro(s_oggi, fit_oggi)
            riepilogo_txt = (
                f"{'🔴' if fonte_curr == 'Huawei' else '🔵'} [{fonte_curr}] Oggi {oggi_str_display} - Ore {ora_attuale_str} -> "
                f"Fitatu: {fit_oggi.get('calorie_mangiate_kcal', 0)} kcal | "
                f"Calorie attive: {tach['calorie_attive_totali_kcal']} kcal | "
                f"Quadrante: {tach['valore_attuale_lancetta_kcal']} kcal (Centro: 1600) | "
                f"Corsa oggi: {'Si (Garmin)' if ha_corso else 'No'}"
            )
            if fonte_curr == "Huawei":
                st.error(riepilogo_txt)
            else:
                st.info(riepilogo_txt)

        if st.session_state.get('runs'):
            st.markdown("---")
            st.markdown("### 🏃 Archivio Corse Garmin")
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
                    fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
                    salute_curr = st.session_state.get('salute_oggi') if fonte_curr == "Huawei" else None
                    dati_json = get_clean_run_data(
                        garmin, selected_run, runs,
                        salute_override=salute_curr, fonte_attiva=fonte_curr, giornata_conclusa=False
                    )
                    st.session_state['dati_json_correnti'] = dati_json
                    st.session_state['ultima_analisi'] = analyze_complete_day(dati_json)
                    st.session_state['risposta_domanda'] = None
                    st.rerun()

        if st.session_state.get('ultima_analisi'):
            st.markdown("---")
            fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
            is_notte_curr = st.session_state.get('giornata_conclusa', False)

            if is_notte_curr:
                st.markdown(
                    '<div class="badge-notte">🌙 GIORNATA CONCLUSA: Resoconto Finale e Previsione Peso Domattina</div>',
                    unsafe_allow_html=True
                )
            elif fonte_curr == "Huawei":
                st.markdown(
                    '<div class="badge-huawei">🔴 Modalita attiva: Calorie Attive da Huawei Fit 4 Pro + Fitatu (+ eventuali corse Garmin)</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    '<div class="badge-garmin">🔵 Modalita attiva: Dati da Fitatu + Garmin Connect</div>',
                    unsafe_allow_html=True
                )

            led_dim, led_all, term_stress, box_post_corsa, testo = estrai_led_e_testo(st.session_state['ultima_analisi'])
            st.markdown("### 📊 Cruscotto e Analisi del Dietologo Sportivo & Coach")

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
                    f'<div class="box-post-corsa"><b>🥗 Cosa Mangiare Subito Dopo la Corsa di Oggi:</b><br>{box_post_corsa}</div>',
                    unsafe_allow_html=True
                )

            st.markdown('<div class="box-analisi-testo">', unsafe_allow_html=True)
            st.markdown(testo)
            st.markdown('</div>', unsafe_allow_html=True)

        if st.session_state.get('salute_oggi') or st.session_state.get('runs'):
            st.markdown("---")
            st.markdown("### 💬 Chiedi al tuo Dietologo Sportivo & Coach")
            domanda = st.text_input("Fai una domanda su Fitatu, peso, misure, calorie, stress o corsa:")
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
