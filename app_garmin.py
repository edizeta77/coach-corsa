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

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"
HUAWEI_FILE = "huawei_manuale.json"
DEFICIT_FILE = "deficit_giornaliero.json"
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


def aggiorna_verifica_peso_reale(data_str, peso_kg):
    ieri = (datetime.fromisoformat(data_str).date() - timedelta(days=1)).isoformat()
    storico_sp = dict(st.session_state.get("storico_stress_peso") or {})
    voce = dict(storico_sp.get(ieri) or {})
    prev_map = st.session_state.get("previsioni") or {}
    prev_oggi = (prev_map.get(data_str) or {}).get("peso_previsto_kg")
    if voce or prev_oggi is not None:
        voce["data_giorno"] = ieri
        voce["data_verifica"] = data_str
        voce["peso_reale_mattina_dopo_kg"] = round(float(peso_kg), 2)
        if prev_oggi is not None:
            voce["peso_previsto_kg"] = round(float(prev_oggi), 2)
            voce["scarto_kg"] = round(float(peso_kg) - float(prev_oggi), 2)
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

        reale_kg = to_float(voce.get("peso_reale_mattina_dopo_kg"), None)
        if reale_kg is None and d_verifica in misure_map:
            reale_kg = to_float(misure_map[d_verifica].get("peso_kg"), None)

        if prev_kg is None and reale_kg is None:
            continue

        scarto = round(reale_kg - prev_kg, 2) if (prev_kg is not None and reale_kg is not None) else None
        fonte = voce.get("fonte_giornata") or prev_info.get("fonte_giornata") or "misto"
        righe.append({
            "giorno": d_giorno,
            "verifica": d_verifica,
            "previsto": prev_kg,
            "reale": reale_kg,
            "scarto": scarto,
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

    s_int = to_int(stress_val, 0)
    b_int = to_int(bb_val, 100)
    fattore_stress = 1.0 if has_garmin else 0.5
    if s
