import os
import json
import math
import traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import streamlit as st
from garminconnect import Garmin
from google import genai
from google.genai import types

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
.card-huawei {
    background: linear-gradient(180deg, #fff1f2 0%, #ffffff 100%);
    border: 1.5px solid #fda4af;
    border-left: 6px solid #e11d48;
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(225, 29, 72, 0.08);
}
.card-garmin {
    background: linear-gradient(180deg, #eff6ff 0%, #ffffff 100%);
    border: 1.5px solid #93c5fd;
    border-left: 6px solid #2563eb;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 8px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.08);
}
.card-notte {
    background: linear-gradient(180deg, #f5f3ff 0%, #ffffff 100%);
    border: 1.5px solid #c4b5fd;
    border-left: 6px solid #7c3aed;
    border-radius: 14px;
    padding: 14px 16px;
    margin-top: 12px;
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
  * Lo zero (partenza a sinistra, zona rossa) corrisponde a 1900 kcal (il carico alimentare giornaliero).
  * Il centro del contachilometri corrisponde a 1600 kcal (il fabbisogno quotidiano di equilibrio, raggiunto dopo 300 kcal attive).
  * Tra 1900 e 1600 (zona rossa, scendendo verso 1750 e 1600) sta ancora smaltendo il surplus sopra il fabbisogno.
  * Superate le 300 kcal attive si entra nella zona verde a destra: qui i numeri sul quadrante salgono progressivamente da 1600 verso 1700, 1800, 1900, 2000 (ogni punto oltre 1600 corrisponde alle calorie di deficit reale).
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
    f'<div class="hero-sub">Bilancio calorico, recupero e allenamento &bull; {now_header.strftime("%d/%m/%Y")} &bull; Ore {now_header.strftime("%H:%M")}</div>'
    f'</div>',
    unsafe_allow_html=True
)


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


def calcola_stato_tachimetro(salute_dict):
    cal_attive = int(to_float_sicuro(salute_dict.get("calorie_attive"), 0))
    if cal_attive <= 300:
        valore_lancetta = PARTENZA_TACHIMETRO_KCAL - cal_attive
        deficit_reale = cal_attive - 300
        zona = "ROSSA (Sopra fabbisogno 1600)"
        dettaglio = f"Zona rossa a {valore_lancetta} kcal: mancano {abs(deficit_reale)} kcal attive per raggiungere il centro (1600)."
    else:
        deficit_reale = cal_attive - 300
        valore_lancetta = FABBISOGNO_CENTRO_KCAL + deficit_reale
        zona = "VERDE (Deficit attivo)"
        dettaglio = f"Zona verde a {valore_lancetta} kcal: deficit reale attivo di {deficit_reale} kcal oltre il centro (1600)."
    return {
        "partenza_sinistra_kcal": PARTENZA_TACHIMETRO_KCAL,
        "centro_fabbisogno_kcal": FABBISOGNO_CENTRO_KCAL,
        "calorie_attive_totali_kcal": cal_attive,
        "valore_attuale_lancetta_kcal": valore_lancetta,
        "deficit_calorico_reale_kcal": deficit_reale,
        "zona_tachimetro": zona,
        "spiegazione": dettaglio
    }


def get_clean_run_data(client, run_summary, all_runs, salute_override=None, fonte_attiva="Garmin", giornata_conclusa=False):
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
        "fonte_salute_attiva": fonte_attiva,
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "data_odierna": now_it.date().isoformat(),
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "tachimetro_calorie": calcola_stato_tachimetro(dati_giornata),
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


def build_today_smart_json(client, salute_oggi, passi_7gg, ultime_3_corse, fonte_attiva="Garmin", giornata_conclusa=False):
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
            salute_override=salute_oggi, fonte_attiva=fonte_attiva, giornata_conclusa=giornata_conclusa
        ), True

    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"

    pacchetto = {
        "fonte_salute_attiva": fonte_attiva,
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "data_odierna": oggi_str,
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "tachimetro_calorie": calcola_stato_tachimetro(salute_oggi),
        "corsa_effettuata": "Nessuna corsa registrata oggi",
        "ha_corso_oggi": False,
        "dati_giornata_analizzata": salute_oggi,
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, ultime_3_corse),
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "storico_peso_e_misure_corporee": misure[:15]
    }
    return json.dumps(pacchetto, ensure_ascii=False), False


def call_gemini_with_fallback(prompt):
    client_ai = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=30)
    )
    modelli = ["gemini-3-flash-preview", "gemini-2.5-flash", "gemini-2.5-flash-lite"]
    ultimo_errore = ""
    for nome_modello in modelli:
        try:
            response = client_ai.models.generate_content(model=nome_modello, contents=prompt)
            if response and response.text:
                return response.text
        except Exception as e:
            ultimo_errore = str(e)
            continue
    return f"Server Google occupati. Riprova tra poco. ({ultimo_errore})"


