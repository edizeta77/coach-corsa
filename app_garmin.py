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
CALORIE_ASSUNTE_DEFAULT = 1800

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Frequenza corsa: Variabile in base al recupero fisico e allo stress.
- Apporto calorico giornaliero previsto di default: circa 1800 kcal al giorno (gia impostato dal mattino).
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
        return ora_str, "DOPO LE 20:00 -> SERATA (eventuale tisana o spuntino leggero se necessario)"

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

def get_clean_run_data(client, run_summary, all_runs, salute_override=None, fonte_attiva="Garmin"):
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

    pacchetto = {
        "fonte_salute_attiva": fonte_attiva,
        "data_odierna": now_it.date().isoformat(),
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "calorie_assunte_previste_giorno": CALORIE_ASSUNTE_DEFAULT,
        "corsa_effettuata": estrai_riepilogo_corsa_singola(run_summary),
        "ha_corso_oggi": is_oggi,
        "parziali_km": parziali_puliti,
        "zone_cardiache_minuti": zone_pulite,
        "dati_giornata_analizzata": dati_giornata,
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, all_runs),
        "ultimi_7_giorni_passi_e_stress": get_last_7_days_steps(client),
        "confronto_mensile_corse": build_monthly_summary(all_runs) if all_runs else [],
        "storico_peso_e_misure_corporee": carica_misure()[:15]
    }
    return json.dumps(pacchetto, ensure_ascii=False)

def build_today_smart_json(client, salute_oggi, passi_7gg, ultime_3_corse, fonte_attiva="Garmin"):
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
        return get_clean_run_data(client, corsa_di_oggi, ultime_3_corse, salute_override=salute_oggi, fonte_attiva=fonte_attiva), True

    pacchetto = {
        "fonte_salute_attiva": fonte_attiva,
        "data_odierna": oggi_str,
        "ora_attuale_italia": ora_str,
        "fascia_pasto_attuale": fascia_str,
        "calorie_assunte_previste_giorno": CALORIE_ASSUNTE_DEFAULT,
        "corsa_effettuata": "Nessuna corsa registrata oggi",
        "ha_corso_oggi": False,
        "dati_giornata_analizzata": salute_oggi,
        "contesto_giornata_precedente_ieri": get_yesterday_context(client, ultime_3_corse),
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "storico_peso_e_misure_corporee": carica_misure()[:15]
    }
    return json.dumps(pacchetto, ensure_ascii=False), False

