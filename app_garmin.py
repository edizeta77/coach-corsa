import os
import json
import math
import hmac
import traceback
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import urllib.request
import streamlit as st
from garminconnect import Garmin
from google import genai

st.set_page_config(page_title="Il mio diario atletico", page_icon="⚖️", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

html, body, .stApp, .main, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background: #f1f5f9 !important;
    color: #0f172a !important;
    color-scheme: light !important;
}
[data-testid="stAppViewContainer"] {
    overflow-x: clip !important;
}
footer {
    visibility: hidden !important;
    height: 0 !important;
}

.block-container {
    padding-top: 3.2rem !important;
    padding-bottom: 3.0rem !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
    max-width: 780px !important;
}

[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] strong,
[data-testid="stMarkdownContainer"] b,
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
[data-testid="stCheckbox"] label,
[data-testid="stCheckbox"] span,
label, .stCaption, [data-testid="stCaptionContainer"] {
    color: #0f172a !important;
    opacity: 1 !important;
    overflow: visible !important;
    white-space: normal !important;
}

[data-testid="stForm"] {
    background: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 16px !important;
    padding: 10px 12px !important;
    margin-bottom: 6px !important;
    overflow: visible !important;
}

[data-testid="stCheckbox"] {
    margin-top: -4px !important;
}

.vs-btn-spacer {
    height: 26px;
    display: block;
}

div[data-baseweb="input"],
div[data-baseweb="base-input"],
textarea {
    background-color: #f8fafc !important;
    border: 1px solid #94a3b8 !important;
    border-radius: 12px !important;
    color: #0f172a !important;
}
div[data-baseweb="input"],
div[data-baseweb="base-input"] {
    min-height: 40px !important;
}
div[data-baseweb="input"] input,
div[data-baseweb="base-input"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background-color: #f8fafc !important;
    color: #0f172a !important;
    -webkit-text-fill-color: #0f172a !important;
    font-weight: 600 !important;
    opacity: 1 !important;
    padding: 6px 8px !important;
}
[data-testid="stNumberInput"] button {
    background-color: #e2e8f0 !important;
    color: #0f172a !important;
    border-color: #94a3b8 !important;
    touch-action: manipulation !important;
}
[data-testid="stNumberInput"] button svg,
[data-testid="stNumberInput"] button path {
    fill: #0f172a !important;
    color: #0f172a !important;
}

[data-testid="stAlert"],
[data-testid="stAlert"] > div,
[data-testid="stAlert"] p {
    background-color: #ffffff !important;
    color: #0f172a !important;
    border: 1px solid #94a3b8 !important;
    border-left: 5px solid #059669 !important;
    border-radius: 14px !important;
    opacity: 1 !important;
}

.vs-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 16px;
    padding: 13px 15px;
    margin: 6px 0 8px 0;
    box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}
.vs-card-title {
    font-size: 14.5px;
    font-weight: 800;
    color: #0f172a !important;
    margin-bottom: 6px;
}
.vs-device-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 16px;
    padding: 12px 14px;
    box-shadow: 0 3px 10px rgba(15, 23, 42, 0.04);
}
.vs-device-gm { border-top: 4px solid #059669; }
.vs-device-hw { border-top: 4px solid #4f46e5; }
.vs-device-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 14px;
    font-weight: 800;
    margin-bottom: 6px;
}
.vs-device-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    font-size: 12.5px;
    padding: 4px 0;
    border-bottom: 1px dashed #e2e8f0;
}
.vs-device-row:last-child { border-bottom: none; }

