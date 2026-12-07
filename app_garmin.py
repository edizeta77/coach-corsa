import os
import json
import math
import hmac
import traceback
from datetime import datetime, timedelta, time as dt_time
from zoneinfo import ZoneInfo
import urllib.request
import streamlit as st
from garminconnect import Garmin
from google import genai

st.set_page_config(page_title="Il mio diario atletico", page_icon="🏃", layout="centered")

st.markdown("""
<style>
.stApp, .main, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    background-color: #f4f6f9 !important;
    color: #0f172a !important;
    opacity: 1 !important;
}
.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 3rem !important;
    max-width: 780px !important;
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
[data-testid="stMarkdownContainer"] code {
    background-color: #e2e8f0 !important;
    color: #0f172a !important;
    border: 1px solid #94a3b8 !important;
    padding: 2px 7px !important;
    border-radius: 8px !important;
}
[data-testid="stAlert"],
[data-testid="stAlert"] > div,
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
.stAlert,
.stAlert > div,
.stAlert p {
    background-color: #e2e8f0 !important;
    color: #0f172a !important;
    border-color: #64748b !important;
    border-radius: 14px !important;
    opacity: 1 !important;
}

/* Dimensioni metriche e numeri proporzionate al layout */
[data-testid="stMetricValue"] {
    font-size: 16px !important;
    font-weight: 800 !important;
    line-height: 1.25 !important;
    color: #0f172a !important;
}
[data-testid="stMetricLabel"] {
    font-size: 11px !important;
    font-weight: 700 !important;
    line-height: 1.2 !important;
    color: #475569 !important;
}

.hero-banner {
    background: linear-gradient(135deg, #0f172a 0%, #065f46 62%, #0d9488 100%);
    color: #ffffff !important;
    border-radius: 22px;
    padding: 22px 24px;
    margin-bottom: 16px;
    border: 1px solid rgba(255,255,255,0.12);
    box-shadow: 0 10px 24px rgba(15, 23, 42, 0.14);
}
.hero-title {
    font-size: 22px;
    font-weight: 800;
    margin: 0;
    letter-spacing: -0.4px;
    color: #ffffff !important;
}
.hero-sub {
    font-size: 13px;
    font-weight: 600;
    color: #ecfdf5 !important;
    margin-top: 6px;
}

.sec-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0;
    border-left: 5px solid #059669;
    border-radius: 16px;
    padding: 12px 16px;
    margin-top: 18px;
    margin-bottom: 10px;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}
.sec-head-input {
    border-left-color: #334155;
}
.sec-title {
    font-size: 15px;
    font-weight: 800;
    color: #0f172a !important;
}
.sec-meta {
    font-size: 12px;
    font-weight: 700;
    color: #065f46 !important;
    background-color: #ecfdf5;
    border: 1px solid #a7f3d0;
    padding: 4px 11px;
    border-radius: 999px;
}
.sec-meta-neutral {
    font-size: 12px;
    font-weight: 700;
    color: #334155 !important;
    background-color: #f1f5f9;
    border: 1px solid #cbd5e1;
    padding: 4px 11px;
    border-radius: 999px;
}

[data-testid="stForm"] {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 18px !important;
    padding: 16px 18px !important;
    margin-bottom: 12px !important;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04) !important;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 18px !important;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04) !important;
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.garmin-panel-marker) {
    background-color: #f8fdfb !important;
    border: 1.5px solid #a7f3d0 !important;
    margin-bottom: 12px !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.garmin-panel-marker) [data-testid="stForm"] {
    background-color: #ffffff !important;
    border: 1px solid #d1fae5 !important;
    padding: 12px 14px !important;
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.huawei-panel-marker) {
    background-color: #f8fbff !important;
    border: 1.5px solid #bae6fd !important;
    margin-bottom: 12px !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.huawei-panel-marker) [data-testid="stForm"] {
    background-color: #ffffff !important;
    border: 1px solid #e0f2fe !important;
    padding: 12px 14px !important;
}

.panel-header-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
    padding-bottom: 8px;
    border-bottom: 1px solid #e2e8f0;
}
.panel-title-garmin {
    font-size: 14.5px;
    font-weight: 800;
    color: #065f46 !important;
}
.panel-pill-garmin {
    font-size: 11.5px;
    font-weight: 700;
    color: #065f46 !important;
    background-color: #d1fae5;
    padding: 3px 10px;
    border-radius: 999px;
}
.panel-title-huawei {
    font-size: 14.5px;
    font-weight: 800;
    color: #0369a1 !important;
}
.panel-pill-huawei {
    font-size: 11.5px;
    font-weight: 700;
    color: #0369a1 !important;
    background-color: #e0f2fe;
    padding: 3px 10px;
    border-radius: 999px;
}

.alert-recupero-rosso {
    background-color: #fef2f2 !important;
    border: 1.5px solid #fca5a5 !important;
    border-left: 6px solid #dc2626 !important;
    border-radius: 16px;
    padding: 13px 16px;
    margin-top: 8px;
    margin-bottom: 12px;
    color: #0f172a !important;
}
.alert-recupero-giallo {
    background-color: #fffbeb !important;
    border: 1.5px solid #fcd34d !important;
    border-left: 6px solid #d97706 !important;
    border-radius: 16px;
    padding: 13px 16px;
    margin-top: 8px;
    margin-bottom: 12px;
    color: #0f172a !important;
}
.alert-recupero-titolo {
    font-size: 13.5px;
    font-weight: 800;
    margin-bottom: 4px;
}
.alert-recupero-testo {
    font-size: 12.5px;
    font-weight: 500;
    line-height: 1.45;
    color: #1e293b !important;
}

.box-chiusura-previsione {
    background-color: #ecfdf5 !important;
    border: 1.5px solid #6ee7b7;
    border-left: 6px solid #065f46;
    border-radius: 16px;
    padding: 13px 16px;
    margin-top: 16px;
    margin-bottom: 10px;
    font-size: 13px;
    font-weight: 700;
    color: #0f172a !important;
}

div.stButton > button,
div[data-testid="stFormSubmitButton"] > button {
    width: 100%;
    border-radius: 999px;
    font-weight: 700;
    font-size: 13px;
    padding: 0.56rem 1rem;
    background-color: #065f46 !important;
    color: #ffffff !important;
    border: 1px solid #044e3a !important;
    box-shadow: 0 2px 6px rgba(6, 95, 70, 0.16);
    transition: all 0.15s ease;
    opacity: 1 !important;
}
div.stButton > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    background-color: #044e3a !important;
    transform: translateY(-1px);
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
    background-color: #1e293b !important;
    color: #ffffff !important;
    border: 1px solid #0f172a !important;
}
div[data-testid="stButton"] button[kind="secondary"]:hover,
div.stButton > button[kind="secondary"]:hover {
    background-color: #0f172a !important;
    color: #ffffff !important;
}
div[data-testid="stButton"] button[kind="secondary"] *,
div.stButton > button[kind="secondary"] * {
    border: none !important;
    background: transparent !important;
    color: #ffffff !important;
    box-shadow: none !important;
    outline: none !important;
}

.badge-info {
    background-color: #ffffff !important;
    color: #0f172a !important;
    border: 1px solid #e2e8f0;
    border-left: 5px solid #0d9488;
    border-radius: 14px;
    padding: 11px 15px;
    font-weight: 600;
    font-size: 12.5px;
    margin-top: 8px;
    margin-bottom: 12px;
    opacity: 1 !important;
}
.box-post-corsa {
    background-color: #ecfdf5 !important;
    border: 1.5px solid #6ee7b7;
    border-left: 6px solid #059669;
    border-radius: 16px;
    padding: 13px 16px;
    margin-top: 10px;
    margin-bottom: 12px;
    color: #0f172a !important;
    opacity: 1 !important;
}
.counter-card {
    background: #ffffff !important;
    border: 1px solid #e2e8f0;
    border-radius: 18px;
    padding: 15px 16px;
    margin-top: 10px;
    margin-bottom: 14px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
}
.counter-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 11px;
}
.counter-title {
    font-size: 14.5px;
    font-weight: 800;
    color: #0f172a !important;
}
.counter-pill {
    font-size: 11.5px;
    font-weight: 700;
    padding: 3px 11px;
    border-radius: 999px;
}
.counter-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 10px;
}
@media (max-width: 640px) {
    .counter-grid {
        grid-template-columns: 1fr;
    }
}
.counter-tile {
    background-color: #f8fafc !important;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 10px 11px;
    text-align: center;
}
.counter-tile-label {
    font-size: 11px;
    font-weight: 700;
    color: #475569 !important;
    margin-bottom: 3px;
}
.counter-tile-val {
    font-size: 15.5px;
    font-weight: 800;
    color: #0f172a !important;
}
.counter-tile-sub {
    font-size: 11px;
    font-weight: 600;
    color: #64748b !important;
    margin-top: 2px;
}
.counter-formula {
    font-size: 11.5px;
    font-weight: 600;
    color: #334155 !important;
    background-color: #f8fafc !important;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 8px 12px;
    margin-top: 10px;
}
div[data-testid="stHorizontalBlock"]:has(.kpi-equal-row) {
    display: flex;
    align-items: stretch;
}
div[data-testid="stHorizontalBlock"]:has(.kpi-equal-row) > [data-testid="column"] {
    display: flex;
    flex-direction: column;
}
div[data-testid="stHorizontalBlock"]:has(.kpi-equal-row) > [data-testid="column"] > div,
div[data-testid="stHorizontalBlock"]:has(.kpi-equal-row) > [data-testid="column"] > div > [data-testid="stMarkdownContainer"] {
    flex: 1 1 auto;
    display: flex;
    flex-direction: column;
}
.kpi-card-equal {
    background-color: #ffffff;
    border-radius: 16px;
    padding: 13px 15px;
    flex: 1 1 auto;
    height: 100%;
    min-height: 112px;
    box-sizing: border-box;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
</style>
""", unsafe_allow_html=True)


def verifica_accesso():
    if st.session_state.get("autenticato"):
        return True

    chiave_dispositivo = st.secrets.get("DEVICE_UNLOCK_KEY", "")
    param_dispositivo = st.query_params.get("dispositivo", "")
    if isinstance(param_dispositivo, list):
        param_dispositivo = param_dispositivo[0] if param_dispositivo else ""

    if chiave_dispositivo and param_dispositivo:
        if hmac.compare_digest(str(param_dispositivo), str(chiave_dispositivo)):
            st.session_state["autenticato"] = True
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