def render_led(titolo, colore, descrizione):
    mappa = {
        "VERDE": ("#22c55e", "#166534", "#f0fdf4"),
        "GIALLO": ("#eab308", "#854d0e", "#fefce8"),
        "ROSSO": ("#ef4444", "#991b1b", "#fef2f2")
    }
    luce, bordo, sfondo = mappa.get(colore.upper(), ("#9ca3af", "#4b5563", "#f9fafb"))
    box = (
        f'<div style="background:{sfondo};border:1.5px solid {bordo};border-radius:14px;'
        f'padding:14px;display:flex;align-items:center;gap:12px;height:100%;'
        f'box-shadow:0 3px 10px rgba(0,0,0,0.06);">'
        f'<div style="width:24px;height:24px;min-width:24px;'
        f'border-radius:50%;background:{luce};box-shadow:0 0 12px {luce};">'
        f'</div><div><b style="color:#0f172a;font-size:14px;">{titolo}</b><br>'
        f'<span style="font-size:12.5px;color:#334155;">{descrizione}</span></div></div>'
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
        f'padding:14px;height:100%;box-shadow:0 3px 10px rgba(0,0,0,0.06);">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">'
        f'<b style="color:#0f172a;font-size:14px;">Batteria Stress</b>'
        f'<span style="font-size:12px;font-weight:800;color:{luce};">{perc_txt}</span></div>'
        f'<div style="display:flex;align-items:center;margin-bottom:8px;">'
        f'<div style="width:100%;height:20px;border:2px solid {bordo};border-radius:6px;padding:2px;background:#ffffff;">'
        f'<div style="width:{livello};height:100%;background:{luce};border-radius:3px;"></div></div>'
        f'<div style="width:4px;height:10px;background:{bordo};border-radius:0 2px 2px 0;margin-left:1px;"></div></div>'
        f'<span style="font-size:12.5px;color:#334155;">{descrizione}</span></div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def render_tachimetro_calorie(dati_json_str):
    cal_attive = 0
    fonte = "Garmin"
    ha_corso = False
    try:
        dati = json.loads(dati_json_str) if dati_json_str else {}
        fonte = dati.get("fonte_salute_attiva", "Garmin")
        salute = dati.get("dati_giornata_analizzata", {})
        cal_val = salute.get("calorie_attive", 0)
        cal_attive = int(cal_val) if isinstance(cal_val, (int, float)) else 0
        corsa = dati.get("corsa_effettuata", "")
        ha_corso = isinstance(corsa, dict)
    except Exception:
        pass

    if cal_attive <= 300:
        valore_display = PARTENZA_TACHIMETRO_KCAL - cal_attive
        deficit_reale = cal_attive - 300
        frazione = cal_attive / 300.0
        angolo_deg = -90.0 + (frazione * 90.0)
    else:
        deficit_reale = cal_attive - 300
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

    etichetta_corsa = " + Corsa" if ha_corso else ""

    svg_html = (
        f'<div style="border:2px solid {bordo};border-radius:18px;padding:16px 14px;'
        f'background:linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);'
        f'text-align:center;box-shadow:0 8px 22px rgba(15, 23, 42, 0.09);">'
        f'<div style="font-weight:800;font-size:15px;margin-bottom:6px;color:#0f172a;letter-spacing:0.2px;">'
        f'CONTACHILOMETRI CALORIE &bull; {fonte.upper()}{etichetta_corsa.upper()}'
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
        f'<text x="16" y="160" font-size="11.5" font-weight="800" fill="#991b1b" text-anchor="middle">1900</text>'
        f'<text x="58" y="60" font-size="11" font-weight="800" fill="#dc2626" text-anchor="middle">1750</text>'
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
        f'{valore_display} kcal <span style="font-size:13px;font-weight:600;color:#475569;">({cal_attive} kcal attive)</span>'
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

    if is_notte:
        prompt = (
            "Agisci esplicitamente come un esperto dietologo sportivo e coach di corsa.\n"
            f"Profilo atleta:\n{PROFILO_UTENTE}\n"
            "Usa un linguaggio semplice, diretto e concreto, senza termini tecnici.\n\n"
            f"Dati completi della giornata appena conclusa:\n{dati_json}\n\n"
            "ATTENZIONE: L'ATLETA HA APPENA PREMUTO IL PULSANTE 'GIORNATA CONCLUSA - VADO A LETTO'.\n"
            "Fai il bilancio definitivo della giornata guardando 'tachimetro_calorie' (partenza 1900 kcal a sinistra, centro 1600 kcal equilibrio, salita progressiva a 1700-1800-1900-2000 nella zona verde) e PREVEDI IL PESO DI DOMATTINA partendo da 'peso_comunicato_stamattina_kg'.\n"
            "Ricorda che circa 7000 kcal di deficit = 1 kg di grasso reale, ma sulla bilancia del mattino seguente influiscono i liquidi (se oggi ha corso o avuto stress alto potra avere +0.2 / +0.4 kg di ritenzione temporanea; se e stato rilassato e idratato vedra il calo subito).\n\n"
            "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
            "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
            "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
            "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
            "CONSIGLIO_POST_CORSA: NESSUNO\n\n"
            "Subito dopo, scrivi l'analisi serale seguendo rigorosamente questi 4 punti:\n"
            "1. **Resoconto Totale della Giornata Appena Conclusa:** Riassumi calorie attive bruciate, posizione finale sul contachilometri (1900 -> 1600 centro -> eventuale salita verde 1700-2000), eventuale corsa e stress (se comunicato).\n"
            "2. **Previsione Peso di Domattina (Dettagliata):** Partendo esattamente dal peso di stamattina ('peso_comunicato_stamattina_kg'), indica in kg esatti quanto pesera domattina (sia la variazione reale di grasso dovuta al bilancio calorico di oggi, sia l'oscillazione attesa sulla bilancia tra liquidi/glicogeno/stress).\n"
            "3. **Valutazione Recupero Notturno:** Indica come preparare il riposo stanotte in base allo sforzo di oggi.\n"
            "4. **Piano per Domani (Corsa o Riposo):** Indica se domani conviene correre o recuperare, con passo (min/km) e battiti (bpm)."
        )
        return call_gemini_with_fallback(prompt)

    prompt = (
        "Agisci esplicitamente come un esperto dietologo sportivo e coach di corsa.\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n"
        "Usa un linguaggio semplice, diretto e concreto, senza termini tecnici.\n\n"
        f"Dati completi:\n{dati_json}\n\n"
        "REGOLE OBBLIGATORIE DI ANALISI:\n"
        "1. CONTACHILOMETRI CALORIE: Guarda 'tachimetro_calorie'. Lo zero parte a sinistra a 1900 kcal (zona rossa), scende verso 1750 fino al centro a 1600 kcal (equilibrio, raggiunti con 300 kcal attive). Oltre le 300 kcal attive si entra nella zona verde a destra dove i numeri salgono progressivamente a 1700, 1800, 1900, 2000 (ogni punto oltre 1600 e deficit calorico reale). Spiega a che punto e la lancetta oggi.\n"
        "2. FOCUS SULLA GIORNATA DI OGGI IN TEMPO REALE: Analizza 'dati_giornata_analizzata' ('fonte_salute_attiva') + eventuale 'corsa_effettuata' oggi in rapporto all'ora attuale ('ora_attuale_italia'). Se lo stress e 'Non comunicato', non inventarlo.\n"
        "3. REGOLA PASTI PER FASCIA ORARIA (MOLTO IMPORTANTE):\n"
        "   - Guarda 'fascia_pasto_attuale'.\n"
        "   - Se e PRIMA DELLE 14:30: consiglia cosa mangiare a PRANZO OGGI (con grammi/porzioni indicative) restando dentro il bilancio giornaliero e senza mai carne bianca.\n"
        "   - Se e TRA LE 14:30 E LE 20:00: consiglia cosa mangiare a CENA STASERA restando dentro il bilancio giornaliero e senza mai carne bianca.\n"
        "   - Se 'ha_corso_oggi' e True: compila la quarta riga iniziale CONSIGLIO_POST_CORSA con un consiglio immediato su cosa mangiare subito dopo la corsa appena fatta (mai carne bianca). Se False, scrivi CONSIGLIO_POST_CORSA: NESSUNO.\n"
        "4. RUOLO DI IERI: Usa 'contesto_giornata_precedente_ieri' per valutare il movimento di ieri e collegarlo al peso di stamattina.\n\n"
        "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
        "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
        "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
        "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
        "CONSIGLIO_POST_CORSA: [Se ha_corso_oggi e True, scrivi qui in 2 frasi cosa mangiare subito dopo la corsa appena terminata; altrimenti scrivi NESSUNO]\n\n"
        "Subito dopo, scrivi l'analisi seguendo rigorosamente questi 4 punti:\n"
        "1. **Contachilometri Calorie e Stato di Oggi:** Indica l'ora attuale, la fonte dati, le calorie attive bruciate, la posizione attuale sul quadrante (1900 -> 1600 centro -> salita verde 1700-2000) e l'eventuale corsa di oggi.\n"
        "2. **Bilancio di Ieri, Peso Mattutino e Recupero:** Analizza il movimento di ieri, collegalo al peso di stamattina e valuta il recupero.\n"
        "3. **Cosa Mangiare (Pranzo o Cena) e Obiettivo Movimento:** In base a 'fascia_pasto_attuale' (Pranzo se prima delle 14:30, Cena se prima delle 20:00) proponi un menu preciso senza carne bianca + quante calorie attive bruciare per entrare o salire nella zona verde.\n"
        "4. **Prossima Corsa (Quando e Ritmo):** Consiglia quando fare la prossima corsa basandoti sul recupero fisico, indicando passo (min/km) e battiti (bpm)."
    )
    return call_gemini_with_fallback(prompt)


def ask_followup(dati_json, prima_analisi, domanda):
    prompt = (
        "Sei un esperto dietologo sportivo e coach di corsa.\n"
        f"Atleta:\n{PROFILO_UTENTE}\n"
        "Rispondi in modo semplice e diretto, senza termini tecnici, tenendo conto del contachilometri calorico (1900 partenza rossa, 1600 centro equilibrio, salita progressiva 1700-1800-1900-2000 nella zona verde) e del divieto di carne bianca.\n"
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
        garmin, salute_oggi, passi_7gg, ultime_3_corse, fonte_attiva="Garmin", giornata_conclusa=False
    )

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
            with st.spinner("Accesso effettuato! Scarico dati iniziali e preparo l'analisi..."):
                try:
                    esegui_scarico_e_analisi_oggi()
                except Exception as e:
                    st.error(f"Errore nello scarico automatico iniziale: {e}")

        # 1. CONTACHILOMETRI SEMPRE IN CIMA
        render_tachimetro_calorie(st.session_state.get('dati_json_correnti', ''))
        st.markdown("")

        # 2. SCHEDA HUAWEI WATCH FIT 4 PRO (PRIMA PER USO QUOTIDIANO)
        st.markdown(
            '<div class="card-huawei">'
            '<div style="font-weight:800;font-size:15px;color:#9f1239;">🔴 HUAWEI WATCH FIT 4 PRO (Uso Quotidiano)</div>'
            '<div style="font-size:13px;color:#475569;margin-top:2px;">Inserisci le calorie attive lette su Huawei Health: le unisco alle eventuali corse Garmin di oggi.</div>'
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
                with st.spinner("Aggiorno contachilometri con dati Huawei Fit 4 Pro + eventuali corse Garmin..."):
                    try:
                        garmin = get_garmin_client()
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
                            fonte_attiva="Huawei", giornata_conclusa=False
                        )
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

        # 3. SCHEDA GARMIN CONNECT (SECONDA, PER QUANDO CORRI)
        st.markdown(
            '<div class="card-garmin">'
            '<div style="font-weight:800;font-size:15px;color:#1e40af;">🔵 GARMIN CONNECT (Quando Corri e Storico Corse)</div>'
            '<div style="font-size:13px;color:#475569;margin-top:2px;">Scarica l\'ultima corsa registrata con Garmin o apri l\'archivio completo delle tue uscite.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("Scarica Corsa / Dati Garmin Oggi", type="primary"):
                with st.spinner("Scarico dati aggiornati da Garmin Connect..."):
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

        # 4. FINE GIORNATA / PREVISIONE PESO DOMATTINA
        st.markdown(
            '<div class="card-notte">'
            '<div style="font-weight:800;font-size:15px;color:#5b21b6;">🌙 FINE GIORNATA (Prima di Andare a Letto)</div>'
            '<div style="font-size:13px;color:#475569;margin-top:2px;">Chiudi il bilancio calorico della giornata e calcola la previsione del peso di domattina.</div>'
            '</div>',
            unsafe_allow_html=True
        )
        if st.button("Giornata Conclusa: Vado a Letto (Prevedi Peso Domani)", type="secondary"):
            with st.spinner("Chiusura giornata in corso... calcolo bilancio definitivo e peso previsto per domattina..."):
                try:
                    garmin = get_garmin_client()
                    fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
                    s_oggi = st.session_state.get('salute_oggi')
                    if not s_oggi:
                        oggi_it = get_now_italia().date().isoformat()
                        s_oggi = get_daily_wellness(garmin, oggi_it)
                    passi_7gg = st.session_state.get('passi_7gg') or get_last_7_days_steps(garmin)
                    ultime_3_corse = st.session_state.get('ultime_3_corse') or get_recent_runs(garmin, limit=3)

                    dati_notte_json, corsa_oggi_trovata = build_today_smart_json(
                        garmin, s_oggi, passi_7gg, ultime_3_corse,
                        fonte_attiva=fonte_curr, giornata_conclusa=True
                    )
                    st.session_state['giornata_conclusa'] = True
                    st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
                    st.session_state['dati_json_correnti'] = dati_notte_json
                    st.session_state['ultima_analisi'] = analyze_complete_day(dati_notte_json)
                    st.session_state['risposta_domanda'] = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Errore nella chiusura serale: {e}")

        st.markdown("")

        # 5. PESO E MISURE CORPOREE
        storico_misure = carica_misure()
        ultima_misura = storico_misure[0] if storico_misure and isinstance(storico_misure[0], dict) else {}

        with st.expander("⚖️ Peso Mattutino, Misure Corporee e Grafico Andamento", expanded=False):
            in_peso = st.number_input(
                "Peso di stamattina (kg)",
                min_value=40.0,
                max_value=150.0,
                value=to_float_sicuro(ultima_misura.get("peso_kg"), 77.0),
                step=0.1
            )
            if st.button("Salva solo Peso di oggi (App + Garmin)", type="primary"):
                with st.spinner("Salvataggio e invio a Garmin Connect..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(in_peso, aggiorna_cm=False)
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
                with st.spinner("Salvataggio misure e invio a Garmin Connect..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(
                        in_peso, in_addome, in_vita, in_collo, aggiorna_cm=True
                    )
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
                        st.success("Backup ripristinato con successo!")
                    else:
                        st.error("Il file deve contenere una lista di misurazioni.")
                except Exception:
                    st.error("File non valido.")

        # 6. BARRA RIEPILOGO RAPIDO
        if st.session_state.get('salute_oggi'):
            s_oggi = st.session_state['salute_oggi']
            fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
            now_it = get_now_italia()
            oggi_str_display = now_it.date().isoformat()
            ora_attuale_str = now_it.strftime("%H:%M")
            ha_corso = st.session_state.get('corsa_oggi_trovata', False)
            tach = calcola_stato_tachimetro(s_oggi)
            riepilogo_txt = (
                f"{'🔴' if fonte_curr == 'Huawei' else '🔵'} [{fonte_curr}] Oggi {oggi_str_display} - Ore {ora_attuale_str} -> "
                f"Calorie attive: {s_oggi.get('calorie_attive', 0)} kcal | "
                f"Quadrante: {tach['valore_attuale_lancetta_kcal']} kcal (Centro: 1600) | "
                f"Stress: {s_oggi.get('stress_medio_giorno', 'N/D')} | "
                f"Corsa oggi: {'Si (Garmin)' if ha_corso else 'No'}"
            )
            if fonte_curr == "Huawei":
                st.error(riepilogo_txt)
            else:
                st.info(riepilogo_txt)

        # 7. ARCHIVIO CORSE GARMIN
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

        # 8. CRUSCOTTO LED E ANALISI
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
                    '<div class="badge-huawei">🔴 Modalita attiva: Calorie Attive da Huawei Fit 4 Pro (+ eventuali corse Garmin)</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    '<div class="badge-garmin">🔵 Modalita attiva: Dati da Garmin Connect</div>',
                    unsafe_allow_html=True
                )

            led_dim, led_all, term_stress, box_post_corsa, testo = estrai_led_e_testo(st.session_state['ultima_analisi'])
            st.markdown("### 📊 Cruscotto e Analisi")

            testi_dim = {
                "VERDE": "Assetto buono per dimagrire",
                "GIALLO": "Giornata in corso / nella media",
                "ROSSO": "Stress alto frena il dimagrimento"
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

            st.markdown("")
            st.write(testo)

        # 9. DOMANDE FOLLOW-UP
        if st.session_state.get('salute_oggi') or st.session_state.get('runs'):
            st.markdown("---")
            st.markdown("### 💬 Chiedi al tuo Coach")
            domanda = st.text_input("Fai una domanda su peso, calorie, stress, dimagrimento o corsa:")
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
                st.write(st.session_state['risposta_domanda'])

    except Exception as e:
        st.error(f"Errore imprevisto nell'app: {e}")
        st.code(traceback.format_exc())


avvia_app()import os
import json
import math
import traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import streamlit as st
from garminconnect import Garmin
from google import genai
from google.genai import types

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


def calcola_stato_tachimetro(salute_dict):
    cal_attive = int(to_float_sicuro(salute_dict.get("calorie_attive"), 0))
    valore_attuale = PARTENZA_TACHIMETRO_KCAL - cal_attive
    deficit_reale = FABBISOGNO_CENTRO_KCAL - valore_attuale
    if deficit_reale >= 0:
        zona = "VERDE (Deficit attivo)"
        dettaglio = f"Zona verde a {valore_attuale} kcal: deficit reale di {deficit_reale} kcal."
    else:
        zona = "ROSSA (Sopra fabbisogno 1600)"
        dettaglio = f"Zona rossa a {valore_attuale} kcal: mancano {abs(deficit_reale)} kcal al centro."
    return {
        "partenza_sinistra_kcal": PARTENZA_TACHIMETRO_KCAL,
        "centro_fabbisogno_kcal": FABBISOGNO_CENTRO_KCAL,
        "calorie_attive_sottratte_kcal": cal_attive,
        "valore_attuale_lancetta_kcal": valore_attuale,
        "deficit_calorico_reale_kcal": deficit_reale,
        "zona_tachimetro": zona,
        "spiegazione": dettaglio
    }


def get_clean_run_data(client, run_summary, all_runs, salute_override=None, fonte_attiva="Garmin", giornata_conclusa=False):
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
        "fonte_salute_attiva": fonte_attiva,
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "data_odierna": now_it.date().isoformat(),
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "tachimetro_calorie": calcola_stato_tachimetro(dati_giornata),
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


def build_today_smart_json(client, salute_oggi, passi_7gg, ultime_3_corse, fonte_attiva="Garmin", giornata_conclusa=False):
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
            salute_override=salute_oggi, fonte_attiva=fonte_attiva, giornata_conclusa=giornata_conclusa
        ), True

    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"

    pacchetto = {
        "fonte_salute_attiva": fonte_attiva,
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "data_odierna": oggi_str,
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "tachimetro_calorie": calcola_stato_tachimetro(salute_oggi),
        "corsa_effettuata": "Nessuna corsa registrata oggi",
        "ha_corso_oggi": False,
        "dati_giornata_analizzata": salute_oggi,
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, ultime_3_corse),
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "storico_peso_e_misure_corporee": misure[:15]
    }
    return json.dumps(pacchetto, ensure_ascii=False), False


def call_gemini_with_fallback(prompt):
    client_ai = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=30)
    )
    modelli = ["gemini-3-flash-preview", "gemini-2.5-flash", "gemini-2.5-flash-lite"]
    ultimo_errore = ""
    for nome_modello in modelli:
        try:
            response = client_ai.models.generate_content(model=nome_modello, contents=prompt)
            if response and response.text:
                return response.text
        except Exception as e:
            ultimo_errore = str(e)
            continue
    return f"Server Google occupati. Riprova tra poco. ({ultimo_errore})"


