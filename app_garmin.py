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
.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 3.5rem !important;
    max-width: 760px !important;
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
    border-radius: 18px !important;
    padding: 18px 20px !important;
    margin-bottom: 14px !important;
    overflow: visible !important;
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
    min-height: 46px !important;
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
    padding: 10px 12px !important;
}
[data-testid="stNumberInput"] button {
    background-color: #e2e8f0 !important;
    color: #0f172a !important;
    border-color: #94a3b8 !important;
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

/* Finestra previsione peso COMPATTA */
.vs-card-dark {
    background: linear-gradient(145deg, #0f172a 0%, #064e3b 100%);
    color: #f8fafc !important;
    border-radius: 18px;
    padding: 13px 16px;
    margin: 8px 0 10px 0;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.14);
}
.vs-eyebrow {
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #a7f3d0 !important;
}
.vs-big-num {
    font-size: 30px;
    font-weight: 800;
    line-height: 1.1;
    letter-spacing: -0.02em;
    color: #ffffff !important;
    margin-top: 4px;
}
.vs-pill-dark {
    display: inline-block;
    background: rgba(255,255,255,0.18);
    color: #ffffff !important;
    font-size: 11px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 999px;
    margin-left: 8px;
    vertical-align: middle;
}
.vs-sub-dark {
    font-size: 12px;
    color: #e2e8f0 !important;
    margin-top: 6px;
}

/* Termometro viola/indaco Ritenzione vs Grasso */
.vs-card-rit {
    background: #ffffff;
    border: 1px solid #c4b5fd;
    border-left: 5px solid #6d28d9;
    border-radius: 18px;
    padding: 13px 16px;
    margin: 8px 0 12px 0;
    box-shadow: 0 4px 14px rgba(109, 40, 217, 0.06);
}

.vs-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 20px;
    padding: 16px 18px;
    margin: 10px 0 14px 0;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
}
.vs-card-title {
    font-size: 15px;
    font-weight: 800;
    color: #0f172a !important;
    margin-bottom: 10px;
}
.vs-grid-3 {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    text-align: center;
}
.vs-grid-4 {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
    text-align: center;
}
@media (max-width: 640px) {
    .vs-grid-4 { grid-template-columns: repeat(2, 1fr); }
    .vs-big-num { font-size: 26px; }
}
.vs-stat-lbl {
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    color: #475569 !important;
}
.vs-stat-val {
    font-size: 26px;
    font-weight: 800;
    color: #0f172a !important;
    margin-top: 2px;
}
.vs-stat-val-green { color: #047857 !important; }
.vs-mini-box {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 14px;
    padding: 10px 12px;
    margin-top: 12px;
}
.vs-mini-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 8px;
    font-size: 12px;
    font-weight: 700;
}
.vs-badge {
    background: #e2e8f0;
    color: #0f172a !important;
    padding: 3px 9px;
    border-radius: 999px;
}
.vs-badge-ok {
    background: #d1fae5;
    color: #065f46 !important;
}
.vs-report-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 10px;
    border-bottom: 1px solid #e2e8f0;
    font-size: 13px;
    gap: 8px;
    flex-wrap: wrap;
}
.vs-report-row:last-child { border-bottom: none; }
.vs-close-box {
    background: #ecfdf5;
    border: 1.5px solid #6ee7b7;
    border-left: 6px solid #065f46;
    border-radius: 16px;
    padding: 13px 15px;
    margin: 12px 0;
    font-weight: 700;
    color: #0f172a !important;
}
div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
    width: 100%;
    min-height: 46px;
    border-radius: 999px;
    font-weight: 700;
    background: #0f172a !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
    border: none !important;
}
div.stButton > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button[kind="primary"] {
    background: #047857 !important;
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
.vs-inline-sync div.stButton > button {
    min-height: 36px !important;
    padding: 4px 10px !important;
    font-size: 12px !important;
    border-radius: 12px !important;
}
.vs-inline-hw div[data-testid="stForm"] {
    background: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 12px !important;
    padding: 8px 10px !important;
    margin: 6px 0 0 0 !important;
}
.vs-inline-hw div[data-testid="stFormSubmitButton"] > button {
    min-height: 34px !important;
    padding: 4px 10px !important;
    font-size: 12px !important;
    border-radius: 10px !important;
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
    base = dict(carica_gist(forza=True) or st.session_state.get("_gist_cache") or {})
    base.update(patch)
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
        pass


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
        righe.append({
            "giorno": d_giorno,
            "verifica": d_verifica,
            "previsto": prev_kg,
            "reale": reale_kg,
            "scarto": scarto,
            "vino": to_int(voce.get("vino"), 0),
            "stress": voce.get("stress"),
        })
    return righe


def stima_ritenzione_vs_grasso(bilancio_kcal, vino_tot, stress_val, bb_val, has_garmin):
    """
    Restituisce (pos_0_100, etichetta, nota_breve)
    0 = molto probabilmente ACQUA/RITENZIONE
    50 = MISTO / INCERTO
    100 = molto probabilmente GRASSO (se in surplus)
    """
    punteggio = 50.0  # partenza neutra

    # Segnali pro-ritenzione (spostano verso sinistra)
    if vino_tot >= 2:
        punteggio -= 26
    elif vino_tot == 1:
        punteggio -= 12

    s_int = to_int(stress_val, 0)
    if s_int >= SOGLIA_STRESS_CRITICA:
        punteggio -= (22 if has_garmin else 11)
    elif s_int >= SOGLIA_STRESS_ATTENZIONE:
        punteggio -= (12 if has_garmin else 6)

    if has_garmin and bb_val is not None:
        b_int = to_int(bb_val, 100)
        if b_int <= SOGLIA_BB_CRITICA:
            punteggio -= 18
        elif b_int <= SOGLIA_BB_ATTENZIONE:
            punteggio -= 10

    # Segnali energetici (bilancio)
    if bilancio_kcal <= -250:
        punteggio -= 18  # impossibile sia grasso se sei in deficit netto
    elif bilancio_kcal <= 0:
        punteggio -= 6
    elif bilancio_kcal >= 450:
        punteggio += 28
    elif bilancio_kcal >= 200:
        punteggio += 15
    else:
        punteggio += 5

    pos = max(0.0, min(100.0, punteggio))
    if pos <= 33:
        lbl = "Prevalenza Ritenzione / Acqua"
    elif pos <= 66:
        lbl = "Segnale Misto / Neutro"
    else:
        lbl = "Più rischio Grasso (surplus)"

    fonte = "Dati completi (Garmin + Huawei)" if has_garmin else "Dati parziali (senza Body Battery Garmin)"
    return pos, lbl, fonte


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


def get_correzione_appresa_corpo(vino_oggi=0, stress_oggi=0):
    storico_sp = st.session_state.get("storico_stress_peso") or {}
    scarti_base = []
    scarti_vino = []
    scarti_stress = []

    for v in storico_sp.values():
        if not isinstance(v, dict):
            continue
        scarto = to_float(v.get("scarto_kg"), None)
        if scarto is None:
            continue
        s = to_int(v.get("stress"), 0)
        vn = to_int(v.get("vino"), 0)
        if s >= SOGLIA_STRESS_ATTENZIONE:
            scarti_stress.append(scarto)
        elif vn >= 1:
            scarti_vino.append(scarto)
        else:
            scarti_base.append(scarto)

    corr = 0.0
    n_tot = len(scarti_base) + len(scarti_vino) + len(scarti_stress)

    if len(scarti_base) >= 2:
        corr += sum(scarti_base) / len(scarti_base)
    if vino_oggi >= 1 and len(scarti_vino) >= 2:
        corr += (sum(scarti_vino) / len(scarti_vino)) * 0.7
    if to_int(stress_oggi, 0) >= SOGLIA_STRESS_ATTENZIONE and len(scarti_stress) >= 1:
        corr += (sum(scarti_stress) / len(scarti_stress)) * 0.7

    corr = round(max(-0.35, min(0.35, corr)), 2)
    return corr, n_tot


def calcola_previsione_domani(peso_kg, assunte_previste, cal_bruciate, vino_tot, stress_val=None, bb_val=None, salva=True):
    if peso_kg is None:
        return None
    bmr = 10 * float(peso_kg) + 6.25 * ALTEZZA_CM - 5 * ETA_ATLETA + 5
    dispendio = bmr + max(0, to_int(cal_bruciate, 0))
    delta = (max(0, to_int(assunte_previste, TETTO_KCAL)) - dispendio) / 7700.0
    if vino_tot >= 2:
        delta += 0.16
    elif vino_tot == 1:
        delta += 0.07
    s_int = to_int(stress_val, 0)
    b_int = to_int(bb_val, 100)
    if s_int >= SOGLIA_STRESS_CRITICA or b_int <= SOGLIA_BB_CRITICA:
        delta += 0.14
    elif s_int >= SOGLIA_STRESS_ATTENZIONE or b_int <= SOGLIA_BB_ATTENZIONE:
        delta += 0.06
    corr, n_camp = get_correzione_appresa_corpo(vino_oggi=vino_tot, stress_oggi=s_int)
    delta = max(-0.35, min(0.50, delta + corr))
    previsto = round(float(peso_kg) + delta, 2)
    risultato = (previsto, round(delta, 2), corr, n_camp)
    if salva:
        oggi = now_it().date().isoformat()
        domani = (now_it().date() + timedelta(days=1)).isoformat()
        prev_map = dict(st.session_state.get("previsioni") or {})
        prev_map[domani] = {"peso_previsto_kg": previsto, "delta_kg": round(delta, 2), "data": oggi}
        st.session_state["previsioni"] = prev_map
        storico_sp = dict(st.session_state.get("storico_stress_peso") or {})
        voce = dict(storico_sp.get(oggi) or {})
        voce.update({"data_giorno": oggi, "stress": s_int, "calorie_bruciate": to_int(cal_bruciate, 0), "vino": vino_tot, "peso_previsto_domani_kg": previsto, "peso_previsto_kg": previsto})
        storico_sp[oggi] = voce
        st.session_state["storico_stress_peso"] = storico_sp
        salva_gist({"previsioni": prev_map, "storico_stress_peso": storico_sp})
    return risultato


def sync_garmin_sommando_huawei():
    garmin_client.clear()
    c = garmin_client()
    oggi = now_it().date().isoformat()
    summary = c.get_user_summary(oggi) or {}
    cal_gm = to_int(summary.get("activeKilocalories"), 0)
    stress_gm = summary.get("averageStressLevel") or summary.get("mostRecentStressLevel")
    bb_gm = summary.get("bodyBatteryMostRecentValue")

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
    salva_gist({"garmin_oggi": st.session_state["garmin_oggi"]})
    return st.session_state["garmin_oggi"]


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
misure = get_misure()
ultima = misure[0] if misure else {}
peso_att = to_float(ultima.get("peso_kg"), None)
peso_ieri = to_float(misure[1].get("peso_kg"), None) if len(misure) > 1 else None

cal_hw = max(0, to_int(hw.get("calorie"), 0))
cal_gm = max(0, to_int(gm.get("calorie_attive"), 0))
cal_bruciate = (cal_gm + cal_hw) if gm else cal_hw

vino_p = max(0, to_int(hw.get("vino_pranzo"), 0))
vino_c = max(0, to_int(hw.get("vino_cena"), 0))
vino_tot = vino_p + vino_c
kcal_vino = vino_tot * KCAL_VINO

stress_eff = hw.get("stress") if hw.get("stress") is not None else gm.get("stress")
bb_eff = gm.get("body_battery")

bmr_oggi = int(round(10 * float(peso_att or 76.0) + 6.25 * ALTEZZA_CM - 5 * ETA_ATLETA + 5))
assunte_previste = deficit + kcal_vino
dispendio_totale = bmr_oggi + cal_bruciate
bilancio_kcal = assunte_previste - dispendio_totale

if st.session_state.get("msg_garmin"):
    st.caption(st.session_state["msg_garmin"])

# 1. TERMOMETRO DEFICIT GIORNATA + SYNC GARMIN COMPATTO + BOX HUAWEI
if bilancio_kcal <= -200:
    stato_lbl = f"DEFICIT {bilancio_kcal} kcal"
    col_term = "#059669"
    bg_pill = "#d1fae5"
    txt_pill = "#065f46"
elif bilancio_kcal <= 0:
    stato_lbl = f"LEGGERO DEFICIT {bilancio_kcal} kcal"
    col_term = "#d97706"
    bg_pill = "#fef3c7"
    txt_pill = "#92400e"
else:
    stato_lbl = f"SURPLUS +{bilancio_kcal} kcal"
    col_term = "#dc2626"
    bg_pill = "#fee2e2"
    txt_pill = "#991b1b"

pos_perc = max(0.0, min(100.0, ((bilancio_kcal + 800.0) / 1600.0) * 100.0))
gm_ora = gm.get("aggiornato") or "--:--"
bb_gm = gm.get("body_battery")
stress_gm = gm.get("stress")
bb_txt = f"{to_int(bb_gm)}%" if bb_gm is not None else "--"
stress_gm_txt = f"{to_int(stress_gm)}" if stress_gm is not None else "--"

st.markdown(
    f'<div class="vs-card">'
    f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:10px;">'
    f'<span class="vs-card-title" style="margin:0;">1. Termometro Deficit Giornata</span>'
    f'<span style="background:{bg_pill};color:{txt_pill};font-size:12px;font-weight:800;padding:4px 10px;border-radius:999px;">{stato_lbl}</span>'
    f'</div>'
    f'<div class="vs-grid-3">'
    f'<div><div class="vs-stat-lbl">Previste + Vino</div><div class="vs-stat-val">{assunte_previste}</div></div>'
    f'<div><div class="vs-stat-lbl">Bonus Bruciate</div><div class="vs-stat-val vs-stat-val-green">+{cal_bruciate}</div></div>'
    f'<div><div class="vs-stat-lbl">Bilancio</div><div class="vs-stat-val" style="color:{col_term} !important;">{bilancio_kcal:+d}</div></div>'
    f'</div>'
    f'<div style="position:relative;width:100%;height:14px;border-radius:999px;margin-top:14px;background:linear-gradient(90deg, #059669 0%, #34d399 35%, #fbbf24 50%, #f87171 75%, #dc2626 100%);">'
    f'<div style="position:absolute;left:50%;top:-2px;width:2px;height:18px;background:#0f172a;opacity:0.45;"></div>'
    f'<div style="position:absolute;left:calc({pos_perc:.1f}% - 7px);top:-3px;width:14px;height:20px;background:#0f172a;border:2px solid #ffffff;border-radius:6px;box-shadow:0 2px 6px rgba(0,0,0,0.28);"></div>'
    f'</div>'
    f'<div style="display:flex;justify-content:space-between;font-size:11px;font-weight:700;color:#475569;margin-top:6px;">'
    f'<span>Deficit (-800)</span><span>Pareggio (0)</span><span>Surplus (+800)</span>'
    f'</div>'
    f'<div class="vs-mini-box">'
    f'<div class="vs-mini-badges">'
    f'<span class="vs-badge vs-badge-ok">Garmin: {cal_gm} kcal ({gm_ora})</span>'
    f'<span class="vs-badge">Huawei: +{cal_hw} kcal</span>'
    f'<span class="vs-badge">Totale: {cal_bruciate} kcal</span>'
    f'<span class="vs-badge">BB GM: {bb_txt}</span>'
    f'<span class="vs-badge">Stress GM: {stress_gm_txt}</span>'
    f'</div>'
    f'<div style="font-size:12px;color:#475569;font-weight:600;">'
    f'Cibo {deficit} + Vino {kcal_vino} ({vino_tot} bicch.) − (Basale {bmr_oggi} + Attive {cal_bruciate})'
    f'</div>'
    f'</div>'
    f'</div>',
    unsafe_allow_html=True
)

col_sync, col_hw_wrap = st.columns([1.05, 2.35])
with col_sync:
    st.markdown('<div class="vs-inline-sync">', unsafe_allow_html=True)
    if st.button("Sync Garmin", key="btn_sync_term", type="primary"):
        try:
            res = sync_garmin_sommando_huawei()
            st.session_state["msg_garmin"] = f"Garmin {res['calorie_attive']} + Huawei {res['calorie_huawei_sommate']} = {res['calorie_sommate_huawei']} kcal"
            if peso_att is not None:
                st.session_state["prev_domani"] = calcola_previsione_domani(
                    peso_att, assunte_previste, res["calorie_sommate_huawei"],
                    vino_tot, hw.get("stress") or res.get("stress"), res.get("body_battery"), salva=True
                )
            st.rerun()
        except Exception as e:
            st.error(f"Errore Garmin: {e}")
            st.code(traceback.format_exc())
    st.markdown('</div>', unsafe_allow_html=True)

with col_hw_wrap:
    st.markdown('<div class="vs-inline-hw">', unsafe_allow_html=True)
    with st.form("form_huawei_term"):
        hc1, hc2, hc3 = st.columns([1.2, 1.0, 0.9])
        h_cal = hc1.number_input("Kcal HW", 0, 10000, cal_hw, 10, key="hw_cal_term")
        h_str = hc2.number_input("Stress", 0, 100, to_int(hw.get("stress"), 0), 1, key="hw_str_term")
        if hc3.form_submit_button("Salva HW"):
            set_huawei(calorie=int(h_cal), stress=(int(h_str) if h_str > 0 else None))
            if gm:
                gm_agg = dict(gm)
                gm_agg["calorie_huawei_sommate"] = int(h_cal)
                gm_agg["calorie_sommate_huawei"] = to_int(gm.get("calorie_attive"), 0) + int(h_cal)
                gm_agg["data"] = oggi_str
                st.session_state["garmin_oggi"] = gm_agg
                salva_gist({"garmin_oggi": gm_agg})
            if peso_att is not None:
                tot_agg = (to_int(gm.get("calorie_attive"), 0) + int(h_cal)) if gm else int(h_cal)
                st.session_state["prev_domani"] = calcola_previsione_domani(
                    peso_att, assunte_previste, tot_agg, vino_tot,
                    int(h_str) if h_str > 0 else gm.get("stress"), bb_eff, salva=True
                )
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

with st.form("form_deficit"):
    nuovo_def = st.number_input("Calorie previste giornata (kcal)", min_value=0, max_value=5000, value=deficit, step=50)
    if st.form_submit_button("Salva calorie previste"):
        set_deficit(nuovo_def)
        st.rerun()

# 2. INSERISCI PESO
with st.form("form_peso"):
    peso_in = st.number_input("2. Inserisci peso (kg)", min_value=40.0, max_value=180.0, value=peso_att or 76.0, step=0.1, format="%.2f")
    invia_gm = st.checkbox("Invia anche a Garmin Connect", value=True)
    salva_peso_btn = st.form_submit_button("Salva peso", type="primary")

if salva_peso_btn:
    _, ok_g, msg_g = salva_peso_e_misure(peso_in, invia_garmin=invia_gm)
    st.session_state["msg_garmin"] = msg_g if ok_g else f"⚠️ {msg_g}"
    peso_att = float(peso_in)
    st.session_state["prev_domani"] = calcola_previsione_domani(peso_att, assunte_previste, cal_bruciate, vino_tot, stress_eff, bb_eff, salva=True)
    st.rerun()

# 3. PREVISIONE PESO DOMANI (PIÙ COMPATTA)
prev_tuple = st.session_state.get("prev_domani")
if prev_tuple is None and peso_att is not None:
    prev_tuple = calcola_previsione_domani(peso_att, assunte_previste, cal_bruciate, vino_tot, stress_eff, bb_eff, salva=False)

if prev_tuple:
    prev_kg, prev_delta, corr_sp, n_camp = prev_tuple
    diff_75 = round(peso_att - PESO_TARGET, 2) if peso_att is not None else 0.0
    confronto_ieri = f" • Ieri: {peso_ieri:.2f} ({peso_att - peso_ieri:+.2f})" if (peso_att is not None and peso_ieri is not None) else ""
    sp_txt = f" • Corr: {corr_sp:+.2f} ({n_camp}gg)" if n_camp > 0 else ""
    st.markdown(
        f'<div class="vs-card-dark">'
        f'<div class="vs-eyebrow">3. Previsione peso domani</div>'
        f'<div class="vs-big-num">{prev_kg:.2f} kg<span class="vs-pill-dark">{prev_delta:+.2f} kg</span></div>'
        f'<div class="vs-sub-dark">Attuale: {peso_att:.2f} • Target 75 ({diff_75:+.2f}){confronto_ieri}{sp_txt}</div>'
        f'</div>',
        unsafe_allow_html=True
    )
else:
    st.markdown(
        '<div class="vs-card-dark">'
        '<div class="vs-eyebrow">3. Previsione peso domani</div>'
        '<div class="vs-big-num">--.-- kg<span class="vs-pill-dark">Inserisci peso</span></div>'
        '</div>',
        unsafe_allow_html=True
    )

# TERMOMETRO RITENZIONE / ACQUA vs GRASSO (VIOLA/INDACO)
rit_pos, rit_lbl, rit_fonte = stima_ritenzione_vs_grasso(bilancio_kcal, vino_tot, stress_eff, bb_eff, has_garmin)
st.markdown(
    f'<div class="vs-card-rit">'
    f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">'
    f'<span style="font-size:13px;font-weight:800;color:#4c1d95;">Termometro: Ritenzione / Acqua vs Grasso</span>'
    f'<span style="background:#ede9fe;color:#4c1d95;font-size:11px;font-weight:800;padding:3px 9px;border-radius:999px;">{rit_lbl}</span>'
    f'</div>'
    f'<div style="position:relative;width:100%;height:12px;border-radius:999px;margin-top:10px;background:linear-gradient(90deg, #06b6d4 0%, #6366f1 50%, #9333ea 100%);">'
    f'<div style="position:absolute;left:50%;top:-2px;width:2px;height:16px;background:#0f172a;opacity:0.35;"></div>'
    f'<div style="position:absolute;left:calc({rit_pos:.1f}% - 6px);top:-3px;width:12px;height:18px;background:#1e1b4b;border:2px solid #ffffff;border-radius:5px;box-shadow:0 2px 5px rgba(0,0,0,0.28);"></div>'
    f'</div>'
    f'<div style="display:flex;justify-content:space-between;font-size:10.5px;font-weight:700;color:#475569;margin-top:5px;">'
    f'<span>Acqua / Ritenzione</span><span>Misto</span><span>Rischio Grasso</span>'
    f'</div>'
    f'<div style="font-size:11px;color:#64748b;margin-top:5px;">Stima indicativa • {rit_fonte}</div>'
    f'</div>',
    unsafe_allow_html=True
)

# REPORT PREVISIONE VS PESO REALE
righe_report = costruisci_report_previsioni()
verificate = [r for r in righe_report if r["previsto"] is not None and r["reale"] is not None and r["scarto"] is not None]

with st.expander("Report: Peso previsto vs Peso reale", expanded=bool(verificate)):
    if verificate:
        ultimo = verificate[0]
        mae = sum(abs(r["scarto"]) for r in verificate) / len(verificate)
        precisione = max(0.0, min(100.0, (1.0 - (mae / 1.0)) * 100.0))
        sc_u = ultimo["scarto"]
        if abs(sc_u) <= 0.10:
            esito_u = "Centro perfetto"
        elif abs(sc_u) <= 0.25:
            esito_u = "Molto vicino"
        else:
            esito_u = "Scarto da monitorare"

        st.markdown(
            f'<div class="vs-grid-3" style="margin-bottom:10px;">'
            f'<div><div class="vs-stat-lbl">Ultimo previsto</div><div class="vs-stat-val">{ultimo["previsto"]:.2f}</div></div>'
            f'<div><div class="vs-stat-lbl">Peso reale</div><div class="vs-stat-val vs-stat-val-green">{ultimo["reale"]:.2f}</div></div>'
            f'<div><div class="vs-stat-lbl">Scarto</div><div class="vs-stat-val">{sc_u:+.2f} kg</div></div>'
            f'</div>'
            f'<div style="font-size:12px;color:#475569;font-weight:700;margin-bottom:8px;">'
            f'Esito: {esito_u} • Errore medio: {mae:.2f} kg su {len(verificate)} gg • Indice stima: {precisione:.0f}%'
            f'</div>',
            unsafe_allow_html=True
        )
        for r in righe_report[:7]:
            p_s = f'{r["previsto"]:.2f}' if r["previsto"] is not None else "--"
            r_s = f'{r["reale"]:.2f}' if r["reale"] is not None else "in attesa"
            sc_s = f'{r["scarto"]:+.2f} kg' if r["scarto"] is not None else "--"
            st.markdown(
                f'<div class="vs-report-row">'
                f'<span><b>{r["verifica"]}</b> <span style="color:#64748b;">(da {r["giorno"]})</span></span>'
                f'<span>Prev: <b>{p_s}</b> • Reale: <b>{r_s}</b> • <b>{sc_s}</b></span>'
                f'</div>',
                unsafe_allow_html=True
            )
    else:
        st.caption("Appena avrai almeno una previsione salvata e il peso reale del giorno dopo, qui comparirà il confronto.")

    if peso_att is not None and st.button("Aggiorna confronto con peso di oggi", key="btn_agg_report"):
        aggiorna_verifica_peso_reale(oggi_str, peso_att)
        st.rerun()

# 4. MISURE DEL CORPO
st.markdown(
    f'<div class="vs-card">'
    f'<div class="vs-card-title">4. Misure del corpo</div>'
    f'<div class="vs-grid-4">'
    f'<div><div class="vs-stat-lbl">Vita</div><div class="vs-stat-val">{ultima.get("vita_cm") or "--"}</div></div>'
    f'<div><div class="vs-stat-lbl">Addome</div><div class="vs-stat-val">{ultima.get("addome_cm") or "--"}</div></div>'
    f'<div><div class="vs-stat-lbl">Polso</div><div class="vs-stat-val">{ultima.get("polso_cm") or "--"}</div></div>'
    f'<div><div class="vs-stat-lbl">Collo</div><div class="vs-stat-val">{ultima.get("collo_cm") or "--"}</div></div>'
    f'</div></div>',
    unsafe_allow_html=True
)
with st.form("form_misure"):
    c1, c2, c3, c4 = st.columns(4)
    v_in = c1.number_input("Vita", 0.0, 160.0, float(ultima.get("vita_cm") or 0.0), 0.5)
    a_in = c2.number_input("Addome", 0.0, 160.0, float(ultima.get("addome_cm") or 0.0), 0.5)
    p_in = c3.number_input("Polso", 0.0, 40.0, float(ultima.get("polso_cm") or 0.0), 0.5)
    cl_in = c4.number_input("Collo", 0.0, 60.0, float(ultima.get("collo_cm") or 0.0), 0.5)
    if st.form_submit_button("Salva misure"):
        salva_peso_e_misure(peso_att or 76.0, v_in, a_in, p_in, cl_in, invia_garmin=False)
        st.rerun()

# 5. BICCHIERI DI VINO
with st.form("form_vino"):
    st.markdown("**5. Bicchieri di vino**")
    vc1, vc2 = st.columns(2)
    vp_in = vc1.number_input("Pranzo", 0, 10, vino_p, 1)
    vc_in = vc2.number_input("Cena", 0, 10, vino_c, 1)
    if st.form_submit_button("Salva vino"):
        set_huawei(vino_pranzo=int(vp_in), vino_cena=int(vc_in))
        if peso_att is not None:
            st.session_state["prev_domani"] = calcola_previsione_domani(peso_att, deficit + (int(vp_in) + int(vc_in)) * KCAL_VINO, cal_bruciate, int(vp_in) + int(vc_in), stress_eff, bb_eff, salva=True)
        st.rerun()

# ANALISI COACH + SPIEGAZIONE GIORNATA
c_coach, c_spiega = st.columns(2)

if c_coach.button("Analisi Coach", type="primary"):
    ora_now = now_it()
    pasto_target = "CENA" if ora_now.hour >= 16 else "PRANZO"
    stato_stress = "ALTO (cortisolo/ritenzione)" if (to_int(stress_eff, 0) >= SOGLIA_STRESS_ATTENZIONE) else "NELLA NORMA"
    with st.spinner("..."):
        st.session_state["coach_txt"] = chiedi_coach(
            f"{PROFILO_UTENTE}\nAgisci come un perfetto nutrizionista sportivo, diretto e senza giri di parole.\n"
            f"Ora: {ora_now.strftime('%H:%M')} -> consiglia ESCLUSIVAMENTE per {pasto_target}.\n"
            f"Calorie previste+vino: {assunte_previste} kcal • Bonus bruciate: +{cal_bruciate} kcal (GM {cal_gm} + HW {cal_hw}) • Bilancio: {bilancio_kcal:+d} kcal.\n"
            f"SUBITO dopo aver indicato le calorie caricate, scrivi in 1-2 righe brevi cosa mangiare a {pasto_target} (fibre, verdure, legumi, olio EVO a crudo, pesce o uova; MAI carne bianca).\n"
            f"Poi valuta in 2 righe stress ({stress_eff} -> {stato_stress}), Body Battery ({bb_eff}), peso ({peso_att} kg vs target 75 kg) e previsione domani."
        )

if c_spiega.button("Spiegazione giornata"):
    ora_now = now_it()
    stato_stress = "ALTO (cortisolo/ritenzione)" if (to_int(stress_eff, 0) >= SOGLIA_STRESS_ATTENZIONE) else "NELLA NORMA"
    prev_tuple_now = st.session_state.get("prev_domani") or calcola_previsione_domani(
        peso_att, assunte_previste, cal_bruciate, vino_tot, stress_eff, bb_eff, salva=False
    )
    prev_str = f"{prev_tuple_now[0]:.2f} kg ({prev_tuple_now[1]:+.2f})" if prev_tuple_now else "N/D"
    with st.spinner("..."):
        st.session_state["coach_txt"] = chiedi_coach(
            f"{PROFILO_UTENTE}\nSpiega in modo chiaro, diretto e sintetico (max 5-6 righe) com'è impostata la giornata alle {ora_now.strftime('%H:%M')}:\n"
            f"- Cibo previsto {deficit} + vino {vino_tot} bicch. ({kcal_vino} kcal) = {assunte_previste} kcal.\n"
            f"- Basale stimato {bmr_oggi} + bonus bruciate {cal_bruciate} kcal (GM {cal_gm} + HW {cal_hw}) -> bilancio {bilancio_kcal:+d} kcal.\n"
            f"- Stress {stress_eff} ({stato_stress}), Body Battery {bb_eff}, peso {peso_att} kg (ieri {peso_ieri} kg), previsione domani {prev_str}, chiusa={bool(st.session_state.get('giornata_conclusa'))}.\n"
            f"Di' se sei in rotta per chiudere in deficit o se serve correggere qualcosa entro sera (MAI carne bianca)."
        )

if st.session_state.get("coach_txt"):
    st.info(st.session_state["coach_txt"])

# BOX DOMANDE LIBERE AL COACH
with st.form("form_domanda_coach"):
    st.markdown("**Fai una domanda al Coach**")
    domanda_utente = st.text_area(
        "Scrivi la tua domanda",
        placeholder="Es: stasera posso mangiare legumi? Oppure: questo +0,3 kg è ritenzione?",
        height=80,
        label_visibility="collapsed"
    )
    invia_domanda = st.form_submit_button("Invia domanda", type="primary")

if invia_domanda:
    testo_dom = str(domanda_utente or "").strip()
    if testo_dom:
        with st.spinner("Rispondo..."):
            contesto_oggi = (
                f"Dati di oggi ({oggi_str}): peso {peso_att} kg (ieri {peso_ieri} kg), "
                f"cibo previsto {deficit} kcal, vino {vino_tot} bicchieri ({kcal_vino} kcal), "
                f"bonus bruciate {cal_bruciate} kcal (Garmin {cal_gm} + Huawei {cal_hw}), "
                f"bilancio {bilancio_kcal:+d} kcal, stress {stress_eff}, Body Battery {bb_eff}, "
                f"termometro ritenzione/grasso: {rit_lbl}."
            )
            st.session_state["risposta_domanda"] = chiedi_coach(
                f"{PROFILO_UTENTE}\n{contesto_oggi}\nDomanda dell'utente: {testo_dom}\n"
                f"Rispondi in modo chiaro, diretto, pratico e sintetico in italiano."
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
        st.session_state["prev_domani"] = calcola_previsione_domani(peso_att, assunte_previste, cal_bruciate, vino_tot, stress_eff, bb_eff, salva=True)
    salva_gist({"chiusura_giornata": {"data": oggi_str, "attiva": True, "ora": ora_now}})
    st.rerun()

if cc2.button("Annulla Giornata", type="primary" if chiusa else "secondary"):
    st.session_state["giornata_conclusa"] = False
    st.session_state["ora_chiusura"] = None
    salva_gist({"chiusura_giornata": {"data": oggi_str, "attiva": False, "ora": None}})
    st.rerun()