.vs-hw-meter {
    background: #f8fafc;
    border: 1px solid #c7d2fe;
    border-radius: 14px;
    padding: 9px 11px;
    margin: 6px 0 6px 0;
}
.vs-hw-meter-row {
    display: flex;
    justify-content: space-between;
    font-size: 11.5px;
    font-weight: 800;
    color: #312e81 !important;
    margin-bottom: 4px;
}
.vs-hw-track {
    width: 100%;
    height: 8px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin-bottom: 7px;
}
.vs-hw-track:last-child { margin-bottom: 0; }
.vs-hw-fill-cal {
    height: 100%;
    background: linear-gradient(90deg, #4f46e5, #06b6d4);
    border-radius: 999px;
}
.vs-hw-fill-str {
    height: 100%;
    background: linear-gradient(90deg, #10b981, #f59e0b, #ef4444);
    border-radius: 999px;
}

.vs-card-dark {
    background: linear-gradient(145deg, #0f172a 0%, #064e3b 100%);
    color: #f8fafc !important;
    border-radius: 16px;
    padding: 12px 14px;
    margin: 6px 0 8px 0;
    box-shadow: 0 6px 16px rgba(15, 23, 42, 0.14);
}
.vs-eyebrow {
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #a7f3d0 !important;
}
.vs-big-num {
    font-size: 28px;
    font-weight: 800;
    line-height: 1.15;
    color: #ffffff !important;
    margin-top: 2px;
}
.vs-pill-dark {
    display: inline-block;
    background: rgba(255,255,255,0.18);
    color: #ffffff !important;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 999px;
    margin-left: 6px;
    vertical-align: middle;
}
.vs-sub-dark {
    font-size: 11.5px;
    color: #e2e8f0 !important;
    margin-top: 4px;
}
.vs-learn-pill {
    font-size: 11px;
    color: #a7f3d0 !important;
    margin-top: 5px;
    font-weight: 700;
}

.vs-split-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 16px;
    padding: 11px 13px;
    margin: 6px 0 8px 0;
}
.vs-bar-track {
    width: 100%;
    height: 11px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 5px;
}
.vs-bar-fill-rit {
    height: 100%;
    background: linear-gradient(90deg, #06b6d4, #6d28d9);
    border-radius: 999px;
}
.vs-bar-fill-fat {
    height: 100%;
    background: linear-gradient(90deg, #f59e0b, #dc2626);
    border-radius: 999px;
}
.vs-rec-divider {
    border-top: 1px dashed #cbd5e1;
    margin: 10px 0 9px 0;
}
.vs-rec-track {
    position: relative;
    width: 100%;
    height: 12px;
    border-radius: 999px;
    margin-top: 6px;
    background: linear-gradient(90deg, #dc2626 0%, #f59e0b 48%, #059669 100%);
}
.vs-rec-mask {
    position: absolute;
    right: 0;
    top: 0;
    height: 100%;
    background: rgba(226, 232, 240, 0.85);
}
.vs-rec-marker {
    position: absolute;
    top: -3px;
    width: 12px;
    height: 18px;
    background: #0f172a;
    border: 2px solid #ffffff;
    border-radius: 5px;
}
.vs-rec-pill {
    font-size: 11px;
    font-weight: 800;
    padding: 2px 8px;
    border-radius: 999px;
    white-space: nowrap;
}

.vs-learn-box {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #047857;
    border-radius: 12px;
    padding: 9px 11px;
    margin: 8px 0;
    font-size: 12px;
    line-height: 1.45;
    color: #0f172a !important;
}
.vs-learn-title {
    font-size: 12px;
    font-weight: 800;
    color: #065f46 !important;
    margin-bottom: 4px;
}

.vs-avg-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    margin: 8px 0 10px 0;
}
.vs-avg-card {
    background: #f8fafc;
    border: 1.5px solid #cbd5e1;
    border-radius: 14px;
    padding: 9px 8px;
    text-align: center;
}
.vs-avg-card-active {
    background: #ecfdf5;
    border-color: #059669;
    box-shadow: 0 2px 8px rgba(5, 150, 105, 0.14);
}
.vs-avg-lbl {
    font-size: 10.5px;
    font-weight: 800;
    text-transform: uppercase;
    color: #475569 !important;
}
.vs-avg-val {
    font-size: 19px;
    font-weight: 800;
    color: #0f172a !important;
    margin: 3px 0;
}
.vs-avg-diff {
    display: inline-block;
    font-size: 11px;
    font-weight: 800;
    padding: 2px 8px;
    border-radius: 999px;
    margin-bottom: 3px;
}
.vs-avg-sub {
    font-size: 10px;
    color: #64748b !important;
    font-weight: 600;
}
.vs-chart-box {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 14px;
    padding: 10px 12px 8px 12px;
    margin-top: 6px;
}
.vs-chart-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 11px;
    font-weight: 700;
    color: #334155 !important;
    margin-bottom: 6px;
}
.vs-legend-item {
    display: inline-flex;
    align-items: center;
    gap: 5px;
}
.vs-legend-dot {
    width: 10px;
    height: 10px;
    border-radius: 999px;
    display: inline-block;
}
.vs-chart-meta {
    font-size: 11px;
    color: #475569 !important;
    font-weight: 600;
    margin-top: 6px;
    text-align: center;
}

.vs-grid-3 {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    text-align: center;
}
.vs-grid-4 {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 6px;
    text-align: center;
}
.vs-stat-lbl {
    font-size: 10.5px;
    font-weight: 800;
    text-transform: uppercase;
    color: #475569 !important;
}
.vs-stat-val {
    font-size: 23px;
    font-weight: 800;
    color: #0f172a !important;
    margin-top: 2px;
}
.vs-stat-val-green { color: #047857 !important; }
.vs-report-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 6px;
    border-bottom: 1px solid #e2e8f0;
    font-size: 12.5px;
    gap: 6px;
    flex-wrap: wrap;
}
.vs-report-row:last-child { border-bottom: none; }
.vs-close-box {
    background: #ecfdf5;
    border: 1.5px solid #6ee7b7;
    border-left: 6px solid #065f46;
    border-radius: 14px;
    padding: 11px 13px;
    margin: 8px 0;
    font-size: 13px;
    font-weight: 700;
    color: #0f172a !important;
}
div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
    width: 100%;
    min-height: 42px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 14px;
    touch-action: manipulation !important;
    background: #0f172a !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    border: none !important;
}
div.stButton > button[kind="primary"],
div[data-testid="stFormSubmitButton"] > button[kind="primary"],
div[data-testid="stFormSubmitButton"] > button[kind="primaryFormSubmit"] {
    background: #047857 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}

/* --- OTTIMIZZAZIONI SMARTPHONE --- */
@media (max-width: 640px) {
    .block-container {
        padding-top: 3.4rem !important;
        padding-bottom: 4.5rem !important;
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
        max-width: 100% !important;
    }
    [data-testid="stVerticalBlock"] {
        gap: 0.45rem !important;
    }
    div[data-testid="stForm"] {
        padding: 9px 10px !important;
        margin-bottom: 2px !important;
        border-radius: 14px !important;
    }
    div[data-testid="stForm"] [data-testid="stVerticalBlock"] {
        gap: 0.35rem !important;
    }
    .vs-btn-spacer {
        display: none !important;
    }
    .vs-sync-gap {
        height: 4px !important;
    }
    div[data-baseweb="input"],
    div[data-baseweb="base-input"] {
        min-height: 44px !important;
    }
    div[data-baseweb="input"] input,
    div[data-baseweb="base-input"] input,
    [data-testid="stNumberInput"] input,
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea {
        font-size: 16px !important;
        padding: 6px 8px !important;
    }
    [data-testid="stNumberInput"] button {
        width: 34px !important;
        min-width: 34px !important;
        padding: 0 !important;
    }
    div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
        min-height: 44px !important;
        font-size: 14.5px !important;
    }
    .vs-card, .vs-device-card, .vs-split-card, .vs-card-dark {
        padding: 11px 12px !important;
        border-radius: 14px !important;
    }
    .vs-card-title {
        font-size: 14px !important;
    }
    .vs-big-num {
        font-size: 25px !important;
    }
    .vs-stat-lbl {
        font-size: 9.5px !important;
    }
    .vs-stat-val {
        font-size: 19px !important;
    }
    .vs-grid-3 {
        gap: 4px !important;
    }
    .vs-grid-4 {
        gap: 4px !important;
    }
    .vs-avg-grid {
        grid-template-columns: repeat(2, 1fr);
        gap: 6px;
    }
    .vs-avg-val {
        font-size: 17.5px;
    }
    .vs-device-row {
        font-size: 12px !important;
    }
    .vs-report-row {
        flex-direction: column;
        align-items: flex-start;
        gap: 2px;
        font-size: 12px;
    }
}
</style>
""", unsafe_allow_html=True)

TZ_ITALIA = ZoneInfo("Europe/Rome")
DATA_START_MEDIE = datetime(2027, 1, 1).date()
TETTO_KCAL = 1600
DEFICIT_DEFAULT = 2000
KCAL_VINO = 100
ALTEZZA_CM = 166.0
ETA_ATLETA = 49
PESO_TARGET = 75.0
SOGLIA_STRESS_ATTENZIONE = 38
SOGLIA_STRESS_CRITICA = 45
SOGLIA_BB_ATTENZIONE = 45
SOGLIA_BB_CRITICA = 30

# Parametri apprendimento personale del corpo
GIORNI_FINESTRA_APPRENDIMENTO = 21
GIORNI_FINESTRA_FATTORI = 30
HALF_LIFE_GIORNI = 10.0
CAP_SCARTO_APPRENDIMENTO = 0.45
SOGLIA_ANOMALIA_KG = 0.70
CAP_CORREZIONE_KG = 0.25
MIN_CAMPIONI_FATTORI = 4
MIN_CAMPIONI_METABOLICO = 14

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"
HUAWEI_FILE = "huawei_manuale.json"
DEFICIT_FILE = "deficit_giornaliero.json"
CORSE_FILE = "corse_recenti.json"
RECUPERO_GM_FILE = "recupero_garmin.json"
GIST_FILENAME = "diario_atletico_stato.json"

GIST_ID = str(st.secrets.get("GIST_ID", "") or "").strip()
GITHUB_TOKEN = str(st.secrets.get("GITHUB_TOKEN", "") or "").strip()
GARMIN_EMAIL = st.secrets.get("GARMIN_EMAIL", "")
GARMIN_PASSWORD = st.secrets.get("GARMIN_PASSWORD", "")
GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "")

PROFILO_UTENTE = """
- Uomo, 49 anni, 166 cm, obiettivo 75,00 kg e riduzione girovita (addome/vita).
- Analisi recenti (17/11/2026): LDL 127 mg/dl, Colesterolo totale 196, HDL 60, Trigliceridi 74, Glicemia 100 mg/dl.
- Tetto massimo 1600 kcal/giorno; vino ~100 kcal/bicchiere. Privilegia fibre, verdure, legumi, olio EVO a crudo, pesce, uova.
- Regola assoluta: non menzionare mai carne bianca né dire che non la mangia. Prima delle 12:00 se vino=0 non citare l'assenza di vino.
- Non assecondare mai: diretto, schietto, senza termini tecnici.
"""


def now_it():
    return datetime.now(TZ_ITALIA)


def ts_it(dt=None):
    ref = dt or now_it()
    return ref.astimezone(TZ_ITALIA).strftime("%Y-%m-%d %H:%M")


def parse_dt_it(s):
    if not s:
        return None
    testo = str(s).replace("T", " ").replace("Z", "").strip()[:19]
    try:
        return datetime.strptime(testo, "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ_ITALIA)
    except Exception:
        try:
            return datetime.strptime(testo[:16], "%Y-%m-%d %H:%M").replace(tzinfo=TZ_ITALIA)
        except Exception:
            return None


def giorni_da_data(data_str):
    if not data_str:
        return None
    try:
        d = datetime.fromisoformat(str(data_str)[:10]).date()
        return (now_it().date() - d).days
    except Exception:
        return None


def formatta_ore_minuti(ore_float):
    tot_min = max(0, int(round(float(ore_float) * 60.0)))
    h = tot_min // 60
    m = tot_min % 60
    if m == 0:
        return f"{h}h"
    return f"{h}h {m:02d}m"


def to_float(v, default=None):
    try:
        if v is None or v == "" or v == "N/D":
            return default
        x = float(v)
        return default if (math.isnan(x) or math.isinf(x)) else x
    except Exception:
        return default


def to_int(v, default=0):
    x = to_float(v, None)
    return default if x is None else int(round(x))


def sanifica_stress(v):
    x = to_float(v, None)
    if x is None or x < 0 or x > 100:
        return None
    return int(round(x))


def sanifica_bb(v):
    x = to_float(v, None)
    if x is None or x < 0 or x > 100:
        return None
    return int(round(x))


def calcola_massa_grassa(peso_kg):
    p = to_float(peso_kg, None)
    if not p or p <= 0:
        return None
    bmi = p / ((ALTEZZA_CM / 100.0) ** 2)
    bf = (1.20 * bmi) + (0.23 * ETA_ATLETA) - 10.8 - 5.4
    return round(bf, 1) if 3.0 <= bf <= 65.0 else None


def verifica_accesso():
    if st.session_state.get("autenticato"):
        return True

    chiave = str(st.secrets.get("DEVICE_UNLOCK_KEY", "") or "").strip()
    raw_param = st.query_params.get("dispositivo", "")
    if isinstance(raw_param, list):
        raw_param = raw_param[0] if raw_param else ""
    param_str = str(raw_param or "").strip()

    if chiave and param_str and hmac.compare_digest(param_str, chiave):
        st.session_state["autenticato"] = True
        st.query_params["dispositivo"] = param_str
        return True

    st.markdown(
        '<div class="vs-card">'
        '<div class="vs-card-title">Accesso al diario atletico</div>'
        '<div style="font-size:13px;color:#475569;">Inserisci la password per entrare.</div>'
        '</div>',
        unsafe_allow_html=True
    )

    with st.form("login_form"):
        pwd = st.text_input("Password", type="password", placeholder="Digita la password")
        if st.form_submit_button("Entra", type="primary"):
            app_pwd = str(st.secrets.get("APP_PASSWORD", "") or "").strip()
            if app_pwd and hmac.compare_digest(str(pwd or "").strip(), app_pwd):
                st.session_state["autenticato"] = True
                if chiave:
                    st.query_params["dispositivo"] = chiave
                st.rerun()
            st.error("Password errata.")

    if not chiave:
        st.caption("Nota: DEVICE_UNLOCK_KEY non è impostata nei Secrets di Streamlit Cloud.")
    elif not param_str:
        st.caption("Suggerimento: salva il segnalibro con ?dispositivo=TUA_CHIAVE alla fine dell'URL.")
    else:
        st.caption("Il parametro ?dispositivo= presente nell'URL non corrisponde a DEVICE_UNLOCK_KEY nei Secrets.")
    return False


if not verifica_accesso():
    st.stop()


def gist_ok():
    return bool(GIST_ID and GITHUB_TOKEN)


def carica_gist(forza=False):
    if not gist_ok():
        return {}
    if not forza and isinstance(st.session_state.get("_gist_cache"), dict):
        return st.session_state["_gist_cache"]
    req = urllib.request.Request(
        f"https://api.github.com/gists/{GIST_ID}",
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "DiarioAtletico"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            payload = json.loads(r.read().decode("utf-8"))
            files = payload.get("files") or {}
            fobj = files.get(GIST_FILENAME) or (next(iter(files.values())) if files else {})
            data = json.loads((fobj or {}).get("content") or "{}")
            if isinstance(data, dict):
                st.session_state["_gist_cache"] = data
                return data
    except Exception:
        pass
    return st.session_state.get("_gist_cache") or {}


def salva_gist(patch):
    remoto = carica_gist(forza=True) or {}
    locale = st.session_state.get("_gist_cache") or {}
    base = dict(remoto) if remoto else dict(locale)

    for k in ("storico_huawei", "previsioni", "storico_stress_peso"):
        merged = {}
        if isinstance(base.get(k), dict):
            merged.update(base[k])
        if isinstance(locale.get(k), dict):
            merged.update(locale[k])
        if isinstance(patch.get(k), dict):
            merged.update(patch[k])
        if merged:
            base[k] = merged

    for k, v in patch.items():
        if k not in ("storico_huawei", "previsioni", "storico_stress_peso"):
            base[k] = v

    base["_gist_rev"] = to_int(base.get("_gist_rev"), 0) + 1
    base["ultimo_aggiornamento"] = ts_it()
    st.session_state["_gist_cache"] = base

    if not gist_ok():
        return
    req = urllib.request.Request(
        f"https://api.github.com/gists/{GIST_ID}",
        data=json.dumps({"files": {GIST_FILENAME: {"content": json.dumps(base, indent=2, ensure_ascii=False)}}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "DiarioAtletico"
        },
        method="PATCH"
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            r.read()
    except Exception:
        st.session_state["_gist_sync_warn"] = "Salvataggio locale OK, sincronizzazione Gist in attesa."


def init_stato_da_gist():
    if st.session_state.get("_gist_init"):
        return
    st.session_state["_gist_init"] = True
    g = carica_gist(forza=True)
    if isinstance(g.get("misure"), list) and g["misure"]:
        st.session_state["misure"] = g["misure"]
    if g.get("deficit") is not None:
        st.session_state["deficit"] = max(0, to_int(g["deficit"], DEFICIT_DEFAULT))
    oggi = now_it().date().isoformat()
    if isinstance(g.get("storico_huawei"), dict):
        st.session_state["storico_huawei"] = g["storico_huawei"]
    hw = g.get("huawei")
    if isinstance(hw, dict) and hw.get("data") == oggi:
        st.session_state["huawei"] = hw
    gm_g = g.get("garmin_oggi")
    if isinstance(gm_g, dict) and gm_g.get("data") == oggi:
        st.session_state["garmin_oggi"] = gm_g
    if isinstance(g.get("corse_recenti"), list):
        st.session_state["corse_recenti"] = g["corse_recenti"]
    if isinstance(g.get("recupero_garmin_manuale"), dict):
        st.session_state["recupero_garmin_manuale"] = g["recupero_garmin_manuale"]
    if isinstance(g.get("previsioni"), dict):
        st.session_state["previsioni"] = g["previsioni"]
    if isinstance(g.get("storico_stress_peso"), dict):
        st.session_state["storico_stress_peso"] = g["storico_stress_peso"]
    chiusura = g.get("chiusura_giornata")
    if isinstance(chiusura, dict) and chiusura.get("data") == oggi:
        st.session_state["giornata_conclusa"] = bool(chiusura.get("attiva"))
        st.session_state["ora_chiusura"] = chiusura.get("ora")


init_stato_da_gist()


def get_deficit():
    if "deficit" in st.session_state:
        return max(0, to_int(st.session_state["deficit"], DEFICIT_DEFAULT))
    if os.path.exists(DEFICIT_FILE):
        try:
            d = json.load(open(DEFICIT_FILE, encoding="utf-8"))
            val = max(0, to_int(d.get("deficit"), DEFICIT_DEFAULT))
            st.session_state["deficit"] = val
            return val
        except Exception:
            pass
    return DEFICIT_DEFAULT


def set_deficit(val):
    val = max(0, to_int(val, DEFICIT_DEFAULT))
    st.session_state["deficit"] = val
    try:
        json.dump({"deficit": val}, open(DEFICIT_FILE, "w", encoding="utf-8"))
    except Exception:
        pass
    salva_gist({"deficit": val})


def get_huawei():
    oggi = now_it().date().isoformat()
    hw = st.session_state.get("huawei")
    if isinstance(hw, dict) and hw.get("data") == oggi:
        return hw
    if os.path.exists(HUAWEI_FILE):
        try:
            d = json.load(open(HUAWEI_FILE, encoding="utf-8"))
            if isinstance(d, dict) and d.get("data") == oggi:
                st.session_state["huawei"] = d
                return d
        except Exception:
            pass
    vuoto = {"data": oggi, "calorie": 0, "stress": None, "vino_pranzo": 0, "vino_cena": 0, "aggiornato": None}
    st.session_state["huawei"] = vuoto
    return vuoto


def set_huawei(**kwargs):
    oggi = now_it().date().isoformat()
    hw = dict(get_huawei())
    hw["data"] = oggi
    hw.update(kwargs)
    hw["aggiornato"] = ts_it()
    st.session_state["huawei"] = hw
    storico = dict(st.session_state.get("storico_huawei") or {})
    storico[oggi] = dict(hw)
    st.session_state["storico_huawei"] = storico
    try:
        json.dump(hw, open(HUAWEI_FILE, "w", encoding="utf-8"))
    except Exception:
        pass
    salva_gist({"huawei": hw, "storico_huawei": storico})
    return hw


def get_misure():
    if isinstance(st.session_state.get("misure"), list):
        return st.session_state["misure"]
    if os.path.exists(MISURE_FILE):
        try:
            d = json.load(open(MISURE_FILE, encoding="utf-8"))
            if isinstance(d, list):
                st.session_state["misure"] = d
                return d
        except Exception:
            pass
    return []


def get_corse_recenti():
    if isinstance(st.session_state.get("corse_recenti"), list):
        return st.session_state["corse_recenti"]
    if os.path.exists(CORSE_FILE):
        try:
            d = json.load(open(CORSE_FILE, encoding="utf-8"))
            if isinstance(d, list):
                st.session_state["corse_recenti"] = d
                return d
        except Exception:
            pass
    return []


def salva_corse_recenti_locale(lista_corse):
    st.session_state["corse_recenti"] = lista_corse
    try:
        json.dump(lista_corse, open(CORSE_FILE, "w", encoding="utf-8"), indent=2)
    except Exception:
        pass


def get_recupero_garmin_manuale():
    rec_m = st.session_state.get("recupero_garmin_manuale")
    if isinstance(rec_m, dict):
        return rec_m
    if os.path.exists(RECUPERO_GM_FILE):
        try:
            d = json.load(open(RECUPERO_GM_FILE, encoding="utf-8"))
            if isinstance(d, dict):
                st.session_state["recupero_garmin_manuale"] = d
                return d
        except Exception:
            pass
    return {}


def set_recupero_garmin_manuale(ore):
    ore_int = max(0, min(96, to_int(ore, 0)))
    if ore_int > 0:
        dato = {
            "ore_iniziali": ore_int,
            "salvato_il": now_it().strftime("%Y-%m-%d %H:%M:%S"),
        }
    else:
        dato = {}
    st.session_state["recupero_garmin_manuale"] = dato
    try:
        json.dump(dato, open(RECUPERO_GM_FILE, "w", encoding="utf-8"))
    except Exception:
        pass
    salva_gist({"recupero_garmin_manuale": dato})
    return dato


def estrai_scarto_grezzo_voce(voce, prev_info=None, misure_map=None):
    prev_info = prev_info or {}
    misure_map = misure_map or {}
    sg = to_float(voce.get("scarto_grezzo_kg"), None)
    if sg is not None:
        return sg
    grezzo_kg = to_float(voce.get("peso_grezzo_kg"), None)
    if grezzo_kg is None:
        grezzo_kg = to_float(prev_info.get("peso_grezzo_kg"), None)
    reale_kg = to_float(voce.get("peso_reale_mattina_dopo_kg"), None)
    if reale_kg is None and voce.get("data_verifica") in misure_map:
        reale_kg = to_float(misure_map[voce["data_verifica"]].get("peso_kg"), None)
    if grezzo_kg is not None and reale_kg is not None:
        return round(reale_kg - grezzo_kg, 2)
    return None


def aggiorna_verifica_peso_reale(data_str, peso_kg):
    ieri = (datetime.fromisoformat(data_str).date() - timedelta(days=1)).isoformat()
    storico_sp = dict(st.session_state.get("storico_stress_peso") or {})
    voce = dict(storico_sp.get(ieri) or {})
    prev_map = st.session_state.get("previsioni") or {}
    prev_info = prev_map.get(data_str) or {}

    prev_oggi = to_float(prev_info.get("peso_previsto_kg"), None)
    if prev_oggi is None:
        prev_oggi = to_float(voce.get("peso_previsto_kg"), None)

    grezzo_oggi = to_float(prev_info.get("peso_grezzo_kg"), None)
    if grezzo_oggi is None:
        grezzo_oggi = to_float(voce.get("peso_grezzo_kg"), None)

    if voce or prev_oggi is not None or grezzo_oggi is not None:
        voce["data_giorno"] = ieri
        voce["data_verifica"] = data_str
        voce["peso_reale_mattina_dopo_kg"] = round(float(peso_kg), 2)
        if prev_oggi is not None:
            voce["peso_previsto_kg"] = round(float(prev_oggi), 2)
            voce["scarto_kg"] = round(float(peso_kg) - float(prev_oggi), 2)
        if grezzo_oggi is not None:
            voce["peso_grezzo_kg"] = round(float(grezzo_oggi), 2)
            voce["scarto_grezzo_kg"] = round(float(peso_kg) - float(grezzo_oggi), 2)
        storico_sp[ieri] = voce
        st.session_state["storico_stress_peso"] = storico_sp
        salva_gist({"storico_stress_peso": storico_sp})


def costruisci_report_previsioni():
    storico_sp = st.session_state.get("storico_stress_peso") or {}
    prev_map = st.session_state.get("previsioni") or {}
    misure_map = {m.get("data"): m for m in get_misure() if isinstance(m, dict) and m.get("data")}

    righe = []
    tutte_date = sorted(set(storico_sp.keys()) | set(prev_map.keys()), reverse=True)
    for d_giorno in tutte_date:
        try:
            d_verifica = (datetime.fromisoformat(d_giorno).date() + timedelta(days=1)).isoformat()
        except Exception:
            continue
        voce = dict(storico_sp.get(d_giorno) or {})
        prev_info = prev_map.get(d_verifica) or {}

        prev_kg = to_float(voce.get("peso_previsto_kg"), None)
        if prev_kg is None:
            prev_kg = to_float(prev_info.get("peso_previsto_kg"), None)
        if prev_kg is None:
            prev_kg = to_float(voce.get("peso_previsto_domani_kg"), None)

        grezzo_kg = to_float(voce.get("peso_grezzo_kg"), None)
        if grezzo_kg is None:
            grezzo_kg = to_float(prev_info.get("peso_grezzo_kg"), None)

        reale_kg = to_float(voce.get("peso_reale_mattina_dopo_kg"), None)
        if reale_kg is None and d_verifica in misure_map:
            reale_kg = to_float(misure_map[d_verifica].get("peso_kg"), None)

        if prev_kg is None and reale_kg is None:
            continue

        scarto = round(reale_kg - prev_kg, 2) if (prev_kg is not None and reale_kg is not None) else None
        scarto_grezzo = round(reale_kg - grezzo_kg, 2) if (grezzo_kg is not None and reale_kg is not None) else None
        corr_app = to_float(voce.get("correzione_applicata_kg"), to_float(prev_info.get("correzione_applicata_kg"), None))
        fonte = voce.get("fonte_giornata") or prev_info.get("fonte_giornata") or "misto"
        righe.append({
            "giorno": d_giorno,
            "verifica": d_verifica,
            "previsto": prev_kg,
            "grezzo": grezzo_kg,
            "reale": reale_kg,
            "scarto": scarto,
            "scarto_grezzo": scarto_grezzo,
            "correzione": corr_app,
            "fonte": fonte,
        })
    return righe


def calcola_contributi_previsione(peso_kg, assunte_previste, cal_bruciate, vino_tot, stress_val, bb_val, has_garmin):
    bmr = 10 * float(peso_kg or 76.0) + 6.25 * ALTEZZA_CM - 5 * ETA_ATLETA + 5
    dispendio = bmr + max(0, to_int(cal_bruciate, 0))
    delta_grasso = (max(0, to_int(assunte_previste, TETTO_KCAL)) - dispendio) / 7700.0

    delta_acqua = 0.0
    if vino_tot >= 2:
        delta_acqua += 0.16
    elif vino_tot == 1:
        delta_acqua += 0.07

    s_val = sanifica_stress(stress_val)
    b_val = sanifica_bb(bb_val)
    fattore_stress = 1.0 if has_garmin else 0.5
    if s_val is not None:
        if s_val >= SOGLIA_STRESS_CRITICA:
            delta_acqua += 0.14 * fattore_stress
        elif s_val >= SOGLIA_STRESS_ATTENZIONE:
            delta_acqua += 0.06 * fattore_stress

    if has_garmin and b_val is not None:
        if b_val <= SOGLIA_BB_CRITICA:
            delta_acqua += 0.12
        elif b_val <= SOGLIA_BB_ATTENZIONE:
            delta_acqua += 0.05

    peso_acqua_raw = max(0.0, delta_acqua) * 260.0
    peso_grasso_raw = abs(delta_grasso) * 260.0
    tot_raw = peso_acqua_raw + peso_grasso_raw
    if tot_raw <= 0:
        pct_rit, pct_fat = 50, 50
    else:
        pct_rit = int(round((peso_acqua_raw / tot_raw) * 100))
        pct_fat = 100 - pct_rit

    s_att = 15 if (s_val is not None and s_val >= SOGLIA_STRESS_ATTENZIONE) else 0
    influsso_rit = int(max(1, min(100, round(min(100.0, max(0.0, delta_acqua) * 280.0 + s_att)))))
    influsso_fat = int(max(1, min(100, round(min(100.0, abs(delta_grasso) * 280.0 + (20 if delta_grasso > 0 else 5))))))

    return delta_grasso, delta_acqua, influsso_rit, influsso_fat, pct_rit, pct_fat


def calcola_recupero_fisico(corse_recenti, hw, gm, has_garmin, rec_manuale=None):
    adesso = now_it()
    pen_corse_raw = 0.0
    dettagli_corse = []
    dt_ultima_corsa_fine = None
    label_ultima_corsa = None

    for c in (corse_recenti or []):
        if not isinstance(c, dict):
            continue
        dt_start = parse_dt_it(c.get("start_local"))
        if dt_start is None:
            continue
        durata_min = max(0.0, to_float(c.get("durata_min"), 0.0))
        distanza_km = max(0.0, to_float(c.get("distanza_km"), 0.0))
        if durata_min <= 0 and distanza_km <= 0:
            continue

        dt_fine = dt_start + timedelta(minutes=durata_min)
        if dt_ultima_corsa_fine is None or dt_fine > dt_ultima_corsa_fine:
            dt_ultima_corsa_fine = dt_fine
            label_ultima_corsa = f"Corsa {dt_start.strftime('%d/%m')} ({distanza_km:.1f} km, {int(round(durata_min))} min)"

        ore_passate = max(0.0, (adesso - dt_fine).total_seconds() / 3600.0)
        if ore_passate > 72.0:
            continue

        te = to_float(c.get("aerobic_te"), 0.0)
        avg_hr = to_float(c.get("avg_hr"), 0.0)
        max_hr = to_float(c.get("max_hr"), 0.0)

        # Formula automatica più severa e vicina alla stima di Garmin
        if te and te > 0:
            bonus_int = te * 5.5
        elif avg_hr and avg_hr > 0:
            fc_rif = max(220.0 - ETA_ATLETA, max_hr or 0.0)
            pct_fc = avg_hr / fc_rif
            if pct_fc >= 0.85:
                bonus_int = 20.0
            elif pct_fc >= 0.78:
                bonus_int = 13.0
            elif pct_fc >= 0.70:
                bonus_int = 7.0
            else:
                bonus_int = 3.0
        else:
            bonus_int = 6.0

        fatica_iniziale = min(78.0, (durata_min * 0.65) + (distanza_km * 2.2) + bonus_int)
        ore_smaltimento = max(24.0, min(72.0, fatica_iniziale * 0.85 + 10.0))
        residuo = fatica_iniziale * max(0.0, 1.0 - (ore_passate / ore_smaltimento))

        if residuo >= 1.0:
            pen_corse_raw += residuo
            data_breve = dt_start.strftime("%d/%m")
            dettagli_corse.append((
                ore_passate,
                f"Corsa {data_breve} ({distanza_km:.1f} km, {int(round(durata_min))} min): -{int(round(residuo))}%"
            ))

    dettagli_corse.sort(key=lambda x: x[0])

    # Stress: se inserito su Huawei oggi, priorità allo stress Huawei
    stress_hw = sanifica_stress(hw.get("stress"))
    stress_gm = sanifica_stress(gm.get("stress")) if has_garmin else None
    sta_usando_hw_stress = stress_hw is not None

    if sta_usando_hw_stress:
        stress_val = stress_hw
        fonte_stress = "Huawei"
    elif stress_gm is not None:
        stress_val = stress_gm
        fonte_stress = "Garmin"
    else:
        stress_val = None
        fonte_stress = None

    # Controlla se è attivo il conto alla rovescia manuale inserito da Garmin
    rec_manuale = rec_manuale if isinstance(rec_manuale, dict) else {}
    ore_iniz = to_float(rec_manuale.get("ore_iniziali"), 0.0)
    dt_salvato = parse_dt_it(rec_manuale.get("salvato_il"))
    ore_residue = 0.0
    corsa_dopo_inserimento = False
    manuale_attivo = False

    if ore_iniz > 0 and dt_salvato is not None:
        ore_passate_sal = max(0.0, (adesso - dt_salvato).total_seconds() / 3600.0)
        ore_residue = max(0.0, ore_iniz - ore_passate_sal)
        if dt_ultima_corsa_fine is not None and dt_ultima_corsa_fine > (dt_salvato + timedelta(minutes=5)):
            corsa_dopo_inserimento = True
        elif ore_residue > 0.05:
            manuale_attivo = True

    if manuale_attivo:
        pen_ore = min(100.0, ore_residue * 2.1)
        pen_stress = 0
        if stress_val is not None:
            if stress_val >= SOGLIA_STRESS_CRITICA:
                pen_stress = 8
            elif stress_val >= SOGLIA_STRESS_ATTENZIONE:
                pen_stress = 4
        pen_corse = int(round(pen_ore))
        pen_bb = 0
        pct = int(max(0, min(100, round(100.0 - pen_ore - pen_stress))))
        ore_txt = formatta_ore_minuti(ore_residue)

        parti = [f"Ore Garmin residue: {ore_txt}"]
        if label_ultima_corsa:
            parti.append(label_ultima_corsa)
        if fonte_stress == "Huawei":
            parti.append(f"Stress HW {stress_val}" + (f" (-{pen_stress}%)" if pen_stress > 0 else ""))
        elif fonte_stress == "Garmin":
            parti.append(f"Stress GM {stress_val}" + (f" (-{pen_stress}%)" if pen_stress > 0 else ""))
        tipo_stima = "Allineato alle ore di recupero Garmin salvate"
        modo = "manuale"
        riepilogo_corsa = f"ore Garmin residue {ore_txt}"
    else:
        pen_corse = int(min(82, round(pen_corse_raw)))
        pen_stress = 0
        if stress_val is not None:
            if stress_val >= SOGLIA_STRESS_CRITICA:
                pen_stress = int(min(22, round(10 + (stress_val - SOGLIA_STRESS_CRITICA) * 0.4)))
            elif stress_val >= 31:
                pen_stress = int(min(10, round(3 + (stress_val - 31) * 0.5)))

        bb_val = sanifica_bb(gm.get("body_battery")) if (has_garmin and not sta_usando_hw_stress) else None
        pen_bb = 0
        if bb_val is not None:
            if bb_val <= SOGLIA_BB_CRITICA:
                pen_bb = 16
            elif bb_val <= SOGLIA_BB_ATTENZIONE:
                pen_bb = 9
            elif bb_val < 70:
                pen_bb = 4

        pct = int(max(0, min(100, round(100 - pen_corse - pen_stress - pen_bb))))
        ore_txt = ""
        parti = []
        if dettagli_corse:
            parti.append(dettagli_corse[0][1])
        else:
            parti.append("Nessuna corsa nelle ultime 72 ore")

        if fonte_stress == "Huawei":
            parti.append(f"Stress HW {stress_val}" + (f" (-{pen_stress}%)" if pen_stress > 0 else ""))
        elif fonte_stress == "Garmin":
            parti.append(f"Stress GM {stress_val}" + (f" (-{pen_stress}%)" if pen_stress > 0 else ""))
        else:
            parti.append("Stress di oggi non inserito")

        if bb_val is not None:
            ora_gm = gm.get("aggiornato") or "--:--"
            parti.append(f"BB Garmin {bb_val}% ({ora_gm})" + (f" (-{pen_bb}%)" if pen_bb > 0 else ""))
            tipo_stima = "Stima automatica completa (Garmin di oggi)"
        elif sta_usando_hw_stress:
            tipo_stima = "Stima automatica parziale (corsa Garmin + stress Huawei, senza Body Battery)"
        else:
            tipo_stima = "Stima automatica base (solo corse Garmin salvate)"

        if corsa_dopo_inserimento:
            tipo_stima += " • Nuova corsa rilevata: aggiorna le ore Garmin se vuoi"
        modo = "auto"
        riepilogo_corsa = dettagli_corse[0][1] if dettagli_corse else "nessuna corsa recente"

    if pct < 40:
        stato, bg_pill, txt_pill = "Stanchezza alta", "#fee2e2", "#991b1b"
    elif pct < 70:
        stato, bg_pill, txt_pill = "Recupero parziale", "#fef3c7", "#92400e"
    else:
        stato, bg_pill, txt_pill = "Recupero completato", "#d1fae5", "#065f46"

    return {
        "pct": pct,
        "stato": stato,
        "bg_pill": bg_pill,
        "txt_pill": txt_pill,
        "pen_corse": pen_corse,
        "pen_stress": pen_stress,
        "pen_bb": pen_bb,
        "riepilogo": " • ".join(parti),
        "tipo_stima": tipo_stima,
        "ultima_corsa": riepilogo_corsa,
        "modo": modo,
        "ore_residue": ore_residue if manuale_attivo else 0.0,
        "ore_txt": ore_txt,
    }


@st.cache_resource
def garmin_client():
    c = Garmin(GARMIN_EMAIL, GARMIN_PASSWORD)
    if os.path.exists(SESSION_DIR):
        try:
            c.login(SESSION_DIR)
            return c
        except Exception:
            pass
    c.login()
    try:
        c.garth.dump(SESSION_DIR)
    except Exception:
        pass
    return c


def invia_peso_a_garmin(peso_kg):
    try:
        c = garmin_client()
        ts = now_it().strftime("%Y-%m-%dT%H:%M:%S")
        bf = calcola_massa_grassa(peso_kg)
        if bf is not None and hasattr(c, "add_body_composition"):
            c.add_body_composition(timestamp=ts, weight=float(peso_kg), percent_fat=float(bf))
        else:
            c.add_weigh_in(weight=float(peso_kg), unitKey="kg", timestamp=ts)
        return True, "Inviato anche a Garmin Connect."
    except Exception as e:
        return False, f"Salvato nell'app, ma errore invio Garmin: {e}"


def salva_peso_e_misure(peso_kg, vita=None, addome=None, polso=None, collo=None, invia_garmin=True):
    oggi = now_it().date().isoformat()
    storico = [m for m in get_misure() if isinstance(m, dict) and m.get("data") != oggi]
    prev = get_misure()[0] if get_misure() else {}
    record = {
        "data": oggi,
        "peso_kg": round(float(peso_kg), 2),
        "vita_cm": round(float(vita), 1) if (vita and vita > 0) else prev.get("vita_cm"),
        "addome_cm": round(float(addome), 1) if (addome and addome > 0) else prev.get("addome_cm"),
        "polso_cm": round(float(polso), 1) if (polso and polso > 0) else prev.get("polso_cm"),
        "collo_cm": round(float(collo), 1) if (collo and collo > 0) else prev.get("collo_cm"),
    }
    storico.append(record)
    storico.sort(key=lambda x: x.get("data", ""), reverse=True)
    st.session_state["misure"] = storico
    try:
        json.dump(storico, open(MISURE_FILE, "w", encoding="utf-8"), indent=2)
    except Exception:
        pass
    salva_gist({"misure": storico})
    aggiorna_verifica_peso_reale(oggi, record["peso_kg"])
    if invia_garmin:
        return record, *invia_peso_a_garmin(record["peso_kg"])
    return record, True, "Salvato nell'app."


def get_correzione_appresa_corpo(fonte="misto"):
    storico_sp = st.session_state.get("storico_stress_peso") or {}
    prev_map = st.session_state.get("previsioni") or {}
    misure_map = {m.get("data"): m for m in get_misure() if isinstance(m, dict) and m.get("data")}

    campioni_fonte = []
    campioni_tutti = []
    n_anomali = 0

    for d_giorno, v in storico_sp.items():
        if not isinstance(v, dict):
            continue
        g_fa = giorni_da_data(v.get("data_giorno") or d_giorno)
        if g_fa is None or g_fa < 0 or g_fa > GIORNI_FINESTRA_APPRENDIMENTO:
            continue

        try:
            d_ver = (datetime.fromisoformat(str(d_giorno)[:10]).date() + timedelta(days=1)).isoformat()
        except Exception:
            d_ver = ""
        prev_info = prev_map.get(d_ver) or {}
        sg = estrai_scarto_grezzo_voce(v, prev_info, misure_map)
        if sg is None:
            continue

        if abs(sg) > SOGLIA_ANOMALIA_KG:
            w_anom = 0.3
            n_anomali += 1
        else:
            w_anom = 1.0

        sg_frenato = max(-CAP_SCARTO_APPRENDIMENTO, min(CAP_SCARTO_APPRENDIMENTO, sg))
        w_tempo = 0.5 ** (g_fa / HALF_LIFE_GIORNI)
        peso = w_tempo * w_anom

        campioni_tutti.append((sg_frenato, peso))
        if v.get("fonte_giornata") == fonte:
            campioni_fonte.append((sg_frenato, peso))

    if len(campioni_fonte) >= 3:
        usati = campioni_fonte
        fonte_usata = fonte
    elif len(campioni_tutti) >= 2:
        usati = campioni_tutti
        fonte_usata = "misto"
    else:
        return 0.0, len(campioni_tutti), "calibrazione", n_anomali

    somma_w = sum(w for _, w in usati)
    if somma_w <= 0:
        return 0.0, len(usati), "calibrazione", n_anomali
    corr = sum(sg * w for sg, w in usati) / somma_w
    corr = round(max(-CAP_CORREZIONE_KG, min(CAP_CORREZIONE_KG, corr)), 2)
    return corr, len(usati), fonte_usata, n_anomali


def analizza_risposta_corpo():
    storico_sp = st.session_state.get("storico_stress_peso") or {}
    prev_map = st.session_state.get("previsioni") or {}
    misure_map = {m.get("data"): m for m in get_misure() if isinstance(m, dict) and m.get("data")}

    scarti_tutti = []
    scarti_vino = []
    scarti_no_vino = []
    scarti_stress_alto = []
    scarti_stress_ok = []

    for d_giorno, v in storico_sp.items():
        if not isinstance(v, dict):
            continue
        g_fa = giorni_da_data(v.get("data_giorno") or d_giorno)
        if g_fa is None or g_fa < 0 or g_fa > GIORNI_FINESTRA_FATTORI:
            continue

        try:
            d_ver = (datetime.fromisoformat(str(d_giorno)[:10]).date() + timedelta(days=1)).isoformat()
        except Exception:
            d_ver = ""
        prev_info = prev_map.get(d_ver) or {}
        sg = estrai_scarto_grezzo_voce(v, prev_info, misure_map)
        if sg is None:
            continue

        if abs(sg) <= SOGLIA_ANOMALIA_KG:
            scarti_tutti.append(sg)

        sg_clip = max(-0.60, min(0.60, sg))
        vino_v = to_float(v.get("vino"), None)
        if vino_v is not None:
            if vino_v >= 1:
                scarti_vino.append(sg_clip)
            else:
                scarti_no_vino.append(sg_clip)

        str_v = sanifica_stress(v.get("stress"))
        if str_v is not None and str_v > 0:
            if str_v >= SOGLIA_STRESS_ATTENZIONE:
                scarti_stress_alto.append(sg_clip)
            else:
                scarti_stress_ok.append(sg_clip)

    diff_vino = None
    if len(scarti_vino) >= MIN_CAMPIONI_FATTORI and len(scarti_no_vino) >= MIN_CAMPIONI_FATTORI:
        diff_vino = round((sum(scarti_vino) / len(scarti_vino)) - (sum(scarti_no_vino) / len(scarti_no_vino)), 2)

    diff_stress = None
    if len(scarti_stress_alto) >= MIN_CAMPIONI_FATTORI and len(scarti_stress_ok) >= MIN_CAMPIONI_FATTORI:
        diff_stress = round((sum(scarti_stress_alto) / len(scarti_stress_alto)) - (sum(scarti_stress_ok) / len(scarti_stress_ok)), 2)

    diff_kcal_gg = None
    if len(scarti_tutti) >= MIN_CAMPIONI_METABOLICO:
        media_scarto = sum(scarti_tutti) / len(scarti_tutti)
        diff_kcal_gg = int(max(-500, min(500, round(media_scarto * 7700.0))))

    return {
        "n_puliti": len(scarti_tutti),
        "n_vino": len(scarti_vino),
        "n_no_vino": len(scarti_no_vino),
        "diff_vino": diff_vino,
        "n_stress_alto": len(scarti_stress_alto),
        "n_stress_ok": len(scarti_stress_ok),
        "diff_stress": diff_stress,
        "diff_kcal_gg": diff_kcal_gg,
    }


def calcola_previsione_domani(peso_kg, assunte_previste, cal_bruciate, vino_tot, stress_val=None, bb_val=None, has_garmin=False, salva=True, cal_gm_oggi=None, cal_hw_oggi=None):
    if peso_kg is None:
        return None

    c_gm_v = to_int(cal_gm_oggi, 0) if (has_garmin and cal_gm_oggi is not None) else (to_int(cal_bruciate, 0) if has_garmin else 0)
    c_hw_v = to_int(cal_hw_oggi, 0) if cal_hw_oggi is not None else (0 if has_garmin else to_int(cal_bruciate, 0))
    if c_gm_v > 0 and c_hw_v > 0:
        fonte = "garmin+huawei"
    elif c_gm_v > 0:
        fonte = "garmin"
    elif c_hw_v > 0:
        fonte = "huawei"
    else:
        fonte = "solo base"

    s_clean = sanifica_stress(stress_val)
    b_clean = sanifica_bb(bb_val)

    d_fat, d_rit, infl_rit, infl_fat, pct_rit, pct_fat = calcola_contributi_previsione(
        peso_kg, assunte_previste, cal_bruciate, vino_tot, s_clean, b_clean, has_garmin
    )
    delta_grezzo = max(-0.35, min(0.50, d_fat + d_rit))
    peso_grezzo = round(float(peso_kg) + delta_grezzo, 2)

    corr, n_camp, fonte_corr, n_anomali = get_correzione_appresa_corpo(fonte=fonte)
    delta = max(-0.35, min(0.50, delta_grezzo + corr))
    previsto = round(float(peso_kg) + delta, 2)

    risultato = {
        "previsto": previsto,
        "delta": round(delta, 2),
        "grezzo": peso_grezzo,
        "delta_grezzo": round(delta_grezzo, 2),
        "corr": corr,
        "n_camp": n_camp,
        "fonte_corr": fonte_corr,
        "n_anomali": n_anomali,
        "infl_rit": infl_rit,
        "infl_fat": infl_fat,
        "pct_rit": pct_rit,
        "pct_fat": pct_fat,
        "fonte": fonte,
    }
    if salva:
        oggi = now_it().date().isoformat()
        domani = (now_it().date() + timedelta(days=1)).isoformat()
        prev_map = dict(st.session_state.get("previsioni") or {})
        prev_map[domani] = {
            "peso_previsto_kg": previsto,
            "peso_grezzo_kg": peso_grezzo,
            "correzione_applicata_kg": corr,
            "delta_kg": round(delta, 2),
            "delta_grezzo_kg": round(delta_grezzo, 2),
            "data": oggi,
            "fonte_giornata": fonte,
        }
        st.session_state["previsioni"] = prev_map
        storico_sp = dict(st.session_state.get("storico_stress_peso") or {})
        voce = dict(storico_sp.get(oggi) or {})
        voce.update({
            "data_giorno": oggi,
            "stress": s_clean,
            "calorie_bruciate": to_int(cal_bruciate, 0),
            "vino": int(vino_tot),
            "fonte_giornata": fonte,
            "peso_partenza_kg": round(float(peso_kg), 2),
            "peso_previsto_domani_kg": previsto,
            "peso_previsto_kg": previsto,
            "peso_grezzo_kg": peso_grezzo,
            "correzione_applicata_kg": corr,
        })
        storico_sp[oggi] = voce
        st.session_state["storico_stress_peso"] = storico_sp
        salva_gist({"previsioni": prev_map, "storico_stress_peso": storico_sp})
    return risultato


def scarica_corse_recenti_garmin(client, oggi_date):
    start_str = (oggi_date - timedelta(days=4)).isoformat()
    end_str = oggi_date.isoformat()
    raw_list = []
    err_msg = None

    try:
        raw_list = client.get_activities_by_date(start_str, end_str) or []
    except Exception:
        try:
            raw_list = client.get_activities(0, 12) or []
        except Exception as e:
            err_msg = f"Impossibile leggere le corse Garmin: {e}"
            raw_list = []

    esistenti = {}
    for c in get_corse_recenti():
        if isinstance(c, dict):
            k = str(c.get("id") or c.get("start_local") or "")
            if k:
                esistenti[k] = c

    nuove_trovate = 0
    for act in raw_list:
        if not isinstance(act, dict):
            continue
        act_type = act.get("activityType")
        if isinstance(act_type, dict):
            type_key = str(act_type.get("typeKey") or "").lower()
        else:
            type_key = str(act_type or "").lower()
        if "running" not in type_key and type_key != "run":
            continue

        start_local = str(act.get("startTimeLocal") or act.get("startTimeGMT") or "").strip()
        dt_start = parse_dt_it(start_local)
        if dt_start is None:
            continue
        if (now_it() - dt_start).total_seconds() > 7 * 86400:
            continue

        act_id = str(act.get("activityId") or start_local)
        esistenti[act_id] = {
            "id": act_id,
            "start_local": start_local[:19],
            "tipo": type_key,
            "distanza_km": round(max(0.0, to_float(act.get("distance"), 0.0)) / 1000.0, 2),
            "durata_min": round(max(0.0, to_float(act.get("duration"), 0.0)) / 60.0, 1),
            "avg_hr": to_int(act.get("averageHR"), 0) or None,
            "max_hr": to_int(act.get("maxHR"), 0) or None,
            "aerobic_te": round(to_float(act.get("aerobicTrainingEffect"), 0.0), 1) or None,
            "calorie": to_int(act.get("calories"), 0),
        }
        nuove_trovate += 1

    filtrate = []
    for c in esistenti.values():
        dt_start = parse_dt_it(c.get("start_local"))
        if dt_start is not None and (now_it() - dt_start).total_seconds() <= 7 * 86400:
            filtrate.append(c)
    filtrate.sort(key=lambda x: str(x.get("start_local") or ""), reverse=True)
    return filtrate, nuove_trovate, err_msg


def sync_garmin_sommando_huawei():
    garmin_client.clear()
    c = garmin_client()
    oggi_date = now_it().date()
    oggi = oggi_date.isoformat()
    summary = c.get_user_summary(oggi) or {}
    cal_gm = max(0, to_int(summary.get("activeKilocalories"), 0))
    stress_gm = sanifica_stress(summary.get("averageStressLevel"))
    if stress_gm is None:
        stress_gm = sanifica_stress(summary.get("mostRecentStressLevel"))
    bb_gm = sanifica_bb(summary.get("bodyBatteryMostRecentValue"))

    corse_agg, n_corse, err_corse = scarica_corse_recenti_garmin(c, oggi_date)
    salva_corse_recenti_locale(corse_agg)

    hw = get_huawei()
    cal_hw = max(0, to_int(hw.get("calorie"), 0))
    cal_tot = cal_gm + cal_hw

    st.session_state["garmin_oggi"] = {
        "data": oggi,
        "calorie_attive": cal_gm,
        "calorie_huawei_sommate": cal_hw,
        "calorie_sommate_huawei": cal_tot,
        "stress": stress_gm,
        "body_battery": bb_gm,
        "aggiornato": now_it().strftime("%H:%M")
    }
    salva_gist({"garmin_oggi": st.session_state["garmin_oggi"], "corse_recenti": corse_agg})
    return st.session_state["garmin_oggi"], n_corse, err_corse


def estrai_pesate_ordinate(misure_list):
    by_date = {}
    for m in (misure_list or []):
        if not isinstance(m, dict):
            continue
        d_raw = str(m.get("data") or "").strip()[:10]
        p = to_float(m.get("peso_kg"), None)
        if not d_raw or p is None or p <= 0:
            continue
        try:
            d_obj = datetime.fromisoformat(d_raw).date()
        except Exception:
            continue
        by_date[d_obj] = round(float(p), 2)
    return sorted(by_date.items(), key=lambda x: x[0])


def calcola_statistiche_periodo(pesate, data_rif, giorni, solo_da_inizio=False):
    if not pesate:
        return {
            "punti": [], "media": None, "peso_rif": None, "data_rif_eff": None,
            "diff_media": None, "diff_inizio": None, "primo_peso": None,
            "min_kg": None, "max_kg": None, "d_start": None, "d_end": data_rif,
        }

    p_rif, d_rif_eff = None, None
    for d, p in reversed(pesate):
        if d <= data_rif:
            d_rif_eff, p_rif = d, p
            break

    d_start_teorico = data_rif - timedelta(days=giorni - 1)
    d_start = max(DATA_START_MEDIE, d_start_teorico) if solo_da_inizio else d_start_teorico
    punti = [(d, p) for (d, p) in pesate if d_start <= d <= data_rif]

    if not punti:
        return {
            "punti": [], "media": None, "peso_rif": p_rif, "data_rif_eff": d_rif_eff,
            "diff_media": None, "diff_inizio": None, "primo_peso": None,
            "min_kg": None, "max_kg": None, "d_start": d_start, "d_end": data_rif,
        }

    valori = [p for _, p in punti]
    media = round(sum(valori) / len(valori), 2)
    primo_peso = valori[0]
    diff_media = round(p_rif - media, 2) if p_rif is not None else None
    diff_inizio = round(p_rif - primo_peso, 2) if p_rif is not None else None

    return {
        "punti": punti,
        "media": media,
        "peso_rif": p_rif,
        "data_rif_eff": d_rif_eff,
        "diff_media": diff_media,
        "diff_inizio": diff_inizio,
        "primo_peso": primo_peso,
        "min_kg": round(min(valori), 2),
        "max_kg": round(max(valori), 2),
        "d_start": d_start,
        "d_end": data_rif,
    }


def badge_diff_peso(diff_val):
    if diff_val is None:
        return "--", "#e2e8f0", "#64748b"
    if diff_val < 0:
        return f"{diff_val:+.2f} kg", "#d1fae5", "#065f46"
    if diff_val > 0:
        return f"{diff_val:+.2f} kg", "#fee2e2", "#991b1b"
    return "0.00 kg", "#e2e8f0", "#334155"


def genera_svg_grafico_peso(stats):
    punti = stats.get("punti") or []
    media = stats.get("media")
    peso_rif = stats.get("peso_rif")
    if not punti or media is None:
        return ""

    w, h = 640, 240
    pad_l, pad_r, pad_t, pad_b = 54, 20, 20, 34
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    vals = [p for _, p in punti] + [media]
    if peso_rif is not None:
        vals.append(peso_rif)

    v_min, v_max = min(vals), max(vals)
    span = v_max - v_min
    if span < 0.4:
        mid = (v_max + v_min) / 2.0
        y_min, y_max = mid - 0.5, mid + 0.5
    else:
        pad_y = max(0.2, span * 0.14)
        y_min, y_max = v_min - pad_y, v_max + pad_y

    def y_px(val):
        return pad_t + ((y_max - val) / (y_max - y_min)) * ph

    d_min, d_max = punti[0][0], punti[-1][0]
    tot_gg = max(1, (d_max - d_min).days)

    def x_px(d_obj):
        if len(punti) == 1:
            return pad_l + (pw / 2.0)
        return pad_l + ((d_obj - d_min).days / tot_gg) * pw

    grid_parts = []
    for i in range(4):
        frac = i / 3.0
        val_g = y_max - frac * (y_max - y_min)
        yg = pad_t + frac * ph
        grid_parts.append(
            f'<line x1="{pad_l}" y1="{yg:.1f}" x2="{w - pad_r}" y2="{yg:.1f}" stroke="#e2e8f0" stroke-width="1"/>'
            f'<text x="{pad_l - 8}" y="{yg + 4:.1f}" text-anchor="end" font-size="11" font-weight="600" fill="#475569">{val_g:.1f}</text>'
        )

    x_labels = []
    if len(punti) == 1:
        x_labels.append(
            f'<text x="{pad_l + pw/2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" font-weight="600" fill="#475569">{d_min.strftime("%d/%m/%y")}</text>'
        )
    else:
        x_labels.append(
            f'<text x="{pad_l}" y="{h - 10}" text-anchor="start" font-size="11" font-weight="600" fill="#475569">{d_min.strftime("%d/%m/%y")}</text>'
        )
        if tot_gg >= 4:
            d_mid = d_min + timedelta(days=tot_gg // 2)
            x_labels.append(
                f'<text x="{pad_l + pw/2:.1f}" y="{h - 10}" text-anchor="middle" font-size="11" font-weight="600" fill="#475569">{d_mid.strftime("%d/%m/%y")}</text>'
            )
        x_labels.append(
            f'<text x="{w - pad_r}" y="{h - 10}" text-anchor="end" font-size="11" font-weight="600" fill="#475569">{d_max.strftime("%d/%m/%y")}</text>'
        )

    coords = [(x_px(d), y_px(p), d, p) for d, p in punti]
    line_svg, area_svg = "", ""
    if len(coords) >= 2:
        pts_str = " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in coords)
        y_base = pad_t + ph
        area_pts = f"{coords[0][0]:.1f},{y_base:.1f} {pts_str} {coords[-1][0]:.1f},{y_base:.1f}"
        area_svg = f'<polygon points="{area_pts}" fill="url(#vsPesoGrad)"/>'
        line_svg = f'<polyline points="{pts_str}" fill="none" stroke="#059669" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>'

    ym = y_px(media)
    media_svg = f'<line x1="{pad_l}" y1="{ym:.1f}" x2="{w - pad_r}" y2="{ym:.1f}" stroke="#0284c7" stroke-width="2" stroke-dasharray="7,5"/>'
    rif_svg = ""
    if peso_rif is not None:
        yr = y_px(peso_rif)
        rif_svg = f'<line x1="{pad_l}" y1="{yr:.1f}" x2="{w - pad_r}" y2="{yr:.1f}" stroke="#d97706" stroke-width="1.8" stroke-dasharray="3,4"/>'

    dots = []
    if len(coords) <= 45:
        for i, (x, y, d, p) in enumerate(coords):
            is_last = (i == len(coords) - 1)
            r = 4.6 if is_last else 3.2
            stroke = "#0f172a" if is_last else "#ffffff"
            sw = 1.8 if is_last else 1.2
            dots.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#059669" stroke="{stroke}" stroke-width="{sw}">'
                f'<title>{d.strftime("%d/%m/%Y")}: {p:.2f} kg</title></circle>'
            )
    else:
        idx_min = min(range(len(coords)), key=lambda k: coords[k][3])
        idx_max = max(range(len(coords)), key=lambda k: coords[k][3])
        for idx in sorted({0, idx_min, idx_max, len(coords) - 1}):
            x, y, d, p = coords[idx]
            dots.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" fill="#059669" stroke="#0f172a" stroke-width="1.5">'
                f'<title>{d.strftime("%d/%m/%Y")}: {p:.2f} kg</title></circle>'
            )

    return (
        f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:auto;display:block;" role="img">'
        f'<defs><linearGradient id="vsPesoGrad" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="#10b981" stop-opacity="0.22"/>'
        f'<stop offset="100%" stop-color="#10b981" stop-opacity="0.01"/>'
        f'</linearGradient></defs>'
        + "".join(grid_parts) + area_svg + media_svg + rif_svg + line_svg + "".join(dots) + "".join(x_labels)
        + '</svg>'
    )


def chiedi_coach(prompt_utente):
    if not GEMINI_API_KEY:
        return "GEMINI_API_KEY non configurata."
    ai = genai.Client(api_key=GEMINI_API_KEY)
    for mod in ("gemini-2.5-flash", "gemini-3.5-flash-lite"):
        try:
            r = ai.models.generate_content(model=mod, contents=prompt_utente)
            if getattr(r, "text", None):
                return r.text
        except Exception:
            continue
    return "Analisi non disponibile al momento."


oggi_str = now_it().date().isoformat()
deficit = get_deficit()
hw = get_huawei()
gm = st.session_state.get("garmin_oggi") or {}
if gm.get("data") != oggi_str:
    gm = {}
has_garmin = bool(gm)
corse_recenti = get_corse_recenti()
rec_manuale = get_recupero_garmin_manuale()
misure = get_misure()
ultima = misure[0] if misure else {}
peso_att = to_float(ultima.get("peso_kg"), None)
peso_ieri = to_float(misure[1].get("peso_kg"), None) if len(misure) > 1 else None

cal_hw = max(0, to_int(hw.get("calorie"), 0))
cal_gm = max(0, to_int(gm.get("calorie_attive"), 0))
cal_bruciate = (cal_gm + cal_hw) if has_garmin else cal_hw

vino_p = max(0, to_int(hw.get("vino_pranzo"), 0))
vino_c = max(0, to_int(hw.get("vino_cena"), 0))
vino_tot = vino_p + vino_c
kcal_vino = vino_tot * KCAL_VINO

stress_hw_clean = sanifica_stress(hw.get("stress"))
stress_gm_clean = sanifica_stress(gm.get("stress"))
stress_eff = stress_hw_clean if stress_hw_clean is not None else stress_gm_clean
bb_eff = sanifica_bb(gm.get("body_battery"))

bmr_oggi = int(round(10 * float(peso_att or 76.0) + 6.25 * ALTEZZA_CM - 5 * ETA_ATLETA + 5))
assunte_previste = deficit + kcal_vino
dispendio_totale = bmr_oggi + cal_bruciate
bilancio_kcal = assunte_previste - dispendio_totale

rec = calcola_recupero_fisico(corse_recenti, hw, gm, has_garmin, rec_manuale)

if st.session_state.get("_gist_sync_warn"):
    st.caption(st.session_state["_gist_sync_warn"])
if st.session_state.get("msg_garmin"):
    st.caption(st.session_state["msg_garmin"])

# 0. PRIME DUE VOCI: CALORIE TOTALI GIORNATA E PESO
col_top1, col_top2 = st.columns(2)

with col_top1:
    with st.form("form_deficit_top"):
        c1, c2 = st.columns([1.4, 1.0])
        nuovo_def = c1.number_input("Calorie (kcal)", min_value=0, max_value=5000, value=deficit, step=50)
        with c2:
            st.markdown('<div class="vs-btn-spacer"></div>', unsafe_allow_html=True)
            if st.form_submit_button("Salva"):
                set_deficit(nuovo_def)
                if peso_att is not None:
                    calcola_previsione_domani(
                        peso_att, int(nuovo_def) + kcal_vino, cal_bruciate, vino_tot,
                        stress_eff, bb_eff, has_garmin=has_garmin, salva=True,
                        cal_gm_oggi=cal_gm, cal_hw_oggi=cal_hw
                    )
                st.rerun()

with col_top2:
    with st.form("form_peso_top"):
        p1, p2 = st.columns([1.4, 1.0])
        peso_in = p1.number_input("Peso (kg)", min_value=40.0, max_value=180.0, value=peso_att or 76.0, step=0.1, format="%.2f")
        with p2:
            st.markdown('<div class="vs-btn-spacer"></div>', unsafe_allow_html=True)
            salva_peso_top = st.form_submit_button("Salva", type="primary")
        invia_gm = st.checkbox("Invia anche a Garmin Connect", value=True)
        if salva_peso_top:
            _, ok_g, msg_g = salva_peso_e_misure(peso_in, invia_garmin=invia_gm)
            st.session_state["msg_garmin"] = msg_g if ok_g else f"⚠️ {msg_g}"
            calcola_previsione_domani(
                float(peso_in), assunte_previste, cal_bruciate, vino_tot,
                stress_eff, bb_eff, has_garmin=has_garmin, salva=True,
                cal_gm_oggi=cal_gm, cal_hw_oggi=cal_hw
            )
            st.rerun()

# 1. BILANCIO CALORIE GIORNATA
if bilancio_kcal <= -200:
    stato_lbl, col_term, bg_pill, txt_pill = f"DEFICIT {bilancio_kcal} kcal", "#059669", "#d1fae5", "#065f46"
elif bilancio_kcal <= 0:
    stato_lbl, col_term, bg_pill, txt_pill = f"LEGGERO DEFICIT {bilancio_kcal} kcal", "#d97706", "#fef3c7", "#92400e"
else:
    stato_lbl, col_term, bg_pill, txt_pill = f"SURPLUS +{bilancio_kcal} kcal", "#dc2626", "#fee2e2", "#991b1b"

pos_perc = max(0.0, min(100.0, ((bilancio_kcal + 800.0) / 1600.0) * 100.0))

st.markdown(
    f'<div class="vs-card">'
    f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:8px;">'
    f'<span class="vs-card-title" style="margin:0;">1. Bilancio Calorie Giornata</span>'
    f'<span style="background:{bg_pill};color:{txt_pill};font-size:11.5px;font-weight:800;padding:3px 9px;border-radius:999px;">{stato_lbl}</span>'
    f'</div>'
    f'<div class="vs-grid-3">'
    f'<div><div class="vs-stat-lbl">Previste + Vino</div><div class="vs-stat-val">{assunte_previste}</div></div>'
    f'<div><div class="vs-stat-lbl">Attive Bruciate</div><div class="vs-stat-val vs-stat-val-green">+{cal_bruciate}</div></div>'
    f'<div><div class="vs-stat-lbl">Bilancio</div><div class="vs-stat-val" style="color:{col_term} !important;">{bilancio_kcal:+d}</div></div>'
    f'</div>'
    f'<div style="position:relative;width:100%;height:13px;border-radius:999px;margin-top:11px;background:linear-gradient(90deg, #059669 0%, #34d399 35%, #fbbf24 50%, #f87171 75%, #dc2626 100%);">'
    f'<div style="position:absolute;left:50%;top:-2px;width:2px;height:17px;background:#0f172a;opacity:0.45;"></div>'
    f'<div style="position:absolute;left:calc({pos_perc:.1f}% - 7px);top:-3px;width:14px;height:19px;background:#0f172a;border:2px solid #ffffff;border-radius:6px;"></div>'
    f'</div>'
    f'<div style="display:flex;justify-content:space-between;font-size:10.5px;font-weight:700;color:#475569;margin-top:5px;">'
    f'<span>Deficit (-800)</span><span>Pareggio (0)</span><span>Surplus (+800)</span>'
    f'</div>'
    f'</div>',
    unsafe_allow_html=True
)

# 2. GARMIN E HUAWEI AFFIANCATI (SU PC) / IN COLONNA ORDINATA (SU SMARTPHONE)
gm_ora = gm.get("aggiornato") or "--:--"
bb_gm_txt = f"{bb_eff}%" if bb_eff is not None else "--"
stress_gm_txt = f"{stress_gm_clean}" if stress_gm_clean is not None else "--"
rec_gm_row_txt = rec["ore_txt"] if rec["modo"] == "manuale" else "Auto"
stress_hw_int = stress_hw_clean if stress_hw_clean is not None else 0
stress_hw_txt = f"{stress_hw_clean}" if stress_hw_clean is not None else "--"
hw_ora = (hw.get("aggiornato") or "--:--")[-5:]

pct_hw_cal = max(0.0, min(100.0, (cal_hw / 1200.0) * 100.0))
pct_hw_str = max(0.0, min(100.0, (stress_hw_int / 100.0) * 100.0))

d_col1, d_col2 = st.columns(2)

with d_col1:
    st.markdown(
        f'<div class="vs-device-card vs-device-gm">'
        f'<div class="vs-device-head"><span>Garmin</span><span style="font-size:11px;color:#047857;">{gm_ora}</span></div>'
        f'<div class="vs-device-row"><span>Inserimento calorie Garmin</span><b>{cal_gm} kcal</b></div>'
        f'<div class="vs-device-row"><span>Stress</span><b>{stress_gm_txt}</b></div>'
        f'<div class="vs-device-row"><span>Body Battery</span><b>{bb_gm_txt}</b></div>'
        f'<div class="vs-device-row"><span>Ore recupero residue</span><b>{rec_gm_row_txt}</b></div>'
        f'</div>',
        unsafe_allow_html=True
    )
    st.markdown('<div class="vs-sync-gap" style="height:8px;"></div>', unsafe_allow_html=True)
    if st.button("Sincronizza Garmin", key="btn_sync_gm", type="primary"):
        try:
            res, n_corse, err_corse = sync_garmin_sommando_huawei()
            extra = f" • Corse lette: {n_corse}" if err_corse is None else f" • ⚠️ {err_corse}"
            st.session_state["msg_garmin"] = (
                f"Inserimento calorie Garmin: {res['calorie_attive']} kcal + Huawei: {res['calorie_huawei_sommate']} kcal "
                f"= {res['calorie_sommate_huawei']} kcal{extra}"
            )
            if peso_att is not None:
                stress_sync = stress_hw_clean if stress_hw_clean is not None else res.get("stress")
                calcola_previsione_domani(
                    peso_att, assunte_previste, res["calorie_sommate_huawei"],
                    vino_tot, stress_sync, res.get("body_battery"), has_garmin=True, salva=True,
                    cal_gm_oggi=res["calorie_attive"], cal_hw_oggi=res["calorie_huawei_sommate"]
                )
            st.rerun()
        except Exception as e:
            st.error(f"Errore Garmin: {e}")
            st.code(traceback.format_exc())

    with st.form("form_rec_garmin"):
        ore_def = int(math.ceil(rec["ore_residue"])) if rec["modo"] == "manuale" else 0
        rc1, rc2 = st.columns([1.4, 1.0])
        ore_in = rc1.number_input("Ore recupero Garmin (0 = auto)", min_value=0, max_value=96, value=ore_def, step=1)
        with rc2:
            st.markdown('<div class="vs-btn-spacer"></div>', unsafe_allow_html=True)
            if st.form_submit_button("Salva ore"):
                set_recupero_garmin_manuale(ore_in)
                if ore_in > 0:
                    st.session_state["msg_garmin"] = f"Impostato recupero Garmin: {int(ore_in)}h (scende da solo col passare del tempo)."
                else:
                    st.session_state["msg_garmin"] = "Ore manuali azzerate: recupero tornato in modalità automatica."
                st.rerun()

with d_col2:
    st.markdown(
        f'<div class="vs-device-card vs-device-hw">'
        f'<div class="vs-device-head"><span>Huawei</span><span style="font-size:11px;color:#4f46e5;">{hw_ora}</span></div>'
        f'<div class="vs-device-row"><span>Inserimento calorie Huawei</span><b>{cal_hw} kcal</b></div>'
        f'<div class="vs-device-row"><span>Stress</span><b>{stress_hw_txt}</b></div>'
        f'<div class="vs-device-row"><span>Body Battery</span><b>N/D</b></div>'
        f'</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        f'<div class="vs-hw-meter">'
        f'<div class="vs-hw-meter-row"><span>Barra Calorie Huawei</span><span>{cal_hw} kcal</span></div>'
        f'<div class="vs-hw-track"><div class="vs-hw-fill-cal" style="width:{pct_hw_cal:.1f}%;"></div></div>'
        f'<div class="vs-hw-meter-row"><span>Barra Stress Huawei</span><span>{stress_hw_txt}/100</span></div>'
        f'<div class="vs-hw-track"><div class="vs-hw-fill-str" style="width:{pct_hw_str:.1f}%;"></div></div>'
        f'</div>',
        unsafe_allow_html=True
    )
    with st.form("form_huawei_box"):
        hc1, hc2 = st.columns(2)
        h_cal = hc1.number_input("Inserimento calorie Huawei", 0, 10000, cal_hw, 10, key="hw_cal_box")
        h_str = hc2.number_input("Stress Huawei", 0, 100, stress_hw_int, 1, key="hw_str_box")
        if st.form_submit_button("Salva Huawei"):
            nuovo_stress_hw = int(h_str) if h_str > 0 else None
            set_huawei(calorie=int(h_cal), stress=nuovo_stress_hw)
            if has_garmin:
                gm_agg = dict(gm)
                gm_agg["calorie_huawei_sommate"] = int(h_cal)
                gm_agg["calorie_sommate_huawei"] = cal_gm + int(h_cal)
                st.session_state["garmin_oggi"] = gm_agg
                salva_gist({"garmin_oggi": gm_agg})
            tot_agg = (cal_gm + int(h_cal)) if has_garmin else int(h_cal)
            st.session_state["msg_garmin"] = f"Salvato inserimento calorie Huawei: {int(h_cal)} kcal (Garmin: {cal_gm} kcal)."
            if peso_att is not None:
                stress_per_prev = nuovo_stress_hw if nuovo_stress_hw is not None else stress_gm_clean
                calcola_previsione_domani(
                    peso_att, assunte_previste, tot_agg, vino_tot,
                    stress_per_prev, bb_eff, has_garmin=has_garmin, salva=True,
                    cal_gm_oggi=cal_gm if has_garmin else 0, cal_hw_oggi=int(h_cal)
                )
            st.rerun()

# 3. PREVISIONE PESO (SEMPRE AGGIORNATA AI VALORI CORRENTI) + BARRE RITENZIONE/GRASSO + BARRA RECUPERO
prev_info_live = None
if peso_att is not None:
    prev_info_live = calcola_previsione_domani(
        peso_att, assunte_previste, cal_bruciate, vino_tot,
        stress_eff, bb_eff, has_garmin=has_garmin, salva=False,
        cal_gm_oggi=cal_gm, cal_hw_oggi=cal_hw
    )

if prev_info_live:
    prev_kg = prev_info_live["previsto"]
    prev_delta = prev_info_live["delta"]
    prev_grezzo = prev_info_live["grezzo"]
    corr_sp = prev_info_live["corr"]
    n_camp = prev_info_live["n_camp"]
    fonte_corr = prev_info_live["fonte_corr"]
    n_anomali = prev_info_live["n_anomali"]
    infl_rit = prev_info_live["infl_rit"]
    infl_fat = prev_info_live["infl_fat"]
    pct_rit = prev_info_live["pct_rit"]
    pct_fat = prev_info_live["pct_fat"]
    fonte_prev = prev_info_live["fonte"]

    if fonte_corr == "calibrazione":
        riga_learn = f"Adattamento personale: in calibrazione ({n_camp}/2 giorni puliti)"
    else:
        anom_txt = f" • {n_anomali} sbalz. frenati" if n_anomali > 0 else ""
        riga_learn = f"Adattamento personale: {corr_sp:+.2f} kg (su {n_camp} gg • {fonte_corr}{anom_txt})"

    eyebrow_fonte = "solo base (nessun dato orologio)" if fonte_prev == "solo base" else f"fonte {fonte_prev}"
    diff_75 = round(peso_att - PESO_TARGET, 2)
    confronto_ieri = f" • Ieri: {peso_ieri:.2f} ({peso_att - peso_ieri:+.2f})" if peso_ieri is not None else ""
    st.markdown(
        f'<div class="vs-card-dark">'
        f'<div class="vs-eyebrow">Previsione peso domani • {eyebrow_fonte}</div>'
        f'<div class="vs-big-num">{prev_kg:.2f} kg<span class="vs-pill-dark">{prev_delta:+.2f} kg</span></div>'
        f'<div class="vs-sub-dark">Attuale: {peso_att:.2f} • Target 75 ({diff_75:+.2f}){confronto_ieri}</div>'
        f'<div class="vs-learn-pill">{riga_learn} • Base teorica: {prev_grezzo:.2f} kg</div>'
        f'</div>',
        unsafe_allow_html=True
    )
else:
    prev_kg = prev_grezzo = None
    corr_sp, n_camp, fonte_corr = 0.0, 0, "calibrazione"
    _, _, infl_rit, infl_fat, pct_rit, pct_fat = calcola_contributi_previsione(
        76.0, assunte_previste, cal_bruciate, vino_tot, stress_eff, bb_eff, has_garmin
    )
    st.markdown(
        '<div class="vs-card-dark">'
        '<div class="vs-eyebrow">Previsione peso domani</div>'
        '<div class="vs-big-num">--.-- kg<span class="vs-pill-dark">Inserisci peso</span></div>'
        '</div>',
        unsafe_allow_html=True
    )

rec_pct = rec["pct"]
rec_mask_w = max(0, 100 - rec_pct)
rec_mask_radius = "999px" if rec_mask_w >= 100 else "0 999px 999px 0"
rec_marker_left = max(2.0, min(98.0, float(rec_pct)))

st.markdown(
    f'<div class="vs-split-card">'
    f'<div style="margin-bottom:9px;">'
    f'<div style="display:flex;justify-content:space-between;font-size:12px;font-weight:800;gap:6px;flex-wrap:wrap;">'
    f'<span style="color:#4c1d95;">Barra Ritenzione (1–100): {infl_rit}/100</span>'
    f'<span style="color:#475569;">Peso previsione: {pct_rit}%</span>'
    f'</div>'
    f'<div class="vs-bar-track"><div class="vs-bar-fill-rit" style="width:{infl_rit}%;"></div></div>'
    f'</div>'
    f'<div>'
    f'<div style="display:flex;justify-content:space-between;font-size:12px;font-weight:800;gap:6px;flex-wrap:wrap;">'
    f'<span style="color:#991b1b;">Barra Grasso (1–100): {infl_fat}/100</span>'
    f'<span style="color:#475569;">Peso previsione: {pct_fat}%</span>'
    f'</div>'
    f'<div class="vs-bar-track"><div class="vs-bar-fill-fat" style="width:{infl_fat}%;"></div></div>'
    f'</div>'
    f'<div style="font-size:11px;color:#64748b;margin-top:6px;">'
    f'{"Stima peso completa (Garmin + Huawei)" if has_garmin else "Stima peso parziale (senza Body Battery Garmin)"}'
    f'</div>'
    f'<div class="vs-rec-divider"></div>'
    f'<div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;font-weight:800;gap:6px;flex-wrap:wrap;">'
    f'<span style="color:#0f172a;">Recupero fisico: {rec_pct}%</span>'
    f'<span class="vs-rec-pill" style="background:{rec["bg_pill"]};color:{rec["txt_pill"]};">{rec["stato"]}</span>'
    f'</div>'
    f'<div class="vs-rec-track">'
    f'<div class="vs-rec-mask" style="width:{rec_mask_w}%;border-radius:{rec_mask_radius};"></div>'
    f'<div class="vs-rec-marker" style="left:calc({rec_marker_left:.1f}% - 6px);"></div>'
    f'</div>'
    f'<div style="display:flex;justify-content:space-between;font-size:10px;font-weight:700;color:#475569;margin-top:4px;">'
    f'<span>0% Stanchezza</span><span>50%</span><span>100% Recuperato</span>'
    f'</div>'
    f'<div style="font-size:11px;color:#334155;margin-top:5px;font-weight:600;">{rec["riepilogo"]}</div>'
    f'<div style="font-size:10.5px;color:#64748b;margin-top:2px;">{rec["tipo_stima"]}</div>'
    f'</div>',
    unsafe_allow_html=True
)

# REPORT PREVISIONE VS PESO REALE + ANALISI RISPOSTA DEL CORPO
righe_report = costruisci_report_previsioni()
verificate = [r for r in righe_report if r["previsto"] is not None and r["reale"] is not None and r["scarto"] is not None]
verificate_grezze = [r for r in verificate if r["scarto_grezzo"] is not None]
analisi = analizza_risposta_corpo()

with st.expander("Report: Peso previsto vs Peso reale", expanded=bool(verificate)):
    if verificate:
        ultimo = verificate[0]
        mae_tot = sum(abs(r["scarto"]) for r in verificate) / len(verificate)
        mae_gr_txt = f"{sum(abs(r['scarto_grezzo']) for r in verificate_grezze) / len(verificate_grezze):.2f} kg" if verificate_grezze else "in attesa"
        sc_gm = [abs(r["scarto"]) for r in verificate if r["fonte"] in ("garmin", "garmin+huawei")]
        sc_hw = [abs(r["scarto"]) for r in verificate if r["fonte"] == "huawei"]
        mae_gm = f"{sum(sc_gm)/len(sc_gm):.2f}" if sc_gm else "--"
        mae_hw = f"{sum(sc_hw)/len(sc_hw):.2f}" if sc_hw else "--"

        st.markdown(
            f'<div class="vs-grid-3" style="margin-bottom:8px;">'
            f'<div><div class="vs-stat-lbl">Ultimo previsto</div><div class="vs-stat-val">{ultimo["previsto"]:.2f}</div></div>'
            f'<div><div class="vs-stat-lbl">Peso reale</div><div class="vs-stat-val vs-stat-val-green">{ultimo["reale"]:.2f}</div></div>'
            f'<div><div class="vs-stat-lbl">Scarto</div><div class="vs-stat-val">{ultimo["scarto"]:+.2f} kg</div></div>'
            f'</div>'
            f'<div style="font-size:11.5px;color:#475569;font-weight:700;margin-bottom:6px;">'
            f'Errore medio (MAE): {mae_tot:.2f} kg • Senza adattamento: {mae_gr_txt}<br>'
            f'MAE Garmin: {mae_gm} kg • MAE Huawei: {mae_hw} kg'
            f'</div>',
            unsafe_allow_html=True
        )
        for r in righe_report[:7]:
            p_s = f'{r["previsto"]:.2f}' if r["previsto"] is not None else "--"
            r_s = f'{r["reale"]:.2f}' if r["reale"] is not None else "in attesa"
            sc_s = f'{r["scarto"]:+.2f} kg' if r["scarto"] is not None else "--"
            gr_s = f' (base {r["grezzo"]:.2f})' if r["grezzo"] is not None else ""
            st.markdown(
                f'<div class="vs-report-row">'
                f'<span><b>{r["verifica"]}</b> <span style="color:#64748b;">({r["fonte"]})</span></span>'
                f'<span>Prev: <b>{p_s}</b>{gr_s} • Reale: <b>{r_s}</b> • <b>{sc_s}</b></span>'
                f'</div>',
                unsafe_allow_html=True
            )
    else:
        st.caption("Appena avrai almeno una previsione salvata e il peso reale del giorno dopo, qui comparirà il confronto.")

    if analisi["diff_vino"] is not None:
        vino_txt = f"<b>Vino (effetto extra reale):</b> {analisi['diff_vino']:+.2f} kg rispetto ai giorni senza vino ({analisi['n_vino']} gg con, {analisi['n_no_vino']} senza)"
    else:
        vino_txt = f"<b>Vino:</b> in raccolta dati ({analisi['n_vino']}/{MIN_CAMPIONI_FATTORI} gg con vino, {analisi['n_no_vino']}/{MIN_CAMPIONI_FATTORI} senza)"

    if analisi["diff_stress"] is not None:
        str_txt = f"<b>Stress alto (≥ {SOGLIA_STRESS_ATTENZIONE}):</b> {analisi['diff_stress']:+.2f} kg extra rispetto ai giorni calmi ({analisi['n_stress_alto']} gg alti, {analisi['n_stress_ok']} normali)"
    else:
        str_txt = f"<b>Stress alto (≥ {SOGLIA_STRESS_ATTENZIONE}):</b> in raccolta dati ({analisi['n_stress_alto']}/{MIN_CAMPIONI_FATTORI} gg alti, {analisi['n_stress_ok']}/{MIN_CAMPIONI_FATTORI} normali)"

    if analisi["diff_kcal_gg"] is not None:
        segno_meta = "meno" if analisi["diff_kcal_gg"] > 0 else "più"
        kcal_abs = abs(analisi["diff_kcal_gg"])
        meta_txt = f"<b>Consumo reale stimato:</b> circa {kcal_abs} kcal/giorno in {segno_meta} della formula teorica (su {analisi['n_puliti']} gg puliti)"
    else:
        meta_txt = f"<b>Consumo reale stimato:</b> in raccolta dati ({analisi['n_puliti']}/{MIN_CAMPIONI_METABOLICO} gg puliti negli ultimi {GIORNI_FINESTRA_FATTORI} gg)"

    st.markdown(
        f'<div class="vs-learn-box">'
        f'<div class="vs-learn-title">Cosa sta imparando sul tuo corpo (ultimi {GIORNI_FINESTRA_FATTORI} giorni)</div>'
        f'• {vino_txt}<br>'
        f'• {str_txt}<br>'
        f'• {meta_txt}'
        f'</div>',
        unsafe_allow_html=True
    )

    if peso_att is not None and st.button("Aggiorna confronto con peso di oggi", key="btn_agg_report"):
        aggiorna_verifica_peso_reale(oggi_str, peso_att)
        st.rerun()

# MEDIE PESO E GRAFICO (DA VENERDÌ 1 GENNAIO 2027)
pesate_ord = estrai_pesate_ordinate(misure)
periodi_avg = [
    ("Settimanale", 7),
    ("Mensile", 30),
    ("3 Mesi", 90),
    ("Annua", 365),
]

with st.expander("Medie Peso e Grafico (dal 01/01/2027)", expanded=True):
    if not pesate_ord:
        st.info("Inserisci almeno una pesata per calcolare le medie e vedere il grafico.")
    else:
        modalita_avg = st.radio(
            "Modalità medie",
            ["Storico fino alla data scelta", "Solo dal 01/01/2027 in poi"],
            horizontal=True,
            label_visibility="collapsed",
            key="avg_modalita",
        )
        solo_nuovo_ciclo = (modalita_avg == "Solo dal 01/01/2027 in poi")
        stats_per_periodo = {}

        if solo_nuovo_ciclo:
            p_base_1gen, d_base_1gen = None, None
            for d, p in pesate_ord:
                if d == DATA_START_MEDIE:
                    d_base_1gen, p_base_1gen = d, p
                    break
            if p_base_1gen is None:
                for d, p in pesate_ord:
                    if d > DATA_START_MEDIE:
                        d_base_1gen, p_base_1gen = d, p
                        break
            if p_base_1gen is None:
                for d, p in reversed(pesate_ord):
                    if d < DATA_START_MEDIE:
                        d_base_1gen, p_base_1gen = d, p
                        break

            d_fine_ciclo = max(DATA_START_MEDIE, pesate_ord[-1][0])
            for nome_p, n_gg in periodi_avg:
                s = calcola_statistiche_periodo(pesate_ord, d_fine_ciclo, n_gg, solo_da_inizio=True)
                s["peso_rif"] = p_base_1gen
                s["data_rif_eff"] = d_base_1gen
                s["diff_media"] = round(s["media"] - p_base_1gen, 2) if (s["media"] is not None and p_base_1gen is not None) else None
                s["diff_inizio"] = round(s["punti"][-1][1] - p_base_1gen, 2) if (s["punti"] and p_base_1gen is not None) else None
                stats_per_periodo[nome_p] = s

            rif_val_txt = f"{p_base_1gen:.2f} kg" if p_base_1gen is not None else "--"
            rif_data_txt = d_base_1gen.strftime("%d/%m/%Y") if d_base_1gen else "N/D"
            st.caption(f"Nuovo ciclo dal 01/01/2027 • Peso base ({rif_data_txt}): **{rif_val_txt}** • Segno +/-: media del periodo rispetto al peso base.")
        else:
            ieri_default = max(DATA_START_MEDIE, now_it().date() - timedelta(days=1))
            data_rif_sel = st.date_input(
                "Data di riferimento (predefinita: ieri)",
                value=ieri_default,
                format="DD/MM/YYYY",
                key="avg_data_rif",
            )
            for nome_p, n_gg in periodi_avg:
                stats_per_periodo[nome_p] = calcola_statistiche_periodo(pesate_ord, data_rif_sel, n_gg, solo_da_inizio=False)

            ref_s = stats_per_periodo["Settimanale"]
            p_rif_v, d_rif_v = ref_s["peso_rif"], ref_s["data_rif_eff"]
            if p_rif_v is not None and d_rif_v is not None:
                nota_fallback = "" if d_rif_v == data_rif_sel else f" (nessuna pesata il {data_rif_sel.strftime('%d/%m/%Y')}, usato il {d_rif_v.strftime('%d/%m/%Y')})"
                st.caption(f"Peso di riferimento ({d_rif_v.strftime('%d/%m/%Y')}): **{p_rif_v:.2f} kg**{nota_fallback} • Segno +/-: quanto hai preso (+) o perso (-) rispetto alla media.")
            else:
                st.caption("Nessuna pesata trovata fino alla data scelta.")

        periodo_scelto = st.radio(
            "Seleziona la media per il grafico",
            [nome_p for nome_p, _ in periodi_avg],
            horizontal=True,
            key="avg_periodo_scelto",
        )

        cards_html = []
        for nome_p, _ in periodi_avg:
            s = stats_per_periodo[nome_p]
            cls_act = " vs-avg-card-active" if nome_p == periodo_scelto else ""
            val_s = f"{s['media']:.2f} kg" if s["media"] is not None else "--"
            diff_txt, bg_d, txt_d = badge_diff_peso(s["diff_media"])
            n_pts = len(s["punti"])
            lbl_pesate = "pesata" if n_pts == 1 else "pesate"
            sub_s = f"su {n_pts} {lbl_pesate}"
            cards_html.append(
                f'<div class="vs-avg-card{cls_act}">'
                f'<div class="vs-avg-lbl">{nome_p}</div>'
                f'<div class="vs-avg-val">{val_s}</div>'
                f'<div class="vs-avg-diff" style="background:{bg_d};color:{txt_d};">{diff_txt}</div>'
                f'<div class="vs-avg-sub">{sub_s}</div>'
                f'</div>'
            )

        st.markdown('<div class="vs-avg-grid">' + "".join(cards_html) + '</div>', unsafe_allow_html=True)

        stats_sel = stats_per_periodo[periodo_scelto]
        svg_html = genera_svg_grafico_peso(stats_sel)
        if svg_html:
            rif_lbl_leg = f"Peso rif. {stats_sel['peso_rif']:.2f} kg" if stats_sel["peso_rif"] is not None else "Peso rif. N/D"
            d_ini_s = stats_sel["punti"][0][0].strftime("%d/%m/%y")
            d_fin_s = stats_sel["punti"][-1][0].strftime("%d/%m/%y")
            diff_ini_txt = f"{stats_sel['diff_inizio']:+.2f} kg" if stats_sel["diff_inizio"] is not None else "--"
            lbl_ini = "Ultima vs 01/01" if solo_nuovo_ciclo else "Inizio→Rif"

            st.markdown(
                f'<div class="vs-chart-box">'
                f'<div class="vs-chart-legend">'
                f'<span class="vs-legend-item"><span class="vs-legend-dot" style="background:#059669;"></span>Peso ({periodo_scelto})</span>'
                f'<span class="vs-legend-item"><span class="vs-legend-dot" style="background:#0284c7;"></span>Media {stats_sel["media"]:.2f} kg</span>'
                f'<span class="vs-legend-item"><span class="vs-legend-dot" style="background:#d97706;"></span>{rif_lbl_leg}</span>'
                f'</div>'
                f'{svg_html}'
                f'<div class="vs-chart-meta">'
                f'Dal {d_ini_s} al {d_fin_s} • Min {stats_sel["min_kg"]:.2f} • Max {stats_sel["max_kg"]:.2f} • {lbl_ini}: {diff_ini_txt}'
                f'</div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.caption("Nessuna pesata registrata nel periodo selezionato.")

# MISURE DEL CORPO
st.markdown(
    f'<div class="vs-card">'
    f'<div class="vs-card-title">Misure del corpo</div>'
    f'<div class="vs-grid-4">'
    f'<div><div class="vs-stat-lbl">Vita</div><div class="vs-stat-val">{ultima.get("vita_cm") or "--"}</div></div>'
    f'<div><div class="vs-stat-lbl">Addome</div><div class="vs-stat-val">{ultima.get("addome_cm") or "--"}</div></div>'
    f'<div><div class="vs-stat-lbl">Polso</div><div class="vs-stat-val">{ultima.get("polso_cm") or "--"}</div></div>'
    f'<div><div class="vs-stat-lbl">Collo</div><div class="vs-stat-val">{ultima.get("collo_cm") or "--"}</div></div>'
    f'</div></div>',
    unsafe_allow_html=True
)
with st.expander("Aggiorna misure del corpo", expanded=False):
    with st.form("form_misure"):
        c1, c2 = st.columns(2)
        v_in = c1.number_input("Vita", 0.0, 160.0, float(ultima.get("vita_cm") or 0.0), 0.5)
        a_in = c2.number_input("Addome", 0.0, 160.0, float(ultima.get("addome_cm") or 0.0), 0.5)
        c3, c4 = st.columns(2)
        p_in = c3.number_input("Polso", 0.0, 40.0, float(ultima.get("polso_cm") or 0.0), 0.5)
        cl_in = c4.number_input("Collo", 0.0, 60.0, float(ultima.get("collo_cm") or 0.0), 0.5)
        if st.form_submit_button("Salva misure"):
            salva_peso_e_misure(peso_att or 76.0, v_in, a_in, p_in, cl_in, invia_garmin=False)
            st.rerun()

# BICCHIERI DI VINO
with st.form("form_vino"):
    st.markdown("**Bicchieri di vino**")
    vc1, vc2 = st.columns(2)
    vp_in = vc1.number_input("Pranzo", 0, 10, vino_p, 1)
    vc_in = vc2.number_input("Cena", 0, 10, vino_c, 1)
    if st.form_submit_button("Salva vino"):
        set_huawei(vino_pranzo=int(vp_in), vino_cena=int(vc_in))
        if peso_att is not None:
            calcola_previsione_domani(
                peso_att, deficit + (int(vp_in) + int(vc_in)) * KCAL_VINO, cal_bruciate,
                int(vp_in) + int(vc_in), stress_eff, bb_eff, has_garmin=has_garmin, salva=True,
                cal_gm_oggi=cal_gm, cal_hw_oggi=cal_hw
            )
        st.rerun()

# COACH + DOMANDE LIBERE
c_coach, c_spiega = st.columns(2)
if c_coach.button("Analisi Coach", type="primary"):
    ora_now = now_it()
    pasto_target = "CENA" if ora_now.hour >= 16 else "PRANZO"
    with st.spinner("..."):
        st.session_state["coach_txt"] = chiedi_coach(
            f"{PROFILO_UTENTE}\nOra: {ora_now.strftime('%H:%M')} -> consiglia ESCLUSIVAMENTE per {pasto_target}.\n"
            f"Calorie previste+vino: {assunte_previste} kcal • Bonus bruciate: +{cal_bruciate} kcal • Bilancio: {bilancio_kcal:+d} kcal.\n"
            f"Influsso ritenzione {infl_rit}/100 ({pct_rit}%), grasso {infl_fat}/100 ({pct_fat}%), "
            f"adattamento personale {corr_sp:+.2f} kg (su {n_camp} gg), "
            f"recupero fisico {rec_pct}% ({rec['stato']}, {rec['ultima_corsa']}), peso {peso_att} kg vs 75 kg."
        )
if c_spiega.button("Spiegazione giornata"):
    with st.spinner("..."):
        st.session_state["coach_txt"] = chiedi_coach(
            f"{PROFILO_UTENTE}\nSintetizza in 4-5 righe la giornata: cibo {deficit}, vino {vino_tot} bicch., bruciate {cal_bruciate}, "
            f"bilancio {bilancio_kcal:+d}, ritenzione {infl_rit}/100 ({pct_rit}%), grasso {infl_fat}/100 ({pct_fat}%), "
            f"adattamento personale {corr_sp:+.2f} kg, recupero fisico {rec_pct}% ({rec['ultima_corsa']})."
        )
if st.session_state.get("coach_txt"):
    st.info(st.session_state["coach_txt"])

with st.form("form_domanda_coach"):
    st.markdown("**Fai una domanda al Coach**")
    domanda_utente = st.text_area("Scrivi la tua domanda", placeholder="Es: oggi pesa di più il grasso o la ritenzione?", height=75, label_visibility="collapsed")
    if st.form_submit_button("Invia domanda", type="primary"):
        testo_dom = str(domanda_utente or "").strip()
        if testo_dom:
            with st.spinner("Rispondo..."):
                st.session_state["risposta_domanda"] = chiedi_coach(
                    f"{PROFILO_UTENTE}\nPeso {peso_att} kg, bilancio {bilancio_kcal:+d}, vino {vino_tot}, "
                    f"ritenzione {infl_rit}/100 ({pct_rit}%), grasso {infl_fat}/100 ({pct_fat}%), "
                    f"adattamento personale {corr_sp:+.2f} kg, "
                    f"recupero fisico {rec_pct}% ({rec['stato']}, {rec['ultima_corsa']}).\nDomanda: {testo_dom}"
                )
        else:
            st.warning("Scrivi prima una domanda.")
if st.session_state.get("risposta_domanda"):
    st.info(st.session_state["risposta_domanda"])

# CHIUSURA GIORNATA
chiusa = bool(st.session_state.get("giornata_conclusa"))
ora_chiusura = st.session_state.get("ora_chiusura") or now_it().strftime("%H:%M")
if chiusa:
    prev_dom = (st.session_state.get("previsioni") or {}).get((now_it().date() + timedelta(days=1)).isoformat(), {})
    p_txt = f"{prev_dom['peso_previsto_kg']:.2f} kg ({prev_dom.get('delta_kg', 0):+.2f})" if prev_dom.get("peso_previsto_kg") is not None else "N/D"
    st.markdown(f'<div class="vs-close-box">Giornata chiusa alle {ora_chiusura} — Previsione domani: {p_txt}</div>', unsafe_allow_html=True)

cc1, cc2 = st.columns(2)
if cc1.button("Chiudi Giornata", type="primary" if not chiusa else "secondary"):
    ora_now = now_it().strftime("%H:%M")
    st.session_state["giornata_conclusa"] = True
    st.session_state["ora_chiusura"] = ora_now
    if peso_att is not None:
        calcola_previsione_domani(
            peso_att, assunte_previste, cal_bruciate, vino_tot,
            stress_eff, bb_eff, has_garmin=has_garmin, salva=True,
            cal_gm_oggi=cal_gm, cal_hw_oggi=cal_hw
        )
    salva_gist({"chiusura_giornata": {"data": oggi_str, "attiva": True, "ora": ora_now}})
    st.rerun()

if cc2.button("Annulla Giornata", type="primary" if chiusa else "secondary"):
    st.session_state["giornata_conclusa"] = False
    st.session_state["ora_chiusura"] = None
    salva_gist({"chiusura_giornata": {"data": oggi_str, "attiva": False, "ora": None}})
    st.rerun()