def render_led(titolo, colore, descrizione):
    mappa = {
        "VERDE": ("#22c55e", "#166534"),
        "GIALLO": ("#eab308", "#854d0e"),
        "ROSSO": ("#ef4444", "#991b1b")
    }
    luce, bordo = mappa.get(colore.upper(), ("#9ca3af", "#4b5563"))
    box = (
        f'<div style="border:2px solid {bordo};border-radius:10px;'
        f'padding:12px;display:flex;align-items:center;gap:12px;height:100%;">'
        f'<div style="width:24px;height:24px;min-width:24px;'
        f'border-radius:50%;background:{luce};box-shadow:0 0 10px {luce};">'
        f'</div><div><b>{titolo}</b><br>'
        f'<span style="font-size:13px;">{descrizione}</span></div></div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def render_batteria_stress(colore, descrizione):
    mappa = {
        "VERDE": ("#22c55e", "#166534", "100%", "100%"),
        "GIALLO": ("#eab308", "#854d0e", "55%", "55%"),
        "ROSSO": ("#ef4444", "#991b1b", "18%", "18%")
    }
    luce, bordo, livello, perc_txt = mappa.get(colore.upper(), ("#9ca3af", "#4b5563", "55%", "55%"))
    box = (
        f'<div style="border:2px solid {bordo};border-radius:10px;'
        f'padding:12px;height:100%;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">'
        f'<b>Batteria Stress</b><span style="font-size:12px;font-weight:bold;color:{luce};">{perc_txt}</span></div>'
        f'<div style="display:flex;align-items:center;margin-bottom:8px;">'
        f'<div style="width:100%;height:22px;border:2px solid {bordo};border-radius:5px;padding:2px;background:#f3f4f6;">'
        f'<div style="width:{livello};height:100%;background:{luce};border-radius:2px;"></div></div>'
        f'<div style="width:4px;height:10px;background:{bordo};border-radius:0 2px 2px 0;margin-left:1px;"></div></div>'
        f'<span style="font-size:13px;">{descrizione}</span></div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def render_tachimetro_calorie(dati_json_str):
    cal_attive = 0
    fonte = "Garmin"
    ha_corso = False
    try:
        dati = json.loads(dati_json_str) if dati_json_str else {}
        fonte = dati.get("fonte_salute_attiva", "Garmin")
        salute = dati.get("dati_giornata_analizzata", {})
        cal_val = salute.get("calorie_attive", 0)
        cal_attive = int(cal_val) if isinstance(cal_val, (int, float)) else 0
        corsa = dati.get("corsa_effettuata", "")
        ha_corso = isinstance(corsa, dict)
    except Exception:
        pass

    valore_attuale = PARTENZA_TACHIMETRO_KCAL - cal_attive
    deficit_reale = FABBISOGNO_CENTRO_KCAL - valore_attuale

    if valore_attuale >= 1900:
        angolo_deg = -90.0
    elif valore_attuale >= 1600:
        frazione = (1900.0 - valore_attuale) / 300.0
        angolo_deg = -90.0 + (frazione * 90.0)
    elif valore_attuale >= 1000:
        frazione = (1600.0 - valore_attuale) / 600.0
        angolo_deg = 0.0 + (frazione * 90.0)
    else:
        angolo_deg = 90.0

    rad = math.radians(angolo_deg)
    nx = round(160.0 + 92.0 * math.sin(rad), 1)
    ny = round(155.0 - 92.0 * math.cos(rad), 1)

    if deficit_reale >= 0:
        bordo = "#166534"
        colore_stato = "#16a34a"
        stato_txt = f"ZONA VERDE: Deficit reale -{deficit_reale} kcal"
    else:
        bordo = "#991b1b"
        colore_stato = "#dc2626"
        stato_txt = f"ZONA ROSSA: Mancano {abs(deficit_reale)} kcal al centro (1600)"

    etichetta_corsa = " + Corsa" if ha_corso else ""

    svg_html = (
        f'<div style="border:2px solid {bordo};border-radius:12px;padding:12px;background:#ffffff;text-align:center;">'
        f'<div style="font-weight:700;font-size:15px;margin-bottom:4px;color:#111827;">'
        f'Contachilometri Calorie ({fonte}{etichetta_corsa})'
        f'</div>'
        f'<svg viewBox="0 0 320 185" style="width:100%;max-width:340px;height:auto;display:block;margin:0 auto;">'
        f'<defs>'
        f'<linearGradient id="gradRossoSfumato" x1="0%" y1="100%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="#991b1b" />'
        f'<stop offset="50%" stop-color="#ef4444" />'
        f'<stop offset="100%" stop-color="#fecaca" />'
        f'</linearGradient>'
        f'<linearGradient id="gradVerdeSfumato" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="#86efac" />'
        f'<stop offset="50%" stop-color="#22c55e" />'
        f'<stop offset="100%" stop-color="#15803d" />'
        f'</linearGradient>'
        f'</defs>'
        f'<path d="M 45 155 A 115 115 0 0 1 160 40" fill="none" stroke="url(#gradRossoSfumato)" stroke-width="26" stroke-linecap="butt" />'
        f'<path d="M 160 40 A 115 115 0 0 1 275 155" fill="none" stroke="url(#gradVerdeSfumato)" stroke-width="26" stroke-linecap="butt" />'
        f'<line x1="160" y1="24" x2="160" y2="55" stroke="#111827" stroke-width="3" />'
        f'<line x1="78" y1="73" x2="90" y2="85" stroke="#ffffff" stroke-width="2" />'
        f'<line x1="217" y1="55" x2="209" y2="70" stroke="#ffffff" stroke-width="2" />'
        f'<line x1="259" y1="97" x2="244" y2="106" stroke="#ffffff" stroke-width="2" />'
        f'<text x="18" y="160" font-size="12" font-weight="bold" fill="#991b1b" text-anchor="middle">1900</text>'
        f'<text x="58" y="60" font-size="11" font-weight="bold" fill="#dc2626" text-anchor="middle">1750</text>'
        f'<text x="160" y="17" font-size="13" font-weight="bold" fill="#111827" text-anchor="middle">1600</text>'
        f'<text x="232" y="42" font-size="11" font-weight="bold" fill="#16a34a" text-anchor="middle">1400</text>'
        f'<text x="283" y="92" font-size="11" font-weight="bold" fill="#15803d" text-anchor="middle">1200</text>'
        f'<text x="302" y="160" font-size="12" font-weight="bold" fill="#14532d" text-anchor="middle">1000</text>'
        f'<line x1="160" y1="155" x2="{nx}" y2="{ny}" stroke="#111827" stroke-width="4" stroke-linecap="round" />'
        f'<circle cx="160" cy="155" r="9" fill="#111827" />'
        f'<circle cx="160" cy="155" r="4" fill="#f9fafb" />'
        f'</svg>'
        f'<div style="font-size:18px;font-weight:800;color:{colore_stato};margin-top:-4px;">'
        f'{valore_attuale} kcal <span style="font-size:13px;font-weight:600;color:#4b5563;">(1900 - {cal_attive} attive)</span>'
        f'</div>'
        f'<div style="font-size:13px;font-weight:700;color:{colore_stato};margin-top:2px;">'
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

    if is_notte:
        prompt = (
            "Agisci esplicitamente come un esperto dietologo sportivo e coach di corsa.\n"
            f"Profilo atleta:\n{PROFILO_UTENTE}\n"
            "Usa un linguaggio semplice, diretto e concreto, senza termini tecnici.\n\n"
            f"Dati completi della giornata appena conclusa:\n{dati_json}\n\n"
            "ATTENZIONE: L'ATLETA HA APPENA PREMUTO IL PULSANTE 'GIORNATA CONCLUSA - VADO A LETTO'.\n"
            "Fai il bilancio definitivo della giornata guardando 'tachimetro_calorie' (partenza 1900 kcal - calorie attive, confronto con il centro fabbisogno 1600 kcal) e PREVEDI IL PESO DI DOMATTINA partendo da 'peso_comunicato_stamattina_kg'.\n"
            "Ricorda che circa 7000 kcal di deficit = 1 kg di grasso reale, ma sulla bilancia del mattino seguente influiscono i liquidi (se oggi ha corso o avuto stress alto potra avere +0.2 / +0.4 kg di ritenzione temporanea; se e stato rilassato e idratato vedra il calo subito).\n\n"
            "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
            "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
            "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
            "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
            "CONSIGLIO_POST_CORSA: NESSUNO\n\n"
            "Subito dopo, scrivi l'analisi serale seguendo rigorosamente questi 4 punti:\n"
            "1. **Resoconto Totale della Giornata Appena Conclusa:** Riassumi calorie attive bruciate, posizione finale sul contachilometri (partenza 1900 -> valore attuale vs centro 1600 kcal), eventuale corsa e stress (se comunicato).\n"
            "2. **Previsione Peso di Domattina (Dettagliata):** Partendo esattamente dal peso di stamattina ('peso_comunicato_stamattina_kg'), indica in kg esatti quanto pesera domattina (sia la variazione reale di grasso dovuta al bilancio calorico di oggi, sia l'oscillazione attesa sulla bilancia tra liquidi/glicogeno/stress).\n"
            "3. **Valutazione Recupero Notturno:** Indica come preparare il riposo stanotte in base allo sforzo di oggi.\n"
            "4. **Piano per Domani (Corsa o Riposo):** Indica se domani conviene correre o recuperare, con passo (min/km) e battiti (bpm)."
        )
        return call_gemini_with_fallback(prompt)

    prompt = (
        "Agisci esplicitamente come un esperto dietologo sportivo e coach di corsa.\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n"
        "Usa un linguaggio semplice, diretto e concreto, senza termini tecnici.\n\n"
        f"Dati completi:\n{dati_json}\n\n"
        "REGOLE OBBLIGATORIE DI ANALISI:\n"
        "1. CONTACHILOMETRI CALORIE (1900 -> 1600 -> VERDE): Guarda 'tachimetro_calorie'. Lo zero parte a 1900 kcal (zona rossa), il centro e 1600 kcal (fabbisogno quotidiano) e oltre 1600 si entra nella zona verde. Spiega esattamente a che punto e la lancetta oggi dopo aver sottratto le calorie attive dai 1900 kcal.\n"
        "2. FOCUS SULLA GIORNATA DI OGGI IN TEMPO REALE: Analizza 'dati_giornata_analizzata' ('fonte_salute_attiva') + eventuale 'corsa_effettuata' oggi in rapporto all'ora attuale ('ora_attuale_italia'). Se lo stress e 'Non comunicato', non inventarlo.\n"
        "3. REGOLA PASTI PER FASCIA ORARIA (MOLTO IMPORTANTE):\n"
        "   - Guarda 'fascia_pasto_attuale'.\n"
        "   - Se e PRIMA DELLE 14:30: consiglia cosa mangiare a PRANZO OGGI (con grammi/porzioni indicative) restando dentro il bilancio di 1900 kcal giornaliere e senza mai carne bianca.\n"
        "   - Se e TRA LE 14:30 E LE 20:00: consiglia cosa mangiare a CENA STASERA restando dentro il bilancio di 1900 kcal giornaliere e senza mai carne bianca.\n"
        "   - Se 'ha_corso_oggi' e True: compila la quarta riga iniziale CONSIGLIO_POST_CORSA con un consiglio immediato su cosa mangiare subito dopo la corsa appena fatta (mai carne bianca). Se False, scrivi CONSIGLIO_POST_CORSA: NESSUNO.\n"
        "4. RUOLO DI IERI: Usa 'contesto_giornata_precedente_ieri' per valutare il movimento di ieri e collegarlo al peso di stamattina.\n\n"
        "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
        "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
        "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
        "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
        "CONSIGLIO_POST_CORSA: [Se ha_corso_oggi e True, scrivi qui in 2 frasi cosa mangiare subito dopo la corsa appena terminata; altrimenti scrivi NESSUNO]\n\n"
        "Subito dopo, scrivi l'analisi seguendo rigorosamente questi 4 punti:\n"
        "1. **Contachilometri Calorie e Stato di Oggi:** Indica l'ora attuale, la fonte dati, le calorie attive sottratte ai 1900 kcal, la posizione attuale rispetto al centro (1600 kcal) e l'eventuale corsa di oggi.\n"
        "2. **Bilancio di Ieri, Peso Mattutino e Recupero:** Analizza il movimento di ieri, collegalo al peso di stamattina e valuta il recupero.\n"
        "3. **Cosa Mangiare (Pranzo o Cena) e Obiettivo Movimento:** In base a 'fascia_pasto_attuale' (Pranzo se prima delle 14:30, Cena se prima delle 20:00) proponi un menu preciso senza carne bianca + quante calorie attive bruciare per entrare o scendere nella zona verde.\n"
        "4. **Prossima Corsa (Quando e Ritmo):** Consiglia quando fare la prossima corsa basandoti sul recupero fisico, indicando passo (min/km) e battiti (bpm)."
    )
    return call_gemini_with_fallback(prompt)


def ask_followup(dati_json, prima_analisi, domanda):
    prompt = (
        "Sei un esperto dietologo sportivo e coach di corsa.\n"
        f"Atleta:\n{PROFILO_UTENTE}\n"
        "Rispondi in modo semplice e diretto, senza termini tecnici, tenendo conto del contachilometri calorico (1900 partenza, 1600 centro fabbisogno, zona verde sotto 1600) e del divieto di carne bianca.\n"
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
        garmin, salute_oggi, passi_7gg, ultime_3_corse, fonte_attiva="Garmin", giornata_conclusa=False
    )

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
            with st.spinner("Accesso effettuato! Scarico dati di oggi e preparo subito l'analisi..."):
                try:
                    esegui_scarico_e_analisi_oggi()
                except Exception as e:
                    st.error(f"Errore nello scarico automatico iniziale: {e}")

        render_tachimetro_calorie(st.session_state.get('dati_json_correnti', ''))
        st.markdown("")

        storico_misure = carica_misure()
        ultima_misura = storico_misure[0] if storico_misure and isinstance(storico_misure[0], dict) else {}

        with st.expander("Peso Mattutino, Misure Corporee e Grafico Andamento", expanded=False):
            in_peso = st.number_input(
                "Peso di stamattina (kg)",
                min_value=40.0,
                max_value=150.0,
                value=to_float_sicuro(ultima_misura.get("peso_kg"), 77.0),
                step=0.1
            )
            if st.button("Salva solo Peso di oggi (App + Garmin)", type="primary"):
                with st.spinner("Salvataggio e invio a Garmin Connect..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(in_peso, aggiorna_cm=False)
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
                with st.spinner("Salvataggio misure e invio a Garmin Connect..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(
                        in_peso, in_addome, in_vita, in_collo, aggiorna_cm=True
                    )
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
                        st.success("Backup ripristinato con successo!")
                    else:
                        st.error("Il file deve contenere una lista di misurazioni.")
                except Exception:
                    st.error("File non valido.")

        st.markdown(
            '<div class="box-garmin"><b>🔵 GARMIN CONNECT (Corse + Dati Giornalieri Garmin)</b></div>',
            unsafe_allow_html=True
        )
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("Aggiorna da Garmin Oggi", type="primary"):
                with st.spinner("Scarico dati aggiornati da Garmin Connect..."):
                    try:
                        esegui_scarico_e_analisi_oggi()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Errore di connessione Garmin: {e}")

        with col_btn2:
            if st.button("Scarica Storico Corse Garmin", type="secondary"):
                with st.spinner("Scarico lo storico completo delle corse da Garmin..."):
                    try:
                        garmin = get_garmin_client()
                        runs_scaricate = get_recent_runs(garmin, limit=60)
                        st.session_state['runs'] = runs_scaricate
                        st.success(f"Trovate {len(runs_scaricate)} corse recenti!")
                    except Exception as e:
                        st.error(f"Errore scarico corse: {e}")

        st.markdown("")
        st.markdown(
            '<div class="box-huawei"><b>🔴 HUAWEI WATCH FIT 4 PRO (Calorie Attive + Stress Facoltativo)</b><br>'
            '<span style="font-size:13px;">Inserisci le calorie attive lette su Huawei Health: le sottraggo dai 1900 kcal e le unisco alle eventuali corse Garmin.</span></div>',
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

            invia_huawei = st.form_submit_button("Analizza con Dati Huawei Fit 4 Pro")
            if invia_huawei:
                with st.spinner("Aggiorno contachilometri con dati Huawei Fit 4 Pro + eventuali corse Garmin..."):
                    try:
                        garmin = get_garmin_client()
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
                            fonte_attiva="Huawei", giornata_conclusa=False
                        )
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

        st.markdown(
            '<div class="box-notte"><b>🌙 FINE GIORNATA (Prima di Andare a Letto)</b><br>'
            '<span style="font-size:13px;">Premi questo pulsante quando hai finito la giornata: chiudo il contachilometri e prevedo quanto peserai domattina.</span></div>',
            unsafe_allow_html=True
        )
        if st.button("Giornata Conclusa: Vado a Letto (Prevedi Peso Domani)", type="secondary"):
            with st.spinner("Chiusura giornata in corso... calcolo bilancio definitivo e peso previsto per domattina..."):
                try:
                    garmin = get_garmin_client()
                    fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
                    s_oggi = st.session_state.get('salute_oggi')
                    if not s_oggi:
                        oggi_it = get_now_italia().date().isoformat()
                        s_oggi = get_daily_wellness(garmin, oggi_it)
                    passi_7gg = st.session_state.get('passi_7gg') or get_last_7_days_steps(garmin)
                    ultime_3_corse = st.session_state.get('ultime_3_corse') or get_recent_runs(garmin, limit=3)

                    dati_notte_json, corsa_oggi_trovata = build_today_smart_json(
                        garmin, s_oggi, passi_7gg, ultime_3_corse,
                        fonte_attiva=fonte_curr, giornata_conclusa=True
                    )
                    st.session_state['giornata_conclusa'] = True
                    st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
                    st.session_state['dati_json_correnti'] = dati_notte_json
                    st.session_state['ultima_analisi'] = analyze_complete_day(dati_notte_json)
                    st.session_state['risposta_domanda'] = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Errore nella chiusura serale: {e}")

        if st.session_state.get('salute_oggi'):
            s_oggi = st.session_state['salute_oggi']
            fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
            now_it = get_now_italia()
            oggi_str_display = now_it.date().isoformat()
            ora_attuale_str = now_it.strftime("%H:%M")
            ha_corso = st.session_state.get('corsa_oggi_trovata', False)
            tach = calcola_stato_tachimetro(s_oggi)
            riepilogo_txt = (
                f"{'🔴' if fonte_curr == 'Huawei' else '🔵'} [{fonte_curr}] Oggi {oggi_str_display} - Ore {ora_attuale_str} -> "
                f"Calorie attive: {s_oggi.get('calorie_attive', 0)} kcal | "
                f"Lancetta: {tach['valore_attuale_lancetta_kcal']} kcal (Centro: 1600) | "
                f"Stress: {s_oggi.get('stress_medio_giorno', 'N/D')} | "
                f"Corsa oggi: {'Si (Garmin)' if ha_corso else 'No'}"
            )
            if fonte_curr == "Huawei":
                st.error(riepilogo_txt)
            else:
                st.info(riepilogo_txt)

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
                    '<div class="badge-huawei">🔴 Modalita attiva: Calorie Attive da Huawei Fit 4 Pro (+ eventuali corse Garmin)</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    '<div class="badge-garmin">🔵 Modalita attiva: Dati da Garmin Connect</div>',
                    unsafe_allow_html=True
                )

            led_dim, led_all, term_stress, box_post_corsa, testo = estrai_led_e_testo(st.session_state['ultima_analisi'])
            st.markdown("### Cruscotto e Analisi")

            testi_dim = {
                "VERDE": "Assetto buono per dimagrire",
                "GIALLO": "Giornata in corso / nella media",
                "ROSSO": "Stress alto frena il dimagrimento"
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

            st.markdown("")
            st.write(testo)

        if st.session_state.get('salute_oggi') or st.session_state.get('runs'):
            st.markdown("---")
            st.markdown("### Fai una domanda al Dietologo / Coach")
            domanda = st.text_input("Chiedi qualsiasi cosa su peso, calorie, stress, dimagrimento o corsa:")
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
                st.write(st.session_state['risposta_domanda'])

    except Exception as e:
        st.error(f"Errore imprevisto nell'app: {e}")
        st.code(traceback.format_exc())


avvia_app()
