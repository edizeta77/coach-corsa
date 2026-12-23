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

st.set_page_config(page_title="Diario AtleticO", page_icon="⚖️", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

html, body, .stApp, .main, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background: #f1f5f9 !important;
    color: #0f172a !important;
}
.block-container {
    padding-top: 1rem !important;
    padding-bottom: 3.5rem !important;
    max-width: 760px !important;
}
.vs-card-dark {
    background: linear-gradient(145deg, #0f172a 0%, #1e293b 100%);
    color: #f8fafc !important;
    border-radius: 22px;
    padding: 20px 22px;
    margin: 10px 0 14px 0;
    box-shadow: 0 12px 28px rgba(15, 23, 42, 0.16);
}
.vs-eyebrow {
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #38bdf8 !important;
}
.vs-dark-title {
    font-size: 20px;
    font-weight: 800;
    margin: 4px 0 10px 0;
    color: #ffffff !important;
}
.vs-big-num {
    font-size: 42px;
    font-weight: 800;
    line-height: 1.05;
    letter-spacing: -0.02em;
    color: #ffffff !important;
}
.vs-pill-dark {
    display: inline-block;
    background: rgba(255,255,255,0.12);
    color: #e2e8f0 !important;
    font-size: 12px;
    font-weight: 700;
    padding: 5px 12px;
    border-radius: 999px;
    margin-left: 10px;
    vertical-align: middle;
}
.vs-sub-dark {
    font-size: 13px;
    color: #cbd5e1 !important;
    margin-top: 10px;
}
.vs-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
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
    .vs-big-num { font-size: 34px; }
}
.vs-stat-lbl {
    font-size: 11px;
    font-weight: 800;
    text-transform: uppercase;
    color: #64748b !important;
}
.vs-stat-val {
    font-size: 26px;
    font-weight: 800;
    color: #0f172a !important;
    margin-top: 2px;
}
.vs-stat-val-green { color: #059669 !important; }
.vs-stat-val-amber { color: #d97706 !important; }
.vs-bar-bg {
    width: 100%;
    height: 8px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin-top: 12px;
}
.vs-bar-fill {
    height: 100%;
    background: #059669;
    border-radius: 999px;
}
div[data-testid="stForm"] {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 18px !important;
    padding: 14px 16px !important;
    margin-bottom: 12px !important;
}
div.stButton > button, div[data-testid="stFormSubmitButton"] > button {
    width: 100%;
    min-height: 46px;
    border-radius: 999px;
    font-weight: 700;
    background: #0f172a !important;
    color: #ffffff !important;
    border: none !important;
}
div.stButton > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button[kind="primary"] {
    background: #059669 !important;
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


def now_it():
    return datetime.now(TZ_ITALIA)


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


def verifica_accesso():
    if st.session_state.get("autenticato"):
        return True
    chiave = st.secrets.get("DEVICE_UNLOCK_KEY", "")
    param = st.query_params.get("dispositivo", "")
    if isinstance(param, list):
        param = param[0] if param else ""
    if chiave and param and hmac.compare_digest(str(param), str(chiave)):
        st.session_state["autenticato"] = True
        return True
    with st.form("login_form"):
        pwd = st.text_input("Password", type="password")
        if st.form_submit_button("Entra", type="primary"):
            if st.secrets.get("APP_PASSWORD") and pwd == st.secrets.get("APP_PASSWORD"):
                st.session_state["autenticato"] = True
                st.rerun()
            st.error("Password errata.")
    return False


if not verifica_accesso():
    st.stop()


def gist_ok():
    return bool(GIST_ID and GITHUB_TOKEN)


def carica_gist():
    if not gist_ok():
        return {}
    if isinstance(st.session_state.get("_gist_cache"), dict):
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
        with urllib.request.urlopen(req, timeout=5) as r:
            payload = json.loads(r.read().decode("utf-8"))
            files = payload.get("files") or {}
            fobj = files.get(GIST_FILENAME) or (next(iter(files.values())) if files else {})
            data = json.loads((fobj or {}).get("content") or "{}")
            if isinstance(data, dict):
                st.session_state["_gist_cache"] = data
                return data
    except Exception:
        pass
    return {}


def salva_gist(patch):
    base = dict(st.session_state.get("_gist_cache") or {})
    base.update(patch)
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
        with urllib.request.urlopen(req, timeout=5) as r:
            r.read()
    except Exception:
        pass


def init_stato_da_gist():
    if st.session_state.get("_gist_init"):
        return
    st.session_state["_gist_init"] = True
    g = carica_gist()
    if isinstance(g.get("misure"), list) and g["misure"]:
        st.session_state["misure"] = g["misure"]
    if g.get("deficit") is not None:
        st.session_state["deficit"] = max(0, to_int(g["deficit"], DEFICIT_DEFAULT))
    oggi = now_it().date().isoformat()
    hw = g.get("huawei")
    if isinstance(hw, dict) and hw.get("data") == oggi:
        st.session_state["huawei"] = hw
    if isinstance(g.get("previsioni"), dict):
        st.session_state["previsioni"] = g["previsioni"]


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
    vuoto = {"data": oggi, "calorie": 0, "stress": None, "vino_pranzo": 0, "vino_cena": 0}
    st.session_state["huawei"] = vuoto
    return vuoto


def set_huawei(**kwargs):
    hw = dict(get_huawei())
    hw["data"] = now_it().date().isoformat()
    hw.update(kwargs)
    st.session_state["huawei"] = hw
    try:
        json.dump(hw, open(HUAWEI_FILE, "w", encoding="utf-8"))
    except Exception:
        pass
    salva_gist({"huawei": hw})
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


def salva_peso_e_misure(peso_kg, vita=None, addome=None, polso=None, collo=None):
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
    return record


def calcola_previsione_domani(peso_kg, cal_bruciate, vino_tot, stress_val=None):
    if peso_kg is None:
        return None
    bmr = 10 * float(peso_kg) + 6.25 * ALTEZZA_CM - 5 * ETA_ATLETA + 5
    assunte_stimate = TETTO_KCAL + (vino_tot * KCAL_VINO)
    dispendio = bmr + max(0, to_int(cal_bruciate, 0))
    delta = (assunte_stimate - dispendio) / 7700.0
    if vino_tot >= 2:
        delta += 0.14
    elif vino_tot == 1:
        delta += 0.06
    if stress_val and stress_val >= 45:
        delta += 0.12
    delta = max(-0.35, min(0.50, delta))
    previsto = round(float(peso_kg) + delta, 2)
    prev_map = dict(st.session_state.get("previsioni") or {})
    domani = (now_it().date() + timedelta(days=1)).isoformat()
    prev_map[domani] = {"peso_previsto_kg": previsto, "delta_kg": round(delta, 2), "data": now_it().date().isoformat()}
    st.session_state["previsioni"] = prev_map
    salva_gist({"previsioni": prev_map})
    return previsto, round(delta, 2)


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


def sync_garmin_sommando_huawei():
    c = garmin_client()
    oggi = now_it().date().isoformat()
    summary = c.get_user_summary(oggi) or {}
    cal_gm = to_int(summary.get("activeKilocalories"), 0)
    stress_gm = summary.get("averageStressLevel") or summary.get("mostRecentStressLevel")
    bb_gm = summary.get("bodyBatteryMostRecentValue")

    hw = get_huawei()
    cal_hw = max(0, to_int(hw.get("calorie"), 0))
    # Somma esplicita richiesta: calorie Garmin + calorie Huawei
    cal_tot = cal_gm + cal_hw

    st.session_state["garmin_oggi"] = {
        "calorie_attive": cal_gm,
        "calorie_sommate_huawei": cal_tot,
        "stress": stress_gm,
        "body_battery": bb_gm,
        "aggiornato": now_it().strftime("%H:%M")
    }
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


# ---------------- UI IN ORDINE 1..7 ----------------
deficit = get_deficit()
hw = get_huawei()
gm = st.session_state.get("garmin_oggi") or {}
misure = get_misure()
ultima = misure[0] if misure else {}
peso_att = to_float(ultima.get("peso_kg"), None)

cal_hw = max(0, to_int(hw.get("calorie"), 0))
cal_gm = max(0, to_int(gm.get("calorie_attive"), 0))
cal_bruciate = (cal_gm + cal_hw) if gm else cal_hw

vino_p = max(0, to_int(hw.get("vino_pranzo"), 0))
vino_c = max(0, to_int(hw.get("vino_cena"), 0))
vino_tot = vino_p + vino_c
kcal_vino = vino_tot * KCAL_VINO

assunte = min(TETTO_KCAL, deficit) + kcal_vino
rimanenti = max(0, TETTO_KCAL - kcal_vino - max(0, assunte - TETTO_KCAL))
perc_bar = min(100, int((assunte / TETTO_KCAL) * 100)) if TETTO_KCAL else 0

# 1. CALORIE PREVISTE DELLA GIORNATA
st.markdown(
    f'<div class="vs-card">'
    f'<div class="vs-card-title">1. Calorie previste della giornata</div>'
    f'<div class="vs-grid-3">'
    f'<div><div class="vs-stat-lbl">Assunte</div><div class="vs-stat-val">{assunte}</div></div>'
    f'<div><div class="vs-stat-lbl">Rimanenti</div><div class="vs-stat-val vs-stat-val-green">{rimanenti}</div></div>'
    f'<div><div class="vs-stat-lbl">Bruciate</div><div class="vs-stat-val vs-stat-val-amber">{cal_bruciate}</div></div>'
    f'</div>'
    f'<div class="vs-bar-bg"><div class="vs-bar-fill" style="width:{perc_bar}%;"></div></div>'
    f'</div>',
    unsafe_allow_html=True
)
with st.form("form_deficit"):
    nuovo_def = st.number_input("Calorie previste / obiettivo (kcal)", min_value=0, max_value=5000, value=deficit, step=50)
    if st.form_submit_button("Salva calorie previste"):
        set_deficit(nuovo_def)
        st.rerun()

# 2. INSERISCI PESO + 3. PREVISIONE PESO DOMANI (immediata)
with st.form("form_peso"):
    peso_in = st.number_input("2. Inserisci peso (kg)", min_value=40.0, max_value=180.0, value=peso_att or 76.0, step=0.1, format="%.2f")
    salva_peso_btn = st.form_submit_button("Salva peso e aggiorna previsione", type="primary")

if salva_peso_btn:
    salva_peso_e_misure(peso_in)
    peso_att = float(peso_in)
    prev_val, prev_delta = calcola_previsione_domani(peso_att, cal_bruciate, vino_tot, hw.get("stress") or gm.get("stress"))
    st.session_state["prev_domani"] = (prev_val, prev_delta)
    st.rerun()

prev_tuple = st.session_state.get("prev_domani")
if prev_tuple is None and peso_att is not None:
    prev_tuple = calcola_previsione_domani(peso_att, cal_bruciate, vino_tot, hw.get("stress") or gm.get("stress"))

if prev_tuple:
    prev_kg, prev_delta = prev_tuple
    diff_75 = round(peso_att - PESO_TARGET, 2) if peso_att else 0.0
    st.markdown(
        f'<div class="vs-card-dark">'
        f'<div class="vs-eyebrow">3. Previsione peso domani</div>'
        f'<div class="vs-big-num">{prev_kg:.2f} kg<span class="vs-pill-dark">{prev_delta:+.2f} kg</span></div>'
        f'<div class="vs-sub-dark">Peso attuale: {peso_att:.2f} kg • Target 75,00 kg ({diff_75:+.2f} kg)</div>'
        f'</div>',
        unsafe_allow_html=True
    )
else:
    st.markdown(
        '<div class="vs-card-dark">'
        '<div class="vs-eyebrow">3. Previsione peso domani</div>'
        '<div class="vs-big-num">--.-- kg<span class="vs-pill-dark">In attesa di peso</span></div>'
        '</div>',
        unsafe_allow_html=True
    )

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
        salva_peso_e_misure(peso_att or 76.0, v_in, a_in, p_in, cl_in)
        st.rerun()

# 5. BICCHIERI DI VINO
with st.form("form_vino"):
    st.markdown("**5. Bicchieri di vino**")
    vc1, vc2 = st.columns(2)
    vp_in = vc1.number_input("Pranzo", 0, 10, vino_p, 1)
    vc_in = vc2.number_input("Cena", 0, 10, vino_c, 1)
    if st.form_submit_button("Salva vino"):
        set_huawei(vino_pranzo=int(vp_in), vino_cena=int(vc_in))
        if peso_att:
            st.session_state["prev_domani"] = calcola_previsione_domani(peso_att, cal_bruciate, int(vp_in) + int(vc_in), hw.get("stress"))
        st.rerun()

# 6. SINCRONIZZA GARMIN (somma calorie Huawei se presenti)
st.markdown("**6. Sincronizza Garmin**")
if st.button("Sincronizza Garmin", type="primary"):
    try:
        res = sync_garmin_sommando_huawei()
        st.success(f"Garmin: {res['calorie_attive']} kcal + Huawei: {cal_hw} kcal = {res['calorie_sommate_huawei']} kcal")
        if peso_att:
            st.session_state["prev_domani"] = calcola_previsione_domani(peso_att, res["calorie_sommate_huawei"], vino_tot, res.get("stress") or hw.get("stress"))
        st.rerun()
    except Exception as e:
        st.error(f"Errore Garmin: {e}")
        st.code(traceback.format_exc())

# 7. DATI HUAWEI (calorie e stress)
with st.form("form_huawei"):
    st.markdown("**7. Dati Huawei**")
    hc1, hc2 = st.columns(2)
    h_cal = hc1.number_input("Calorie Huawei (kcal)", 0, 10000, cal_hw, 10)
    h_str = hc2.number_input("Stress Huawei (1-100)", 0, 100, to_int(hw.get("stress"), 0), 1)
    if st.form_submit_button("Salva Huawei"):
        set_huawei(calorie=int(h_cal), stress=(int(h_str) if h_str > 0 else None))
        if gm:
            st.session_state["garmin_oggi"]["calorie_sommate_huawei"] = to_int(gm.get("calorie_attive"), 0) + int(h_cal)
        st.rerun()

# Coach rapido
if st.button("Analisi Coach"):
    with st.spinner("..."):
        st.session_state["coach_txt"] = chiedi_coach(
            f"Peso {peso_att} kg, target 75 kg, calorie bruciate {cal_bruciate} (Garmin+Huawei), "
            f"vino {vino_tot} bicchieri, stress Huawei {hw.get('stress')}, Garmin {gm.get('stress')}. "
            f"Rispondi breve e diretto in italiano, max 4 righe."
        )
if st.session_state.get("coach_txt"):
    st.info(st.session_state["coach_txt"])