def call_gemini_with_fallback(prompt):
    client_ai = genai.Client(api_key=GEMINI_API_KEY, http_options={'timeout': 20000})
    modelli = ["gemini-3-flash-preview", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
    ultimo_errore = ""
    for nome_modello in modelli:
        try:
            response = client_ai.models.generate_content(model=nome_modello, contents=prompt)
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

def render_indicatore_calorie(dati_json_str):
    cal_attive = 0
    passi = 0
    ha_corso = False
    fonte = "Garmin"
    try:
        dati = json.loads(dati_json_str) if dati_json_str else {}
        fonte = dati.get("fonte_salute_attiva", "Garmin")
        salute = dati.get("dati_giornata_analizzata", {})
        cal_val = salute.get("calorie_attive", 0)
        passi_val = salute.get("passi_totali", 0)
        cal_attive = int(cal_val) if isinstance(cal_val, (int, float)) else 0
        passi = int(passi_val) if isinstance(passi_val, (int, float)) else 0
        corsa = dati.get("corsa_effettuata", "")
        ha_corso = isinstance(corsa, dict)
    except Exception:
        pass

    target_cal = 750 if ha_corso else 450
    perc = min(100, round((cal_attive / target_cal) * 100)) if target_cal > 0 else 0

    if perc >= 80:
        luce, bordo = "#22c55e", "#166534"
    elif perc >= 40:
        luce, bordo = "#eab308", "#854d0e"
    else:
        luce, bordo = "#e11d48" if fonte == "Huawei" else "#3b82f6", "#9f1239" if fonte == "Huawei" else "#1d4ed8"

    box = (
        f'<div style="border:2px solid {bordo};border-radius:10px;'
        f'padding:12px;height:100%;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">'
        f'<b>Calorie Bruciate ({fonte})</b><span style="font-size:12px;font-weight:bold;color:{luce};">{cal_attive} / {target_cal} kcal</span></div>'
        f'<div style="width:100%;height:14px;background:#e5e7eb;'
        f'border-radius:999px;overflow:hidden;border:1px solid {bordo};margin-bottom:8px;">'
        f'<div style="width:{perc}%;height:100%;background:{luce};border-radius:999px;"></div></div>'
        f'<span style="font-size:13px;"><b>{cal_attive} kcal</b> attive ({passi:,} passi{" + corsa" if ha_corso else ""}) | Assunte stimate: <b>1800 kcal</b></span></div>'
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
    prompt = (
        "Agisci esplicitamente come un esperto dietologo sportivo e coach di corsa.\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n"
        "Usa un linguaggio semplice, diretto e concreto, senza termini tecnici.\n\n"
        f"Dati completi:\n{dati_json}\n\n"
        "REGOLE OBBLIGATORIE DI ANALISI:\n"
        "1. FOCUS SULLA GIORNATA DI OGGI IN TEMPO REALE: Il centro dell'analisi e COME STA PROCEDENDO LA GIORNATA DI OGGI ('dati_giornata_analizzata' provenienti da 'fonte_salute_attiva' + eventuale 'corsa_effettuata' oggi) in rapporto all'ora attuale ('ora_attuale_italia').\n"
        "2. BILANCIO CALORICO CON 1800 KCAL ASSUNTE DI DEFAULT: Considera gia impostato dal mattino che l'atleta mangera circa 1800 kcal nell'arco della giornata ('calorie_assunte_previste_giorno': 1800). Confronta queste 1800 kcal in entrata con il suo dispendio totale (metabolismo basale + 'calorie_attive' + eventuale corsa) per calcolare il deficit calorico reale di oggi.\n"
        "3. REGOLA PASTI PER FASCIA ORARIA (MOLTO IMPORTANTE):\n"
        "   - Guarda 'fascia_pasto_attuale' e 'calorie_attive'.\n"
        "   - Se e PRIMA DELLE 14:30: consiglia cosa mangiare a PRANZO OGGI (con grammi/porzioni indicative) restando dentro il budget giornaliero di circa 1800 kcal totali e senza mai carne bianca.\n"
        "   - Se e TRA LE 14:30 E LE 20:00: consiglia cosa mangiare a CENA STASERA restando dentro il budget giornaliero di circa 1800 kcal totali e senza mai carne bianca.\n"
        "   - Se 'ha_corso_oggi' e True (hai corso oggi): compila anche la quarta riga iniziale CONSIGLIO_POST_CORSA con un consiglio immediato su cosa mangiare subito dopo la corsa appena fatta (rientrando nelle 1800 kcal giornaliere, mai carne bianca). Se 'ha_corso_oggi' e False, scrivi CONSIGLIO_POST_CORSA: NESSUNO.\n"
        "4. RUOLO DI IERI (OBIETTIVO CALORIE, SEDENTARIETA, RECUPERO E PESO): Usa 'contesto_giornata_precedente_ieri' per valutare se ieri ha raggiunto l'obiettivo movimento (450 kcal senza corsa / 750 kcal con corsa), verificare il recupero e spiegare il peso mattutino.\n\n"
        "PRIME QUATTRO RIGHE OBBLIGATORIE:\n"
        "LED_DIMAGRIMENTO: [VERDE, GIALLO o ROSSO]\n"
        "LED_ALLENAMENTO: [VERDE, GIALLO o ROSSO]\n"
        "TERMOMETRO_STRESS: [VERDE, GIALLO o ROSSO]\n"
        "CONSIGLIO_POST_CORSA: [Se ha_corso_oggi e True, scrivi qui in 2 frasi cosa mangiare subito dopo la corsa appena terminata; altrimenti scrivi NESSUNO]\n\n"
        "Subito dopo, scrivi l'analisi seguendo rigorosamente questi 4 punti:\n"
        "1. **Come Sta Procedendo Oggi (Fonte Dati, Calorie Bruciate vs 1800 kcal e Corsa):** Indica l'ora attuale ('ora_attuale_italia'), la fonte dati ('fonte_salute_attiva'), sonno, passi, 'calorie_attive', bilancio rispetto alle 1800 kcal previste oggi e eventuale corsa.\n"
        "2. **Bilancio di Ieri, Peso Mattutino e Recupero:** Indica se ieri hai raggiunto l'obiettivo movimento o se sei stato sedentario, collega il peso di stamattina e valuta il recupero.\n"
        "3. **Cosa Mangiare (Pranzo o Cena dentro le 1800 kcal) e Obiettivo Passi:** In base a 'fascia_pasto_attuale' (Pranzo se prima delle 14:30, Cena se prima delle 20:00) proponi un menu preciso senza carne bianca che rispetti le 1800 kcal giornaliere + quanti passi/calorie aggiungere entro sera.\n"
        "4. **Prossima Corsa (Quando e Ritmo):** Consiglia quando fare la prossima corsa basandoti solo sul recupero fisico e sullo stress, indicando passo (min/km) e battiti (bpm)."
    )
    return call_gemini_with_fallback(prompt)

def ask_followup(dati_json, prima_analisi, domanda):
    prompt = (
        "Sei un esperto dietologo sportivo e coach di corsa.\n"
        f"Atleta:\n{PROFILO_UTENTE}\n"
        "Rispondi in modo semplice e diretto, senza termini tecnici, tenendo conto dell'ora attuale, del budget di 1800 kcal giornaliere, delle calorie attive e del divieto di carne bianca.\n"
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
    dati_oggi_json, corsa_oggi_trovata = build_today_smart_json(garmin, salute_oggi, passi_7gg, ultime_3_corse, fonte_attiva="Garmin")

    st.session_state['fonte_attiva'] = "Garmin"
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
            with st.spinner("Accesso effettuato! Scarico dati di oggi e preparo subito l'analisi..."):
                try:
                    esegui_scarico_e_analisi_oggi()
                except Exception as e:
                    st.error(f"Errore nello scarico automatico iniziale: {e}")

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
                in_addome = st.number_input("Addome (cm)", min_value=50.0, max_value=160.0, value=to_float_sicuro(ultima_misura.get("addome_cm"), 90.0), step=0.5)
            with c_m2:
                in_vita = st.number_input("Vita (cm)", min_value=50.0, max_value=160.0, value=to_float_sicuro(ultima_misura.get("vita_cm"), 86.0), step=0.5)
            with c_m3:
                in_collo = st.number_input("Collo (cm)", min_value=25.0, max_value=60.0, value=to_float_sicuro(ultima_misura.get("collo_cm"), 39.0), step=0.5)

            if st.button("Salva Peso + Nuove Misure (App + Garmin)", type="primary"):
                with st.spinner("Salvataggio misure e invio a Garmin Connect..."):
                    storico_misure, ok_g, msg_g = salva_registrazione_corporea(in_peso, in_addome, in_vita, in_collo, aggiorna_cm=True)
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

        st.markdown('<div class="box-garmin"><b>🔵 GARMIN CONNECT (Corse + Dati Giornalieri Garmin)</b></div>', unsafe_allow_html=True)
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("Aggiorna da Garmin Oggi", type="primary"):
                with st.spinner("Scarico dati aggiornati da Garmin Connect..."):
                    try:
                        esegui_scarico_e_analisi_oggi()
                        st.success("Analisi aggiornata con i dati Garmin!")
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
        st.markdown('<div class="box-huawei"><b>🔴 HUAWEI WATCH FIT 4 PRO (Inserimento Manuale Quotidiano)</b><br><span style="font-size:13px;">Inserisci i valori letti su Huawei Health: verranno uniti alle eventuali corse Garmin.</span></div>', unsafe_allow_html=True)
        with st.form("form_huawei_manuale"):
            s_corr = st.session_state.get('salute_oggi', {})
            h_c1, h_c2 = st.columns(2)
            with h_c1:
                hw_sonno = st.number_input("Ore di sonno (Huawei)", min_value=0.0, max_value=16.0, value=to_float_sicuro(s_corr.get("ore_sonno_totali"), 7.0), step=0.5)
                hw_passi = st.number_input("Passi di oggi (Huawei)", min_value=0, max_value=60000, value=int(to_float_sicuro(s_corr.get("passi_totali"), 5000)), step=250)
            with h_c2:
                hw_calorie = st.number_input("Calorie attive oggi (kcal)", min_value=0, max_value=4000, value=int(to_float_sicuro(s_corr.get("calorie_attive"), 300)), step=25)
                hw_stress = st.number_input("Stress medio (1-99)", min_value=1, max_value=99, value=int(to_float_sicuro(s_corr.get("stress_medio_giorno"), 35)), step=1)

            invia_huawei = st.form_submit_button("Analizza con Dati Huawei Fit 4 Pro")
            if invia_huawei:
                with st.spinner("Unisco dati Huawei Fit 4 Pro + eventuali corse Garmin e preparo l'analisi..."):
                    try:
                        garmin = get_garmin_client()
                        oggi_it = get_now_italia().date().isoformat()
                        salute_huawei = {
                            "data": oggi_it,
                            "fonte_dati": "Huawei Watch Fit 4 Pro (Manuale)",
                            "ore_sonno_totali": round(float(hw_sonno), 1),
                            "passi_totali": int(hw_passi),
                            "calorie_attive": int(hw_calorie),
                            "stress_medio_giorno": int(hw_stress)
                        }
                        passi_7gg = st.session_state.get('passi_7gg') or get_last_7_days_steps(garmin)
                        ultime_3_corse = st.session_state.get('ultime_3_corse') or get_recent_runs(garmin, limit=3)
                        dati_oggi_json, corsa_oggi_trovata = build_today_smart_json(
                            garmin, salute_huawei, passi_7gg, ultime_3_corse, fonte_attiva="Huawei"
                        )
                        st.session_state['fonte_attiva'] = "Huawei"
                        st.session_state['salute_oggi'] = salute_huawei
                        st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
                        st.session_state['dati_json_correnti'] = dati_oggi_json
                        st.session_state['ultima_analisi'] = analyze_complete_day(dati_oggi_json)
                        st.session_state['risposta_domanda'] = None
                        st.success("Analisi aggiornata con i dati del tuo Huawei Fit 4 Pro!")
                    except Exception as e:
                        st.error(f"Errore elaborazione dati Huawei: {e}")

        if st.session_state.get('salute_oggi'):
            s_oggi = st.session_state['salute_oggi']
            fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
            now_it = get_now_italia()
            oggi_str_display = now_it.date().isoformat()
            ora_attuale_str = now_it.strftime("%H:%M")
            ha_corso = st.session_state.get('corsa_oggi_trovata', False)
            riepilogo_txt = (
                f"{'🔴' if fonte_curr == 'Huawei' else '🔵'} [{fonte_curr}] Oggi {oggi_str_display} - Ore {ora_attuale_str} -> "
                f"Passi: {s_oggi.get('passi_totali', 'N/D')} | "
                f"Calorie attive: {s_oggi.get('calorie_attive', 'N/D')} kcal | "
                f"Sonno: {s_oggi.get('ore_sonno_totali', 'N/D')}h | "
                f"Stress: {s_oggi.get('stress_medio_giorno', 'N/D')} | "
                f"Assunte default: {CALORIE_ASSUNTE_DEFAULT} kcal | "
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
                    dati_json = get_clean_run_data(garmin, selected_run, runs, salute_override=salute_curr, fonte_attiva=fonte_curr)
                    st.session_state['dati_json_correnti'] = dati_json
                    st.session_state['ultima_analisi'] = analyze_complete_day(dati_json)
                    st.session_state['risposta_domanda'] = None

        if st.session_state.get('ultima_analisi'):
            st.markdown("---")
            fonte_curr = st.session_state.get('fonte_attiva', 'Garmin')
            if fonte_curr == "Huawei":
                st.markdown('<div class="badge-huawei">🔴 Modalita attiva: Dati giornalieri da Huawei Watch Fit 4 Pro (+ eventuali corse Garmin) | Budget: 1800 kcal</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="badge-garmin">🔵 Modalita attiva: Dati da Garmin Connect | Budget: 1800 kcal</div>', unsafe_allow_html=True)

            led_dim, led_all, term_stress, box_post_corsa, testo = estrai_led_e_testo(st.session_state['ultima_analisi'])
            st.markdown("### Cruscotto e Analisi")

            testi_dim = {"VERDE": "Assetto buono per dimagrire", "GIALLO": "Giornata in corso / nella media", "ROSSO": "Stress alto frena il dimagrimento"}
            testi_all = {"VERDE": "Recupero / stimolo ottimo", "GIALLO": "Recupero in corso / medio", "ROSSO": "Recupero allungato / fatica"}
            testi_stress = {"VERDE": "Carica piena: nessuno stress", "GIALLO": "A meta: stress moderato", "ROSSO": "In riserva: stress alto"}

            c1, c2 = st.columns(2)
            with c1:
                render_led("Dimagrimento", led_dim, testi_dim[led_dim])
            with c2:
                render_led("Allenamento", led_all, testi_all[led_all])

            st.markdown("")
            c3, c4 = st.columns(2)
            with c3:
                render_batteria_stress(term_stress, testi_stress[term_stress])
            with c4:
                render_indicatore_calorie(st.session_state.get('dati_json_correnti', ''))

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
            domanda = st.text_input("Chiedi qualsiasi cosa su peso, sonno, stress, dimagrimento o corsa:")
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
