import streamlit as st
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
import json
import os
import re
import urllib.request
import urllib.error
from garminconnect import Garmin
from google import genai
from google.genai import types

# ==========================================
# 1. CONFIGURAZIONE PAGINA E COLORI
# ==========================================
st.set_page_config(
    page_title="Coach Corsa & Dimagrimento",
    page_icon="🏃‍♂️",
    layout="centered",
    initial_sidebar_state="collapsed"
)

FUSO_ORARIO_IT = ZoneInfo("Europe/Rome")
TETTO_MASSIMO_KCAL = 1600
KCAL_PER_BICCHIERE_VINO = 125
FATTORE_PESO_CIRCONFERENZE = 0.25

COLORE_CHIARO = {
    "verde": "#10B981",
    "giallo": "#F59E0B",
    "rosso": "#EF4444",
    "grigio": "#94A3B8"
}

COLORE_SCURO = {
    "verde": "#34D399",
    "giallo": "#FBBF24",
    "rosso": "#F87171",
    "grigio": "#64748B"
}

# ==========================================
# 2. CSS PERSONALIZZATO
# ==========================================
st.markdown("""
<style>
    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 3rem !important;
        max-width: 780px !important;
    }
    [data-testid="stHeader"] {
        background: transparent !important;
    }
    .stButton > button, .stFormSubmitButton > button {
        width: 100% !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        padding: 0.55rem 0.9rem !important;
        transition: all 0.15s ease !important;
    }
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div > div {
        border-radius: 10px !important;
    }
    .dashboard-card {
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-radius: 16px;
        padding: 16px 18px;
        margin-bottom: 14px;
        background: rgba(148, 163, 184, 0.05);
    }
    .dashboard-title {
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        opacity: 0.72;
        margin-bottom: 10px;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 10px;
    }
    .kpi-grid-2 {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 10px;
    }
    .kpi-box {
        border: 1px solid rgba(148, 163, 184, 0.20);
        border-radius: 12px;
        padding: 10px 12px;
        background: rgba(255, 255, 255, 0.02);
    }
    .kpi-label {
        font-size: 0.72rem;
        opacity: 0.72;
        margin-bottom: 3px;
    }
    .kpi-value {
        font-size: 1.05rem;
        font-weight: 700;
        line-height: 1.25;
    }
    .kpi-sub {
        font-size: 0.72rem;
        opacity: 0.75;
        margin-top: 2px;
    }
    .semaforo-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 10px;
    }
    .semaforo-box {
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 12px;
        padding: 10px 12px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .led-dot {
        width: 14px;
        height: 14px;
        border-radius: 50%;
        flex-shrink: 0;
        box-shadow: 0 0 8px currentColor;
    }
    .led-label {
        font-size: 0.72rem;
        opacity: 0.72;
    }
    .led-state {
        font-size: 0.88rem;
        font-weight: 700;
    }
    .callout-post-corsa {
        border-left: 4px solid #10B981;
        background: rgba(16, 185, 129, 0.08);
        border-radius: 10px;
        padding: 12px 14px;
        margin: 10px 0 14px 0;
        font-size: 0.92rem;
    }
    @media (max-width: 640px) {
        .kpi-grid, .semaforo-grid {
            grid-template-columns: 1fr;
        }
        .kpi-grid-2 {
            grid-template-columns: 1fr;
        }
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. FUNZIONI DI SUPPORTO E PERSISTENZA GIST
# ==========================================
def get_now_italia():
    return datetime.now(FUSO_ORARIO_IT)

def get_oggi_it_str():
    return get_now_italia().date().isoformat()

def get_secret_or_env(key, default=""):
    try:
        if key in st.secrets:
            val = st.secrets[key]
            if val is not None and str(val).strip() != "":
                return str(val).strip()
    except Exception:
        pass
    env_val = os.getenv(key, default)
    return str(env_val).strip() if env_val is not None else default

def get_gist_config():
    token = get_secret_or_env("GITHUB_GIST_TOKEN", "")
    gist_id = get_secret_or_env("GITHUB_GIST_ID", "")
    filename = get_secret_or_env("GITHUB_GIST_FILENAME", "coach_corsa_stato.json")
    return token, gist_id, filename

def carica_stato_remoto_gist(force_reload=False):
    if not force_reload and st.session_state.get("_gist_caricato_in_sessione"):
        return st.session_state.get("_gist_cache_dati", {})

    token, gist_id, filename = get_gist_config()
    if not token or not gist_id:
        st.session_state["_gist_caricato_in_sessione"] = True
        st.session_state["_gist_cache_dati"] = {}
        return {}

    url = f"https://api.github.com/gists/{gist_id}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "CoachCorsaApp/1.0"
        },
        method="GET"
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8")
            payload = json.loads(raw)
            files = payload.get("files") or {}
            file_obj = files.get(filename)
            if not file_obj and files:
                file_obj = next(iter(files.values()))
            content = (file_obj or {}).get("content") or "{}"
            dati = json.loads(content)
            if not isinstance(dati, dict):
                dati = {}
            st.session_state["_gist_caricato_in_sessione"] = True
            st.session_state["_gist_cache_dati"] = dati
            return dati
    except Exception as e:
        st.session_state["_gist_ultimo_errore"] = f"Lettura Gist: {e}"
        return st.session_state.get("_gist_cache_dati", {})

def salva_stato_remoto_gist(dati_dict):
    st.session_state["_gist_cache_dati"] = dati_dict
    token, gist_id, filename = get_gist_config()
    if not token or not gist_id:
        return False

    url = f"https://api.github.com/gists/{gist_id}"
    body = json.dumps({
        "files": {
            filename: {
                "content": json.dumps(dati_dict, ensure_ascii=False, indent=2)
            }
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "CoachCorsaApp/1.0"
        },
        method="PATCH"
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            _ = resp.read()
        st.session_state["_gist_ultimo_errore"] = ""
        return True
    except Exception as e:
        st.session_state["_gist_ultimo_errore"] = f"Salvataggio Gist: {e}"
        return False

def to_float_sicuro(val, default=0.0):
    if val is None:
        return float(default)
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(",", ".")
    if not s or s.upper() in ("N/D", "NONE", "NULL", "NAN"):
        return float(default)
    m = re.search(r"[-+]?\d*\.?\d+", s)
    if not m:
        return float(default)
    try:
        return float(m.group(0))
    except Exception:
        return float(default)

def to_int_sicuro(val, default=0):
    return int(round(to_float_sicuro(val, default)))

def format_pace(sec_per_km):
    if not sec_per_km or sec_per_km <= 0:
        return "N/D"
    sec_int = int(round(sec_per_km))
    mins = sec_int // 60
    secs = sec_int % 60
    return f"{mins}:{secs:02d} min/km"

def get_giorno_settimana_it(data_obj):
    giorni = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]
    return giorni[data_obj.weekday()]

def is_giorno_corsa(data_obj):
    # Martedì (1), Venerdì (4), Domenica (6)
    return data_obj.weekday() in (1, 4, 6)

def is_fascia_serale(now_dt=None):
    if now_dt is None:
        now_dt = get_now_italia()
    return now_dt.hour >= 19

def normalizza_colore_led(val):
    s = str(val or "").strip().lower()
    if s in ("verde", "green"):
        return "verde"
    if s in ("giallo", "yellow", "ambra", "amber"):
        return "giallo"
    if s in ("rosso", "red"):
        return "rosso"
    return "grigio"

# ==========================================
# 4. CALCOLI CALORIE, DEFICIT E CIRCONFERENZE
# ==========================================
def calcola_contatore_calorie_e_deficit(deficit_kcal, calorie_caricate_effettive=0, kcal_vino_scalate=0):
    deficit_impostato = max(0, to_int_sicuro(deficit_kcal, 0))
    caricate_base = max(0, to_int_sicuro(calorie_caricate_effettive, 0))
    vino_kcal = max(0, to_int_sicuro(kcal_vino_scalate, 0))
    caricate_totali = caricate_base + vino_kcal
    saldo_rispetto_1600 = (TETTO_MASSIMO_KCAL - deficit_impostato) + caricate_totali
    return {
        "tetto_base_kcal": TETTO_MASSIMO_KCAL,
        "deficit_impostato_kcal": deficit_impostato,
        "calorie_caricate_base_kcal": caricate_base,
        "kcal_vino_scalate": vino_kcal,
        "calorie_caricate_totali_kcal": caricate_totali,
        "saldo_rispetto_1600_kcal": saldo_rispetto_1600
    }

def calcola_budget_pasti_giornaliero(deficit_kcal, calorie_caricate_effettive=0, vino_pranzo=0, vino_cena=0):
    vp = max(0, to_int_sicuro(vino_pranzo, 0))
    vc = max(0, to_int_sicuro(vino_cena, 0))
    kcal_vp = vp * KCAL_PER_BICCHIERE_VINO
    kcal_vc = vc * KCAL_PER_BICCHIERE_VINO
    kcal_vino_tot = kcal_vp + kcal_vc

    contatore = calcola_contatore_calorie_e_deficit(deficit_kcal, calorie_caricate_effettive, kcal_vino_tot)
    tetto_netto_cibo = max(0, TETTO_MASSIMO_KCAL - kcal_vino_tot)
    margine_cibo = tetto_netto_cibo

    fascia_pranzo = max(0, int(round((TETTO_MASSIMO_KCAL * 0.52) - kcal_vp)))
    fascia_cena = max(0, margine_cibo - fascia_pranzo)
    return {
        "tetto_massimo_giornaliero_kcal": TETTO_MASSIMO_KCAL,
        "kcal_vino_pranzo_scalate": kcal_vp,
        "kcal_vino_cena_scalate": kcal_vc,
        "kcal_vino_totali_scalate": kcal_vino_tot,
        "deficit_impostato_kcal": contatore["deficit_impostato_kcal"],
        "calorie_aggiunte_kcal": contatore["calorie_caricate_totali_kcal"],
        "budget_cibo_netto_kcal": margine_cibo,
        "target_pranzo_kcal": fascia_pranzo,
        "target_cena_kcal": fascia_cena,
        "contatore_calorie": contatore
    }

def calcola_delta_peso_da_circonferenze(circonferenze_dict, storico_misure):
    if not storico_misure:
        return 0.0, {}
    ultima = storico_misure[-1]
    chiavi = ["collo_cm", "vita_cm", "addome_cm", "fianchi_cm"]
    delta_cm_tot = 0.0
    dettagli = {}
    for k in chiavi:
        nuovo_v = to_float_sicuro(circonferenze_dict.get(k), 0.0)
        vecchio_v = to_float_sicuro(ultima.get(k), 0.0)
        if nuovo_v > 0 and vecchio_v > 0:
            diff = round(nuovo_v - vecchio_v, 2)
            dettagli[k] = diff
            delta_cm_tot += diff
    delta_peso_stimato = round(delta_cm_tot * FATTORE_PESO_CIRCONFERENZE, 2)
    return delta_peso_stimato, dettagli

def calcola_previsione_peso_domani(peso_attuale, deficit_kcal, calorie_caricate_effettive=0, circonferenze_dict=None):
    p_att = to_float_sicuro(peso_attuale, 0.0)
    if p_att <= 0:
        return None
    contatore = calcola_contatore_calorie_e_deficit(deficit_kcal, calorie_caricate_effettive, 0)
    # 7700 kcal ~ 1 kg di tessuto adiposo (stima conservativa)
    variazione_kcal_kg = -contatore["deficit_impostato_kcal"] / 7700.0
    variazione_cariche_kg = contatore["calorie_caricate_totali_kcal"] / 7700.0
    storico = st.session_state.get("storico_circonferenze", [])
    delta_circ_kg, _ = calcola_delta_peso_da_circonferenze(circonferenze_dict or {}, storico)
    previsto = round(p_att + variazione_kcal_kg + variazione_cariche_kg + delta_circ_kg, 2)
    return {
        "peso_base_kg": round(p_att, 2),
        "peso_previsto_domani_kg": previsto,
        "variazione_stimata_kg": round(previsto - p_att, 2),
        "deficit_considerato_kcal": contatore["deficit_impostato_kcal"],
        "calorie_caricate_considerate_kcal": contatore["calorie_caricate_totali_kcal"],
        "delta_circonferenze_kg": delta_circ_kg
    }

def salva_previsione_peso_per_domani():
    oggi_str = get_oggi_it_str()
    domani_str = (get_now_italia().date() + timedelta(days=1)).isoformat()
    p_att = to_float_sicuro(st.session_state.get("peso_oggi_kg"), 0.0)
    if p_att <= 0:
        return None
    deficit = to_int_sicuro(st.session_state.get("deficit_oggi_kcal"), 0)
    caricate = to_int_sicuro(st.session_state.get("calorie_caricate_oggi_kcal"), 0)
    circ = st.session_state.get("circonferenze_oggi", {})
    prev = calcola_previsione_peso_domani(p_att, deficit, caricate, circ)
    if not prev:
        return None

    previsioni = dict(st.session_state.get("previsioni_peso", {}))
    previsioni[domani_str] = {
        "data_generazione": oggi_str,
        "data_target": domani_str,
        **prev
    }
    st.session_state["previsioni_peso"] = previsioni
    salva_stato_remoto_gist({
        "previsioni_peso": previsioni,
        "storico_circonferenze": st.session_state.get("storico_circonferenze", []),
        "giornata_conclusa_data": oggi_str if st.session_state.get("giornata_conclusa") else "",
        "ora_chiusura_giornata": st.session_state.get("ora_chiusura_giornata", "")
    })
    return previsioni[domani_str]

# ==========================================
# 5. CLIENT GARMIN & GEMINI
# ==========================================
def get_garmin_client():
    if "garmin_client" in st.session_state and st.session_state["garmin_client"] is not None:
        return st.session_state["garmin_client"]

    email = get_secret_or_env("GARMIN_EMAIL", "")
    password = get_secret_or_env("GARMIN_PASSWORD", "")
    if not email or not password:
        raise ValueError("Credenziali Garmin (GARMIN_EMAIL / GARMIN_PASSWORD) non configurate.")

    client = Garmin(email, password)
    client.login()
    st.session_state["garmin_client"] = client
    return client

def get_daily_wellness(garmin, target_date_str):
    risultato = {
        "data": target_date_str,
        "passi": 0,
        "calorie_attive_kcal": 0,
        "calorie_totali_kcal": 0,
        "fc_riposo_bpm": "N/D",
        "punteggio_sonno": "N/D",
        "durata_sonno_ore": "N/D",
        "body_battery_max": "N/D",
        "body_battery_min": "N/D",
        "stress_medio": "N/D"
    }
    try:
        stats = garmin.get_stats(target_date_str) or {}
        risultato["passi"] = to_int_sicuro(stats.get("totalSteps"), 0)
        risultato["calorie_attive_kcal"] = to_int_sicuro(stats.get("activeKilocalories"), 0)
        risultato["calorie_totali_kcal"] = to_int_sicuro(stats.get("totalKilocalories"), 0)
        if stats.get("restingHeartRate") is not None:
            risultato["fc_riposo_bpm"] = to_int_sicuro(stats.get("restingHeartRate"), 0)
        if stats.get("bodyBatteryHighestValue") is not None:
            risultato["body_battery_max"] = to_int_sicuro(stats.get("bodyBatteryHighestValue"), 0)
        if stats.get("bodyBatteryLowestValue") is not None:
            risultato["body_battery_min"] = to_int_sicuro(stats.get("bodyBatteryLowestValue"), 0)
        if stats.get("averageStressLevel") is not None:
            risultato["stress_medio"] = to_int_sicuro(stats.get("averageStressLevel"), 0)
    except Exception:
        pass

    try:
        sleep = garmin.get_sleep_data(target_date_str) or {}
        dto = sleep.get("dailySleepDTO") or {}
        sleep_sec = to_int_sicuro(dto.get("sleepTimeSeconds"), 0)
        if sleep_sec > 0:
            risultato["durata_sonno_ore"] = round(sleep_sec / 3600.0, 1)
        scores = (dto.get("sleepScores") or {}).get("overall") or {}
        if scores.get("value") is not None:
            risultato["punteggio_sonno"] = to_int_sicuro(scores.get("value"), 0)
    except Exception:
        pass

    return risultato

def get_last_7_days_steps(garmin):
    oggi = get_now_italia().date()
    righe = []
    for offset in range(6, -1, -1):
        d = oggi - timedelta(days=offset)
        d_str = d.isoformat()
        passi = 0
        try:
            st_day = garmin.get_stats(d_str) or {}
            passi = to_int_sicuro(st_day.get("totalSteps"), 0)
        except Exception:
            passi = 0
        righe.append({
            "data": d_str,
            "giorno": get_giorno_settimana_it(d),
            "passi": passi
        })
    return righe

def get_recent_runs(garmin, max_activities=150):
    corse = []
    try:
        attivita = garmin.get_activities(0, max_activities) or []
    except Exception:
        attivita = []

    for act in attivita:
        type_key = str(((act.get("activityType") or {}).get("typeKey")) or "").lower()
        if "running" not in type_key:
            continue
        dist_m = to_float_sicuro(act.get("distance"), 0.0)
        dist_km = round(dist_m / 1000.0, 2)
        dur_sec = to_float_sicuro(act.get("duration"), 0.0)
        if dist_km <= 0.05 or dur_sec <= 0:
            continue
        pace_sec_km = dur_sec / dist_km
        start_local = str(act.get("startTimeLocal") or "")
        data_corsa = start_local[:10] if len(start_local) >= 10 else ""
        corse.append({
            "data": data_corsa,
            "ora_inizio": start_local[11:16] if len(start_local) >= 16 else "",
            "titolo": str(act.get("activityName") or "Corsa"),
            "tipo": type_key,
            "distanza_km": dist_km,
            "durata_min": round(dur_sec / 60.0, 1),
            "passo_medio": format_pace(pace_sec_km),
            "fc_media_bpm": to_int_sicuro(act.get("averageHR"), 0),
            "fc_max_bpm": to_int_sicuro(act.get("maxHR"), 0),
            "calorie_kcal": to_int_sicuro(act.get("calories"), 0)
        })
    return corse

def build_today_smart_json(garmin, salute_oggi, passi_7gg, ultime_corse, giornata_conclusa=False):
    oggi_str = get_oggi_it_str()
    now_it = get_now_italia()
    corse_oggi = [c for c in ultime_corse if c.get("data") == oggi_str]
    corsa_oggi_trovata = len(corse_oggi) > 0

    deficit_impostato = to_int_sicuro(st.session_state.get("deficit_oggi_kcal"), 0)
    caricate_base = to_int_sicuro(st.session_state.get("calorie_caricate_oggi_kcal"), 0)
    vino_pranzo = to_int_sicuro(st.session_state.get("vino_pranzo"), 0)
    vino_cena = to_int_sicuro(st.session_state.get("vino_cena"), 0)
    budget_pasti = calcola_budget_pasti_giornaliero(deficit_impostato, caricate_base, vino_pranzo, vino_cena)

    storico_circ = st.session_state.get("storico_circonferenze", [])
    circ_oggi = st.session_state.get("circonferenze_oggi", {})
    delta_circ_kg, dettagli_circ = calcola_delta_peso_da_circonferenze(circ_oggi, storico_circ)

    payload = {
        "data_oggi": oggi_str,
        "giorno_settimana": get_giorno_settimana_it(now_it.date()),
        "ora_attuale_it": now_it.strftime("%H:%M"),
        "fascia_serale": is_fascia_serale(now_it),
        "giornata_conclusa": bool(giornata_conclusa),
        "corsa_oggi_trovata": corsa_oggi_trovata,
        "corse_oggi": corse_oggi,
        "profilo_utente": {
            "eta": 49,
            "altezza_cm": 166,
            "sesso": "M",
            "obiettivo_principale": "perdere peso e ridurre la circonferenza addominale/vita",
            "giorni_corsa": ["Martedì", "Venerdì", "Domenica"],
            "forza_casa": "2 manubri da 14 kg + panca",
            "esclusioni_alimentari": ["carne bianca (pollo, tacchino, coniglio)", "pompelmo"]
        },
        "biometria_e_circonferenze": {
            "peso_oggi_kg": to_float_sicuro(st.session_state.get("peso_oggi_kg"), 0.0),
            "circonferenze_oggi_cm": circ_oggi,
            "delta_peso_stimato_circonferenze_kg": delta_circ_kg,
            "variazioni_circonferenze_cm": dettagli_circ,
            "previsione_peso_domani": st.session_state.get("previsioni_peso", {}).get(
                (now_it.date() + timedelta(days=1)).isoformat()
            )
        },
        "calorie_e_pasti": budget_pasti,
        "salute_oggi": salute_oggi,
        "passi_ultimi_7_giorni": passi_7gg,
        "storico_corse_recenti": ultime_corse[:15]
    }
    return json.dumps(payload, ensure_ascii=False, indent=2), corsa_oggi_trovata

def get_gemini_client():
    api_key = get_secret_or_env("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError("GEMINI_API_KEY non configurata.")
    return genai.Client(api_key=api_key)

def estrai_led_e_testo(risposta_grezza):
    grezzo = str(risposta_grezza or "").strip()
    pulito = re.sub(r"^```(?:json)?\s*|\s*```$", "", grezzo, flags=re.IGNORECASE | re.MULTILINE).strip()

    primo_graffa = pulito.find("{")
    ultimo_graffa = pulito.rfind("}")
    if primo_graffa != -1 and ultimo_graffa != -1 and ultimo_graffa > primo_graffa:
        candidato_json = pulito[primo_graffa : ultimo_graffa + 1]
        try:
            parsed = json.loads(candidato_json)
            if isinstance(parsed, dict):
                led_dim = normalizza_colore_led(parsed.get("led_dimagrimento"))
                led_all = normalizza_colore_led(parsed.get("led_allenamento"))
                term_stress = normalizza_colore_led(parsed.get("termometro_stress"))
                box_post_corsa = str(parsed.get("consiglio_post_corsa") or "NESSUNO").strip()
                testo = str(parsed.get("analisi") or "").strip()
                if testo:
                    return led_dim, led_all, term_stress, box_post_corsa, testo
        except Exception:
            pass

    # Fallback se la risposta non è JSON valido
    led_dim = "grigio"
    led_all = "grigio"
    term_stress = "grigio"
    box_post_corsa = "NESSUNO"
    for line in grezzo.splitlines():
        up = line.upper()
        if "LED_DIMAGRIMENTO" in up:
            led_dim = normalizza_colore_led(line.split(":", 1)[-1])
        elif "LED_ALLENAMENTO" in up:
            led_all = normalizza_colore_led(line.split(":", 1)[-1])
        elif "TERMOMETRO_STRESS" in up:
            term_stress = normalizza_colore_led(line.split(":", 1)[-1])
        elif "CONSIGLIO_POST_CORSA" in up:
            box_post_corsa = line.split(":", 1)[-1].strip() or "NESSUNO"
    return led_dim, led_all, term_stress, box_post_corsa, grezzo

def analyze_complete_day(dati_json_str):
    client = get_gemini_client()
    prompt = f"""Sei un coach pratico di dimagrimento, camminata/corsa e recupero.
Rispondi in italiano semplice, chiaro e diretto, senza termini tecnici superflui.
Rispetta sempre queste regole:
- Priorità: perdita di peso e riduzione giro vita/addome, mantenendo costanza nelle uscite (Mar/Ven/Dom) e nei lavori di forza a casa (manubri 14 kg).
- Mai consigliare carne bianca (pollo, tacchino, coniglio) o pompelmo.
- Se corsa_oggi_trovata è true, includi un consiglio pratico post-corsa/recupero in "consiglio_post_corsa"; altrimenti metti "NESSUNO".

Rispondi ESCLUSIVAMENTE con un oggetto JSON valido con queste chiavi:
{{
  "led_dimagrimento": "verde" | "giallo" | "rosso",
  "led_allenamento": "verde" | "giallo" | "rosso",
  "termometro_stress": "verde" | "giallo" | "rosso",
  "consiglio_post_corsa": "stringa breve o NESSUNO",
  "analisi": "testo strutturato con punti essenziali su dimagrimento, alimentazione/budget pasti e gestione allenamento/recupero"
}}

Dati giornata:
{dati_json_str}
"""
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.35
        )
    )
    raw_text = getattr(resp, "text", "") or ""
    led_dim, led_all, term_stress, box_post_corsa, testo = estrai_led_e_testo(raw_text)
    return {
        "led_dimagrimento": led_dim,
        "led_allenamento": led_all,
        "termometro_stress": term_stress,
        "consiglio_post_corsa": box_post_corsa,
        "testo": testo
    }

def ask_followup_question(domanda_utente, dati_json_str, ultima_analisi_testo):
    client = get_gemini_client()
    prompt = f"""Rispondi in italiano semplice, puntuale e diretto alla domanda dell'utente usando i dati della giornata e l'analisi già svolta.
Non consigliare carne bianca (pollo, tacchino, coniglio) né pompelmo.

Domanda:
{domanda_utente}

Analisi precedente:
{ultima_analisi_testo}

Dati giornata:
{dati_json_str}
"""
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.35
        )
    )
    return (getattr(resp, "text", "") or "").strip()

# ==========================================
# 6. FLUSSO OPERATIVO GIORNALIERO
# ==========================================
def esegui_scarico_e_analisi_oggi(forza_nuova_analisi=True):
    oggi_str = get_oggi_it_str()
    oggi_date = get_now_italia().date()

    garmin = get_garmin_client()
    salute_oggi = get_daily_wellness(garmin, oggi_str)
    passi_7gg = get_last_7_days_steps(garmin)
    ultime_corse = get_recent_runs(garmin, max_activities=150)

    st.session_state["salute_oggi"] = salute_oggi
    st.session_state["passi_7gg"] = passi_7gg
    st.session_state["ultime_corse"] = ultime_corse

    dati_json, corsa_oggi_trovata = build_today_smart_json(
        garmin,
        salute_oggi,
        passi_7gg,
        ultime_corse,
        giornata_conclusa=bool(st.session_state.get("giornata_conclusa"))
    )
    st.session_state["dati_json_correnti"] = dati_json
    st.session_state["corsa_oggi_trovata"] = corsa_oggi_trovata

    if forza_nuova_analisi or not st.session_state.get("ultima_analisi"):
        st.session_state["ultima_analisi"] = analyze_complete_day(dati_json)
        st.session_state["risposta_domanda"] = None

    st.session_state["data_ultimo_scarico"] = oggi_date.isoformat()
    st.session_state["auto_caricato_oggi"] = True
    st.session_state["messaggio_aggiornamento"] = f"Dati aggiornati alle {get_now_italia().strftime('%H:%M')}."

def chiudi_giornata_ora():
    now_chiusura = get_now_italia()
    ora_chiusura_str = now_chiusura.strftime("%H:%M")
    oggi_str = now_chiusura.date().isoformat()

    st.session_state["giornata_conclusa"] = True
    st.session_state["ora_chiusura_giornata"] = ora_chiusura_str

    garmin = get_garmin_client()
    s_oggi = st.session_state.get("salute_oggi") or get_daily_wellness(garmin, oggi_str)
    passi_7gg = st.session_state.get("passi_7gg") or get_last_7_days_steps(garmin)
    ultime_corse = st.session_state.get("ultime_corse") or get_recent_runs(garmin, max_activities=150)

    dati_notte_json, corsa_oggi_trovata = build_today_smart_json(
        garmin,
        s_oggi,
        passi_7gg,
        ultime_corse,
        giornata_conclusa=True
    )
    st.session_state["salute_oggi"] = s_oggi
    st.session_state["passi_7gg"] = passi_7gg
    st.session_state["ultime_corse"] = ultime_corse
    st.session_state["corsa_oggi_trovata"] = corsa_oggi_trovata
    st.session_state["dati_json_correnti"] = dati_notte_json

    salva_previsione_peso_per_domani()

    st.session_state["ultima_analisi"] = analyze_complete_day(dati_notte_json)
    st.session_state["risposta_domanda"] = None
    st.session_state["messaggio_aggiornamento"] = f"Giornata chiusa alle {ora_chiusura_str}."

def avvia_app():
    oggi_str = get_oggi_it_str()

    if "inizializzato" not in st.session_state:
        dati_gist = carica_stato_remoto_gist(force_reload=False)
        st.session_state["previsioni_peso"] = dati_gist.get("previsioni_peso") or {}
        st.session_state["storico_circonferenze"] = dati_gist.get("storico_circonferenze") or []

        conclusa_data = str(dati_gist.get("giornata_conclusa_data") or "")
        st.session_state["giornata_conclusa"] = (conclusa_data == oggi_str)
        st.session_state["ora_chiusura_giornata"] = str(dati_gist.get("ora_chiusura_giornata") or "") if conclusa_data == oggi_str else ""

        st.session_state["peso_oggi_kg"] = 0.0
        st.session_state["deficit_oggi_kcal"] = 0
        st.session_state["calorie_caricate_oggi_kcal"] = 0
        st.session_state["vino_pranzo"] = 0
        st.session_state["vino_cena"] = 0
        st.session_state["circonferenze_oggi"] = {}
        st.session_state["salute_oggi"] = None
        st.session_state["passi_7gg"] = []
        st.session_state["ultime_corse"] = []
        st.session_state["dati_json_correnti"] = ""
        st.session_state["ultima_analisi"] = None
        st.session_state["risposta_domanda"] = None
        st.session_state["corsa_oggi_trovata"] = False
        st.session_state["messaggio_aggiornamento"] = ""
        st.session_state["auto_caricato_oggi"] = False
        st.session_state["inizializzato"] = True

    if st.session_state.get("data_ultimo_scarico") != oggi_str:
        st.session_state["auto_caricato_oggi"] = False

    if not st.session_state.get("auto_caricato_oggi"):
        try:
            with st.spinner("Scaricamento dati Garmin e analisi iniziale..."):
                esegui_scarico_e_analisi_oggi(forza_nuova_analisi=True)
            st.rerun()
        except Exception as e:
            st.session_state["auto_caricato_oggi"] = True
            st.warning(f"Avvio automatico in modalità parziale: {e}")

# ==========================================
# 7. COMPONENTI UI
# ==========================================
def render_header_e_controlli():
    now_it = get_now_italia()
    oggi_str = now_it.date().isoformat()
    giorno_it = get_giorno_settimana_it(now_it.date())
    tipo_giorno = "Giorno corsa" if is_giorno_corsa(now_it.date()) else "Giorno recupero/forza"

    st.markdown(f"### 🏃‍♂️ Coach Corsa & Dimagrimento")
    st.caption(f"{giorno_it} {oggi_str} · {now_it.strftime('%H:%M')} · {tipo_giorno}")

    if st.session_state.get("messaggio_aggiornamento"):
        st.success(st.session_state["messaggio_aggiornamento"])
        st.session_state["messaggio_aggiornamento"] = ""

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("🔄 Aggiorna ora", key="btn_aggiorna_ora"):
            try:
                with st.spinner("Aggiornamento dati e analisi..."):
                    esegui_scarico_e_analisi_oggi(forza_nuova_analisi=True)
                st.rerun()
            except Exception as e:
                st.error(f"Errore aggiornamento: {e}")
    with c2:
        if st.button("🌙 Chiudi giornata", key="btn_chiudi_giornata"):
            try:
                with st.spinner("Chiusura giornata e calcolo previsione..."):
                    chiudi_giornata_ora()
                st.rerun()
            except Exception as e:
                st.error(f"Errore chiusura giornata: {e}")
    with c3:
        if st.button("☁️ Ricarica Gist", key="btn_ricarica_gist"):
            dati_gist = carica_stato_remoto_gist(force_reload=True)
            st.session_state["previsioni_peso"] = dati_gist.get("previsioni_peso") or {}
            st.session_state["storico_circonferenze"] = dati_gist.get("storico_circonferenze") or []
            st.session_state["messaggio_aggiornamento"] = "Stato ricaricato da Gist."
            st.rerun()

def render_semaforo_e_post_corsa(analisi):
    if not analisi:
        return

    palette = COLORE_CHIARO
    stati = [
        ("Dimagrimento", analisi.get("led_dimagrimento", "grigio")),
        ("Allenamento", analisi.get("led_allenamento", "grigio")),
        ("Stress / Recupero", analisi.get("termometro_stress", "grigio")),
    ]

    html_items = []
    for etichetta, colore in stati:
        c_hex = palette.get(colore, palette["grigio"])
        html_items.append(f"""
        <div class="semaforo-box">
            <div class="led-dot" style="background:{c_hex}; color:{c_hex};"></div>
            <div>
                <div class="led-label">{etichetta}</div>
                <div class="led-state">{colore.capitalize()}</div>
            </div>
        </div>
        """)

    st.markdown(f"""
    <div class="dashboard-card">
        <div class="dashboard-title">Stato Giornaliero</div>
        <div class="semaforo-grid">{''.join(html_items)}</div>
    </div>
    """, unsafe_allow_html=True)

    consiglio_post = str(analisi.get("consiglio_post_corsa") or "").strip()
    if consiglio_post and consiglio_post.upper() != "NESSUNO":
        st.markdown(f"""
        <div class="callout-post-corsa">
            <strong>👟 Post-corsa:</strong> {consiglio_post}
        </div>
        """, unsafe_allow_html=True)

def render_dashboard_kpi():
    salute = st.session_state.get("salute_oggi") or {}
    passi = to_int_sicuro(salute.get("passi"), 0)
    cal_att = to_int_sicuro(salute.get("calorie_attive_kcal"), 0)
    fc_rip = salute.get("fc_riposo_bpm", "N/D")
    sonno_score = salute.get("punteggio_sonno", "N/D")
    sonno_ore = salute.get("durata_sonno_ore", "N/D")
    bb_max = salute.get("body_battery_max", "N/D")

    deficit = to_int_sicuro(st.session_state.get("deficit_oggi_kcal"), 0)
    caricate = to_int_sicuro(st.session_state.get("calorie_caricate_oggi_kcal"), 0)
    vino_p = to_int_sicuro(st.session_state.get("vino_pranzo"), 0)
    vino_c = to_int_sicuro(st.session_state.get("vino_cena"), 0)
    budget = calcola_budget_pasti_giornaliero(deficit, caricate, vino_p, vino_c)

    p_oggi = to_float_sicuro(st.session_state.get("peso_oggi_kg"), 0.0)
    domani_str = (get_now_italia().date() + timedelta(days=1)).isoformat()
    prev_domani = st.session_state.get("previsioni_peso", {}).get(domani_str)
    prev_str = f"{prev_domani['peso_previsto_domani_kg']} kg" if prev_domani else "N/D"

    st.markdown(f"""
    <div class="dashboard-card">
        <div class="dashboard-title">Benessere, Calorie & Peso</div>
        <div class="kpi-grid">
            <div class="kpi-box">
                <div class="kpi-label">Passi oggi</div>
                <div class="kpi-value">{passi:,}</div>
                <div class="kpi-sub">Attive: {cal_att} kcal</div>
            </div>
            <div class="kpi-box">
                <div class="kpi-label">Sonno & FC riposo</div>
                <div class="kpi-value">{sonno_score} / 100</div>
                <div class="kpi-sub">{sonno_ore} h · FC {fc_rip} bpm</div>
            </div>
            <div class="kpi-box">
                <div class="kpi-label">Body Battery max</div>
                <div class="kpi-value">{bb_max}</div>
                <div class="kpi-sub">Saldo 1600: {budget['contatore_calorie']['saldo_rispetto_1600_kcal']} kcal</div>
            </div>
        </div>
        <div class="kpi-grid-2" style="margin-top:10px;">
            <div class="kpi-box">
                <div class="kpi-label">Budget cibo netto</div>
                <div class="kpi-value">{budget['budget_cibo_netto_kcal']} kcal</div>
                <div class="kpi-sub">Pranzo ~{budget['target_pranzo_kcal']} · Cena ~{budget['target_cena_kcal']}</div>
            </div>
            <div class="kpi-box">
                <div class="kpi-label">Peso oggi / Prev. domani</div>
                <div class="kpi-value">{f"{p_oggi:.1f} kg" if p_oggi > 0 else "Non inserito"}</div>
                <div class="kpi-sub">Domani: {prev_str}</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_form_dati_giornalieri():
    with st.expander("📝 Inserisci peso, deficit, calorie e vino di oggi", expanded=False):
        with st.form("form_giornata_dati"):
            c1, c2 = st.columns(2)
            with c1:
                peso_val = st.number_input(
                    "Peso stamattina (kg)",
                    min_value=0.0,
                    max_value=200.0,
                    step=0.1,
                    value=float(st.session_state.get("peso_oggi_kg") or 0.0)
                )
                deficit_val = st.number_input(
                    "Deficit impostato oggi (kcal)",
                    min_value=0,
                    max_value=5000,
                    step=50,
                    value=int(st.session_state.get("deficit_oggi_kcal") or 0)
                )
            with c2:
                caricate_val = st.number_input(
                    "Calorie extra / caricate oggi (kcal)",
                    min_value=0,
                    max_value=5000,
                    step=50,
                    value=int(st.session_state.get("calorie_caricate_oggi_kcal") or 0)
                )
                v_pranzo = st.number_input(
                    "Bicchieri vino a pranzo",
                    min_value=0,
                    max_value=10,
                    step=1,
                    value=int(st.session_state.get("vino_pranzo") or 0)
                )
                v_cena = st.number_input(
                    "Bicchieri vino a cena",
                    min_value=0,
                    max_value=10,
                    step=1,
                    value=int(st.session_state.get("vino_cena") or 0)
                )

            st.caption("Circonferenze opzionali (cm)")
            cc1, cc2, cc3, cc4 = st.columns(4)
            circ_curr = st.session_state.get("circonferenze_oggi", {})
            with cc1:
                collo = st.number_input("Collo", min_value=0.0, max_value=80.0, step=0.5, value=float(circ_curr.get("collo_cm") or 0.0))
            with cc2:
                vita = st.number_input("Vita", min_value=0.0, max_value=180.0, step=0.5, value=float(circ_curr.get("vita_cm") or 0.0))
            with cc3:
                addome = st.number_input("Addome", min_value=0.0, max_value=180.0, step=0.5, value=float(circ_curr.get("addome_cm") or 0.0))
            with cc4:
                fianchi = st.number_input("Fianchi", min_value=0.0, max_value=180.0, step=0.5, value=float(circ_curr.get("fianchi_cm") or 0.0))

            aggiorna_subito_ia = st.checkbox("Rigenera analisi IA dopo il salvataggio", value=True)
            submitted = st.form_submit_button("💾 Salva dati giornalieri")

            if submitted:
                st.session_state["peso_oggi_kg"] = float(peso_val)
                st.session_state["deficit_oggi_kcal"] = int(deficit_val)
                st.session_state["calorie_caricate_oggi_kcal"] = int(caricate_val)
                st.session_state["vino_pranzo"] = int(v_pranzo)
                st.session_state["vino_cena"] = int(v_cena)

                nuove_circ = {
                    "collo_cm": float(collo),
                    "vita_cm": float(vita),
                    "addome_cm": float(addome),
                    "fianchi_cm": float(fianchi)
                }
                st.session_state["circonferenze_oggi"] = nuove_circ

                if any(v > 0 for v in nuove_circ.values()):
                    storico = list(st.session_state.get("storico_circonferenze", []))
                    storico.append({"data": get_oggi_it_str(), **nuove_circ})
                    st.session_state["storico_circonferenze"] = storico[-30:]

                salva_previsione_peso_per_domani()

                garmin = get_garmin_client()
                s_oggi = st.session_state.get("salute_oggi") or get_daily_wellness(garmin, get_oggi_it_str())
                passi_7gg = st.session_state.get("passi_7gg") or get_last_7_days_steps(garmin)
                ultime_corse = st.session_state.get("ultime_corse") or get_recent_runs(garmin, max_activities=150)
                dati_json, corsa_trovata = build_today_smart_json(
                    garmin, s_oggi, passi_7gg, ultime_corse,
                    giornata_conclusa=bool(st.session_state.get("giornata_conclusa"))
                )
                st.session_state["dati_json_correnti"] = dati_json
                st.session_state["corsa_oggi_trovata"] = corsa_trovata

                if aggiorna_subito_ia:
                    with st.spinner("Aggiornamento analisi IA..."):
                        st.session_state["ultima_analisi"] = analyze_complete_day(dati_json)
                        st.session_state["risposta_domanda"] = None

                st.session_state["messaggio_aggiornamento"] = "Dati giornalieri salvati."
                st.rerun()

def render_analisi_e_domanda():
    analisi = st.session_state.get("ultima_analisi")
    if analisi:
        st.markdown('<div class="dashboard-card"><div class="dashboard-title">Analisi del Giorno</div>', unsafe_allow_html=True)
        st.markdown(analisi.get("testo") or "")
        st.markdown("</div>", unsafe_allow_html=True)

    with st.form("form_domanda_coach"):
        domanda = st.text_input("Fai una domanda rapida al coach", placeholder="Es. Come gestire la cena o il recupero di domani?")
        invia_domanda = st.form_submit_button("💬 Chiedi al coach")
        if invia_domanda and domanda.strip():
            dati_json = st.session_state.get("dati_json_correnti") or "{}"
            testo_prec = (analisi or {}).get("testo") or ""
            try:
                with st.spinner("Risposta in corso..."):
                    risp = ask_followup_question(domanda.strip(), dati_json, testo_prec)
                st.session_state["risposta_domanda"] = risp
            except Exception as e:
                st.error(f"Errore domanda: {e}")

    if st.session_state.get("risposta_domanda"):
        st.info(st.session_state["risposta_domanda"])

def render_storico_corse_e_passi():
    with st.expander("📊 Ultimi 7 giorni passi e ultime corse Garmin", expanded=False):
        passi_7gg = st.session_state.get("passi_7gg") or []
        if passi_7gg:
            st.markdown("**Passi ultimi 7 giorni**")
            st.dataframe(passi_7gg, use_container_width=True, hide_index=True)

        corse = st.session_state.get("ultime_corse") or []
        if corse:
            st.markdown("**Ultime corse registrate**")
            st.dataframe(corse[:10], use_container_width=True, hide_index=True)

# ==========================================
# 8. MAIN
# ==========================================
def main():
    avvia_app()
    render_header_e_controlli()

    if st.session_state.get("_gist_ultimo_errore"):
        st.caption(f"Nota persistenza: {st.session_state['_gist_ultimo_errore']}")

    analisi = st.session_state.get("ultima_analisi")
    render_semaforo_e_post_corsa(analisi)
    render_dashboard_kpi()
    render_form_dati_giornalieri()
    render_analisi_e_domanda()
    render_storico_corse_e_passi()

if __name__ == "__main__":
    main()