GIST_ID = str(st.secrets.get("GIST_ID", "") or "").strip()
GITHUB_TOKEN = str(st.secrets.get("GITHUB_TOKEN", "") or "").strip()
GIST_FILENAME = "diario_atletico_stato.json"

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"
HUAWEI_FILE = "huawei_manuale.json"
DEFICIT_FILE = "deficit_giornaliero.json"
TZ_ITALIA = ZoneInfo("Europe/Rome")
TETTO_MASSIMO_KCAL = 1600
DEFICIT_DEFAULT_KCAL = 2000
KCAL_PER_BICCHIERE_VINO = 100
ALTEZZA_CM = 166.0
ETA_ATLETA = 49
IS_UOMO = True
PESO_BERSAGLIO_KG = 75.0

SOGLIA_BB_CRITICA = 30
SOGLIA_BB_ATTENZIONE = 45
SOGLIA_STRESS_GM_CRITICA = 45
SOGLIA_STRESS_GM_ATTENZIONE = 38

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Raggiungere il peso target di 75,00 kg e ridurre i centimetri di girovita (addome/vita), tenendo sotto controllo cortisolo, ritenzione idrica e recupero.
- Obiettivo secondario: Miglioramento graduale del passo senza accumulare fatica eccessiva.
- Quadro analisi cliniche recenti (Lab. Sibillo, referto 17/11/2026 vs 10/09/2026):
  - Colesterolo LDL salito da 88 a 127 mg/dl (vicino alla soglia borderline 130) e Colesterolo Totale a 196 mg/dl (HDL buono a 60 mg/dl, Trigliceridi ottimi a 74 mg/dl).
  - Glicemia a digiuno salita da 90 a 100 mg/dl (entro il limite 105 mg/dl, ma al margine alto).
  - Fegato (AST 21, ALT 19, Gamma GT 13), reni (Creatinina 0,93, Urea 31, Urato 4,6) ed emocromo (HGB 14,3 g/dL, Ferro 91 mcg/dl) regolari.
  - Traduzione pratica nei consigli dietetici: dentro il budget massimo di 1600 kcal privilegia fibre (verdure, legumi), grassi insaturi (olio extravergine a crudo, pesce azzurro/magro, frutta secca misurata) e proteine consentite (pesce, uova, legumi, latticini magri), riducendo al minimo vino serale, taralli/prodotti da forno raffinati e grassi saturi che frenano il calo addominale e spingono in alto LDL e glicemia.
- Frequenza corsa: Alternare uscite intense e uscite piu tranquille/recupero; curare il movimento leggero quotidiano (camminate) nei giorni in cui non si corre.
- Fonte dati attivita e salute: Garmin Connect (scarico dati dimagrimento, BMR, calorie attive/totali, passi, minuti intensita, sonno, HRV, stress, Body Battery) + inserimenti manuali Huawei SOLO quando inseriti oggi (se ci sono entrambi, si usa la media tra i due valori) + storico giornaliero Huawei sul Gist per il giorno prima + registro separato vino e cena.
- Regola previsione peso 24h ('previsione_peso_24h'):
  - Usa SEMPRE 'previsione_peso_24h' ('peso_previsto_domani_kg', 'variazione_stimata_24h_kg', 'tendenza_24h') calcolata dal sistema su base reale (passi, calorie, vino, stress/recupero e storico), che limita la variazione giornaliera a una fascia realistica (-0.35 kg / +0.50 kg). Non inventare mai cali o aumenti superiori a 1 kg in un singolo giorno.
- Regola apprendimento automatico stress-peso ('apprendimento_stress_peso'):
  - L'app registra ogni sera lo stress effettivo, i passi, il bilancio calorico e il peso previsto per il mattino dopo, confrontandoli poi con il peso reale registrato al mattino.
  - Usa 'apprendimento_stress_peso' ('fattore_correzione_stress_alto_kg', 'scarto_medio_stress_alto_kg', 'scarto_medio_stress_normale_kg', 'storico_recente_stress_peso') per spiegare se uno scarto sulla bilancia dipende da ritenzione idrica da cortisolo/stress alto o dal deficit/passi del giorno precedente.
- Regola allerta recupero Garmin ('allerta_recupero_garmin'):
  - Se 'attiva' e True, tieni conto che la Body Battery Garmin e bassa o lo stress Garmin ha superato la soglia di recupero: segnala chiaramente il rischio di cortisolo alto e ritenzione idrica sulla pancia e invita ad alleggerire l'intensita.
- Regola cena e chiusura giornata = orario in cui va a letto:
  - La cena e registrata SOLO se l'atleta ha premuto il tasto 'Ho Cenato' ('cena_effettuata' = True).
  - Se 'cena_effettuata' e False, NON ha cenato: 'ora_cena' e None e NON devi mai inventare o ipotizzare alcun orario di cena.
  - Quando 'giornata_conclusa_vado_a_letto' e True, 'ora_letto_da_chiusura' e l'orario esatto in cui sta andando a dormire. Solo se 'cena_effettuata' e True e 'ora_cena' e presente, calcola le ore tra 'ora_cena' e 'ora_letto_da_chiusura'.
- Regola vino, orario del giorno, pancia e ritenzione:
  - PRIMA DELLE 12:00 ('prima_delle_12' = True): NON menzionare mai che non ha bevuto vino! E' ovvio che al mattino non si beve vino; non fare osservazioni ovvie o banali sul vino prima di mezzogiorno.
  - DOPO LE 12:00 o se ha dichiarato bicchieri di vino ('vino_totale_bicchieri' > 0): valuta l'effetto del vino (~100 kcal a bicchiere) su blocco temporaneo dell'uso dei grassi, ritenzione addominale, glicemia serale e sonno.
- Regola calcolo stress (Garmin e Huawei):
  - Considera Huawei per oggi solo se 'huawei_inserito_oggi' e True.
  - Se ci sono sia stress Garmin che stress Huawei, usa la media tra i due valori ('stress_media_combinata'), citando entrambi chiaramente.
  - Se c'e solo Garmin, usa solo Garmin. Se c'e solo Huawei, usa solo Huawei.
- Regola calorie (Garmin e Huawei):
  - Considera le calorie Huawei per oggi solo se 'huawei_inserito_oggi' e True.
  - Se ci sono sia calorie Garmin che calorie Huawei, usa la media tra i due valori.
- Regola Huawei sui passi/calorie: Quando sono presenti calorie consumate (Huawei o Garmin), NON devi mai rimproverargli che non ha fatto passi.
- Regola alimentare assoluta: Tetto massimo 1600 kcal giornaliere; abitualmente beve vino e a volte mangia taralli a cena, da scalare sempre dal budget calorico giornaliero. Non scrivere mai che non mangia carne bianca o di evitarla perche non gli piace.
- Regola confronto peso con ieri, bersaglio 75 kg, cm girovita e previsione: Confronta sempre il peso reale di oggi con il peso di ieri, con la distanza dall'obiettivo di 75,00 kg ('distanza_da_obiettivo_75_kg'), con l'andamento dei centimetri del girovita ('variazione_addome_cm', 'variazione_vita_cm') e con l'eventuale previsione fatta ieri sera ('confronto_peso_ieri_e_previsione'), indicando con chiarezza se la previsione era stata indovinata o qual e stato lo scarto esatto.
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


def calcola_media_o_singolo(val_a, val_b):
    ha_a = val_a is not None and to_float_sicuro(val_a, 0) > 0
    ha_b = val_b is not None and to_float_sicuro(val_b, 0) > 0
    if ha_a and ha_b:
        return int(round((to_float_sicuro(val_a, 0.0) + to_float_sicuro(val_b, 0.0)) / 2.0)), "media"
    if ha_a:
        return int(round(to_float_sicuro(val_a, 0.0))), "singolo_a"
    if ha_b:
        return int(round(to_float_sicuro(val_b, 0.0))), "singolo_b"
    return 0, "nessuno"


def get_now_italia():
    return datetime.now(TZ_ITALIA)


def format_timestamp_italia(dt=None):
    ref = dt if isinstance(dt, datetime) else get_now_italia()
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=TZ_ITALIA)
    else:
        ref = ref.astimezone(TZ_ITALIA)
    return ref.strftime("%Y-%m-%d %H:%M")


def parse_timestamp_sicuro(ts_str):
    if not ts_str or not isinstance(ts_str, str):
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            dt = datetime.strptime(ts_str[:len(fmt)], fmt)
            return dt.replace(tzinfo=TZ_ITALIA)
        except Exception:
            continue
    return None


def gist_abilitato():
    return bool(GIST_ID and GITHUB_TOKEN)


def carica_stato_remoto_gist():
    if not gist_abilitato():
        return None
    if st.session_state.get("_gist_caricato_in_sessione"):
        return st.session_state.get("_gist_cache_dati")
    url = f"https://api.github.com/gists/{GIST_ID}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "DiarioAtleticoStreamlit"
        },
        method="GET"
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            files = payload.get("files") or {}
            file_obj = files.get(GIST_FILENAME)
            if not file_obj and files:
                file_obj = next(iter(files.values()))
            contenuto = (file_obj or {}).get("content") or "{}"
            dati = json.loads(contenuto)
            if not isinstance(dati, dict):
                dati = {}
            st.session_state["_gist_caricato_in_sessione"] = True
            st.session_state["_gist_cache_dati"] = dati
            return dati
    except Exception:
        st.session_state["_gist_caricato_in_sessione"] = True
        return st.session_state.get("_gist_cache_dati")


def salva_stato_remoto_gist(patch_dict):
    base = st.session_state.get("_gist_cache_dati")
    if not isinstance(base, dict):
        base = {}
    aggiornato = dict(base)
    aggiornato.update(patch_dict)
    aggiornato["ultimo_aggiornamento_gist"] = format_timestamp_italia()
    st.session_state["_gist_cache_dati"] = aggiornato

    if not gist_abilitato():
        return False

    url = f"https://api.github.com/gists/{GIST_ID}"
    body = json.dumps({
        "files": {
            GIST_FILENAME: {
                "content": json.dumps(aggiornato, indent=2, ensure_ascii=False)
            }
        }
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "DiarioAtleticoStreamlit"
        },
        method="PATCH"
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            resp.read()
        return True
    except Exception:
        return False


def normalizza_orario_cena_registrata(ora_val):
    if isinstance(ora_val, dt_time):
        return ora_val.strftime("%H:%M")
    if ora_val is None:
        return None
    s = str(ora_val).strip().replace(".", ":")
    if not s or "-" in s or s.lower() in ("none", "n/d", "no"):
        return None
    import re
    m = re.match(r"^(\d{1,2}):(\d{1,2})$", s)
    if not m:
        return None
    hh = int(m.group(1))
    mm = int(m.group(2))
    if hh < 0 or hh > 23 or mm < 0 or mm > 59:
        return None
    return f"{hh:02d}:{mm:02d}"


def normalizza_dati_huawei(dati, oggi_it):
    if not isinstance(dati, dict) or dati.get("data") != oggi_it:
        return {
            "data": oggi_it,
            "calorie_huawei": None,
            "stress_huawei": None,
            "aggiornato_alle_huawei": None,
            "vino_pranzo": 0,
            "vino_cena": 0,
            "cena_effettuata": False,
            "ora_cena": None,
            "aggiornato_alle": None
        }
    cal_raw = to_int_sicuro(dati.get("calorie_huawei"), None)
    stress_raw = to_int_sicuro(dati.get("stress_huawei"), None)
    cal = cal_raw if (cal_raw is not None and cal_raw > 0) else None
    stress = stress_raw if (stress_raw is not None and stress_raw > 0) else None
    vp = max(0, to_int_sicuro(dati.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(dati.get("vino_cena"), 0))
    ha_cenato = bool(dati.get("cena_effettuata", False))
    ora_cena_norm = normalizza_orario_cena_registrata(dati.get("ora_cena")) if ha_cenato else None
    if ha_cenato and not ora_cena_norm:
        ha_cenato = False
    ts = str(dati.get("aggiornato_alle") or "").strip() or None
    ts_hw = str(dati.get("aggiornato_alle_huawei") or (ts if (cal or stress) else "") or "").strip() or None
    return {
        "data": oggi_it,
        "calorie_huawei": cal,
        "stress_huawei": stress,
        "aggiornato_alle_huawei": ts_hw,
        "vino_pranzo": vp,
        "vino_cena": vc,
        "cena_effettuata": ha_cenato,
        "ora_cena": ora_cena_norm if ha_cenato else None,
        "aggiornato_alle": ts
    }


def normalizza_log_stress_giorno(log_list, oggi_it):
    if not isinstance(log_list, list):
        return []
    pulito = []
    for item in log_list:
        if not isinstance(item, dict):
            continue
        ts_str = str(item.get("data_ora") or "").strip()
        fonte = str(item.get("fonte") or "").strip()
        val = to_int_sicuro(item.get("valore"), None)
        if ts_str.startswith(oggi_it) and fonte in ("Huawei", "Garmin") and val is not None and val > 0:
            pulito.append({
                "data_ora": ts_str,
                "fonte": fonte,
                "valore": int(val),
                "minuti": max(0, to_int_sicuro(item.get("minuti"), 0))
            })
    pulito.sort(key=lambda x: x.get("data_ora", ""))
    return pulito


def sincronizza_tutto_da_gist_all_avvio():
    if st.session_state.get("_init_gist_fatto"):
        return
    st.session_state["_init_gist_fatto"] = True
    dati = carica_stato_remoto_gist()
    if not isinstance(dati, dict) or not dati:
        return

    if isinstance(dati.get("misure"), list) and dati["misure"]:
        st.session_state["storico_misure_mem"] = dati["misure"]
        try:
            with open(MISURE_FILE, "w", encoding="utf-8") as f:
                json.dump(dati["misure"], f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    if isinstance(dati.get("previsioni_peso"), dict):
        st.session_state["previsioni_peso_mem"] = dati["previsioni_peso"]

    if isinstance(dati.get("storico_huawei"), dict):
        st.session_state["storico_huawei_mem"] = dati["storico_huawei"]

    if isinstance(dati.get("storico_stress_peso"), dict):
        st.session_state["storico_stress_peso_mem"] = dati["storico_stress_peso"]

    if dati.get("deficit_kcal") is not None:
        val_def = max(0, to_int_sicuro(dati.get("deficit_kcal"), DEFICIT_DEFAULT_KCAL))
        st.session_state["deficit_mem"] = val_def
        try:
            with open(DEFICIT_FILE, "w", encoding="utf-8") as f:
                json.dump({"deficit_kcal": val_def}, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    oggi_it = get_now_italia().date().isoformat()
    if isinstance(dati.get("huawei"), dict) and dati["huawei"].get("data") == oggi_it:
        norm_hw = normalizza_dati_huawei(dati["huawei"], oggi_it)
        st.session_state["huawei_dati_mem"] = norm_hw
        try:
            with open(HUAWEI_FILE, "w", encoding="utf-8") as f:
                json.dump(norm_hw, f, indent=2, ensure_ascii=False)
        except Exception:
            pass
    elif isinstance(dati.get("storico_huawei"), dict) and isinstance(dati["storico_huawei"].get(oggi_it), dict):
        norm_hw = normalizza_dati_huawei(dati["storico_huawei"][oggi_it], oggi_it)
        st.session_state["huawei_dati_mem"] = norm_hw

    if isinstance(dati.get("log_stress_giorno"), list):
        st.session_state["log_stress_giorno"] = normalizza_log_stress_giorno(dati["log_stress_giorno"], oggi_it)


sincronizza_tutto_da_gist_all_avvio()


def parse_orario_hhmm(ora_str, default_time=None):
    ora_norm = normalizza_orario_cena_registrata(ora_str)
    if not ora_norm:
        return default_time
    parti = ora_norm.split(":")
    return dt_time(int(parti[0]), int(parti[1]))


def get_orario_letto_effettivo():
    if st.session_state.get("giornata_conclusa") and st.session_state.get("ora_chiusura_giornata"):
        return str(st.session_state["ora_chiusura_giornata"])[:5], True
    return None, False


def calcola_ore_tra_cena_e_letto(ora_cena_str, ora_letto_str):
    t_cena = parse_orario_hhmm(ora_cena_str, None)
    t_letto = parse_orario_hhmm(ora_letto_str, None)
    if t_cena is None or t_letto is None:
        return None
    min_cena = t_cena.hour * 60 + t_cena.minute
    min_letto = t_letto.hour * 60 + t_letto.minute
    diff_min = min_letto - min_cena
    if diff_min < 0:
        diff_min += 24 * 60
    return round(diff_min / 60.0, 2)


def valuta_impatto_vino_e_orari(vino_pranzo, vino_cena, cena_effettuata=False, ora_cena_str=None):
    now_it = get_now_italia()
    prima_delle_12 = now_it.hour < 12
    vp = max(0, to_int_sicuro(vino_pranzo, 0))
    vc = max(0, to_int_sicuro(vino_cena, 0))
    tot_bicchieri = vp + vc
    kcal_vino_pranzo = vp * KCAL_PER_BICCHIERE_VINO
    kcal_vino_cena = vc * KCAL_PER_BICCHIERE_VINO
    kcal_vino_tot = tot_bicchieri * KCAL_PER_BICCHIERE_VINO

    ha_cenato = bool(cena_effettuata)
    ora_cena_eff = normalizza_orario_cena_registrata(ora_cena_str) if ha_cenato else None
    if ha_cenato and not ora_cena_eff:
        ora_cena_eff = now_it.strftime("%H:%M")

    ora_letto_eff, chiusa_reale = get_orario_letto_effettivo()
    ore_cena_letto = calcola_ore_tra_cena_e_letto(ora_cena_eff, ora_letto_eff) if (ha_cenato and ora_cena_eff and chiusa_reale) else None

    penalita_stress = 0
    if vp >= 2:
        penalita_stress += (vp - 1) * 3

    if vc == 1:
        penalita_stress += 3
    elif vc >= 2:
        penalita_stress += 3 + (vc - 1) * 7

    if chiusa_reale and ore_cena_letto is not None:
        if ore_cena_letto < 1.5:
            penalita_stress += 8 if vc > 0 else 5
        elif ore_cena_letto < 2.0:
            penalita_stress += 6 if vc > 0 else 3
        elif ore_cena_letto < 2.5 and vc > 0:
            penalita_stress += 3

    if chiusa_reale and ore_cena_letto is not None:
        if ore_cena_letto < 2.0:
            giudizio_orario = f"Cena {ora_cena_eff} → Letto {ora_letto_eff} ({ore_cena_letto:.1f} h): intervallo ridotto"
        elif ore_cena_letto < 3.0:
            giudizio_orario = f"Cena {ora_cena_eff} → Letto {ora_letto_eff} ({ore_cena_letto:.1f} h): intervallo discreto"
        else:
            giudizio_orario = f"Cena {ora_cena_eff} → Letto {ora_letto_eff} ({ore_cena_letto:.1f} h): buon intervallo"
    elif chiusa_reale:
        giudizio_orario = f"Letto {ora_letto_eff} • Nessuna cena"
    elif ha_cenato and ora_cena_eff:
        giudizio_orario = f"Cena {ora_cena_eff}"
    else:
        giudizio_orario = "Nessuna cena"

    if tot_bicchieri >= 2 or vc >= 2:
        fattore_vino_txt = "Alto rischio ritenzione/gonfiore addominale e freno all'uso dei grassi"
    elif tot_bicchieri == 1:
        fattore_vino_txt = "Moderato (freno temporaneo all'uso dei grassi)"
    elif prima_delle_12:
        fattore_vino_txt = "Mattina prima delle 12:00 (non applicabile, non menzionare il vino)"
    else:
        fattore_vino_txt = "Nessun impatto alcolico"

    return {
        "prima_delle_12": prima_delle_12,
        "vino_pranzo_bicchieri": vp,
        "vino_cena_bicchieri": vc,
        "vino_totale_bicchieri": tot_bicchieri,
        "kcal_vino_pranzo": kcal_vino_pranzo,
        "kcal_vino_cena": kcal_vino_cena,
        "kcal_vino_totali": kcal_vino_tot,
        "fattore_pancia_ritenzione_vino": fattore_vino_txt,
        "cena_effettuata": ha_cenato,
        "ora_cena": ora_cena_eff,
        "ora_letto_da_chiusura": ora_letto_eff if chiusa_reale else None,
        "giornata_chiusa_a_letto": chiusa_reale,
        "ore_tra_cena_e_letto": ore_cena_letto,
        "giudizio_intervallo_serale": giudizio_orario,
        "penalita_stress_alcol_e_orario": penalita_stress
    }


def get_fascia_oraria_info(ora_dt, cena_effettuata=False):
    ora_str = ora_dt.strftime("%H:%M")
    minuti_totali = ora_dt.hour * 60 + ora_dt.minute
    if cena_effettuata:
        return (
            ora_str,
            "CENA GIA EFFETTUATA -> NON CONSIGLIARE PIU COSA MANGIARE (NE PER OGGI NE PER DOMANI)"
        )
    if minuti_totali < 14 * 60 + 30:
        return (
            ora_str,
            "PRIMA DI PRANZO (CENA NON ANCORA EFFETTUATA) -> CONSIGLIA SOLO COSA MANGIARE A PRANZO OGGI (NON CONSIGLIARE CENA)"
        )
    return (
        ora_str,
        "DOPO PRANZO E PRIMA DI CENA (CENA NON ANCORA EFFETTUATA) -> CONSIGLIA SOLO COSA MANGIARE A CENA STASERA (NON CONSIGLIARE PRANZO)"
    )


def estrai_stress_e_minuti_garmin(summary):
    if not isinstance(summary, dict):
        return "N/D", 0

    stress_val = "N/D"
    for chiave in (
        "averageStressLevel",
        "mostRecentStressLevel",
        "currentStressLevel",
        "maxStressLevel",
        "stressPercentage"
    ):
        val = to_int_sicuro(summary.get(chiave), None)
        if val is not None and val > 0:
            stress_val = val
            break

    sec_tot = to_int_sicuro(summary.get("stressDuration"), 0)
    if sec_tot <= 0:
        sec_tot = (
            to_int_sicuro(summary.get("restStressDuration"), 0)
            + to_int_sicuro(summary.get("lowStressDuration"), 0)
            + to_int_sicuro(summary.get("mediumStressDuration"), 0)
            + to_int_sicuro(summary.get("highStressDuration"), 0)
        )
    minuti_misurati = int(round(sec_tot / 60.0)) if sec_tot > 0 else 0
    return stress_val, minuti_misurati


def registra_rilevazione_stress_in_log(fonte, valore, minuti=0, timestamp_str=None):
    oggi_it = get_now_italia().date().isoformat()
    ts_eff = timestamp_str or format_timestamp_italia()
    val_int = to_int_sicuro(valore, None)
    if val_int is None or val_int <= 0:
        return normalizza_log_stress_giorno(st.session_state.get("log_stress_giorno"), oggi_it)

    log_att = normalizza_log_stress_giorno(st.session_state.get("log_stress_giorno"), oggi_it)
    if log_att and log_att[-1]["fonte"] == fonte and log_att[-1]["valore"] == int(val_int) and log_att[-1]["data_ora"] == ts_eff:
        return log_att
    log_att.append({
        "data_ora": ts_eff,
        "fonte": fonte,
        "valore": int(val_int),
        "minuti": max(0, to_int_sicuro(minuti, 0))
    })
    log_att.sort(key=lambda x: x.get("data_ora", ""))
    st.session_state["log_stress_giorno"] = log_att
    salva_stato_remoto_gist({"log_stress_giorno": log_att})
    return log_att


def valuta_allerta_recupero_garmin(salute_dict=None):
    s = salute_dict if isinstance(salute_dict, dict) else st.session_state.get("salute_oggi")
    if not isinstance(s, dict):
        return {"attiva": False, "livello": "OK", "motivi": [], "consiglio": ""}

    bb = to_int_sicuro(s.get("body_battery_attuale"), None)
    stress_gm = to_int_sicuro(s.get("stress_garmin_valore"), None)
    if stress_gm is None or stress_gm <= 0:
        stress_gm = to_int_sicuro(s.get("stress_ultimo_aggiornato"), None)

    ha_bb = bb is not None and bb >= 0
    ha_stress = stress_gm is not None and stress_gm > 0

    if not ha_bb and not ha_stress:
        return {"attiva": False, "livello": "OK", "motivi": [], "consiglio": ""}

    livello = "OK"
    motivi = []

    if ha_bb:
        if bb <= SOGLIA_BB_CRITICA:
            livello = "ROSSO"
            motivi.append(f"Body Battery critica a {bb}/100 (soglia ≤ {SOGLIA_BB_CRITICA})")
        elif bb <= SOGLIA_BB_ATTENZIONE:
            if livello != "ROSSO":
                livello = "GIALLO"
            motivi.append(f"Body Battery bassa a {bb}/100 (soglia ≤ {SOGLIA_BB_ATTENZIONE})")

    if ha_stress:
        if stress_gm >= SOGLIA_STRESS_GM_CRITICA:
            livello = "ROSSO"
            motivi.append(f"Stress Garmin alto a {stress_gm}/100 (soglia ≥ {SOGLIA_STRESS_GM_CRITICA})")
        elif stress_gm >= SOGLIA_STRESS_GM_ATTENZIONE:
            if livello != "ROSSO":
                livello = "GIALLO"
            motivi.append(f"Stress Garmin in aumento a {stress_gm}/100 (soglia ≥ {SOGLIA_STRESS_GM_ATTENZIONE})")

    if livello == "OK":
        return {
            "attiva": False,
            "livello": "OK",
            "body_battery": bb if ha_bb else None,
            "stress_garmin": stress_gm if ha_stress else None,
            "motivi": [],
            "consiglio": ""
        }

    if livello == "ROSSO":
        consiglio = (
            "Recupero incompleto e cortisolo elevato: evita uscite di corsa intense oggi, "
            "limita l'attività a una camminata leggera, evita il vino ed effettua una cena leggera e anticipata."
        )
    else:
        consiglio = (
            "Carico fisiologico sopra la media: non forzare i ritmi di corsa, "
            "mantieni il deficit senza tagli eccessivi ed evita alcolici per favorire il recupero notturno."
        )

    return {
        "attiva": True,
        "livello": livello,
        "body_battery": bb if ha_bb else None,
        "stress_garmin": stress_gm if ha_stress else None,
        "motivi": motivi,
        "consiglio": consiglio
    }


def render_banner_allerta_recupero_garmin(salute_dict=None):
    allerta = valuta_allerta_recupero_garmin(salute_dict)
    if not allerta.get("attiva"):
        return

    livello = allerta["livello"]
    css_cls = "alert-recupero-rosso" if livello == "ROSSO" else "alert-recupero-giallo"
    colore_titolo = "#991b1b" if livello == "ROSSO" else "#92400e"
    etichetta = (
        "ALLERTA RECUPERO GARMIN (Soglia Critica Superata)"
        if livello == "ROSSO"
        else "ATTENZIONE RECUPERO GARMIN (Affaticamento in Corso)"
    )
    motivi_str = " • ".join(allerta["motivi"])
    st.markdown(
        f'<div class="{css_cls}">'
        f'<div class="alert-recupero-titolo" style="color:{colore_titolo} !important;">{etichetta}</div>'
        f'<div class="alert-recupero-testo"><b>{motivi_str}</b><br>{allerta["consiglio"]}</div>'
        f'</div>',
        unsafe_allow_html=True
    )


def huawei_ha_dati_attivi(hw_dict):
    if not isinstance(hw_dict, dict):
        return False
    cal = to_int_sicuro(hw_dict.get("calorie_huawei"), None)
    stress = to_int_sicuro(hw_dict.get("stress_huawei"), None)
    return (cal is not None and cal > 0) or (stress is not None and stress > 0)


def calcola_quadro_stress_cronologico(salute_dict=None, hw_dict=None):
    oggi_it = get_now_italia().date().isoformat()
    s = salute_dict if isinstance(salute_dict, dict) else st.session_state.get("salute_oggi")
    hw = hw_dict if isinstance(hw_dict, dict) else carica_dati_huawei()
    hw_attivo = huawei_ha_dati_attivi(hw)

    log_oggi = normalizza_log_stress_giorno(st.session_state.get("log_stress_giorno"), oggi_it)
    if not hw_attivo:
        log_oggi = [x for x in log_oggi if x.get("fonte") == "Garmin"]

    impatto_serale = valuta_impatto_vino_e_orari(
        (hw or {}).get("vino_pranzo", 0),
        (hw or {}).get("vino_cena", 0),
        (hw or {}).get("cena_effettuata", False),
        (hw or {}).get("ora_cena")
    )
    penalita_extra = impatto_serale["penalita_stress_alcol_e_orario"]

    stress_gm = to_int_sicuro((s or {}).get("stress_garmin_valore"), None)
    if stress_gm is None or stress_gm <= 0:
        stress_gm = to_int_sicuro((s or {}).get("stress_ultimo_aggiornato"), None)
    min_gm = max(0, to_int_sicuro((s or {}).get("stress_garmin_minuti"), 0))
    ts_gm = str((s or {}).get("stress_garmin_aggiornato_alle") or "").strip()

    stress_hw = to_int_sicuro((hw or {}).get("stress_huawei"), None) if hw_attivo else None
    ts_hw = str((hw or {}).get("aggiornato_alle_huawei") or (hw or {}).get("aggiornato_alle") or "").strip() if hw_attivo else ""

    ha_gm = stress_gm is not None and stress_gm > 0
    ha_hw = hw_attivo and (stress_hw is not None and stress_hw > 0)

    if not log_oggi:
        if ha_hw and ts_hw:
            log_oggi.append({"data_ora": ts_hw, "fonte": "Huawei", "valore": stress_hw, "minuti": 0})
        if ha_gm and ts_gm:
            log_oggi.append({"data_ora": ts_gm, "fonte": "Garmin", "valore": stress_gm, "minuti": min_gm})
        log_oggi.sort(key=lambda x: x.get("data_ora", ""))

    eventi_hw = [x for x in log_oggi if x.get("fonte") == "Huawei"] if hw_attivo else []
    eventi_gm = [x for x in log_oggi if x.get("fonte") == "Garmin"]

    ultimo_hw_val = eventi_hw[-1]["valore"] if eventi_hw else (stress_hw if ha_hw else None)
    ultimo_hw_ts = eventi_hw[-1]["data_ora"] if eventi_hw else (ts_hw if ha_hw else None)

    ultimo_gm_val = eventi_gm[-1]["valore"] if eventi_gm else (stress_gm if ha_gm else None)
    ultimo_gm_ts = eventi_gm[-1]["data_ora"] if eventi_gm else (ts_gm if ha_gm else None)

    if impatto_serale["giornata_chiusa_a_letto"] and impatto_serale["ore_tra_cena_e_letto"] is not None:
        info_chiusura_txt = f"Letto {impatto_serale['ora_letto_da_chiusura']} ({impatto_serale['ore_tra_cena_e_letto']:.1f}h da cena {impatto_serale['ora_cena']})"
    elif impatto_serale["giornata_chiusa_a_letto"]:
        info_chiusura_txt = f"Letto {impatto_serale['ora_letto_da_chiusura']} • Nessuna cena"
    elif impatto_serale["cena_effettuata"] and impatto_serale["ora_cena"]:
        info_chiusura_txt = f"Cena {impatto_serale['ora_cena']}"
    else:
        info_chiusura_txt = "Nessuna cena"

    valore_base, modalita_calcolo = calcola_media_o_singolo(ultimo_gm_val, ultimo_hw_val)

    if modalita_calcolo == "nessuno":
        return {
            "huawei_inserito_oggi": hw_attivo,
            "modalita_stress": "nessuno",
            "ultimo_valore": None,
            "ultimo_fonte": None,
            "ultimo_data_ora": None,
            "stress_garmin_valore": None,
            "stress_huawei_ultimo": None,
            "stress_media_combinata": None,
            "valore_giornaliero": None,
            "valore_effettivo_con_carico": min(100, 25 + penalita_extra) if penalita_extra > 0 else None,
            "penalita_extra": penalita_extra,
            "numero_rilevazioni": len(log_oggi),
            "sequenza": "Nessun dato",
            "dettaglio_breve": f"Nessun dato stress • {info_chiusura_txt}",
            "log_giornaliero": [],
            "impatto_vino_orari": impatto_serale
        }

    valore_effettivo = min(100, valore_base + penalita_extra)

    if ultimo_hw_val is not None and ultimo_gm_val is not None:
        dt_hw = parse_timestamp_sicuro(ultimo_hw_ts)
        dt_gm = parse_timestamp_sicuro(ultimo_gm_ts)
        if dt_hw and dt_gm and dt_hw >= dt_gm:
            ultimo_val, ultimo_fonte, ultimo_ts = ultimo_hw_val, "Huawei", ultimo_hw_ts or format_timestamp_italia()
        else:
            ultimo_val, ultimo_fonte, ultimo_ts = ultimo_gm_val, "Garmin", ultimo_gm_ts or format_timestamp_italia()
    elif ultimo_hw_val is not None:
        ultimo_val, ultimo_fonte, ultimo_ts = ultimo_hw_val, "Huawei", ultimo_hw_ts or format_timestamp_italia()
    else:
        ultimo_val, ultimo_fonte, ultimo_ts = ultimo_gm_val, "Garmin", ultimo_gm_ts or format_timestamp_italia()

    sequenza_str = (
        " → ".join([f"{ev['fonte']} {ev['valore']} ({ev['data_ora'][11:16]})" for ev in log_oggi])
        if log_oggi else f"{ultimo_fonte} {ultimo_val}"
    )

    extra_txt = f" (+{penalita_extra} carico vino/cena)" if penalita_extra > 0 else ""
    if modalita_calcolo == "media":
        stress_desc = f"Stress Media: {valore_base}{extra_txt} (GM {ultimo_gm_val} + HW {ultimo_hw_val})"
    elif modalita_calcolo == "singolo_b":
        ora_hw_txt = ultimo_hw_ts[11:16] if (ultimo_hw_ts and len(str(ultimo_hw_ts)) >= 16) else ""
        stress_desc = f"Stress Huawei{' (' + ora_hw_txt + ')' if ora_hw_txt else ''}: {ultimo_hw_val}{extra_txt}"
    else:
        stress_desc = f"Stress Garmin: {ultimo_gm_val}{extra_txt}"

    dettaglio_breve = f"{stress_desc} • {info_chiusura_txt}"

    return {
        "huawei_inserito_oggi": hw_attivo,
        "modalita_stress": modalita_calcolo,
        "ultimo_valore": ultimo_val,
        "ultimo_fonte": ultimo_fonte,
        "ultimo_data_ora": ultimo_ts,
        "stress_garmin_valore": ultimo_gm_val,
        "stress_huawei_ultimo": ultimo_hw_val if hw_attivo else None,
        "stress_media_combinata": valore_base if modalita_calcolo == "media" else None,
        "valore_giornaliero": valore_base,
        "valore_effettivo_con_carico": valore_effettivo,
        "penalita_extra": penalita_extra,
        "numero_rilevazioni": len(log_oggi),
        "sequenza": sequenza_str,
        "dettaglio_breve": dettaglio_breve,
        "log_giornaliero": log_oggi,
        "impatto_vino_orari": impatto_serale
    }


def get_body_battery_attiva(salute_dict=None):
    s = salute_dict if isinstance(salute_dict, dict) else st.session_state.get("salute_oggi")
    if isinstance(s, dict):
        bb = to_int_sicuro(s.get("body_battery_attuale"), None)
        if bb is not None and bb >= 0:
            return bb
    return None


def calcola_stato_stress_energia_reale(quadro_stress, bb_val):
    q = quadro_stress if isinstance(quadro_stress, dict) else {}
    stress_eff = q.get("valore_effettivo_con_carico")
    if not isinstance(stress_eff, int):
        stress_eff = q.get("valore_giornaliero") if isinstance(q.get("valore_giornaliero"), int) else q.get("ultimo_valore")

    dettaglio_breve = q.get("dettaglio_breve") or "Dato non rilevato"
    penalita_extra = to_int_sicuro(q.get("penalita_extra"), 0)

    ha_stress = isinstance(stress_eff, int) and stress_eff > 0
    ha_bb = isinstance(bb_val, int) and bb_val >= 0

    if not ha_stress and not ha_bb:
        return "GIALLO", "50%", "Dato non ancora rilevato"

    parti = []
    if ha_stress:
        parti.append(dettaglio_breve)
    if ha_bb:
        parti.append(f"Body Battery: {bb_val}")
    desc_numeri = " • ".join(parti)

    if ha_bb:
        perc_num = max(5, min(100, bb_val - penalita_extra))
    else:
        perc_num = max(5, min(100, 100 - stress_eff))

    if (ha_stress and stress_eff >= SOGLIA_STRESS_GM_CRITICA) or (ha_bb and (bb_val - penalita_extra) <= SOGLIA_BB_CRITICA):
        colore = "ROSSO"
    elif (ha_stress and stress_eff >= SOGLIA_STRESS_GM_ATTENZIONE) or (ha_bb and (bb_val - penalita_extra) <= SOGLIA_BB_ATTENZIONE):
        colore = "GIALLO"
    else:
        colore = "VERDE"

    return colore, f"{perc_num}%", desc_numeri


def calcola_calorie_effettive_giorno(cal_garmin, cal_hw, hw_attivo=False):
    gm = max(0, to_int_sicuro(cal_garmin, 0))
    hw = max(0, to_int_sicuro(cal_hw, 0)) if hw_attivo else 0
    val, mod = calcola_media_o_singolo(gm if gm > 0 else None, hw if hw > 0 else None)
    return val, mod, gm, hw


def calcola_led_dimagrimento_coerente(deficit_kcal, cal_hw, cal_garmin, quadro_stress, hw_dict=None):
    hw = hw_dict if isinstance(hw_dict, dict) else carica_dati_huawei()
    hw_attivo = huawei_ha_dati_attivi(hw)
    vp = max(0, to_int_sicuro(hw.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(hw.get("vino_cena"), 0))
    tot_vino = vp + vc
    kcal_vino = tot_vino * KCAL_PER_BICCHIERE_VINO

    cal_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_garmin, cal_hw, hw_attivo)
    cnt = calcola_contatore_calorie_e_deficit(deficit_kcal, cal_eff, kcal_vino)
    saldo_1600 = cnt["saldo_rispetto_1600_kcal"]
    diff_def = cnt["differenza_caricate_meno_deficit_kcal"]

    q = quadro_stress if isinstance(quadro_stress, dict) else {}
    stress_rif = q.get("valore_effettivo_con_carico")
    if not isinstance(stress_rif, int):
        stress_rif = q.get("valore_giornaliero") if isinstance(q.get("valore_giornaliero"), int) else q.get("ultimo_valore")
    ha_stress = isinstance(stress_rif, int) and stress_rif > 0

    if tot_vino >= 3 or (diff_def < -350 and saldo_1600 < -350):
        return "ROSSO"

    if tot_vino == 2 or vc >= 2:
        return "GIALLO"

    if ha_stress and stress_rif >= SOGLIA_STRESS_GM_CRITICA:
        return "GIALLO"

    if saldo_1600 >= 0 or diff_def >= -150:
        if ha_stress and stress_rif >= SOGLIA_STRESS_GM_ATTENZIONE:
            return "GIALLO"
        return "VERDE"

    return "GIALLO"


def calcola_contatore_calorie_e_deficit(deficit_kcal, calorie_caricate_effettive=0, kcal_vino=0):
    deficit_val = max(0, to_int_sicuro(deficit_kcal, DEFICIT_DEFAULT_KCAL))
    tot_caricate = max(0, to_int_sicuro(calorie_caricate_effettive, 0))
    vino_val = max(0, to_int_sicuro(kcal_vino, 0))

    differenza_vs_deficit = tot_caricate - deficit_val
    saldo_vs_1600 = differenza_vs_deficit + (TETTO_MASSIMO_KCAL - vino_val)
    superato_1600 = saldo_vs_1600 > 0

    return {
        "obiettivo_1600_kcal": TETTO_MASSIMO_KCAL,
        "kcal_vino_scalate": vino_val,
        "margine_cibo_netto_da_vino_kcal": max(0, TETTO_MASSIMO_KCAL - vino_val),
        "deficit_impostato_kcal": deficit_val,
        "calorie_caricate_totali_kcal": tot_caricate,
        "differenza_caricate_meno_deficit_kcal": differenza_vs_deficit,
        "saldo_rispetto_1600_kcal": saldo_vs_1600,
        "superato_obiettivo_1600": superato_1600
    }


def calcola_budget_pasti_giornaliero(deficit_kcal, calorie_caricate_effettive=0, vino_pranzo=0, vino_cena=0):
    vp = max(0, to_int_sicuro(vino_pranzo, 0))
    vc = max(0, to_int_sicuro(vino_cena, 0))
    kcal_vp = vp * KCAL_PER_BICCHIERE_VINO
    kcal_vc = vc * KCAL_PER_BICCHIERE_VINO
    kcal_vino_tot = kcal_vp + kcal_vc

    contatore = calcola_contatore_calorie_e_deficit(deficit_kcal, calorie_caricate_effettive, kcal_vino_tot)
    tetto_netto_cibo = max(0, TETTO_MASSIMO_KCAL - kcal_vino_tot)

    if contatore["deficit_impostato_kcal"] >= TETTO_MASSIMO_KCAL:
        margine_cibo = max(0, min(tetto_netto_cibo, tetto_netto_cibo + max(0, contatore["saldo_rispetto_1600_kcal"])))
    else:
        margine_cibo = max(0, min(tetto_netto_cibo, tetto_netto_cibo - contatore["deficit_impostato_kcal"] - contatore["calorie_caricate_totali_kcal"]))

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


def carica_storico_huawei():
    if isinstance(st.session_state.get("storico_huawei_mem"), dict):
        return st.session_state["storico_huawei_mem"]
    dati_gist = carica_stato_remoto_gist()
    if isinstance(dati_gist, dict) and isinstance(dati_gist.get("storico_huawei"), dict):
        st.session_state["storico_huawei_mem"] = dati_gist["storico_huawei"]
        return dati_gist["storico_huawei"]
    st.session_state["storico_huawei_mem"] = {}
    return {}


def archivia_huawei_nel_giorno(dati_giorno):
    if not isinstance(dati_giorno, dict) or not dati_giorno.get("data"):
        return
    data_k = str(dati_giorno["data"])[:10]
    storico = dict(carica_storico_huawei())
    storico[data_k] = dict(dati_giorno)
    st.session_state["storico_huawei_mem"] = storico
    return storico


def get_huawei_per_data(data_str):
    oggi_it = get_now_italia().date().isoformat()
    if data_str == oggi_it:
        return carica_dati_huawei()
    storico = carica_storico_huawei()
    voce = storico.get(data_str) if isinstance(storico, dict) else None
    if not isinstance(voce, dict):
        return None
    cal_raw = to_int_sicuro(voce.get("calorie_huawei"), None)
    stress_raw = to_int_sicuro(voce.get("stress_huawei"), None)
    cal = cal_raw if (cal_raw is not None and cal_raw > 0) else None
    stress = stress_raw if (stress_raw is not None and stress_raw > 0) else None
    vp = max(0, to_int_sicuro(voce.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(voce.get("vino_cena"), 0))
    ha_cenato = bool(voce.get("cena_effettuata", False))
    ora_cena = normalizza_orario_cena_registrata(voce.get("ora_cena")) if ha_cenato else None
    return {
        "data": data_str,
        "calorie_huawei": cal,
        "stress_huawei": stress,
        "aggiornato_alle_huawei": voce.get("aggiornato_alle_huawei"),
        "vino_pranzo": vp,
        "vino_cena": vc,
        "cena_effettuata": ha_cenato,
        "ora_cena": ora_cena,
        "aggiornato_alle": voce.get("aggiornato_alle")
    }


def get_ultimi_7_giorni_huawei():
    oggi = get_now_italia().date()
    out = []
    for i in range(7):
        g_str = (oggi - timedelta(days=i)).isoformat()
        voce = get_huawei_per_data(g_str)
        if isinstance(voce, dict) and (
            voce.get("calorie_huawei") is not None
            or voce.get("stress_huawei") is not None
            or to_int_sicuro(voce.get("vino_pranzo"), 0) > 0
            or to_int_sicuro(voce.get("vino_cena"), 0) > 0
            or voce.get("cena_effettuata")
        ):
            out.append(voce)
    return out


def carica_storico_stress_peso():
    if isinstance(st.session_state.get("storico_stress_peso_mem"), dict):
        return st.session_state["storico_stress_peso_mem"]
    dati_gist = carica_stato_remoto_gist()
    if isinstance(dati_gist, dict) and isinstance(dati_gist.get("storico_stress_peso"), dict):
        st.session_state["storico_stress_peso_mem"] = dati_gist["storico_stress_peso"]
        return dati_gist["storico_stress_peso"]
    st.session_state["storico_stress_peso_mem"] = {}
    return {}


def registra_contesto_serale_stress_peso(data_giorno_str, peso_previsto_domani=None):
    storico = dict(carica_storico_stress_peso())
    esistente = dict(storico.get(data_giorno_str) or {})

    s_oggi = st.session_state.get("salute_oggi") if isinstance(st.session_state.get("salute_oggi"), dict) else {}
    hw_oggi = get_huawei_per_data(data_giorno_str) or {}
    q_stress = calcola_quadro_stress_cronologico(s_oggi, hw_oggi)
    stress_eff = q_stress.get("valore_effettivo_con_carico")
    if not isinstance(stress_eff, int):
        stress_eff = q_stress.get("valore_giornaliero")

    passi_tot = to_int_sicuro(s_oggi.get("passi_totali"), None)
    cal_gm = to_int_sicuro(s_oggi.get("calorie_attive"), 0)
    hw_att = huawei_ha_dati_attivi(hw_oggi)
    cal_hw = to_int_sicuro(hw_oggi.get("calorie_huawei"), 0) if hw_att else 0
    cal_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_gm, cal_hw, hw_att)
    vp = max(0, to_int_sicuro(hw_oggi.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(hw_oggi.get("vino_cena"), 0))
    deficit_val = carica_deficit()

    misure = carica_misure()
    m_giorno = next((m for m in misure if isinstance(m, dict) and m.get("data") == data_giorno_str), None)
    peso_giorno = to_float_sicuro((m_giorno or {}).get("peso_kg"), None)

    esistente["data_giorno"] = data_giorno_str
    esistente["peso_mattina_giorno_kg"] = peso_giorno if peso_giorno is not None else esistente.get("peso_mattina_giorno_kg")
    if stress_eff is not None:
        esistente["stress_effettivo"] = int(stress_eff)
    if q_stress.get("valore_giornaliero") is not None:
        esistente["stress_base"] = int(q_stress["valore_giornaliero"])
    if passi_tot is not None:
        esistente["passi_totali"] = int(passi_tot)
    esistente["calorie_caricate_kcal"] = int(cal_eff)
    esistente["deficit_kcal"] = int(deficit_val)
    esistente["vino_bicchieri"] = int(vp + vc)
    if peso_previsto_domani is not None:
        esistente["peso_previsto_domani_kg"] = round(float(peso_previsto_domani), 2)
    esistente["aggiornato_alle"] = format_timestamp_italia()

    storico[data_giorno_str] = esistente
    st.session_state["storico_stress_peso_mem"] = storico
    salva_stato_remoto_gist({"storico_stress_peso": storico})
    return esistente


def aggiorna_apprendimento_con_peso_reale(data_peso_str, peso_reale_kg, misure_lista=None):
    if peso_reale_kg is None:
        return None
    storico = dict(carica_storico_stress_peso())
    prev_map = carica_previsioni_peso()
    misure = misure_lista if isinstance(misure_lista, list) else carica_misure()

    data_dt = datetime.fromisoformat(data_peso_str).date()
    ieri_str = (data_dt - timedelta(days=1)).isoformat()

    voce_ieri = dict(storico.get(ieri_str) or {})
    prev_per_oggi = prev_map.get(data_peso_str) if isinstance(prev_map, dict) else None
    peso_prev = to_float_sicuro(
        voce_ieri.get("peso_previsto_domani_kg") or (prev_per_oggi or {}).get("peso_previsto_kg"),
        None
    )

    m_ieri = next((m for m in misure if isinstance(m, dict) and m.get("data") == ieri_str), None)
    peso_ieri = to_float_sicuro(voce_ieri.get("peso_mattina_giorno_kg") or (m_ieri or {}).get("peso_kg"), None)

    ha_dati_ieri = bool(voce_ieri) or (peso_prev is not None) or (peso_ieri is not None)
    if not ha_dati_ieri:
        return None

    voce_ieri["data_giorno"] = ieri_str
    voce_ieri["data_verifica_mattina"] = data_peso_str
    voce_ieri["peso_reale_mattina_dopo_kg"] = round(float(peso_reale_kg), 2)
    if peso_prev is not None:
        voce_ieri["peso_previsto_domani_kg"] = round(float(peso_prev), 2)
        voce_ieri["scarto_reale_meno_previsto_kg"] = round(float(peso_reale_kg) - float(peso_prev), 2)
    if peso_ieri is not None:
        voce_ieri["peso_mattina_giorno_kg"] = round(float(peso_ieri), 2)
        voce_ieri["variazione_reale_24h_kg"] = round(float(peso_reale_kg) - float(peso_ieri), 2)
    voce_ieri["verificato_alle"] = format_timestamp_italia()

    storico[ieri_str] = voce_ieri
    st.session_state["storico_stress_peso_mem"] = storico
    salva_stato_remoto_gist({"storico_stress_peso": storico})
    return voce_ieri


def calcola_modello_apprendimento_stress_peso():
    storico = carica_storico_stress_peso()
    if not isinstance(storico, dict) or not storico:
        return {
            "campioni_verificati": 0,
            "stato": "In fase di raccolta dati (chiudi la giornata la sera e salva il peso al mattino per addestrare la previsione).",
            "fattore_correzione_stress_alto_kg": 0.0
        }

    verificati = []
    for k in sorted(storico.keys()):
        v = storico[k]
        if not isinstance(v, dict):
            continue
        scarto = to_float_sicuro(v.get("scarto_reale_meno_previsto_kg"), None)
        var_24h = to_float_sicuro(v.get("variazione_reale_24h_kg"), None)
        stress = to_int_sicuro(v.get("stress_effettivo"), None)
        if stress is not None and (scarto is not None or var_24h is not None):
            verificati.append(v)

    if not verificati:
        return {
            "campioni_verificati": 0,
            "stato": "Nessuna coppia completa sera-mattina ancora verificata.",
            "fattore_correzione_stress_alto_kg": 0.0
        }

    scarti_stress_alto = [
        to_float_sicuro(v.get("scarto_reale_meno_previsto_kg"), None)
        for v in verificati
        if to_int_sicuro(v.get("stress_effettivo"), 0) >= SOGLIA_STRESS_GM_ATTENZIONE
        and to_float_sicuro(v.get("scarto_reale_meno_previsto_kg"), None) is not None
    ]
    scarti_stress_normale = [
        to_float_sicuro(v.get("scarto_reale_meno_previsto_kg"), None)
        for v in verificati
        if to_int_sicuro(v.get("stress_effettivo"), 0) < SOGLIA_STRESS_GM_ATTENZIONE
        and to_float_sicuro(v.get("scarto_reale_meno_previsto_kg"), None) is not None
    ]

    var24_passi_alti = [
        to_float_sicuro(v.get("variazione_reale_24h_kg"), None)
        for v in verificati
        if to_int_sicuro(v.get("passi_totali"), 0) >= 8000
        and to_float_sicuro(v.get("variazione_reale_24h_kg"), None) is not None
    ]
    var24_passi_bassi = [
        to_float_sicuro(v.get("variazione_reale_24h_kg"), None)
        for v in verificati
        if 0 < to_int_sicuro(v.get("passi_totali"), 0) < 5000
        and to_float_sicuro(v.get("variazione_reale_24h_kg"), None) is not None
    ]

    media_scarto_alto = round(sum(scarti_stress_alto) / len(scarti_stress_alto), 2) if scarti_stress_alto else None
    media_scarto_norm = round(sum(scarti_stress_normale) / len(scarti_stress_normale), 2) if scarti_stress_normale else None
    media_var_passi_alti = round(sum(var24_passi_alti) / len(var24_passi_alti), 2) if var24_passi_alti else None
    media_var_passi_bassi = round(sum(var24_passi_bassi) / len(var24_passi_bassi), 2) if var24_passi_bassi else None

    correzione_suggerita = media_scarto_alto if media_scarto_alto is not None else 0.0
    correzione_suggerita = max(-0.25, min(0.25, correzione_suggerita))

    sintesi_parti = [f"Analizzati {len(verificati)} giorni verificati."]
    if media_scarto_alto is not None:
        sintesi_parti.append(
            f"Con stress alto (>= {SOGLIA_STRESS_GM_ATTENZIONE}) lo scarto medio rispetto alla previsione e {media_scarto_alto:+.2f} kg (correzione applicata: {correzione_suggerita:+.2f} kg)."
        )
    if media_scarto_norm is not None:
        sintesi_parti.append(
            f"Con stress normale (< {SOGLIA_STRESS_GM_ATTENZIONE}) lo scarto medio e {media_scarto_norm:+.2f} kg."
        )
    if media_var_passi_alti is not None:
        sintesi_parti.append(f"Nei giorni con >= 8.000 passi la variazione peso media a 24h e {media_var_passi_alti:+.2f} kg.")
    if media_var_passi_bassi is not None:
        sintesi_parti.append(f"Nei giorni con < 5.000 passi la variazione peso media a 24h e {media_var_passi_bassi:+.2f} kg.")

    return {
        "campioni_verificati": len(verificati),
        "campioni_stress_alto": len(scarti_stress_alto),
        "scarto_medio_stress_alto_kg": media_scarto_alto,
        "campioni_stress_normale": len(scarti_stress_normale),
        "scarto_medio_stress_normale_kg": media_scarto_norm,
        "variazione_media_24h_passi_alti_kg": media_var_passi_alti,
        "variazione_media_24h_passi_bassi_kg": media_var_passi_bassi,
        "fattore_correzione_stress_alto_kg": correzione_suggerita,
        "sintesi_apprendimento": " ".join(sintesi_parti),
        "storico_recente_stress_peso": verificati[-7:]
    }


def calcola_previsione_peso_24h(
    peso_base_kg,
    passi_totali=0,
    calorie_attive_kcal=0,
    bmr_kcal=0,
    calorie_assunte_stimate_kcal=None,
    vino_totale_bicchieri=0,
    stress_effettivo=None,
    body_battery=None,
    ha_corso_oggi=False,
    modello_apprendimento=None
):
    peso_att = to_float_sicuro(peso_base_kg, None)
    if peso_att is None:
        return None

    passi = max(0, to_int_sicuro(passi_totali, 0))
    cal_att = max(0, to_int_sicuro(calorie_attive_kcal, 0))
    bmr = to_int_sicuro(bmr_kcal, 0)
    if bmr <= 0:
        bmr = int(round((10 * peso_att) + (6.25 * ALTEZZA_CM) - (5 * ETA_ATLETA) + 5))

    vino_bicch = max(0, to_int_sicuro(vino_totale_bicchieri, 0))
    kcal_vino = vino_bicch * KCAL_PER_BICCHIERE_VINO
    if calorie_assunte_stimate_kcal is not None and to_int_sicuro(calorie_assunte_stimate_kcal, 0) > 0:
        assunte_kcal = to_int_sicuro(calorie_assunte_stimate_kcal, TETTO_MASSIMO_KCAL)
    else:
        assunte_kcal = min(TETTO_MASSIMO_KCAL, 1550) + kcal_vino

    dispendio_attivo_stimato = cal_att if cal_att > 0 else int(round(passi * 0.035)) + (250 if ha_corso_oggi else 0)
    dispendio_totale_stimato = bmr + dispendio_attivo_stimato

    # 1) Componente energetica graduale (~1 kg = 7700 kcal)
    saldo_kcal = assunte_kcal - dispendio_totale_stimato
    delta_energetico_kg = saldo_kcal / 7700.0

    # 2) Componente liquidi, ritenzione, passi e stress
    delta_liquidi_kg = 0.0
    if passi < 4000 and not ha_corso_oggi:
        delta_liquidi_kg += 0.08
    elif passi >= 8500 or ha_corso_oggi:
        delta_liquidi_kg -= 0.08

    if vino_bicch >= 2:
        delta_liquidi_kg += 0.16
    elif vino_bicch == 1:
        delta_liquidi_kg += 0.07

    stress_val = to_int_sicuro(stress_effettivo, None)
    bb_val = to_int_sicuro(body_battery, None)
    if (stress_val is not None and stress_val >= SOGLIA_STRESS_GM_CRITICA) or (bb_val is not None and bb_val <= SOGLIA_BB_CRITICA):
        delta_liquidi_kg += 0.14
    elif (stress_val is not None and stress_val >= SOGLIA_STRESS_GM_ATTENZIONE) or (bb_val is not None and bb_val <= SOGLIA_BB_ATTENZIONE):
        delta_liquidi_kg += 0.06

    # 3) Correzione appresa dallo storico reale
    correzione_appresa = 0.0
    if isinstance(modello_apprendimento, dict):
        correzione_appresa = to_float_sicuro(modello_apprendimento.get("fattore_correzione_stress_alto_kg"), 0.0) or 0.0
        correzione_appresa = max(-0.25, min(0.25, correzione_appresa))

    delta_totale = delta_energetico_kg + delta_liquidi_kg + correzione_appresa
    # Limite fisiologico realistico su 24 ore: mai salti oltre -0.35 kg o +0.50 kg in un giorno
    delta_totale = max(-0.35, min(0.50, delta_totale))

    peso_previsto = round(peso_att + delta_totale, 2)
    variazione_round = round(delta_totale, 2)

    if variazione_round < -0.02:
        tendenza = f"Dimagrimento / calo stimato di {abs(variazione_round):.2f} kg ({variazione_round:+.2f} kg)"
    elif variazione_round > 0.02:
        tendenza = f"Aumento / ritenzione stimata di +{variazione_round:.2f} kg ({variazione_round:+.2f} kg)"
    else:
        tendenza = f"Peso sostanzialmente stabile ({variazione_round:+.2f} kg)"

    return {
        "peso_partenza_kg": round(peso_att, 2),
        "peso_previsto_domani_kg": peso_previsto,
        "variazione_stimata_24h_kg": variazione_round,
        "tendenza_24h": tendenza,
        "passi_considerati": passi,
        "dispendio_totale_stimato_kcal": dispendio_totale_stimato,
        "assunzione_stimata_kcal": assunte_kcal,
        "saldo_calorico_stimato_kcal": saldo_kcal,
        "correzione_appresa_kg": round(correzione_appresa, 2)
    }


def costruisci_previsione_24h_corrente(data_riferimento_str=None):
    oggi_str = data_riferimento_str or get_now_italia().date().isoformat()
    misure = carica_misure()
    m_oggi = next((m for m in misure if isinstance(m, dict) and m.get("data") == oggi_str), None)
    peso_base = to_float_sicuro((m_oggi or {}).get("peso_kg"), None)
    if peso_base is None and misure:
        peso_base = to_float_sicuro((misure[0] or {}).get("peso_kg"), None)

    s_oggi = st.session_state.get("salute_oggi") if isinstance(st.session_state.get("salute_oggi"), dict) else {}
    hw_oggi = get_huawei_per_data(oggi_str) or {}
    q_stress = calcola_quadro_stress_cronologico(s_oggi, hw_oggi)
    stress_eff = q_stress.get("valore_effettivo_con_carico")
    if not isinstance(stress_eff, int):
        stress_eff = q_stress.get("valore_giornaliero")

    hw_att = huawei_ha_dati_attivi(hw_oggi)
    cal_gm = to_int_sicuro(s_oggi.get("calorie_attive"), 0)
    cal_hw = to_int_sicuro(hw_oggi.get("calorie_huawei"), 0) if hw_att else 0
    cal_att_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_gm, cal_hw, hw_att)

    vp = max(0, to_int_sicuro(hw_oggi.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(hw_oggi.get("vino_cena"), 0))

    return calcola_previsione_peso_24h(
        peso_base_kg=peso_base,
        passi_totali=s_oggi.get("passi_totali"),
        calorie_attive_kcal=cal_att_eff,
        bmr_kcal=s_oggi.get("calorie_a_riposo_bmr"),
        vino_totale_bicchieri=vp + vc,
        stress_effettivo=stress_eff,
        body_battery=get_body_battery_attiva(s_oggi),
        ha_corso_oggi=bool(st.session_state.get("corsa_oggi_trovata", False)),
        modello_apprendimento=calcola_modello_apprendimento_stress_peso()
    )


def carica_previsioni_peso():
    if isinstance(st.session_state.get("previsioni_peso_mem"), dict):
        return st.session_state["previsioni_peso_mem"]
    dati_gist = carica_stato_remoto_gist()
    if isinstance(dati_gist, dict) and isinstance(dati_gist.get("previsioni_peso"), dict):
        st.session_state["previsioni_peso_mem"] = dati_gist["previsioni_peso"]
        return dati_gist["previsioni_peso"]
    st.session_state["previsioni_peso_mem"] = {}
    return {}


def salva_previsione_peso_per_domani(testo_analisi=None):
    oggi_it = get_now_italia().date()
    domani_str = (oggi_it + timedelta(days=1)).isoformat()
    oggi_str = oggi_it.isoformat()

    stima = costruisci_previsione_24h_corrente(oggi_str)
    peso_prev = stima["peso_previsto_domani_kg"] if isinstance(stima, dict) else None
    registra_contesto_serale_stress_peso(oggi_str, peso_previsto_domani=peso_prev)

    if peso_prev is None:
        st.session_state.pop("previsione_chiusura_corrente", None)
        return None

    prev_map = dict(carica_previsioni_peso())
    prev_map[domani_str] = {
        "data_previsione": oggi_str,
        "data_bersaglio": domani_str,
        "peso_previsto_kg": peso_prev,
        "variazione_stimata_24h_kg": stima.get("variazione_stimata_24h_kg"),
        "tendenza_24h": stima.get("tendenza_24h"),
        "registrato_alle": format_timestamp_italia()
    }
    st.session_state["previsioni_peso_mem"] = prev_map
    st.session_state["previsione_chiusura_corrente"] = prev_map[domani_str]
    salva_stato_remoto_gist({"previsioni_peso": prev_map})
    return prev_map[domani_str]


def costruisci_confronto_peso_ieri_e_previsione(misure_lista, data_riferimento_str=None):
    ref_date = datetime.fromisoformat(data_riferimento_str).date() if data_riferimento_str else get_now_italia().date()
    oggi_str = ref_date.isoformat()
    ieri_str = (ref_date - timedelta(days=1)).isoformat()

    m_oggi = next((m for m in misure_lista if isinstance(m, dict) and m.get("data") == oggi_str), None)
    m_ieri = next((m for m in misure_lista if isinstance(m, dict) and m.get("data") == ieri_str), None)
    if not m_ieri:
        m_ieri = next((m for m in misure_lista if isinstance(m, dict) and str(m.get("data") or "") < oggi_str), None)

    m_rif = m_oggi if m_oggi else (misure_lista[0] if misure_lista and isinstance(misure_lista[0], dict) else None)
    peso_oggi = to_float_sicuro((m_oggi or {}).get("peso_kg"), None)
    peso_attuale = to_float_sicuro((m_rif or {}).get("peso_kg"), None)
    peso_ieri = to_float_sicuro((m_ieri or {}).get("peso_kg"), None)
    data_ieri_reale = (m_ieri or {}).get("data") or ieri_str

    diff_vs_ieri = round(peso_oggi - peso_ieri, 2) if (peso_oggi is not None and peso_ieri is not None) else None
    distanza_75 = round(peso_attuale - PESO_BERSAGLIO_KG, 2) if peso_attuale is not None else None

    storico_addome = [
        (m.get("data"), to_float_sicuro(m.get("addome_cm"), None))
        for m in misure_lista
        if isinstance(m, dict) and to_float_sicuro(m.get("addome_cm"), None) is not None
    ]
    addome_attuale = storico_addome[0][1] if len(storico_addome) >= 1 else None
    addome_prec = next((val for _, val in storico_addome[1:] if val != addome_attuale), None) if len(storico_addome) >= 2 else None
    var_addome = round(addome_attuale - addome_prec, 2) if (addome_attuale is not None and addome_prec is not None) else None

    storico_vita = [
        (m.get("data"), to_float_sicuro(m.get("vita_cm"), None))
        for m in misure_lista
        if isinstance(m, dict) and to_float_sicuro(m.get("vita_cm"), None) is not None
    ]
    vita_attuale = storico_vita[0][1] if len(storico_vita) >= 1 else None
    vita_prec = next((val for _, val in storico_vita[1:] if val != vita_attuale), None) if len(storico_vita) >= 2 else None
    var_vita = round(vita_attuale - vita_prec, 2) if (vita_attuale is not None and vita_prec is not None) else None

    prev_map = carica_previsioni_peso()
    prev_oggi = prev_map.get(oggi_str) if isinstance(prev_map, dict) else None
    peso_previsto = to_float_sicuro((prev_oggi or {}).get("peso_previsto_kg"), None)

    scarto_previsione = None
    esito_previsione = "Nessuna previsione registrata ieri sera per oggi"
    if peso_oggi is not None and peso_previsto is not None:
        scarto_previsione = round(peso_oggi - peso_previsto, 2)
        if abs(scarto_previsione) <= 0.15:
            esito_previsione = f"Previsione indovinata (previsto {peso_previsto:.2f} kg, reale {peso_oggi:.2f} kg, scarto {scarto_previsione:+.2f} kg)"
        else:
            esito_previsione = f"Previsione non centrata (previsto {peso_previsto:.2f} kg, reale {peso_oggi:.2f} kg, scarto {scarto_previsione:+.2f} kg)"
    elif peso_previsto is not None:
        esito_previsione = f"Peso previsto per oggi: {peso_previsto:.2f} kg (peso reale di oggi non ancora salvato)"

    return {
        "data_oggi": oggi_str,
        "peso_oggi_kg": peso_oggi,
        "peso_attuale_riferimento_kg": peso_attuale,
        "peso_bersaglio_kg": PESO_BERSAGLIO_KG,
        "distanza_da_obiettivo_75_kg": distanza_75,
        "addome_attuale_cm": addome_attuale,
        "variazione_addome_cm": var_addome,
        "vita_attuale_cm": vita_attuale,
        "variazione_vita_cm": var_vita,
        "data_confronto_ieri": data_ieri_reale,
        "peso_ieri_kg": peso_ieri,
        "variazione_peso_vs_ieri_kg": diff_vs_ieri,
        "peso_previsto_ieri_sera_kg": peso_previsto,
        "scarto_reale_meno_previsto_kg": scarto_previsione,
        "esito_previsione_ieri_sera": esito_previsione
    }


def carica_deficit():
    if "deficit_mem" in st.session_state and st.session_state["deficit_mem"] is not None:
        return max(0, to_int_sicuro(st.session_state["deficit_mem"], DEFICIT_DEFAULT_KCAL))
    if os.path.exists(DEFICIT_FILE):
        try:
            with open(DEFICIT_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
                if isinstance(raw, dict) and raw.get("deficit_kcal") is not None:
                    val = max(0, to_int_sicuro(raw.get("deficit_kcal"), DEFICIT_DEFAULT_KCAL))
                    st.session_state["deficit_mem"] = val
                    return val
        except Exception:
            pass
    st.session_state["deficit_mem"] = DEFICIT_DEFAULT_KCAL
    return DEFICIT_DEFAULT_KCAL


def salva_deficit(deficit_kcal):
    val = max(0, to_int_sicuro(deficit_kcal, DEFICIT_DEFAULT_KCAL))
    st.session_state["deficit_mem"] = val
    try:
        with open(DEFICIT_FILE, "w", encoding="utf-8") as f:
            json.dump({"deficit_kcal": val}, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    salva_stato_remoto_gist({"deficit_kcal": val})
    return val


def carica_dati_huawei():
    oggi_it = get_now_italia().date().isoformat()
    if "huawei_dati_mem" in st.session_state and isinstance(st.session_state["huawei_dati_mem"], dict):
        return normalizza_dati_huawei(st.session_state["huawei_dati_mem"], oggi_it)
    if os.path.exists(HUAWEI_FILE):
        try:
            with open(HUAWEI_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
                dati = normalizza_dati_huawei(raw, oggi_it)
                st.session_state["huawei_dati_mem"] = dati
                return dati
        except Exception:
            pass
    return normalizza_dati_huawei({}, oggi_it)


def _scrivi_dati_huawei(dati):
    st.session_state["huawei_dati_mem"] = dati
    try:
        with open(HUAWEI_FILE, "w", encoding="utf-8") as f:
            json.dump(dati, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    storico_hw = archivia_huawei_nel_giorno(dati)
    patch = {"huawei": dati}
    if isinstance(storico_hw, dict):
        patch["storico_huawei"] = storico_hw
    salva_stato_remoto_gist(patch)
    st.session_state.pop("cache_ieri_key", None)
    return dati


def salva_solo_dati_huawei(calorie=None, stress=None):
    now_it = get_now_italia()
    oggi_it = now_it.date().isoformat()
    ts_str = format_timestamp_italia(now_it)
    corr = carica_dati_huawei()

    cal_int = to_int_sicuro(calorie, None) if calorie is not None else corr.get("calorie_huawei")
    if cal_int is not None and cal_int <= 0:
        cal_int = None

    stress_int = to_int_sicuro(stress, None) if stress is not None else corr.get("stress_huawei")
    if stress_int is not None and stress_int <= 0:
        stress_int = None

    dati = {
        "data": oggi_it,
        "calorie_huawei": cal_int,
        "stress_huawei": stress_int,
        "aggiornato_alle_huawei": ts_str if (cal_int is not None or stress_int is not None) else corr.get("aggiornato_alle_huawei"),
        "vino_pranzo": max(0, to_int_sicuro(corr.get("vino_pranzo"), 0)),
        "vino_cena": max(0, to_int_sicuro(corr.get("vino_cena"), 0)),
        "cena_effettuata": bool(corr.get("cena_effettuata", False)),
        "ora_cena": corr.get("ora_cena") if corr.get("cena_effettuata") else None,
        "aggiornato_alle": ts_str
    }
    _scrivi_dati_huawei(dati)
    if stress_int is not None and stress_int > 0:
        registra_rilevazione_stress_in_log("Huawei", stress_int, minuti=0, timestamp_str=ts_str)
    return dati


def salva_solo_vino(vino_pranzo=0, vino_cena=0):
    now_it = get_now_italia()
    oggi_it = now_it.date().isoformat()
    ts_str = format_timestamp_italia(now_it)
    corr = carica_dati_huawei()
    dati = {
        "data": oggi_it,
        "calorie_huawei": corr.get("calorie_huawei"),
        "stress_huawei": corr.get("stress_huawei"),
        "aggiornato_alle_huawei": corr.get("aggiornato_alle_huawei"),
        "vino_pranzo": max(0, to_int_sicuro(vino_pranzo, 0)),
        "vino_cena": max(0, to_int_sicuro(vino_cena, 0)),
        "cena_effettuata": bool(corr.get("cena_effettuata", False)),
        "ora_cena": corr.get("ora_cena") if corr.get("cena_effettuata") else None,
        "aggiornato_alle": ts_str
    }
    return _scrivi_dati_huawei(dati)


def registra_cena_adesso():
    now_it = get_now_italia()
    oggi_it = now_it.date().isoformat()
    ora_str = now_it.strftime("%H:%M")
    corr = carica_dati_huawei()
    dati = {
        "data": oggi_it,
        "calorie_huawei": corr.get("calorie_huawei"),
        "stress_huawei": corr.get("stress_huawei"),
        "aggiornato_alle_huawei": corr.get("aggiornato_alle_huawei"),
        "vino_pranzo": max(0, to_int_sicuro(corr.get("vino_pranzo"), 0)),
        "vino_cena": max(0, to_int_sicuro(corr.get("vino_cena"), 0)),
        "cena_effettuata": True,
        "ora_cena": ora_str,
        "aggiornato_alle": format_timestamp_italia(now_it)
    }
    return _scrivi_dati_huawei(dati)


def annulla_cena_registrata():
    now_it = get_now_italia()
    oggi_it = now_it.date().isoformat()
    corr = carica_dati_huawei()
    dati = {
        "data": oggi_it,
        "calorie_huawei":
