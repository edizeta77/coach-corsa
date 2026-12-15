import os
import json
import math
import hmac
import re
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
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

html, body, .stApp, .main, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background: linear-gradient(180deg, #eef4f2 0%, #f5f7fa 45%, #eef2f7 100%) !important;
    color: #0f172a !important;
    opacity: 1 !important;
}
.block-container {
    padding-top: 1.05rem !important;
    padding-bottom: 4rem !important;
    max-width: 840px !important;
}
@media (max-width: 768px) {
    .block-container {
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
        padding-top: 0.75rem !important;
    }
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

[data-testid="stMetricValue"] {
    font-size: 16.5px !important;
    font-weight: 800 !important;
    line-height: 1.25 !important;
    color: #0f172a !important;
}
[data-testid="stMetricLabel"] {
    font-size: 11.5px !important;
    font-weight: 700 !important;
    line-height: 1.2 !important;
    color: #475569 !important;
}

.hero-banner {
    background: linear-gradient(135deg, #0b132b 0%, #064e3b 52%, #0f766e 100%);
    color: #ffffff !important;
    border-radius: 24px;
    padding: 20px 24px;
    margin-bottom: 14px;
    border: 1px solid rgba(255,255,255,0.18);
    box-shadow: 0 14px 30px rgba(15, 23, 42, 0.16);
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
    color: #d1fae5 !important;
    margin-top: 6px;
}

.sec-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px;
    background: linear-gradient(90deg, #ffffff 0%, #f8fafc 100%) !important;
    border: 1px solid #e2e8f0;
    border-left: 5px solid #059669;
    border-radius: 16px;
    padding: 12px 16px;
    margin-top: 16px;
    margin-bottom: 10px;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
}
.sec-head-input {
    border-left-color: #1e293b;
}
.sec-head-dim {
    border-left-color: #0d9488;
}
.sec-title {
    font-size: 15px;
    font-weight: 800;
    color: #0f172a !important;
}
.sec-meta {
    font-size: 11.5px;
    font-weight: 700;
    color: #065f46 !important;
    background-color: #ecfdf5;
    border: 1px solid #a7f3d0;
    padding: 4px 12px;
    border-radius: 999px;
}
.sec-meta-neutral {
    font-size: 11.5px;
    font-weight: 700;
    color: #1e293b !important;
    background-color: #f1f5f9;
    border: 1px solid #cbd5e1;
    padding: 4px 12px;
    border-radius: 999px;
}

.slim-card {
    background: #ffffff !important;
    border: 1px solid #e2e8f0;
    border-radius: 20px;
    padding: 15px 17px;
    margin-top: 10px;
    margin-bottom: 12px;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05);
}
.slim-grid-4 {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin-top: 10px;
}
@media (max-width: 720px) {
    .slim-grid-4 {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
.slim-box {
    background-color: #f8fafc !important;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 10px 12px;
}
.slim-lbl {
    font-size: 11px;
    font-weight: 700;
    color: #64748b !important;
    text-transform: uppercase;
    letter-spacing: 0.3px;
}
.slim-val {
    font-size: 15px;
    font-weight: 800;
    color: #0f172a !important;
    margin-top: 3px;
}
.slim-sub {
    font-size: 11px;
    font-weight: 600;
    color: #475569 !important;
    margin-top: 2px;
}
.dim-tips {
    margin-top: 10px;
    background-color: #f0fdfa !important;
    border: 1px solid #99f6e4;
    border-radius: 14px;
    padding: 10px 13px;
    font-size: 12px;
    line-height: 1.45;
    color: #134e4a !important;
}

[data-testid="stForm"] {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 18px !important;
    padding: 15px 16px !important;
    margin-bottom: 12px !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04) !important;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 18px !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04) !important;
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

div[data-testid="stVerticalBlockBorderWrapper"]:has(.vino-panel-marker) {
    background-color: #fffaf7 !important;
    border: 1.5px solid #fed7aa !important;
    margin-bottom: 12px !important;
}
div[data-testid="stVerticalBlockBorderWrapper"]:has(.vino-panel-marker) [data-testid="stForm"] {
    background-color: #ffffff !important;
    border: 1px solid #ffedd5 !important;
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
.panel-title-vino {
    font-size: 14.5px;
    font-weight: 800;
    color: #9a3412 !important;
}
.panel-pill-vino {
    font-size: 11.5px;
    font-weight: 700;
    color: #9a3412 !important;
    background-color: #ffedd5;
    padding: 3px 10px;
    border-radius: 999px;
}

.alert-recupero-rosso {
    background-color: #fef2f2 !important;
    border: 1.5px solid #fca5a5 !important;
    border-left: 6px solid #dc2626 !important;
    border-radius: 16px;
    padding: 13px 15px;
    margin-top: 8px;
    margin-bottom: 12px;
    color: #0f172a !important;
}
.alert-recupero-giallo {
    background-color: #fffbeb !important;
    border: 1.5px solid #fcd34d !important;
    border-left: 6px solid #d97706 !important;
    border-radius: 16px;
    padding: 13px 15px;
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
    padding: 13px 15px;
    margin-top: 16px;
    margin-bottom: 10px;
    font-size: 13px;
    font-weight: 700;
    color: #0f172a !important;
}

div.stButton > button,
div[data-testid="stFormSubmitButton"] > button {
    width: 100%;
    min-height: 46px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 13.5px;
    padding: 0.62rem 1.05rem;
    background: linear-gradient(135deg, #065f46 0%, #047857 100%) !important;
    color: #ffffff !important;
    border: 1px solid #044e3a !important;
    box-shadow: 0 4px 12px rgba(6, 95, 70, 0.2);
    transition: all 0.15s ease;
    opacity: 1 !important;
}
div.stButton > button:hover,
div[data-testid="stFormSubmitButton"] > button:hover {
    background: linear-gradient(135deg, #044e3a 0%, #065f46 100%) !important;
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
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%) !important;
    color: #ffffff !important;
    border: 1px solid #0f172a !important;
}
div[data-testid="stButton"] button[kind="secondary"]:hover,
div.stButton > button[kind="secondary"]:hover {
    background: #0f172a !important;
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
    padding: 11px 14px;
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
    padding: 13px 15px;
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
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05);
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
    font-size: 16px;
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
    padding: 12px 14px;
    flex: 1 1 auto;
    height: 100%;
    min-height: 108px;
    box-sizing: border-box;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
@media (max-width: 640px) {
    div[data-testid="stHorizontalBlock"]:has(.kpi-equal-row) {
        flex-direction: column !important;
        gap: 8px !important;
    }
    .kpi-card-equal {
        min-height: 84px !important;
    }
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
        '<div class="hero-sub">Accesso riservato • Smartphone &amp; Tablet</div></div>',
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
- Fonte dati attivita e salute: Garmin Connect (scarico dati dimagrimento, BMR, calorie attive/totali, passi, minuti intensita, sonno, HRV, stress, Body Battery) + inserimenti manuali Huawei SOLO quando inseriti oggi (se ci sono entrambi, si usa la media tra i due valori) + storico giornaliero Huawei sul Gist per il giorno prima + registro separato vino e chiusura giornata.
- Regola previsione peso 24h ('previsione_peso_24h'):
  - Usa 'previsione_peso_24h' ('peso_partenza_kg', 'peso_previsto_domani_kg', 'variazione_stimata_24h_kg', 'tendenza_24h') come riferimento realistico per il mattino dopo: in 24 ore le variazioni fisiologiche sono contenute (tipicamente tra -0.35 kg e +0.50 kg), mai salti da oltre 1 kg in un solo giorno. Spiega chiaramente se si stima un dimagrimento (di quanto) o un aumento/ritenzione (di quanto) in base a passi, calorie, vino/cibo e stress.
- Regola apprendimento automatico stress-peso ('apprendimento_stress_peso'):
  - L'app registra ogni sera lo stress effettivo, i passi, il bilancio calorico e il peso previsto per il mattino dopo, confrontandoli poi con il peso reale registrato al mattino.
  - Usa 'apprendimento_stress_peso' ('fattore_correzione_stress_alto_kg', 'scarto_medio_stress_alto_kg', 'scarto_medio_stress_normale_kg', 'storico_recente_stress_peso') per calibrare la previsione del peso di domattina e per spiegare al mattino se uno scarto sulla bilancia dipende da ritenzione idrica da cortisolo/stress alto o dal deficit/passi del giorno precedente.
- Regola allerta recupero Garmin ('allerta_recupero_garmin'):
  - Se 'attiva' e True, tieni conto che la Body Battery Garmin e bassa o lo stress Garmin ha superato la soglia di recupero: segnala chiaramente il rischio di cortisolo alto e ritenzione idrica sulla pancia e invita ad alleggerire l'intensita.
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
        with urllib.request.urlopen(req, timeout=4.5) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            files = payload.get("files") or {}
            file_obj = files.get(GIST_FILENAME)
            if not file_obj and files:
                file_obj = next(iter(files.values()))
            contenuto = (file_obj or {}).get("content") or "{}"
            dati_gist = json.loads(contenuto)
            if not isinstance(dati_gist, dict):
                dati_gist = {}
            st.session_state["_gist_caricato_in_sessione"] = True
            st.session_state["_gist_cache_dati"] = dati_gist
            return dati_gist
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
        with urllib.request.urlopen(req, timeout=5) as resp:
            resp.read()
        return True
    except Exception:
        return False


def normalizza_orario_hhmm(ora_val):
    if isinstance(ora_val, dt_time):
        return ora_val.strftime("%H:%M")
    if ora_val is None:
        return None
    s = str(ora_val).strip().replace(".", ":")
    if not s or "-" in s or s.lower() in ("none", "n/d", "no"):
        return None
    m = re.match(r"^(\d{1,2}):(\d{1,2})$", s)
    if not m:
        return None
    hh = int(m.group(1))
    mm = int(m.group(2))
    if hh < 0 or hh > 23 or mm < 0 or mm > 59:
        return None
    return f"{hh:02d}:{mm:02d}"


def normalizza_dati_huawei(dati_hw, oggi_it):
    if not isinstance(dati_hw, dict) or dati_hw.get("data") != oggi_it:
        return {
            "data": oggi_it,
            "calorie_huawei": None,
            "stress_huawei": None,
            "aggiornato_alle_huawei": None,
            "vino_pranzo": 0,
            "vino_cena": 0,
            "aggiornato_alle": None
        }
    cal_raw = to_int_sicuro(dati_hw.get("calorie_huawei"), None)
    stress_raw = to_int_sicuro(dati_hw.get("stress_huawei"), None)
    cal = cal_raw if (cal_raw is not None and cal_raw > 0) else None
    stress = stress_raw if (stress_raw is not None and stress_raw > 0) else None
    vp = max(0, to_int_sicuro(dati_hw.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(dati_hw.get("vino_cena"), 0))
    ts = str(dati_hw.get("aggiornato_alle") or "").strip() or None
    ts_hw = str(dati_hw.get("aggiornato_alle_huawei") or (ts if (cal or stress) else "") or "").strip() or None
    return {
        "data": oggi_it,
        "calorie_huawei": cal,
        "stress_huawei": stress,
        "aggiornato_alle_huawei": ts_hw,
        "vino_pranzo": vp,
        "vino_cena": vc,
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


def carica_misure_rapido():
    if "storico_misure_mem" in st.session_state and isinstance(st.session_state["storico_misure_mem"], list):
        return st.session_state["storico_misure_mem"]
    if os.path.exists(MISURE_FILE):
        try:
            with open(MISURE_FILE, "r", encoding="utf-8") as f:
                dati_m = json.load(f)
                if isinstance(dati_m, list):
                    st.session_state["storico_misure_mem"] = dati_m
                    return dati_m
        except Exception:
            pass
    return []


def carica_deficit_rapido():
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
    return DEFICIT_DEFAULT_KCAL


def carica_huawei_rapido():
    oggi_it = get_now_italia().date().isoformat()
    if "huawei_dati_mem" in st.session_state and isinstance(st.session_state["huawei_dati_mem"], dict):
        return normalizza_dati_huawei(st.session_state["huawei_dati_mem"], oggi_it)
    if os.path.exists(HUAWEI_FILE):
        try:
            with open(HUAWEI_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
                dati_hw = normalizza_dati_huawei(raw, oggi_it)
                st.session_state["huawei_dati_mem"] = dati_hw
                return dati_hw
        except Exception:
            pass
    return normalizza_dati_huawei({}, oggi_it)


def sincronizza_tutto_da_gist_all_avvio():
    if st.session_state.get("_init_gist_fatto"):
        return
    st.session_state["_init_gist_fatto"] = True

    ha_locale_misure = bool(carica_misure_rapido())
    ha_locale_def = os.path.exists(DEFICIT_FILE)
    ha_locale_hw = os.path.exists(HUAWEI_FILE)
    if ha_locale_misure and ha_locale_def and ha_locale_hw:
        return

    dati_gist = carica_stato_remoto_gist()
    if not isinstance(dati_gist, dict) or not dati_gist:
        return

    if isinstance(dati_gist.get("misure"), list) and dati_gist["misure"]:
        st.session_state["storico_misure_mem"] = dati_gist["misure"]
        try:
            with open(MISURE_FILE, "w", encoding="utf-8") as f:
                json.dump(dati_gist["misure"], f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    if isinstance(dati_gist.get("previsioni_peso"), dict):
        st.session_state["previsioni_peso_mem"] = dati_gist["previsioni_peso"]

    if isinstance(dati_gist.get("storico_huawei"), dict):
        st.session_state["storico_huawei_mem"] = dati_gist["storico_huawei"]

    if isinstance(dati_gist.get("storico_stress_peso"), dict):
        st.session_state["storico_stress_peso_mem"] = dati_gist["storico_stress_peso"]

    if dati_gist.get("deficit_kcal") is not None:
        val_def = max(0, to_int_sicuro(dati_gist.get("deficit_kcal"), DEFICIT_DEFAULT_KCAL))
        st.session_state["deficit_mem"] = val_def
        try:
            with open(DEFICIT_FILE, "w", encoding="utf-8") as f:
                json.dump({"deficit_kcal": val_def}, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    oggi_it = get_now_italia().date().isoformat()
    if isinstance(dati_gist.get("huawei"), dict) and dati_gist["huawei"].get("data") == oggi_it:
        norm_hw = normalizza_dati_huawei(dati_gist["huawei"], oggi_it)
        st.session_state["huawei_dati_mem"] = norm_hw
        try:
            with open(HUAWEI_FILE, "w", encoding="utf-8") as f:
                json.dump(norm_hw, f, indent=2, ensure_ascii=False)
        except Exception:
            pass
    elif isinstance(dati_gist.get("storico_huawei"), dict) and isinstance(dati_gist["storico_huawei"].get(oggi_it), dict):
        norm_hw = normalizza_dati_huawei(dati_gist["storico_huawei"][oggi_it], oggi_it)
        st.session_state["huawei_dati_mem"] = norm_hw

    if isinstance(dati_gist.get("log_stress_giorno"), list):
        st.session_state["log_stress_giorno"] = normalizza_log_stress_giorno(dati_gist["log_stress_giorno"], oggi_it)


sincronizza_tutto_da_gist_all_avvio()


def get_orario_letto_effettivo():
    if st.session_state.get("giornata_conclusa") and st.session_state.get("ora_chiusura_giornata"):
        return str(st.session_state["ora_chiusura_giornata"])[:5], True
    return None, False


def valuta_impatto_vino_e_chiusura(vino_pranzo, vino_cena):
    now_it = get_now_italia()
    prima_delle_12 = now_it.hour < 12
    vp = max(0, to_int_sicuro(vino_pranzo, 0))
    vc = max(0, to_int_sicuro(vino_cena, 0))
    tot_bicchieri = vp + vc
    kcal_vino_pranzo = vp * KCAL_PER_BICCHIERE_VINO
    kcal_vino_cena = vc * KCAL_PER_BICCHIERE_VINO
    kcal_vino_tot = tot_bicchieri * KCAL_PER_BICCHIERE_VINO

    ora_letto_eff, chiusa_reale = get_orario_letto_effettivo()

    penalita_stress = 0
    if vp >= 2:
        penalita_stress += (vp - 1) * 3

    if vc == 1:
        penalita_stress += 3
    elif vc >= 2:
        penalita_stress += 3 + (vc - 1) * 7

    if chiusa_reale and vc >= 1:
        penalita_stress += 3

    if chiusa_reale:
        giudizio_chiusura = f"Giornata chiusa alle {ora_letto_eff}"
    else:
        giudizio_chiusura = "Giornata in corso"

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
        "ora_letto_da_chiusura": ora_letto_eff if chiusa_reale else None,
        "giornata_chiusa_a_letto": chiusa_reale,
        "giudizio_chiusura_serale": giudizio_chiusura,
        "penalita_stress_alcol_e_chiusura": penalita_stress
    }


def get_fascia_oraria_info(ora_dt, giornata_conclusa=False):
    ora_str = ora_dt.strftime("%H:%M")
    minuti_totali = ora_dt.hour * 60 + ora_dt.minute
    if giornata_conclusa:
        return (
            ora_str,
            "GIORNATA CHIUSA -> NON CONSIGLIARE PASTI ABBONDANTI PER STASERA"
        )
    if minuti_totali < 14 * 60 + 30:
        return (
            ora_str,
            "PRIMA DI PRANZO -> CONSIGLIA SOLO COSA MANGIARE A PRANZO OGGI (NON CONSIGLIARE CENA)"
        )
    return (
        ora_str,
        "DOPO PRANZO -> CONSIGLIA COSA MANGIARE A CENA STASERA (NON CONSIGLIARE PRANZO)"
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
            motivi.append(f"Body Battery critica a {bb}/100 (soglia <= {SOGLIA_BB_CRITICA})")
        elif bb <= SOGLIA_BB_ATTENZIONE:
            if livello != "ROSSO":
                livello = "GIALLO"
            motivi.append(f"Body Battery bassa a {bb}/100 (soglia <= {SOGLIA_BB_ATTENZIONE})")

    if ha_stress:
        if stress_gm >= SOGLIA_STRESS_GM_CRITICA:
            livello = "ROSSO"
            motivi.append(f"Stress Garmin alto a {stress_gm}/100 (soglia >= {SOGLIA_STRESS_GM_CRITICA})")
        elif stress_gm >= SOGLIA_STRESS_GM_ATTENZIONE:
            if livello != "ROSSO":
                livello = "GIALLO"
            motivi.append(f"Stress Garmin in aumento a {stress_gm}/100 (soglia >= {SOGLIA_STRESS_GM_ATTENZIONE})")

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
            "limita l'attivita a una camminata leggera, evita il vino ed effettua una cena leggera e anticipata."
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

    impatto_serale = valuta_impatto_vino_e_chiusura(
        (hw or {}).get("vino_pranzo", 0),
        (hw or {}).get("vino_cena", 0)
    )
    penalita_extra = impatto_serale["penalita_stress_alcol_e_chiusura"]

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

    if impatto_serale["giornata_chiusa_a_letto"]:
        info_chiusura_txt = f"Chiusa {impatto_serale['ora_letto_da_chiusura']}"
    else:
        info_chiusura_txt = "Aperta"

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
            "impatto_vino_chiusura": impatto_serale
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
        " -> ".join([f"{ev['fonte']} {ev['valore']} ({ev['data_ora'][11:16]})" for ev in log_oggi])
        if log_oggi else f"{ultimo_fonte} {ultimo_val}"
    )

    extra_txt = f" (+{penalita_extra} carico vino/chiusura)" if penalita_extra > 0 else ""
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
        "impatto_vino_chiusura": impatto_serale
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
        margine_cibo = max(
            0,
            min(
                tetto_netto_cibo,
                tetto_netto_cibo - contatore["deficit_impostato_kcal"] - contatore["calorie_caricate_totali_kcal"]
            )
        )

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
        return None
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
    return {
        "data": data_str,
        "calorie_huawei": cal,
        "stress_huawei": stress,
        "aggiornato_alle_huawei": voce.get("aggiornato_alle_huawei"),
        "vino_pranzo": vp,
        "vino_cena": vc,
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
            "stato": "In fase di raccolta dati (chiudi la giornata con Chiusura Giornata e salva il peso al mattino per addestrare la previsione).",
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
    if correzione_suggerita > 0.35:
        correzione_suggerita = 0.35
    elif correzione_suggerita < -0.35:
        correzione_suggerita = -0.35

    sintesi_parti = [f"Analizzati {len(verificati)} giorni verificati."]
    if media_scarto_alto is not None:
        sintesi_parti.append(
            f"Con stress alto (>= {SOGLIA_STRESS_GM_ATTENZIONE}) lo scarto medio rispetto alla previsione e {media_scarto_alto:+.2f} kg (correzione consigliata: {correzione_suggerita:+.2f} kg)."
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
        assunte_kcal = min(TETTO_MASSIMO_KCAL, 1500) + kcal_vino

    dispendio_attivo_stimato = cal_att if cal_att > 0 else int(round(passi * 0.035)) + (250 if ha_corso_oggi else 0)
    dispendio_totale_stimato = bmr + dispendio_attivo_stimato

    saldo_kcal = assunte_kcal - dispendio_totale_stimato
    delta_energetico_kg = saldo_kcal / 7700.0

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

    correzione_appresa = 0.0
    if isinstance(modello_apprendimento, dict):
        correzione_appresa = to_float_sicuro(modello_apprendimento.get("fattore_correzione_stress_alto_kg"), 0.0) or 0.0

    delta_totale = delta_energetico_kg + delta_liquidi_kg + correzione_appresa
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
        "dispendio_totale_stimato_kcal": dispendio_totale_stimato,
        "assunzione_stimata_kcal": assunte_kcal,
        "saldo_calorico_stimato_kcal": saldo_kcal,
        "correzione_appresa_kg": round(correzione_appresa, 2)
    }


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

    stima = calcola_previsione_peso_24h(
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
                dati_hw = normalizza_dati_huawei(raw, oggi_it)
                st.session_state["huawei_dati_mem"] = dati_hw
                return dati_hw
        except Exception:
            pass
    return normalizza_dati_huawei({}, oggi_it)


def _scrivi_dati_huawei(dati_hw):
    st.session_state["huawei_dati_mem"] = dati_hw
    try:
        with open(HUAWEI_FILE, "w", encoding="utf-8") as f:
            json.dump(dati_hw, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    storico_hw = archivia_huawei_nel_giorno(dati_hw)
    patch = {"huawei": dati_hw}
    if isinstance(storico_hw, dict):
        patch["storico_huawei"] = storico_hw
    salva_stato_remoto_gist(patch)
    st.session_state.pop("cache_ieri_key", None)
    return dati_hw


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

    dati_hw = {
        "data": oggi_it,
        "calorie_huawei": cal_int,
        "stress_huawei": stress_int,
        "aggiornato_alle_huawei": ts_str if (cal_int is not None or stress_int is not None) else corr.get("aggiornato_alle_huawei"),
        "vino_pranzo": max(0, to_int_sicuro(corr.get("vino_pranzo"), 0)),
        "vino_cena": max(0, to_int_sicuro(corr.get("vino_cena"), 0)),
        "aggiornato_alle": ts_str
    }
    _scrivi_dati_huawei(dati_hw)
    if stress_int is not None and stress_int > 0:
        registra_rilevazione_stress_in_log("Huawei", stress_int, minuti=0, timestamp_str=ts_str)
    return dati_hw


def salva_solo_vino(vino_pranzo=0, vino_cena=0):
    now_it = get_now_italia()
    oggi_it = now_it.date().isoformat()
    ts_str = format_timestamp_italia(now_it)
    corr = carica_dati_huawei()
    dati_hw = {
        "data": oggi_it,
        "calorie_huawei": corr.get("calorie_huawei"),
        "stress_huawei": corr.get("stress_huawei"),
        "aggiornato_alle_huawei": corr.get("aggiornato_alle_huawei"),
        "vino_pranzo": max(0, to_int_sicuro(vino_pranzo, 0)),
        "vino_cena": max(0, to_int_sicuro(vino_cena, 0)),
        "aggiornato_alle": ts_str
    }
    return _scrivi_dati_huawei(dati_hw)


def get_calorie_garmin_attuali(salute_dict=None):
    s = salute_dict if isinstance(salute_dict, dict) else st.session_state.get("salute_oggi")
    if isinstance(s, dict):
        return max(0, to_int_sicuro(s.get("calorie_attive"), 0))
    return 0


def _stima_previsione_24h_da_stato(salute_dict, hw_dict, misure_lista, ha_corso=False):
    m_rif = misure_lista[0] if misure_lista and isinstance(misure_lista[0], dict) else {}
    peso_rif = to_float_sicuro(m_rif.get("peso_kg"), None)
    q_s = calcola_quadro_stress_cronologico(salute_dict, hw_dict)
    stress_eff = q_s.get("valore_effettivo_con_carico")
    if not isinstance(stress_eff, int):
        stress_eff = q_s.get("valore_giornaliero")
    hw_att = huawei_ha_dati_attivi(hw_dict)
    cal_gm = to_int_sicuro((salute_dict or {}).get("calorie_attive"), 0)
    cal_hw = to_int_sicuro((hw_dict or {}).get("calorie_huawei"), 0) if hw_att else 0
    cal_att_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_gm, cal_hw, hw_att)
    vp = max(0, to_int_sicuro((hw_dict or {}).get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro((hw_dict or {}).get("vino_cena"), 0))
    return calcola_previsione_peso_24h(
        peso_base_kg=peso_rif,
        passi_totali=(salute_dict or {}).get("passi_totali"),
        calorie_attive_kcal=cal_att_eff,
        bmr_kcal=(salute_dict or {}).get("calorie_a_riposo_bmr"),
        vino_totale_bicchieri=vp + vc,
        stress_effettivo=stress_eff,
        body_battery=get_body_battery_attiva(salute_dict),
        ha_corso_oggi=ha_corso,
        modello_apprendimento=calcola_modello_apprendimento_stress_peso()
    )


def applica_dati_huawei_a_pacchetto(dati_dict, huawei_dati):
    if not isinstance(huawei_dati, dict):
        return dati_dict
    hw_attivo = huawei_ha_dati_attivi(huawei_dati)
    calorie_hw = to_int_sicuro(huawei_dati.get("calorie_huawei"), 0) if hw_attivo else 0
    stress_hw = to_int_sicuro(huawei_dati.get("stress_huawei"), None) if hw_attivo else None
    vp = max(0, to_int_sicuro(huawei_dati.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(huawei_dati.get("vino_cena"), 0))

    salute = dati_dict.get("dati_giornata_analizzata")
    if not isinstance(salute, dict):
        salute = {}

    cal_garmin = get_calorie_garmin_attuali(salute)
    cal_eff, mod_cal, _, _ = calcola_calorie_effettive_giorno(cal_garmin, calorie_hw, hw_attivo)

    now_it = get_now_italia()
    chiusa_curr = bool(st.session_state.get("giornata_conclusa", False))
    ora_str, fascia_str = get_fascia_oraria_info(now_it, giornata_conclusa=chiusa_curr)
    dati_dict["ora_attuale_italia"] = ora_str
    dati_dict["fascia_pasto_attuale"] = fascia_str

    dati_dict["huawei_inserito_oggi"] = hw_attivo
    dati_dict["fonte_salute_attiva"] = (
        "Media Garmin + Huawei" if (hw_attivo and cal_garmin > 0)
        else ("Huawei" if hw_attivo else "Garmin Connect")
    )
    dati_dict["dati_huawei_manuali"] = (
        huawei_dati if hw_attivo
        else {
            "data": huawei_dati.get("data"),
            "vino_pranzo": vp,
            "vino_cena": vc
        }
    )
    dati_dict["storico_huawei_ultimi_7_giorni"] = get_ultimi_7_giorni_huawei()
    dati_dict["apprendimento_stress_peso"] = calcola_modello_apprendimento_stress_peso()
    dati_dict["previsione_peso_24h"] = _stima_previsione_24h_da_stato(
        salute, huawei_dati, carica_misure(), ha_corso=bool(dati_dict.get("ha_corso_oggi", False))
    )
    dati_dict["allerta_recupero_garmin"] = valuta_allerta_recupero_garmin(salute)

    if hw_attivo and calorie_hw and int(calorie_hw) > 0:
        salute["calorie_huawei_manuali_kcal"] = int(calorie_hw)
    else:
        salute.pop("calorie_huawei_manuali_kcal", None)
    salute["calorie_caricate_effettive_kcal"] = cal_eff
    salute["modalita_calorie_caricate"] = mod_cal

    if hw_attivo and stress_hw is not None and stress_hw > 0:
        salute["stress_huawei_ultimo"] = int(stress_hw)
        salute["stress_huawei_aggiornato_alle"] = huawei_dati.get("aggiornato_alle_huawei")
    else:
        salute.pop("stress_huawei_ultimo", None)
        salute.pop("stress_huawei_aggiornato_alle", None)
    dati_dict["dati_giornata_analizzata"] = salute

    impatto_serale = valuta_impatto_vino_e_chiusura(vp, vc)
    dati_dict["vino_e_chiusura_serale"] = impatto_serale

    quadro = calcola_quadro_stress_cronologico(salute, huawei_dati)
    if quadro.get("ultimo_valore") is not None:
        dati_dict["stress_ultimo_aggiornato"] = quadro["ultimo_valore"]
        dati_dict["stress_ultimo_fonte"] = quadro["ultimo_fonte"]
        dati_dict["stress_ultimo_data_ora"] = quadro["ultimo_data_ora"]
    else:
        dati_dict.pop("stress_ultimo_aggiornato", None)
        dati_dict.pop("stress_ultimo_fonte", None)

    if quadro.get("stress_garmin_valore") is not None:
        dati_dict["stress_garmin_valore"] = quadro["stress_garmin_valore"]

    if hw_attivo and quadro.get("stress_huawei_ultimo") is not None:
        dati_dict["stress_huawei_ultimo"] = quadro["stress_huawei_ultimo"]
    else:
        dati_dict.pop("stress_huawei_ultimo", None)

    if quadro.get("stress_media_combinata") is not None:
        dati_dict["stress_media_combinata"] = quadro["stress_media_combinata"]

    if quadro.get("valore_giornaliero") is not None:
        dati_dict["stress_valore_giornaliero"] = quadro["valore_giornaliero"]
    if quadro.get("valore_effettivo_con_carico") is not None:
        dati_dict["stress_effettivo_con_alcol_e_sonno"] = quadro["valore_effettivo_con_carico"]
    dati_dict["sequenza_stress_giornaliero"] = quadro.get("sequenza")
    dati_dict["log_stress_giornaliero"] = quadro.get("log_giornaliero")

    bb_attuale = get_body_battery_attiva(salute)
    if bb_attuale is not None:
        dati_dict["body_battery_attuale"] = bb_attuale
    if cal_eff > 0:
        dati_dict["modalita_movimento_huawei"] = "calorie_inserite_niente_rimprovero_passi"
    deficit_val = to_int_sicuro(dati_dict.get("deficit_calorico_target_kcal"), carica_deficit())
    dati_dict["piano_calorie_1600"] = calcola_budget_pasti_giornaliero(
        deficit_val, cal_eff, vp, vc
    )
    dati_dict["contatore_calorie"] = calcola_contatore_calorie_e_deficit(
        deficit_val, cal_eff, impatto_serale["kcal_vino_totali"]
    )
    return dati_dict


def applica_deficit_a_pacchetto(dati_dict, deficit_kcal):
    dati_dict["deficit_calorico_target_kcal"] = int(deficit_kcal)
    bilancio = dati_dict.get("bilancio_garmin")
    if isinstance(bilancio, dict):
        bilancio["deficit_calorico_target_kcal"] = int(deficit_kcal)
        dati_dict["bilancio_garmin"] = bilancio
    hw = carica_dati_huawei()
    hw_attivo = huawei_ha_dati_attivi(hw)
    cal_hw_eff = to_int_sicuro(hw.get("calorie_huawei"), 0) if hw_attivo else 0
    vp = max(0, to_int_sicuro(hw.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(hw.get("vino_cena"), 0))
    kcal_vino = (vp + vc) * KCAL_PER_BICCHIERE_VINO
    salute = dati_dict.get("dati_giornata_analizzata")
    cal_garmin = get_calorie_garmin_attuali(salute)
    cal_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_garmin, cal_hw_eff, hw_attivo)
    dati_dict["piano_calorie_1600"] = calcola_budget_pasti_giornaliero(
        deficit_kcal, cal_eff, vp, vc
    )
    dati_dict["contatore_calorie"] = calcola_contatore_calorie_e_deficit(
        deficit_kcal, cal_eff, kcal_vino
    )
    return dati_dict


def costruisci_json_base_minimo():
    now_it = get_now_italia()
    oggi_str = now_it.date().isoformat()
    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"
    deficit_curr = carica_deficit()
    hw_curr = carica_dati_huawei()
    chiusa_curr = bool(st.session_state.get("giornata_conclusa", False))
    ora_str, fascia_str = get_fascia_oraria_info(now_it, giornata_conclusa=chiusa_curr)
    hw_attivo = huawei_ha_dati_attivi(hw_curr)
    cal_hw_eff = to_int_sicuro(hw_curr.get("calorie_huawei"), 0) if hw_attivo else 0
    salute_sessione = st.session_state.get("salute_oggi")
    salute_base = salute_sessione if isinstance(salute_sessione, dict) else {"data": oggi_str, "fonte_dati": "Garmin Connect"}
    cal_garmin = get_calorie_garmin_attuali(salute_base)
    cal_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_garmin, cal_hw_eff, hw_attivo)
    vp = max(0, to_int_sicuro(hw_curr.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(hw_curr.get("vino_cena"), 0))

    pacchetto = {
        "fonte_salute_attiva": "Garmin Connect",
        "allerta_recupero_garmin": valuta_allerta_recupero_garmin(salute_base),
        "obiettivo_peso_target_kg": PESO_BERSAGLIO_KG,
        "tetto_massimo_giornaliero_kcal": TETTO_MASSIMO_KCAL,
        "deficit_calorico_target_kcal": deficit_curr,
        "contatore_calorie": calcola_contatore_calorie_e_deficit(
            deficit_curr, cal_eff, (vp + vc) * KCAL_PER_BICCHIERE_VINO
        ),
        "piano_calorie_1600": calcola_budget_pasti_giornaliero(
            deficit_curr, cal_eff, vp, vc
        ),
        "giornata_conclusa_vado_a_letto": chiusa_curr,
        "orario_chiusura_vado_a_letto": st.session_state.get("ora_chiusura_giornata"),
        "peso_comunicato_stamattina_kg": peso_mattina,
        "confronto_peso_ieri_e_previsione": costruisci_confronto_peso_ieri_e_previsione(misure, oggi_str),
        "apprendimento_stress_peso": calcola_modello_apprendimento_stress_peso(),
        "previsione_peso_24h": _stima_previsione_24h_da_stato(
            salute_base, hw_curr, misure, ha_corso=bool(st.session_state.get("corsa_oggi_trovata", False))
        ),
        "misure_corporee_attuali": misure[0] if misure else "Nessuna misura registrata",
        "data_odierna": oggi_str,
        "ora_attuale_italia": ora_str,
        "prima_delle_12": now_it.hour < 12,
        "fascia_pasto_attuale": fascia_str,
        "bilancio_garmin": calcola_stato_garmin(salute_base),
        "corsa_effettuata": "Nessuna corsa registrata oggi",
        "ha_corso_oggi": bool(st.session_state.get("corsa_oggi_trovata", False)),
        "dati_giornata_analizzata": salute_base,
        "storico_peso_e_misure_corporee": misure[:15]
    }
    applica_dati_huawei_a_pacchetto(pacchetto, hw_curr)
    return json.dumps(pacchetto, ensure_ascii=False)


def sincronizza_json_locale_veloce():
    if not st.session_state.get("dati_json_correnti"):
        st.session_state["dati_json_correnti"] = costruisci_json_base_minimo()
    try:
        dati_dict = json.loads(st.session_state["dati_json_correnti"])
        now_it = get_now_italia()
        oggi_str = now_it.date().isoformat()
        hw_curr = carica_dati_huawei()
        chiusa_curr = bool(st.session_state.get("giornata_conclusa", False))
        ora_str, fascia_str = get_fascia_oraria_info(now_it, giornata_conclusa=chiusa_curr)
        misure = carica_misure()
        salute_curr = dati_dict.get("dati_giornata_analizzata") if isinstance(dati_dict.get("dati_giornata_analizzata"), dict) else {}
        dati_dict["obiettivo_peso_target_kg"] = PESO_BERSAGLIO_KG
        dati_dict["ora_attuale_italia"] = ora_str
        dati_dict["prima_delle_12"] = now_it.hour < 12
        dati_dict["fascia_pasto_attuale"] = fascia_str
        dati_dict["giornata_conclusa_vado_a_letto"] = chiusa_curr
        dati_dict["orario_chiusura_vado_a_letto"] = st.session_state.get("ora_chiusura_giornata")
        dati_dict["peso_comunicato_stamattina_kg"] = misure[0].get("peso_kg") if misure else "N/D"
        dati_dict["confronto_peso_ieri_e_previsione"] = costruisci_confronto_peso_ieri_e_previsione(misure, oggi_str)
        dati_dict["apprendimento_stress_peso"] = calcola_modello_apprendimento_stress_peso()
        dati_dict["previsione_peso_24h"] = _stima_previsione_24h_da_stato(
            salute_curr, hw_curr, misure, ha_corso=bool(dati_dict.get("ha_corso_oggi", False))
        )
        dati_dict["misure_corporee_attuali"] = misure[0] if misure else "Nessuna misura registrata"
        dati_dict["storico_peso_e_misure_corporee"] = misure[:15]
        dati_dict = applica_dati_huawei_a_pacchetto(dati_dict, hw_curr)
        dati_dict = applica_deficit_a_pacchetto(dati_dict, carica_deficit())
        st.session_state["dati_json_correnti"] = json.dumps(dati_dict, ensure_ascii=False)
    except Exception:
        st.session_state["dati_json_correnti"] = costruisci_json_base_minimo()


def aggiorna_analisi_dopo_inserimento(messaggio_spinner="Aggiorno indicatori e analisi del dietologo e coach..."):
    sincronizza_json_locale_veloce()
    dati_json = st.session_state.get("dati_json_correnti")
    if dati_json:
        with st.spinner(messaggio_spinner):
            st.session_state["ultima_analisi"] = analyze_complete_day(dati_json)
            st.session_state["risposta_domanda"] = None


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


def sincronizza_pesate_da_garmin(client=None, giorni=7):
    try:
        g = client or get_garmin_client()
        oggi = get_now_italia().date()
        inizio = (oggi - timedelta(days=max(1, giorni))).isoformat()
        fine = oggi.isoformat()
        raw = g.get_weigh_ins(inizio, fine)
        if not isinstance(raw, dict):
            return False

        voci = []
        for key in ("dailyWeightSummaries", "dateWeightList", "weighIns"):
            lst = raw.get(key)
            if isinstance(lst, list):
                voci.extend(lst)

        storico = list(carica_misure())
        aggiornato = False
        nuovi_pesi_da_verificare = []
        for item in voci:
            if not isinstance(item, dict):
                continue
            data_iso = str(item.get("calendarDate") or item.get("date") or "")[:10]
            if not data_iso:
                ts_ms = item.get("timestampGMT") or item.get("dateTimestamp")
                if ts_ms:
                    try:
                        dt_p = datetime.fromtimestamp(float(ts_ms) / 1000.0, tz=TZ_ITALIA)
                        data_iso = dt_p.date().isoformat()
                    except Exception:
                        pass
            peso_g = to_float_sicuro(item.get("weight"), None)
            if peso_g is not None and peso_g > 300:
                peso_g = peso_g / 1000.0
            if data_iso and peso_g and 40.0 <= peso_g <= 180.0:
                peso_round = round(peso_g, 2)
                esistente = next((m for m in storico if isinstance(m, dict) and m.get("data") == data_iso), None)
                if not esistente:
                    storico.append({
                        "data": data_iso,
                        "peso_kg": peso_round,
                        "addome_cm": None,
                        "vita_cm": None,
                        "collo_cm": None,
                        "coscia_cm": None,
                        "braccio_cm": None,
                        "massa_grassa_stima_perc": calcola_massa_grassa(peso_round),
                        "data_rilevazione_cm": None,
                        "fonte_peso": "Garmin Connect"
                    })
                    aggiornato = True
                    nuovi_pesi_da_verificare.append((data_iso, peso_round))
                elif esistente.get("peso_kg") is None:
                    esistente["peso_kg"] = peso_round
                    aggiornato = True
                    nuovi_pesi_da_verificare.append((data_iso, peso_round))

        if aggiornato:
            storico.sort(key=lambda x: x.get("data", ""), reverse=True)
            st.session_state["storico_misure_mem"] = storico
            try:
                with open(MISURE_FILE, "w", encoding="utf-8") as f:
                    json.dump(storico, f, indent=2, ensure_ascii=False)
            except Exception:
                pass
            salva_stato_remoto_gist({"misure": storico})
            for d_iso, p_val in sorted(nuovi_pesi_da_verificare):
                aggiorna_apprendimento_con_peso_reale(d_iso, p_val, storico)
        return aggiornato
    except Exception:
        return False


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
        return True, "Inviato anche a Garmin Connect."
    except Exception as e:
        return False, f"Salvato nell'app, ma errore invio Garmin: {e}"


def carica_misure():
    if "storico_misure_mem" in st.session_state and isinstance(st.session_state["storico_misure_mem"], list):
        return st.session_state["storico_misure_mem"]
    if os.path.exists(MISURE_FILE):
        try:
            with open(MISURE_FILE, "r", encoding="utf-8") as f:
                dati_m = json.load(f)
                if isinstance(dati_m, list):
                    st.session_state["storico_misure_mem"] = dati_m
                    return dati_m
        except Exception:
            return []
    return []


def calcola_massa_grassa(peso_kg, altezza_cm=ALTEZZA_CM, eta=ETA_ATLETA, is_uomo=IS_UOMO):
    try:
        p = to_float_sicuro(peso_kg, None)
        h_cm = to_float_sicuro(altezza_cm, None)
        eta_val = to_float_sicuro(eta, ETA_ATLETA)
        if p is None or h_cm is None or p <= 0 or h_cm <= 50:
            return None
        h_m = h_cm / 100.0
        bmi = p / (h_m * h_m)
        fattore_sesso = 1.0 if is_uomo else 0.0
        bf = (1.20 * bmi) + (0.23 * eta_val) - (10.8 * fattore_sesso) - 5.4
        if bf < 3.0 or bf > 65.0:
            return None
        return round(bf, 1)
    except Exception:
        return None


def salva_registrazione_corporea(
    peso, addome=None, vita=None, collo=None, coscia=None, braccio=None,
    registra_cm=False, invia_garmin=True
):
    storico = carica_misure()
    oggi_it = get_now_italia().date().isoformat()
    precedente = storico[0] if storico and isinstance(storico[0], dict) else {}

    addome_val = to_float_sicuro(addome, None) if registra_cm else to_float_sicuro(precedente.get("addome_cm"), None)
    vita_val = to_float_sicuro(vita, None) if registra_cm else to_float_sicuro(precedente.get("vita_cm"), None)
    collo_val = to_float_sicuro(collo, None) if registra_cm else to_float_sicuro(precedente.get("collo_cm"), None)
    coscia_val = to_float_sicuro(coscia, None) if registra_cm else to_float_sicuro(precedente.get("coscia_cm"), None)
    braccio_val = to_float_sicuro(braccio, None) if registra_cm else to_float_sicuro(precedente.get("braccio_cm"), None)

    if registra_cm:
        ha_nuove_cm = any(v is not None for v in (addome_val, vita_val, collo_val, coscia_val, braccio_val))
        data_cm = oggi_it if ha_nuove_cm else precedente.get("data_rilevazione_cm")
    else:
        data_cm = precedente.get("data_rilevazione_cm")

    massa_grassa = calcola_massa_grassa(peso, ALTEZZA_CM, ETA_ATLETA, IS_UOMO)

    nuovo_record = {
        "data": oggi_it,
        "peso_kg": round(float(peso), 2),
        "addome_cm": round(addome_val, 2) if addome_val is not None else None,
        "vita_cm": round(vita_val, 2) if vita_val is not None else None,
        "collo_cm": round(collo_val, 2) if collo_val is not None else None,
        "coscia_cm": round(coscia_val, 2) if coscia_val is not None else None,
        "braccio_cm": round(braccio_val, 2) if braccio_val is not None else None,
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
    salva_stato_remoto_gist({"misure": storico})
    aggiorna_apprendimento_con_peso_reale(oggi_it, round(float(peso), 2), storico)

    if invia_garmin:
        bf_da_inviare = massa_grassa if massa_grassa is not None else None
        ok_garmin, msg_garmin = invia_peso_a_garmin(round(float(peso), 2), bf_da_inviare)
    else:
        ok_garmin, msg_garmin = True, "Salvato nell'archivio."
    return storico, ok_garmin, msg_garmin


def get_recent_runs(client, max_activities=150):
    activities = client.get_activities(0, max_activities)
    out = []
    for act in activities:
        if isinstance(act, dict) and act.get('activityType', {}).get('typeKey') == 'running':
            out.append(act)
    return out


def get_daily_wellness(client, data_str):
    cache_w = st.session_state.setdefault("_wellness_cache", {})
    if data_str in cache_w and isinstance(cache_w[data_str], dict):
        return dict(cache_w[data_str])

    now_it = get_now_italia()
    ts_scarico = format_timestamp_italia(now_it)
    dati_w = {
        "data": data_str,
        "fonte_dati": "Garmin Connect",
        "aggiornato_alle": ts_scarico
    }
    try:
        summary = client.get_user_summary(data_str) or {}
        dati_w["passi_totali"] = to_int_sicuro(summary.get("totalSteps"), 0)
        dati_w["obiettivo_passi"] = to_int_sicuro(summary.get("dailyStepGoal"), 0)
        dati_w["distanza_totale_km"] = round(to_float_sicuro(summary.get("totalDistanceMeters"), 0.0) / 1000.0, 2)
        dati_w["calorie_attive"] = to_int_sicuro(summary.get("activeKilocalories"), 0)
        dati_w["calorie_a_riposo_bmr"] = to_int_sicuro(summary.get("bmrKilocalories"), 0)
        dati_w["calorie_totali_giorno"] = to_int_sicuro(summary.get("totalKilocalories"), 0)
        dati_w["minuti_intensita_moderata"] = to_int_sicuro(summary.get("moderateIntensityMinutes"), 0)
        dati_w["minuti_intensita_vigorosa"] = to_int_sicuro(summary.get("vigorousIntensityMinutes"), 0)
        dati_w["minuti_intensita_totali"] = (
            dati_w["minuti_intensita_moderata"] + (dati_w["minuti_intensita_vigorosa"] * 2)
        )
        dati_w["piani_saliti"] = to_int_sicuro(summary.get("floorsAscended"), 0)
        dati_w["fc_riposo_bpm"] = summary.get("restingHeartRate") if summary.get("restingHeartRate") is not None else "N/D"
        dati_w["fc_min_giorno_bpm"] = summary.get("minHeartRate") if summary.get("minHeartRate") is not None else "N/D"
        dati_w["fc_max_giorno_bpm"] = summary.get("maxHeartRate") if summary.get("maxHeartRate") is not None else "N/D"
        dati_w["fc_riposo_media_7gg_bpm"] = summary.get("lastSevenDaysAvgRestingHeartRate") if summary.get("lastSevenDaysAvgRestingHeartRate") is not None else "N/D"

        stress_gm, min_gm = estrai_stress_e_minuti_garmin(summary)
        dati_w["stress_garmin_valore"] = stress_gm
        dati_w["stress_garmin_medio"] = summary.get("averageStressLevel") if summary.get("averageStressLevel") is not None else "N/D"
        dati_w["stress_garmin_max"] = summary.get("maxStressLevel") if summary.get("maxStressLevel") is not None else "N/D"
        dati_w["stress_garmin_minuti"] = min_gm
        dati_w["stress_garmin_riposo_min"] = int(round(to_int_sicuro(summary.get("restStressDuration"), 0) / 60.0))
        dati_w["stress_garmin_alto_min"] = int(round(to_int_sicuro(summary.get("highStressDuration"), 0) / 60.0))
        dati_w["stress_garmin_aggiornato_alle"] = ts_scarico
        dati_w["stress_ultimo_aggiornato"] = stress_gm

        dati_w["body_battery_attuale"] = summary.get("bodyBatteryMostRecentValue") if summary.get("bodyBatteryMostRecentValue") is not None else "N/D"
        dati_w["body_battery_max"] = summary.get("bodyBatteryHighestValue") if summary.get("bodyBatteryHighestValue") is not None else "N/D"
        dati_w["body_battery_min"] = summary.get("bodyBatteryLowestValue") if summary.get("bodyBatteryLowestValue") is not None else "N/D"
        dati_w["body_battery_consumata"] = summary.get("bodyBatteryDrainedValue") if summary.get("bodyBatteryDrainedValue") is not None else "N/D"
        dati_w["body_battery_ricaricata"] = summary.get("bodyBatteryChargedValue") if summary.get("bodyBatteryChargedValue") is not None else "N/D"

        if isinstance(stress_gm, int) and stress_gm > 0 and data_str == now_it.date().isoformat():
            registra_rilevazione_stress_in_log("Garmin", stress_gm, minuti=min_gm, timestamp_str=ts_scarico)
    except Exception:
        dati_w["passi_totali"] = "N/D"
        dati_w["stress_garmin_valore"] = "N/D"
        dati_w["stress_garmin_minuti"] = 0
        dati_w["stress_ultimo_aggiornato"] = "N/D"

    try:
        sleep = client.get_sleep_data(data_str) or {}
        dto = sleep.get("dailySleepDTO") or {}
        sec_sonno = to_float_sicuro(dto.get("sleepTimeSeconds"), 0)
        if sec_sonno and sec_sonno > 0:
            dati_w["ore_sonno_totali"] = round(sec_sonno / 3600.0, 1)
            dati_w["sonno_profondo_min"] = to_int_sicuro((to_float_sicuro(dto.get("deepSleepSeconds"), 0)) / 60.0, 0)
            dati_w["sonno_leggero_min"] = to_int_sicuro((to_float_sicuro(dto.get("lightSleepSeconds"), 0)) / 60.0, 0)
            dati_w["sonno_rem_min"] = to_int_sicuro((to_float_sicuro(dto.get("remSleepSeconds"), 0)) / 60.0, 0)
            dati_w["minuti_sveglio_notte"] = to_int_sicuro((to_float_sicuro(dto.get("awakeSleepSeconds"), 0)) / 60.0, 0)
            scores = dto.get("sleepScores") or {}
            overall = scores.get("overall") or {}
            dati_w["punteggio_sonno"] = overall.get("value") if overall.get("value") is not None else "N/D"
        if "bodyBatteryChange" in sleep:
            dati_w["ricarica_body_battery_notte"] = sleep.get("bodyBatteryChange") if sleep.get("bodyBatteryChange") is not None else "N/D"
    except Exception:
        pass

    try:
        hrv = client.get_hrv_data(data_str) or {}
        if isinstance(hrv.get("hrvSummary"), dict):
            hs = hrv["hrvSummary"]
            dati_w["hrv_media_notte"] = hs.get("lastNightAvg") if hs.get("lastNightAvg") is not None else "N/D"
            dati_w["hrv_stato"] = hs.get("status") if hs.get("status") is not None else "N/D"
    except Exception:
        pass

    try:
        tr = client.get_training_readiness(data_str)
        if tr and isinstance(tr, list) and len(tr) > 0 and isinstance(tr[0], dict):
            dati_w["prontezza_allenamento_score"] = tr[0].get("score") if tr[0].get("score") is not None else "N/D"
            dati_w["prontezza_livello"] = tr[0].get("level") if tr[0].get("level") is not None else "N/D"
            dati_w["tempo_recupero_ore_garmin"] = tr[0].get("recoveryTime") if tr[0].get("recoveryTime") is not None else "N/D"
    except Exception:
        pass

    cache_w[data_str] = dict(dati_w)
    return dati_w


def get_last_7_days_steps(client):
    oggi = get_now_italia().date()
    storico = []
    for i in range(7):
        giorno = (oggi - timedelta(days=i)).isoformat()
        try:
            s = get_daily_wellness(client, giorno)
            hw_g = get_huawei_per_data(giorno) or {}
            storico.append({
                "data": giorno,
                "passi": to_int_sicuro(s.get("passi_totali"), 0),
                "calorie_attive": to_int_sicuro(s.get("calorie_attive"), 0),
                "calorie_totali": to_int_sicuro(s.get("calorie_totali_giorno"), 0),
                "calorie_huawei": hw_g.get("calorie_huawei"),
                "fc_riposo": s.get("fc_riposo_bpm") if s.get("fc_riposo_bpm") is not None else "N/D",
                "stress_garmin": s.get("stress_garmin_valore", "N/D"),
                "stress_huawei": hw_g.get("stress_huawei"),
                "stress_minuti": to_int_sicuro(s.get("stress_garmin_minuti"), 0)
            })
        except Exception:
            pass
    return storico


def format_passo(vel_ms):
    vel = to_float_sicuro(vel_ms, 0.0)
    if vel and vel > 0:
        min_tot = (1000.0 / vel) / 60.0
        minuti = int(min_tot)
        secondi = int((min_tot - minuti) * 60)
        return f"{minuti}:{secondi:02d} min/km"
    return "N/D"


def build_monthly_summary(all_runs):
    mesi = {}
    for r in all_runs:
        mese = (r.get('startTimeLocal') or '')[:7]
        if not mese:
            continue
        if mese not in mesi:
            mesi[mese] = {
                "mese": mese,
                "numero_corse": 0,
                "km_totali": 0.0,
                "minuti_totali": 0.0,
                "calorie_totali": 0,
                "somma_fc": 0.0,
                "conteggio_fc": 0,
                "somma_vel": 0.0,
                "conteggio_vel": 0
            }
        m = mesi[mese]
        m["numero_corse"] += 1
        m["km_totali"] += to_float_sicuro(r.get('distance'), 0.0) / 1000.0
        m["minuti_totali"] += to_float_sicuro(r.get('duration'), 0.0) / 60.0
        m["calorie_totali"] += to_int_sicuro(r.get('calories'), 0)

        fc = to_float_sicuro(r.get('averageHR'), 0.0)
        if fc and fc > 0:
            m["somma_fc"] += fc
            m["conteggio_fc"] += 1

        vel = to_float_sicuro(r.get('averageSpeed'), 0.0)
        if vel and vel > 0:
            m["somma_vel"] += vel
            m["conteggio_vel"] += 1

    riepilogo_mensile = []
    for mese in sorted(mesi.keys(), reverse=True):
        m = mesi[mese]
        fc_media = round(m["somma_fc"] / m["conteggio_fc"]) if m["conteggio_fc"] > 0 else "N/D"
        vel_media = m["somma_vel"] / m["conteggio_vel"] if m["conteggio_vel"] > 0 else 0.0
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
    start_local = run_summary.get('startTimeLocal') or ''
    return {
        "nome": run_summary.get('activityName') or 'Corsa',
        "data": start_local[:10],
        "ora_inizio": start_local[11:16],
        "distanza_km": round(to_float_sicuro(run_summary.get('distance'), 0.0) / 1000.0, 2),
        "durata_minuti": round(to_float_sicuro(run_summary.get('duration'), 0.0) / 60.0, 1),
        "passo_medio": format_passo(run_summary.get('averageSpeed')),
        "fc_media_bpm": run_summary.get('averageHR') if run_summary.get('averageHR') is not None else "N/D",
        "fc_max_bpm": run_summary.get('maxHR') if run_summary.get('maxHR') is not None else "N/D",
        "calorie_corsa": run_summary.get('calories') if run_summary.get('calories') is not None else "N/D",
        "cadenza_media": to_int_sicuro(run_summary.get('averageRunningCadenceInStepsPerMinute'), 0),
        "impatto_aerobico": run_summary.get('aerobicTrainingEffect') if run_summary.get('aerobicTrainingEffect') is not None else "N/D",
        "impatto_anaerobico": run_summary.get('anaerobicTrainingEffect') if run_summary.get('anaerobicTrainingEffect') is not None else "N/D",
        "dislivello_m": to_int_sicuro(run_summary.get('elevationGain'), 0)
    }


def get_yesterday_context(client, recent_runs=None, data_riferimento_str=None):
    base_date = datetime.fromisoformat(data_riferimento_str).date() if data_riferimento_str else get_now_italia().date()
    ieri_str = (base_date - timedelta(days=1)).isoformat()
    cache_key = f"cache_ieri_{ieri_str}"
    if st.session_state.get("cache_ieri_key") == cache_key and st.session_state.get("cache_ieri_obj"):
        return st.session_state["cache_ieri_obj"]

    corsa_ieri = "Nessuna corsa in quel giorno"
    if recent_runs:
        for r in recent_runs:
            if (r.get('startTimeLocal') or '').startswith(ieri_str):
                corsa_ieri = estrai_riepilogo_corsa_singola(r)
                break
    misure = carica_misure()
    peso_ieri_obj = next((m for m in misure if isinstance(m, dict) and m.get("data") == ieri_str), None)
    salute_gm_ieri = get_daily_wellness(client, ieri_str)
    hw_ieri = get_huawei_per_data(ieri_str)

    cal_gm_ieri = to_int_sicuro(salute_gm_ieri.get("calorie_attive"), 0)
    cal_hw_ieri = to_int_sicuro((hw_ieri or {}).get("calorie_huawei"), 0)
    cal_eff_ieri, mod_cal_ieri, _, _ = calcola_calorie_effettive_giorno(
        cal_gm_ieri, cal_hw_ieri, bool(cal_hw_ieri > 0)
    )

    stress_gm_ieri = to_int_sicuro(salute_gm_ieri.get("stress_garmin_valore"), None)
    stress_hw_ieri = to_int_sicuro((hw_ieri or {}).get("stress_huawei"), None)
    stress_eff_ieri, mod_stress_ieri = calcola_media_o_singolo(stress_gm_ieri, stress_hw_ieri)

    risultato = {
        "data_ieri": ieri_str,
        "peso_ieri_kg": (peso_ieri_obj or {}).get("peso_kg"),
        "misure_ieri": peso_ieri_obj,
        "salute_passi_stress_ieri": salute_gm_ieri,
        "dati_huawei_ieri": hw_ieri if hw_ieri else "Nessun dato Huawei salvato ieri",
        "calorie_effettive_ieri_kcal": cal_eff_ieri,
        "modalita_calorie_ieri": mod_cal_ieri,
        "stress_effettivo_ieri": stress_eff_ieri if stress_eff_ieri > 0 else "N/D",
        "modalita_stress_ieri": mod_stress_ieri,
        "corsa_effettuata_ieri": corsa_ieri
    }
    st.session_state["cache_ieri_key"] = cache_key
    st.session_state["cache_ieri_obj"] = risultato
    return risultato


def calcola_stato_garmin(salute_dict):
    cal_attive = to_int_sicuro((salute_dict or {}).get("calorie_attive"), 0)
    cal_bmr = to_int_sicuro((salute_dict or {}).get("calorie_a_riposo_bmr"), 0)
    cal_tot = to_int_sicuro((salute_dict or {}).get("calorie_totali_giorno"), 0)
    passi = to_int_sicuro((salute_dict or {}).get("passi_totali"), 0)
    return {
        "tetto_massimo_giornaliero_kcal": TETTO_MASSIMO_KCAL,
        "deficit_calorico_target_kcal": carica_deficit(),
        "calorie_attive_garmin_kcal": cal_attive,
        "calorie_basali_bmr_garmin_kcal": cal_bmr,
        "calorie_totali_garmin_kcal": cal_tot,
        "passi_garmin": passi,
        "fonte": "Garmin Connect"
    }


def get_clean_run_data(client, run_summary, all_runs, salute_override=None, giornata_conclusa=False):
    now_it = get_now_italia()
    oggi_str = now_it.date().isoformat()
    act_id = run_summary.get('activityId')
    start_local = run_summary.get('startTimeLocal') or ''
    data_corsa = start_local[:10] or oggi_str
    is_oggi = (data_corsa == oggi_str)

    parziali_puliti = []
    zone_pulite = []
    if act_id:
        try:
            splits_raw = client.get_activity_splits(act_id) or {}
            for idx, lap in enumerate(splits_raw.get('lapDTOs') or [], 1):
                if isinstance(lap, dict):
                    parziali_puliti.append({
                        "km": idx,
                        "distanza_m": to_int_sicuro(lap.get('distance'), 0),
                        "passo": format_passo(lap.get('averageSpeed')),
                        "fc_media": lap.get('averageHR') if lap.get('averageHR') is not None else "N/D",
                        "cadenza": to_int_sicuro(lap.get('averageRunCadence'), 0)
                    })
        except Exception:
            pass

        try:
            zone_raw = client.get_activity_hr_in_timezones(act_id) or []
            for z in zone_raw:
                if isinstance(z, dict):
                    zone_pulite.append({
                        "zona": z.get('zoneNumber'),
                        "minuti": round(to_float_sicuro(z.get('secsInZone'), 0.0) / 60.0, 1)
                    })
        except Exception:
            pass

    dati_giornata = salute_override if salute_override else get_daily_wellness(client, data_corsa)
    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"
    passi_7 = st.session_state.get('passi_7gg') if is_oggi else []
    deficit_curr = carica_deficit()
    hw_curr = carica_dati_huawei() if is_oggi else {
        "calorie_huawei": None,
        "stress_huawei": None,
        "vino_pranzo": 0,
        "vino_cena": 0,
        "aggiornato_alle": None
    }
    chiusa_eff = giornata_conclusa if is_oggi else False
    ora_str, fascia_str = get_fascia_oraria_info(now_it, giornata_conclusa=chiusa_eff)
    hw_attivo = huawei_ha_dati_attivi(hw_curr) if is_oggi else False
    cal_hw_eff = to_int_sicuro(hw_curr.get("calorie_huawei"), 0) if hw_attivo else 0
    cal_garmin = get_calorie_garmin_attuali(dati_giornata) if is_oggi else 0
    cal_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_garmin, cal_hw_eff, hw_attivo)
    vp = max(0, to_int_sicuro(hw_curr.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(hw_curr.get("vino_cena"), 0))

    pacchetto = {
        "fonte_salute_attiva": "Garmin Connect",
        "allerta_recupero_garmin": valuta_allerta_recupero_garmin(dati_giornata),
        "obiettivo_peso_target_kg": PESO_BERSAGLIO_KG,
        "tetto_massimo_giornaliero_kcal": TETTO_MASSIMO_KCAL,
        "deficit_calorico_target_kcal": deficit_curr,
        "contatore_calorie": calcola_contatore_calorie_e_deficit(
            deficit_curr, cal_eff, (vp + vc) * KCAL_PER_BICCHIERE_VINO
        ),
        "piano_calorie_1600": calcola_budget_pasti_giornaliero(
            deficit_curr, cal_eff, vp, vc
        ),
        "giornata_conclusa_vado_a_letto": chiusa_eff,
        "orario_chiusura_vado_a_letto": st.session_state.get("ora_chiusura_giornata") if chiusa_eff else None,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "confronto_peso_ieri_e_previsione": costruisci_confronto_peso_ieri_e_previsione(misure, oggi_str),
        "apprendimento_stress_peso": calcola_modello_apprendimento_stress_peso(),
        "previsione_peso_24h": _stima_previsione_24h_da_stato(
            dati_giornata, hw_curr if is_oggi else {}, misure, ha_corso=is_oggi
        ),
        "misure_corporee_attuali": misure[0] if misure else "Nessuna misura registrata",
        "data_odierna": oggi_str,
        "data_attivita_analizzata": data_corsa,
        "ora_attuale_italia": ora_str if is_oggi else (start_local[11:16] or "N/D"),
        "prima_delle_12": (now_it.hour < 12) if is_oggi else False,
        "fascia_pasto_attuale": fascia_str if is_oggi else "ATTIVITA STORICA (NON OGGI)",
        "bilancio_garmin": calcola_stato_garmin(dati_giornata),
        "corsa_effettuata": estrai_riepilogo_corsa_singola(run_summary),
        "ha_corso_oggi": is_oggi,
        "parziali_km": parziali_puliti,
        "zone_cardiache_minuti": zone_pulite,
        "dati_giornata_analizzata": dati_giornata,
        "contesto_giorno_precedente": get_yesterday_context(client, all_runs, data_riferimento_str=data_corsa),
        "ultimi_7_giorni_passi_e_stress": passi_7,
        "confronto_mensile_corse": build_monthly_summary(all_runs) if all_runs else [],
        "storico_peso_e_misure_corporee": misure[:15]
    }
    if is_oggi:
        applica_dati_huawei_a_pacchetto(pacchetto, hw_curr)
    return json.dumps(pacchetto, ensure_ascii=False)


def build_today_smart_json(client, salute_oggi, passi_7gg, ultime_corse, giornata_conclusa=False):
    now_it = get_now_italia()
    oggi_str = now_it.date().isoformat()

    corsa_di_oggi = None
    if ultime_corse:
        for r in ultime_corse:
            if (r.get('startTimeLocal') or '').startswith(oggi_str):
                corsa_di_oggi = r
                break

    if corsa_di_oggi is not None:
        return get_clean_run_data(
            client, corsa_di_oggi, ultime_corse,
            salute_override=salute_oggi,
            giornata_conclusa=giornata_conclusa
        ), True

    misure = carica_misure()
    peso_mattina = misure[0].get("peso_kg") if misure else "N/D"
    deficit_curr = carica_deficit()
    hw_curr = carica_dati_huawei()
    ora_str, fascia_str = get_fascia_oraria_info(now_it, giornata_conclusa=giornata_conclusa)
    hw_attivo = huawei_ha_dati_attivi(hw_curr)
    cal_hw_eff = to_int_sicuro(hw_curr.get("calorie_huawei"), 0) if hw_attivo else 0
    cal_garmin = get_calorie_garmin_attuali(salute_oggi)
    cal_eff, _, _, _ = calcola_calorie_effettive_giorno(cal_garmin, cal_hw_eff, hw_attivo)
    vp = max(0, to_int_sicuro(hw_curr.get("vino_pranzo"), 0))
    vc = max(0, to_int_sicuro(hw_curr.get("vino_cena"), 0))

    pacchetto = {
        "fonte_salute_attiva": "Garmin Connect",
        "allerta_recupero_garmin": valuta_allerta_recupero_garmin(salute_oggi),
        "obiettivo_peso_target_kg": PESO_BERSAGLIO_KG,
        "tetto_massimo_giornaliero_kcal": TETTO_MASSIMO_KCAL,
        "deficit_calorico_target_kcal": deficit_curr,
        "contatore_calorie": calcola_contatore_calorie_e_deficit(
            deficit_curr, cal_eff, (vp + vc) * KCAL_PER_BICCHIERE_VINO
        ),
        "piano_calorie_1600": calcola_budget_pasti_giornaliero(
            deficit_curr, cal_eff, vp, vc
        ),
        "giornata_conclusa_vado_a_letto": giornata_conclusa,
        "orario_chiusura_vado_a_letto": st.session_state.get("ora_chiusura_giornata") if giornata_conclusa else None,
        "peso_comunicato_stamattina_kg": peso_mattina,
        "confronto_peso_ieri_e_previsione": costruisci_confronto_peso_ieri_e_previsione(misure, oggi_str),
        "apprendimento_stress_peso": calcola_modello_apprendimento_stress_peso(),
        "previsione_peso_24h": _stima_previsione_24h_da_stato(
            salute_oggi, hw_curr, misure, ha_corso=False
        ),
        "misure_corporee_attuali": misure[0] if misure else "Nessuna misura registrata",
        "data_odierna": oggi_str,
        "ora_attuale_italia": ora_str,
        "prima_delle_12": now_it.hour < 12,
        "fascia_pasto_attuale": fascia_str,
        "bilancio_garmin": calcola_stato_garmin(salute_oggi),
        "corsa_effettuata": "Nessuna corsa registrata oggi",
        "ha_corso_oggi": False,
        "dati_giornata_analizzata": salute_oggi,
        "contesto_giorno_precedente_ieri": get_yesterday_context(client, ultime_corse, data_riferimento_str=oggi_str),
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "storico_peso_e_misure_corporee": misure[:15]
    }
    applica_dati_huawei_a_pacchetto(pacchetto, hw_curr)
    return json.dumps(pacchetto, ensure_ascii=False), False


def call_gemini_with_fallback(prompt):
    client_ai = genai.Client(api_key=GEMINI_API_KEY)
    modelli = [
        "gemini-2.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.8-flash"
    ]
    errori = []

    for nome_modello in modelli:
        try:
            response = client_ai.models.generate_content(model=nome_modello, contents=prompt)
            if response and getattr(response, "text", None):
                return response.text
        except Exception as e:
            errori.append(f"{nome_modello}: {e}")
            continue

    try:
        for m in client_ai.models.list():
            nome_m = getattr(m, "name", "") or ""
            nome_pulito = nome_m.replace("models/", "")
            if (
                "gemini" in nome_pulito.lower()
                and "flash" in nome_pulito.lower()
                and "tts" not in nome_pulito.lower()
                and "image" not in nome_pulito.lower()
                and "embedding" not in nome_pulito.lower()
                and nome_pulito not in modelli
            ):
                try:
                    response = client_ai.models.generate_content(model=nome_pulito, contents=prompt)
                    if response and getattr(response, "text", None):
                        return response.text
                except Exception as e:
                    errori.append(f"{nome_pulito}: {e}")
    except Exception as e:
        errori.append(f"list_models: {e}")

    dettaglio_err = " | ".join(errori[-2:]) if errori else "Nessuna risposta"
    return f"Analisi non disponibile al momento. ({dettaglio_err})"


def render_led(titolo, colore, descrizione):
    mappa = {
        "VERDE": ("#059669", "#a7f3d0"),
        "GIALLO": ("#d97706", "#fde68a"),
        "ROSSO": ("#dc2626", "#fecaca")
    }
    luce, bordo = mappa.get(colore.upper(), ("#475569", "#e2e8f0"))
    box = (
        f'<div class="kpi-card-equal" style="border:1.5px solid {bordo};">'
        f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">'
        f'<div style="width:14px;height:14px;min-width:14px;border-radius:50%;background-color:{luce};"></div>'
        f'<b style="color:#0f172a;font-size:13.5px;">{titolo}</b>'
        f'</div>'
        f'<span style="font-size:12px;font-weight:500;color:#334155;line-height:1.35;">{descrizione}</span>'
        f'</div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def render_batteria_stress(colore, livello_perc, descrizione):
    mappa = {
        "VERDE": ("#059669", "#a7f3d0"),
        "GIALLO": ("#d97706", "#fde68a"),
        "ROSSO": ("#dc2626", "#fecaca")
    }
    luce, bordo = mappa.get(colore.upper(), ("#475569", "#e2e8f0"))
    box = (
        f'<div class="kpi-card-equal" style="border:1.5px solid {bordo};">'
        f'<div>'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
        f'<b style="color:#0f172a;font-size:13.5px;">Energia &amp; Stress</b>'
        f'<span style="font-size:11.5px;font-weight:800;color:{luce};">{livello_perc}</span></div>'
        f'<div style="display:flex;align-items:center;margin-bottom:8px;">'
        f'<div style="width:100%;height:14px;border:1.5px solid #0f172a;border-radius:6px;padding:2px;background-color:#f1f5f9;">'
        f'<div style="width:{livello_perc};height:100%;background-color:{luce};border-radius:3px;"></div></div>'
        f'<div style="width:4px;height:8px;background-color:#0f172a;border-radius:0 2px 2px 0;margin-left:1px;"></div></div>'
        f'</div>'
        f'<span style="font-size:12px;font-weight:500;color:#334155;line-height:1.35;">{descrizione}</span>'
        f'</div>'
    )
    st.markdown(box, unsafe_allow_html=True)


def normalizza_colore_led(val):
    s = str(val or "").strip().upper()
    if "VERDE" in s:
        return "VERDE"
    if "ROSSO" in s:
        return "ROSSO"
    return "GIALLO"


def estrai_led_e_testo(risposta_grezza):
    grezzo = str(risposta_grezza or "").strip()
    pulito_json = grezzo
    if pulito_json.startswith("```"):
        righe = pulito_json.splitlines()
        if len(righe) >= 2:
            pulito_json = "\n".join(righe[1:-1] if righe[-1].strip() == "```" else righe[1:]).strip()

    try:
        parsed = json.loads(pulito_json)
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

    led_dim = "GIALLO"
    led_all = "GIALLO"
    term_stress = "GIALLO"
    box_post_corsa = ""
    righe_pulite = []
    for riga in grezzo.splitlines():
        riga_up = riga.strip().upper()
        if riga_up.startswith("LED_DIMAGRIMENTO:"):
            led_dim = normalizza_colore_led(riga.split(":", 1)[1])
        elif riga_up.startswith("LED_ALLENAMENTO:"):
            led_all = normalizza_colore_led(riga.split(":", 1)[1])
        elif riga_up.startswith("TERMOMETRO_STRESS:"):
            term_stress = normalizza_colore_led(riga.split(":", 1)[1])
        elif riga_up.startswith("CONSIGLIO_POST_CORSA:"):
            box_post_corsa = riga.split(":", 1)[1].strip()
        else:
            righe_pulite.append(riga)
    return led_dim, led_all, term_stress, box_post_corsa, "\n".join(righe_pulite).strip()


def costruisci_regola_pasti_dinamica(dati_dict, is_notte):
    if is_notte:
        return (
            "REGOLA PASTI OBBLIGATORIA (CHIUSURA GIORNATA): La giornata e stata chiusa con Chiusura Giornata. "
            "Non suggerire ricette o pasti abbondanti; se serve, solo una chiusura leggera senza proporre menu completi."
        )

    now_it = get_now_italia()
    min_tot = now_it.hour * 60 + now_it.minute
    if min_tot < 14 * 60 + 30:
        return (
            "REGOLA PASTI OBBLIGATORIA (PRIMA DI PRANZO): Sono le "
            f"{now_it.strftime('%H:%M')}, prima di pranzo. "
            "Consiglia ESCLUSIVAMENTE cosa mangiare a PRANZO oggi entro il budget netto su 1600 kcal "
            "(considerando eventuali bicchieri di vino a pranzo e i valori di LDL 127 e glicemia 100). "
            "NON dare consigli su cosa mangiare a cena."
        )

    return (
        "REGOLA PASTI OBBLIGATORIA (DOPO PRANZO): Sono le "
        f"{now_it.strftime('%H:%M')}, dopo pranzo. "
        "Consiglia ESCLUSIVAMENTE cosa mangiare a CENA stasera entro il budget netto su 1600 kcal "
        "(tenendo conto di vino serale, taralli se previsti, girovita, LDL 127 e glicemia 100). "
        "NON dare consigli su cosa mangiare a pranzo."
    )


def analyze_complete_day(dati_json):
    try:
        dati_dict = json.loads(dati_json)
        is_notte = bool(dati_dict.get("giornata_conclusa_vado_a_letto", False))
        prima_12 = bool(dati_dict.get("prima_delle_12", False))
        hw_attivo = bool(dati_dict.get("huawei_inserito_oggi", False))
        cal_eff = to_int_sicuro((dati_dict.get("contatore_calorie") or {}).get("calorie_caricate_totali_kcal"), 0)
        ha_calorie_consumate = cal_eff > 0
        vino_tot = to_int_sicuro((dati_dict.get("vino_e_chiusura_serale") or {}).get("vino_totale_bicchieri"), 0)
    except Exception:
        dati_dict = {}
        is_notte = False
        prima_12 = False
        hw_attivo = False
        ha_calorie_consumate = False
        vino_tot = 0

    regola_passi = (
        "REGOLA PASSI / CALORIE: Se ci sono calorie consumate (Huawei o Garmin), NON devi mai ricordargli o rimproverargli che non ha fatto passi."
        if ha_calorie_consumate
        else "Valuta i dati disponibili senza inventare."
    )

    if prima_12 and vino_tot == 0:
        regola_vino_orario = (
            "REGOLA VINO AL MATTINO (OBBLIGATORIA): Sono prima delle 12:00 e 'vino_totale_bicchieri' e 0. "
            "VIETATO ASSOLUTAMENTE scrivere che non ha bevuto vino o fare osservazioni banali sul fatto che al mattino non ci sia vino. "
            "Nel primo punto analizza SOLO calorie caricate (Garmin/Huawei), metabolismo basale/attivo, deficit e margine sul tetto di 1600 kcal."
        )
    else:
        regola_vino_orario = (
            "REGOLA PANCIA, VINO E CHIUSURA A LETTO: Analizza 'vino_e_chiusura_serale'. "
            "Se ci sono bicchieri di vino ('vino_totale_bicchieri' > 0), spiega concretamente l'effetto su blocco temporaneo dell'uso dei grassi, ritenzione addominale, glicemia serale e riposo."
        )

    if hw_attivo:
        regola_fonti = (
            "REGOLA FONTI GARMIN E HUAWEI: Huawei e stato inserito oggi ('huawei_inserito_oggi' = True). "
            "Quando ci sono sia dati Garmin che dati Huawei (calorie o stress), usa la MEDIA calcolata nell'app ('calorie_caricate_totali_kcal' e 'stress_valore_giornaliero' / 'stress_media_combinata'), esplicitando i due valori e la media."
        )
    else:
        regola_fonti = (
            "REGOLA FONTI GARMIN E HUAWEI: Oggi NON sono stati inseriti dati Huawei ('huawei_inserito_oggi' = False). "
            "Usa SOLO i dati Garmin per oggi e NON menzionare Huawei per la giornata odierna (puoi leggerlo solo nello storico di ieri se presente)."
        )

    regola_pasti = costruisci_regola_pasti_dinamica(dati_dict, is_notte)

    regole_comportamento = (
        "Agisci esplicitamente come un esperto dietologo sportivo e coach di corsa.\n"
        "REGOLA ASSOLUTA DI CARATTERE: NON ASSECONDARE MAI L'ATLETA. Sii schietto, diretto, onesto e oggettivo: niente complimenti gratuiti o giri di parole.\n"
        "Usa un linguaggio semplice e concreto, evitando termini medici o tecnici.\n"
        f"{regola_pasti}\n"
        f"{regola_vino_orario}\n"
        f"{regola_fonti}\n"
        "REGOLA PREVISIONE 24H REALISTICA: Usa sempre 'previsione_peso_24h' ('peso_partenza_kg', 'peso_previsto_domani_kg', 'variazione_stimata_24h_kg', 'tendenza_24h'). "
        "Non inventare cali superiori a 0,35 kg in un giorno ne aumenti oltre 0,50 kg in 24 ore. Spiega chiaramente se ci si attende una lieve perdita di peso o un aumento/ritenzione e di quanti kg, in base a passi, calorie, vino e stress.\n"
        "REGOLA APPRENDIMENTO AUTOMATICO STRESS E PASSI: Controlla sempre 'apprendimento_stress_peso'. "
        "Se ci sono campioni verificati ('campioni_verificati' > 0), applica la correzione appresa ('fattore_correzione_stress_alto_kg') quando stimi il peso di domattina e spiega come lo stress e i passi del giorno precedente hanno influenzato il peso reale del mattino.\n"
        "REGOLA CARICO E MOVIMENTO: Controlla 'allerta_recupero_garmin'. Se 'attiva' e True o se la Body Battery Garmin e bassa / lo stress Garmin alto, invitalo subito a ridurre l'intensita di corsa e favorire il recupero.\n"
        f"{regola_passi}\n"
        "REGOLA CONTATORE CALORIE E DEFICIT: Usa sempre 'contatore_calorie': 'calorie_caricate_totali_kcal', 'differenza_caricate_meno_deficit_kcal' e 'saldo_rispetto_1600_kcal'.\n"
        "REGOLA ALIMENTARE E ANALISI RECENTI: Rispetta il budget netto su 1600 kcal e orienta i consigli alimentari tenendo conto dei referti recenti (LDL 127 mg/dl e glicemia 100 mg/dl a novembre): preferisci verdure, fibre, legumi, olio extravergine a crudo, pesce e uova, limitando zuccheri semplici, vino serale e taralli. NON menzionare mai carne bianca ne dire che non la mangia.\n"
        "PESO, BERSAGLIO 75 KG, CM GIROVITA E PREVISIONE: Controlla sempre 'peso_comunicato_stamattina_kg', 'confronto_peso_ieri_e_previsione' ('distanza_da_obiettivo_75_kg', 'variazione_addome_cm', 'variazione_vita_cm') e 'misure_corporee_attuali'.\n"
        "FORMATO OBBLIGATORIO: Rispondi ESCLUSIVAMENTE con un oggetto JSON valido (senza testo fuori dal JSON) con queste chiavi esatte:\n"
        '{"led_dimagrimento": "VERDE|GIALLO|ROSSO", "led_allenamento": "VERDE|GIALLO|ROSSO", "termometro_stress": "VERDE|GIALLO|ROSSO", "consiglio_post_corsa": "testo o NESSUNO", "analisi": "testo in Markdown"}'
    )

    if is_notte:
        prompt = (
            f"{regole_comportamento}\n"
            f"Profilo atleta:\n{PROFILO_UTENTE}\n\n"
            f"Dati completi della giornata appena conclusa:\n{dati_json}\n\n"
            "Imposta 'consiglio_post_corsa' su 'NESSUNO'.\n"
            "Nel campo 'analisi' scrivi in Markdown questi 4 punti:\n"
            "1. **Resoconto Totale, Calorie e Obiettivo 1600 Kcal:**\n"
            "2. **Previsione Peso di Domattina (In Kg Esatti Calibrata su Stress/Passi/Calorie/Vino, Distanza da 75,00 kg e Ritenzione Girovita):**\n"
            "3. **Recupero Notturno, Stress e Chiusura Giornata:**\n"
            "4. **Piano per Domani (Corsa o Riposo e Movimento Leggero):**"
        )
        risposta = call_gemini_with_fallback(prompt)
        salva_previsione_peso_per_domani(risposta)
        return risposta

    if get_now_italia().hour * 60 + get_now_italia().minute < 14 * 60 + 30:
        titolo_punto_2 = "2. **Solo Pranzo di Oggi (Entro 1600 Kcal, Girovita, LDL 127 e Glicemia 100):**"
    else:
        titolo_punto_2 = "2. **Solo Cena di Stasera (Entro 1600 Kcal, Vino/Taralli, Girovita, LDL 127 e Glicemia 100):**"

    titolo_punto_1 = (
        "1. **Contatore Calorie, Consumo Garmin/Huawei e Saldo 1600 Kcal:**"
        if (prima_12 and vino_tot == 0)
        else "1. **Contatore Calorie, Vino Pranzo/Cena e Saldo 1600 Kcal:**"
    )
    titolo_punto_3 = (
        "3. **Percorso verso 75 kg, Cm Girovita (Addome/Vita), Stima 24h & Esito Previsione, Sonno e Stress:**"
        if (prima_12 and vino_tot == 0)
        else "3. **Percorso verso 75 kg, Cm Girovita (Addome/Vita), Stima 24h & Esito Previsione, Vino e Stress:**"
    )

    prompt = (
        f"{regole_comportamento}\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n\n"
        f"Dati completi:\n{dati_json}\n\n"
        "Se 'ha_corso_oggi' e True, in 'consiglio_post_corsa' scrivi in 2 frasi cosa mangiare subito dopo la corsa; altrimenti scrivi 'NESSUNO'.\n"
        "Nel campo 'analisi' scrivi in Markdown questi 4 punti:\n"
        f"{titolo_punto_1}\n"
        f"{titolo_punto_2}\n"
        f"{titolo_punto_3}\n"
        "4. **Prossima Corsa (Quando, Ritmo e Movimento Leggero):**"
    )
    return call_gemini_with_fallback(prompt)


def ask_followup(dati_json, prima_analisi, domanda):
    now_it = get_now_italia()
    is_notte = bool(st.session_state.get("giornata_conclusa", False))
    min_tot = now_it.hour * 60 + now_it.minute
    if is_notte:
        vincolo_pasti = "La giornata e stata chiusa: non suggerire ricette o menu completi."
    elif min_tot < 14 * 60 + 30:
        vincolo_pasti = "Siamo prima di pranzo: se parla di pasti, consiglia SOLO il pranzo, non la cena."
    else:
        vincolo_pasti = "Siamo dopo pranzo: se parla di pasti, consiglia SOLO la cena, non il pranzo."

    prompt = (
        "Agisci come un esperto dietologo sportivo e coach di corsa.\n"
        "REGOLA FONDAMENTALE: Non assecondare mai l'atleta. Sii diretto, schietto e concreto, senza termini tecnici, rispettando il tetto di 1600 kcal giornaliere, l'obiettivo dei 75,00 kg e riduzione cm girovita, i limiti realistici della previsione peso a 24h (-0,35 / +0,50 kg), e i valori delle analisi recenti (LDL 127 mg/dl, glicemia 100 mg/dl). Non menzionare mai carne bianca ne dire che non la mangia. Se 'prima_delle_12' e True e non c'e vino registrato, non fare osservazioni ovvie sull'assenza di vino al mattino. Se 'huawei_inserito_oggi' e True e ci sono sia Garmin che Huawei, usa la media tra i due valori.\n"
        f"{vincolo_pasti}\n"
        f"Atleta:\n{PROFILO_UTENTE}\n"
        f"Dati completi:\n{dati_json}\n"
        f"Analisi precedente:\n{prima_analisi}\n"
        f"Domanda dell'atleta: {domanda}"
    )
    return call_gemini_with_fallback(prompt)


def esegui_scarico_e_analisi_oggi(aggiorna_ai=True):
    garmin = get_garmin_client()
    sincronizza_pesate_da_garmin(garmin, giorni=7)
    oggi_it = get_now_italia().date().isoformat()
    salute_oggi = get_daily_wellness(garmin, oggi_it)
    passi_7gg = get_last_7_days_steps(garmin)
    ultime_corse = get_recent_runs(garmin, max_activities=150)

    st.session_state['giornata_conclusa'] = False
    st.session_state['ora_chiusura_giornata'] = None
    st.session_state.pop('previsione_chiusura_corrente', None)

    dati_oggi_json, corsa_oggi_trovata = build_today_smart_json(
        garmin, salute_oggi, passi_7gg, ultime_corse,
        giornata_conclusa=False
    )

    st.session_state['salute_oggi'] = salute_oggi
    st.session_state['passi_7gg'] = passi_7gg
    st.session_state['ultime_corse'] = ultime_corse
    st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
    st.session_state['dati_json_correnti'] = dati_oggi_json
    if aggiorna_ai:
        st.session_state['ultima_analisi'] = analyze_complete_day(dati_oggi_json)
    st.session_state['risposta_domanda'] = None
    st.session_state['auto_caricato_oggi'] = True


def chiudi_giornata_ora():
    now_chiusura = get_now_italia()
    ora_chiusura_str = now_chiusura.strftime("%H:%M")
    st.session_state['giornata_conclusa'] = True
    st.session_state['ora_chiusura_giornata'] = ora_chiusura_str

    garmin = get_garmin_client()
    s_oggi = st.session_state.get('salute_oggi')
    if not s_oggi:
        s_oggi = get_daily_wellness(garmin, now_chiusura.date().isoformat())
    passi_7gg = st.session_state.get('passi_7gg') or get_last_7_days_steps(garmin)
    ultime_corse = st.session_state.get('ultime_corse') or get_recent_runs(garmin, max_activities=150)

    dati_notte_json, corsa_oggi_trovata = build_today_smart_json(
        garmin, s_oggi, passi_7gg, ultime_corse,
        giornata_conclusa=True
    )
    st.session_state['corsa_oggi_trovata'] = corsa_oggi_trovata
    st.session_state['dati_json_correnti'] = dati_notte_json
    st.session_state['ultima_analisi'] = analyze_complete_day(dati_notte_json)
    st.session_state['risposta_domanda'] = None
    st.session_state['messaggio_aggiornamento'] = f"Giornata chiusa alle {ora_chiusura_str}."


def annulla_fine_giornata():
    st.session_state['giornata_conclusa'] = False
    st.session_state['ora_chiusura_giornata'] = None
    st.session_state.pop('previsione_chiusura_corrente', None)
    sincronizza_json_locale_veloce()
    dati_json = st.session_state.get('dati_json_correnti') or costruisci_json_base_minimo()
    with st.spinner("Annullo chiusura giornata e ripristino l'analisi giornaliera..."):
        st.session_state['ultima_analisi'] = analyze_complete_day(dati_json)
        st.session_state['risposta_domanda'] = None
    st.session_state['messaggio_aggiornamento'] = "Chiusura giornata annullata: modalità giornaliera ripristinata."


def render_info_dimagrimento(confronto_peso, stima_24h, modello_stress_peso, deficit_attuale, vino_pranzo, vino_cena):
    peso_rif = confronto_peso.get("peso_attuale_riferimento_kg")
    dist_75 = confronto_peso.get("distanza_da_obiettivo_75_kg")
    var_add = confronto_peso.get("variazione_addome_cm")
    add_att = confronto_peso.get("addome_attuale_cm")

    peso_txt = f"{peso_rif:.2f} kg" if peso_rif is not None else "N/D"
    if dist_75 is None:
        dist_txt = "Target 75,00 kg"
    elif dist_75 > 0:
        dist_txt = f"Mancano {dist_75:.2f} kg a 75,00 kg"
    else:
        dist_txt = f"Sotto target ({dist_75:+.2f} kg)"

    add_txt = f"{add_att:.1f} cm" if add_att is not None else "N/D"
    var_add_txt = f"Delta {var_add:+.2f} cm" if var_add is not None else "In monitoraggio"

    if isinstance(stima_24h, dict):
        prev_txt = f"{stima_24h['peso_previsto_domani_kg']:.2f} kg"
        prev_sub = f"Variazione {stima_24h['variazione_stimata_24h_kg']:+.2f} kg"
    else:
        prev_txt = "N/D"
        prev_sub = "Calcolo in corso"

    tot_vino = max(0, to_int_sicuro(vino_pranzo, 0)) + max(0, to_int_sicuro(vino_cena, 0))
    kcal_vino = tot_vino * KCAL_PER_BICCHIERE_VINO
    margine_cibo = max(0, TETTO_MASSIMO_KCAL - kcal_vino)
    campioni_sp = to_int_sicuro((modello_stress_peso or {}).get("campioni_verificati"), 0)

    st.markdown(
        f'<div class="sec-head sec-head-dim">'
        f'<span class="sec-title">Info Utili Dimagrimento &amp; Girovita</span>'
        f'<span class="sec-meta">Target 75,00 kg • Tetto 1600 kcal</span>'
        f'</div>'
        f'<div class="slim-card">'
        f'<div class="slim-grid-4">'
        f'<div class="slim-box">'
        f'<div class="slim-lbl">Peso Attuale</div>'
        f'<div class="slim-val">{peso_txt}</div>'
        f'<div class="slim-sub">{dist_txt}</div>'
        f'</div>'
        f'<div class="slim-box">'
        f'<div class="slim-lbl">Addome / Girovita</div>'
        f'<div class="slim-val">{add_txt}</div>'
        f'<div class="slim-sub">{var_add_txt}</div>'
        f'</div>'
        f'<div class="slim-box">'
        f'<div class="slim-lbl">Stima Peso 24h</div>'
        f'<div class="slim-val">{prev_txt}</div>'
        f'<div class="slim-sub">{prev_sub}</div>'
        f'</div>'
        f'<div class="slim-box">'
        f'<div class="slim-lbl">Budget Cibo Netto</div>'
        f'<div class="slim-val">{margine_cibo} kcal</div>'
        f'<div class="slim-sub">Vino {tot_vino} bicch. ({kcal_vino} kcal)</div>'
        f'</div>'
        f'</div>'
        f'<div class="dim-tips">'
        f'<b>Strategia pancia e lipidi:</b> Tetto massimo <b>1600 kcal</b> (deficit attuale <b>{deficit_attuale} kcal</b>). '
        f'Il vino (~100 kcal/bicchiere) e i taralli a cena rallentano l\'uso dei grassi e favoriscono ritenzione addominale. '
        f'Con <b>LDL 127 mg/dl</b> e <b>glicemia 100 mg/dl</b> privilegia fibre, verdure, legumi, olio EVO a crudo e pesce. '
        f'Apprendimento stress-peso: <b>{campioni_sp}</b> giorni verificati.'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True
    )


def render_contatore_dinamico(deficit_attuale, cal_hw, cal_garmin, hw_attivo=False, vino_pranzo=0, vino_cena=0):
    vp = max(0, to_int_sicuro(vino_pranzo, 0))
    vc = max(0, to_int_sicuro(vino_cena, 0))
    kcal_vino = (vp + vc) * KCAL_PER_BICCHIERE_VINO
    cal_eff, mod_cal, gm_v, hw_v = calcola_calorie_effettive_giorno(cal_garmin, cal_hw, hw_attivo)
    cnt = calcola_contatore_calorie_e_deficit(deficit_attuale, cal_eff, kcal_vino)
    diff_def = cnt["differenza_caricate_meno_deficit_kcal"]
    saldo_1600 = cnt["saldo_rispetto_1600_kcal"]
    tetto_netto = cnt["margine_cibo_netto_da_vino_kcal"]

    diff_def_str = f"{diff_def:+d} kcal" if diff_def != 0 else "0 kcal"
    saldo_1600_str = f"{saldo_1600:+d} kcal" if saldo_1600 != 0 else "0 kcal"

    if saldo_1600 > 0:
        stato_1600 = f"Obiettivo netto superato (+{saldo_1600} kcal)"
        accent = "#065f46"
        pill_bg = "#d1fae5"
        pill_border = "#059669"
        perc_barra = 100.0
    elif saldo_1600 == 0:
        stato_1600 = "Obiettivo netto raggiunto (0 kcal)"
        accent = "#065f46"
        pill_bg = "#d1fae5"
        pill_border = "#059669"
        perc_barra = 100.0
    else:
        stato_1600 = f"Mancano {abs(saldo_1600)} kcal ({saldo_1600} kcal)"
        accent = "#92400e"
        pill_bg = "#fef3c7"
        pill_border = "#d97706"
        perc_barra = max(0.0, min(100.0, ((TETTO_MASSIMO_KCAL + saldo_1600) / TETTO_MASSIMO_KCAL) * 100.0))

    if mod_cal == "media":
        sub_caricate = f"Media ({gm_v} GM + {hw_v} HW)"
    elif mod_cal == "singolo_b":
        sub_caricate = f"Solo HW ({hw_v} kcal)"
    else:
        sub_caricate = f"Solo GM ({gm_v} kcal)"

    vino_sub = f"1600 - {kcal_vino} vino ({vp}P+{vc}C)" if kcal_vino > 0 else "Nessun bicchiere vino"

    st.markdown(
        f'<div class="counter-card" style="border-top:4px solid {accent};">'
        f'<div class="counter-header">'
        f'<div class="counter-title">Bilancio Calorie &amp; Obiettivo</div>'
        f'<div class="counter-pill" style="background-color:{pill_bg};color:{accent};border:1px solid {pill_border};">{stato_1600}</div>'
        f'</div>'
        f'<div class="counter-grid">'
        f'<div class="counter-tile">'
        f'<div class="counter-tile-label">Calorie Caricate</div>'
        f'<div class="counter-tile-val">{cnt["calorie_caricate_totali_kcal"]} kcal</div>'
        f'<div class="counter-tile-sub">{sub_caricate}</div>'
        f'</div>'
        f'<div class="counter-tile">'
        f'<div class="counter-tile-label">Caricate - Deficit ({cnt["deficit_impostato_kcal"]})</div>'
        f'<div class="counter-tile-val">{diff_def_str}</div>'
        f'<div class="counter-tile-sub">Scarto sul deficit</div>'
        f'</div>'
        f'<div class="counter-tile">'
        f'<div class="counter-tile-label">Saldo Netto Cibo</div>'
        f'<div class="counter-tile-val" style="color:{accent};">{saldo_1600_str}</div>'
        f'<div class="counter-tile-sub">{vino_sub}</div>'
        f'</div>'
        f'</div>'
        f'<div style="width:100%;height:9px;background-color:#e2e8f0;border-radius:999px;overflow:hidden;">'
        f'<div style="width:{perc_barra:.1f}%;height:100%;background-color:{accent};border-radius:999px;transition:width 0.25s ease;"></div>'
        f'</div>'
        f'<div class="counter-formula">'
        f'Formula: ({cnt["calorie_caricate_totali_kcal"]} - {cnt["deficit_impostato_kcal"]} = <b>{diff_def_str}</b>) + {tetto_netto} kcal nette cibo = <b>{saldo_1600_str}</b>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True
    )


def avvia_app():
    try:
        deficit_attuale = carica_deficit()
        huawei_oggi = carica_dati_huawei()
        hw_attivo = huawei_ha_dati_attivi(huawei_oggi)
        calorie_hw_eff = to_int_sicuro(huawei_oggi.get("calorie_huawei"), 0) if hw_attivo else 0
        stress_hw_input_default = to_int_sicuro(huawei_oggi.get("stress_huawei"), 30) or 30
        vino_pranzo_default = max(0, to_int_sicuro(huawei_oggi.get("vino_pranzo"), 0))
        vino_cena_default = max(0, to_int_sicuro(huawei_oggi.get("vino_cena"), 0))

        # Avvio rapido: inizializza subito lo stato locale senza bloccare la schermata all'apertura
        if not st.session_state.get("dati_json_correnti"):
            sincronizza_json_locale_veloce()

        if not st.session_state.get('auto_caricato_oggi'):
            st.session_state['auto_caricato_oggi'] = True
            try:
                esegui_scarico_e_analisi_oggi(aggiorna_ai=False)
                huawei_oggi = carica_dati_huawei()
                hw_attivo = huawei_ha_dati_attivi(huawei_oggi)
                calorie_hw_eff = to_int_sicuro(huawei_oggi.get("calorie_huawei"), 0) if hw_attivo else 0
                stress_hw_input_default = to_int_sicuro(huawei_oggi.get("stress_huawei"), 30) or 30
                vino_pranzo_default = max(0, to_int_sicuro(huawei_oggi.get("vino_pranzo"), 0))
                vino_cena_default = max(0, to_int_sicuro(huawei_oggi.get("vino_cena"), 0))
            except Exception:
                pass

        if st.session_state.get("messaggio_aggiornamento"):
            st.success(st.session_state.pop("messaggio_aggiornamento"))

        render_banner_allerta_recupero_garmin(st.session_state.get("salute_oggi"))

        now_it = get_now_italia()
        min_tot_now = now_it.hour * 60 + now_it.minute
        is_notte_curr = st.session_state.get('giornata_conclusa', False)

        calorie_garmin_oggi = get_calorie_garmin_attuali()
        quadro_stress_oggi = calcola_quadro_stress_cronologico(st.session_state.get("salute_oggi"), huawei_oggi)
        stress_gm_val = quadro_stress_oggi.get("stress_garmin_valore")
        stress_hw_ultimo_val = quadro_stress_oggi.get("stress_huawei_ultimo") if hw_attivo else None
        bb_reale = get_body_battery_attiva(st.session_state.get('salute_oggi'))

        storico_misure = carica_misure()
        ultima_misura = storico_misure[0] if storico_misure and isinstance(storico_misure[0], dict) else {}
        peso_default = to_float_sicuro(ultima_misura.get("peso_kg"), 77.0)
        addome_reale = to_float_sicuro(ultima_misura.get("addome_cm"), None)
        vita_reale = to_float_sicuro(ultima_misura.get("vita_cm"), None)
        collo_reale = to_float_sicuro(ultima_misura.get("collo_cm"), None)
        coscia_reale = to_float_sicuro(ultima_misura.get("coscia_cm"), None)
        braccio_reale = to_float_sicuro(ultima_misura.get("braccio_cm"), None)
        bf_stima_att = calcola_massa_grassa(peso_default, ALTEZZA_CM, ETA_ATLETA, IS_UOMO)
        confronto_peso = costruisci_confronto_peso_ieri_e_previsione(storico_misure, now_it.date().isoformat())
        modello_stress_peso = calcola_modello_apprendimento_stress_peso()
        stima_24h = _stima_previsione_24h_da_stato(
            st.session_state.get("salute_oggi"),
            huawei_oggi,
            storico_misure,
            ha_corso=bool(st.session_state.get("corsa_oggi_trovata", False))
        )

        # =========================================================
        # 1. INSERIMENTO DEFICIT
        # =========================================================
        st.markdown(
            f'<div class="sec-head sec-head-input">'
            f'<span class="sec-title">Inserimento Dati</span>'
            f'<span class="sec-meta-neutral">Deficit {deficit_attuale} kcal • Tetto 1600</span>'
            f'</div>',
            unsafe_allow_html=True
        )
        with st.form("form_deficit_rapido", clear_on_submit=False):
            in_deficit = st.number_input(
                "Obiettivo deficit (kcal)",
                min_value=0,
                max_value=5000,
                value=min(max(0, deficit_attuale), 5000),
                step=1,
                key="input_deficit_giornaliero"
            )
            salva_def = st.form_submit_button("Aggiorna Deficit", type="primary")

        if salva_def:
            deficit_attuale = salva_deficit(in_deficit)
            aggiorna_analisi_dopo_inserimento("Aggiorno deficit e ricalcolo contatore e analisi...")
            st.session_state["messaggio_aggiornamento"] = f"Deficit aggiornato a {deficit_attuale} kcal."
            st.rerun()

        # =========================================================
        # 2. PESO & GIROVITA
        # =========================================================
        dist_75 = confronto_peso.get("distanza_da_obiettivo_75_kg")
        dist_75_txt = f"{dist_75:+.2f} kg da 75" if dist_75 is not None else "Target 75 kg"
        addome_txt = f"{addome_reale:.2f} cm" if addome_reale is not None else "-"
        bf_txt = f"{bf_stima_att}%" if bf_stima_att is not None else "-"
        st.markdown(
            f'<div class="sec-head sec-head-input">'
            f'<span class="sec-title">Peso &amp; Girovita</span>'
            f'<span class="sec-meta-neutral">{peso_default:.2f} kg ({dist_75_txt}) • Addome {addome_txt} • Grasso {bf_txt}</span>'
            f'</div>',
            unsafe_allow_html=True
        )
        with st.form("form_peso_misure_unificato", clear_on_submit=False):
            c_pm1, c_pm2, c_pm3 = st.columns(3)
            with c_pm1:
                in_peso_uni = st.number_input(
                    "Peso (kg)", min_value=40.0, max_value=150.0,
                    value=peso_default, step=0.1, format="%.2f"
                )
            with c_pm2:
                in_addome_uni = st.number_input(
                    "Addome (cm)", min_value=0.0, max_value=160.0,
                    value=addome_reale if addome_reale is not None else 0.0, step=0.1, format="%.2f"
                )
            with c_pm3:
                in_vita_uni = st.number_input(
                    "Vita (cm)", min_value=0.0, max_value=160.0,
                    value=vita_reale if vita_reale is not None else 0.0, step=0.1, format="%.2f"
                )

            c_pm4, c_pm5, c_pm6 = st.columns(3)
            with c_pm4:
                in_collo_uni = st.number_input(
                    "Collo (cm)", min_value=0.0, max_value=60.0,
                    value=collo_reale if collo_reale is not None else 0.0, step=0.1, format="%.2f"
                )
            with c_pm5:
                in_coscia_uni = st.number_input(
                    "Coscia (cm)", min_value=0.0, max_value=120.0,
                    value=coscia_reale if coscia_reale is not None else 0.0, step=0.1, format="%.2f"
                )
            with c_pm6:
                in_braccio_uni = st.number_input(
                    "Braccio (cm)", min_value=0.0, max_value=80.0,
                    value=braccio_reale if braccio_reale is not None else 0.0, step=0.1, format="%.2f"
                )

            c_chk1, c_chk2 = st.columns(2)
            with c_chk1:
                registra_cm_check = st.checkbox("Salva nuovi cm", value=False)
            with c_chk2:
                invia_a_garmin_check = st.checkbox("Invia peso a Garmin", value=True)
            salva_pm = st.form_submit_button("Salva Peso e Misure", type="primary")

        if salva_pm:
            add_invio = in_addome_uni if in_addome_uni > 0 else None
            vita_invio = in_vita_uni if in_vita_uni > 0 else None
            collo_invio = in_collo_uni if in_collo_uni > 0 else None
            coscia_invio = in_coscia_uni if in_coscia_uni > 0 else None
            braccio_invio = in_braccio_uni if in_braccio_uni > 0 else None
            storico_misure, ok_g, msg_g = salva_registrazione_corporea(
                in_peso_uni, add_invio, vita_invio, collo_invio,
                coscia=coscia_invio, braccio=braccio_invio,
                registra_cm=registra_cm_check,
                invia_garmin=invia_a_garmin_check
            )
            aggiorna_analisi_dopo_inserimento("Aggiorno peso/misure e ricalcolo analisi...")
            st.session_state["messaggio_aggiornamento"] = f"Salvato ({in_peso_uni:.2f} kg). {msg_g}"
            st.rerun()

        parti_confronto = []
        if confronto_peso.get("peso_ieri_kg") is not None:
            var_txt = f" ({confronto_peso['variazione_peso_vs_ieri_kg']:+.2f} kg)" if confronto_peso.get("variazione_peso_vs_ieri_kg") is not None else ""
            parti_confronto.append(f"Ieri ({confronto_peso['data_confronto_ieri']}): {confronto_peso['peso_ieri_kg']:.2f} kg{var_txt}")
        if isinstance(stima_24h, dict):
            parti_confronto.append(
                f"Stima 24h: {stima_24h['peso_previsto_domani_kg']:.2f} kg ({stima_24h['variazione_stimata_24h_kg']:+.2f} kg)"
            )
        if confronto_peso.get("variazione_addome_cm") is not None:
            parti_confronto.append(f"Addome: {confronto_peso['variazione_addome_cm']:+.2f} cm")
        if confronto_peso.get("peso_previsto_ieri_sera_kg") is not None:
            parti_confronto.append(confronto_peso["esito_previsione_ieri_sera"])
        if modello_stress_peso.get("campioni_verificati", 0) > 0:
            parti_confronto.append(f"Apprendimento stress-peso: {modello_stress_peso['campioni_verificati']} gg verificati")
        if parti_confronto:
            st.caption(" • ".join(parti_confronto))

        # =========================================================
        # 3. HUAWEI MANUALE
        # =========================================================
        with st.container(border=True):
            st.markdown(
                f'<div class="huawei-panel-marker"></div>'
                f'<div class="panel-header-row">'
                f'<span class="panel-title-huawei">Huawei Manuale (Opzionale)</span>'
                f'<span class="panel-pill-huawei">{"HW: " + str(calorie_hw_eff) + " kcal • Stress HW: " + (str(stress_hw_ultimo_val) if stress_hw_ultimo_val is not None else "-") if hw_attivo else "Nessun dato Huawei oggi"}</span>'
                f'</div>',
                unsafe_allow_html=True
            )
            with st.form("form_solo_huawei", clear_on_submit=False):
                c_hw1, c_hw2 = st.columns(2)
                with c_hw1:
                    in_calorie_hw = st.number_input(
                        "Calorie Huawei (kcal)",
                        min_value=0,
                        max_value=15000,
                        value=calorie_hw_eff,
                        step=1,
                        key="input_calorie_solo_huawei"
                    )
                with c_hw2:
                    in_stress_hw = st.number_input(
                        "Stress Huawei (1-100)",
                        min_value=1,
                        max_value=100,
                        value=stress_hw_input_default,
                        step=1,
                        key="input_stress_solo_huawei"
                    )
                includi_stress_hw = st.checkbox(
                    "Registra stress Huawei",
                    value=bool(hw_attivo and stress_hw_ultimo_val is not None)
                )
                salva_hw = st.form_submit_button("Salva Dati Huawei", type="primary")

            if salva_hw:
                cal_da_salvare = int(in_calorie_hw) if int(in_calorie_hw) > 0 else None
                stress_da_salvare = int(in_stress_hw) if includi_stress_hw else None
                dati_salvati = salva_solo_dati_huawei(calorie=cal_da_salvare, stress=stress_da_salvare)
                aggiorna_analisi_dopo_inserimento("Registro dati Huawei e ricalcolo analisi...")
                st.session_state["messaggio_aggiornamento"] = (
                    f"Dati Huawei salvati alle {dati_salvati['aggiornato_alle_huawei']}: "
                    f"{str(cal_da_salvare) + ' kcal' if cal_da_salvare else 'senza calorie HW'}"
                    f"{' • Stress HW ' + str(stress_da_salvare) if stress_da_salvare is not None else ''}."
                )
                st.rerun()

        # =========================================================
        # 4. VINO
        # =========================================================
        vino_badge_txt = f"Vino: {vino_pranzo_default}P+{vino_cena_default}C ({(vino_pranzo_default + vino_cena_default) * KCAL_PER_BICCHIERE_VINO} kcal)"
        with st.container(border=True):
            st.markdown(
                f'<div class="vino-panel-marker"></div>'
                f'<div class="panel-header-row">'
                f'<span class="panel-title-vino">Vino</span>'
                f'<span class="panel-pill-vino">{vino_badge_txt}</span>'
                f'</div>',
                unsafe_allow_html=True
            )
            with st.form("form_solo_vino", clear_on_submit=False):
                c_v1, c_v2 = st.columns(2)
                with c_v1:
                    in_vino_pranzo = st.number_input(
                        "Vino pranzo (bicch.)",
                        min_value=0,
                        max_value=10,
                        value=vino_pranzo_default,
                        step=1,
                        key="input_vino_pranzo_indip"
                    )
                with c_v2:
                    in_vino_cena = st.number_input(
                        "Vino cena (bicch.)",
                        min_value=0,
                        max_value=10,
                        value=vino_cena_default,
                        step=1,
                        key="input_vino_cena_indip"
                    )
                salva_vino = st.form_submit_button("Salva Bicchieri di Vino", type="primary")

            if salva_vino:
                salva_solo_vino(vino_pranzo=in_vino_pranzo, vino_cena=in_vino_cena)
                aggiorna_analisi_dopo_inserimento("Aggiorno conteggio vino senza toccare lo stress...")
                st.session_state["messaggio_aggiornamento"] = (
                    f"Vino aggiornato: {int(in_vino_pranzo)} pranzo + {int(in_vino_cena)} cena."
                )
                st.rerun()

        # =========================================================
        # 5. BILANCIO CALORIE & OBIETTIVO (SOPRA INDICATORI & ANALISI)
        # =========================================================
        render_contatore_dinamico(
            deficit_attuale, calorie_hw_eff, calorie_garmin_oggi,
            hw_attivo=hw_attivo,
            vino_pranzo=vino_pranzo_default, vino_cena=vino_cena_default
        )

        # =========================================================
        # 6. GARMIN CONNECT (SOPRA INDICATORI & ANALISI)
        # =========================================================
        bb_pill_txt = f"{bb_reale}%" if bb_reale is not None else "-"
        with st.container(border=True):
            st.markdown(
                f'<div class="garmin-panel-marker"></div>'
                f'<div class="panel-header-row">'
                f'<span class="panel-title-garmin">Garmin Connect</span>'
                f'<span class="panel-pill-garmin">Attive: {calorie_garmin_oggi} kcal • Battery: {bb_pill_txt} • Stress GM: {stress_gm_val if stress_gm_val is not None else "-"}</span>'
                f'</div>',
                unsafe_allow_html=True
            )
            with st.form("form_garmin_compatto", clear_on_submit=False):
                g_c1, g_c2, g_c3 = st.columns(3)
                with g_c1:
                    st.metric("Calorie Attive GM", f"{calorie_garmin_oggi} kcal")
                with g_c2:
                    st.metric("Body Battery", bb_pill_txt)
                with g_c3:
                    st.metric("Stress GM", f"{stress_gm_val if stress_gm_val is not None else 'N/D'}")

                col_gm1, col_gm2 = st.columns(2)
                with col_gm1:
                    btn_sync_gm = st.form_submit_button("Sincronizza Garmin", type="primary")
                with col_gm2:
                    btn_corse_gm = st.form_submit_button("Storico Corse", type="secondary")

            if btn_sync_gm:
                with st.spinner("Scarico dati da Garmin e aggiorno analisi..."):
                    try:
                        esegui_scarico_e_analisi_oggi(aggiorna_ai=True)
                        st.session_state["messaggio_aggiornamento"] = "Dati Garmin e analisi aggiornati."
                        st.rerun()
                    except Exception as e:
                        st.error(f"Errore di connessione Garmin: {e}")

            if btn_corse_gm:
                with st.spinner("Scarico storico corse da Garmin..."):
                    try:
                        garmin = get_garmin_client()
                        runs_scaricate = get_recent_runs(garmin, max_activities=150)
                        st.session_state['runs'] = runs_scaricate
                        st.session_state["messaggio_aggiornamento"] = f"Trovate {len(runs_scaricate)} corse recenti."
                        st.rerun()
                    except Exception as e:
                        st.error(f"Errore scarico corse: {e}")

        if st.session_state.get('runs'):
            with st.expander("Archivio Corse Garmin", expanded=False):
                runs = st.session_state['runs']

                with st.expander("Tabella confronto mensile"):
                    st.dataframe(build_monthly_summary(runs), use_container_width=True)

                run_options = {}
                for r in runs:
                    d_str = (r.get('startTimeLocal') or '')[:10]
                    km = round(to_float_sicuro(r.get('distance'), 0.0) / 1000.0, 2)
                    nome = r.get('activityName') or 'Corsa'
                    run_options[f"{d_str} - {nome} ({km} km)"] = r

                selected_label = st.selectbox("Seleziona una corsa:", list(run_options.keys()))
                selected_run = run_options[selected_label]

                passo_display = format_passo(selected_run.get('averageSpeed')).replace(" min", "")
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Distanza", f"{round(to_float_sicuro(selected_run.get('distance'), 0.0)/1000.0, 2)} km")
                col2.metric("Passo", passo_display)
                col3.metric("FC Media", f"{selected_run.get('averageHR') if selected_run.get('averageHR') is not None else 'N/D'} bpm")
                col4.metric("Calorie", f"{selected_run.get('calories') if selected_run.get('calories') is not None else 'N/D'} kcal")

                if st.button("Analizza questa corsa", type="secondary"):
                    with st.spinner("Analisi della corsa in corso..."):
                        garmin = get_garmin_client()
                        dati_json = get_clean_run_data(
                            garmin, selected_run, runs,
                            giornata_conclusa=False
                        )
                        st.session_state['dati_json_correnti'] = dati_json
                        st.session_state['ultima_analisi'] = analyze_complete_day(dati_json)
                        st.session_state['risposta_domanda'] = None
                        st.rerun()

        # =========================================================
        # 7. INDICATORI & ANALISI COACH
        # =========================================================
        if is_notte_curr:
            pasto_badge = "Giornata chiusa"
        elif min_tot_now < 14 * 60 + 30:
            pasto_badge = "Focus: Pranzo"
        else:
            pasto_badge = "Focus: Cena"

        st.markdown(
            f'<div class="sec-head">'
            f'<span class="sec-title">Indicatori &amp; Analisi Coach</span>'
            f'<span class="sec-meta">{pasto_badge} • Target 75 kg</span>'
            f'</div>',
            unsafe_allow_html=True
        )

        if not st.session_state.get("ultima_analisi"):
            if st.button("Genera Analisi Coach Ora", type="secondary", key="btn_genera_analisi_rapida"):
                aggiorna_analisi_dopo_inserimento("Genero analisi del dietologo e coach...")
                st.rerun()

        _, led_all, _, box_post_corsa, testo = estrai_led_e_testo(
            st.session_state.get('ultima_analisi') or ""
        )
        col_stress_reale, perc_stress_reale, desc_stress_reale = calcola_stato_stress_energia_reale(
            quadro_stress_oggi, bb_reale
        )
        led_dim = calcola_led_dimagrimento_coerente(
            deficit_attuale, calorie_hw_eff, calorie_garmin_oggi, quadro_stress_oggi, huawei_oggi
        )
        testi_dim = {
            "VERDE": "In linea su calorie, vino e girovita",
            "GIALLO": "Attenzione a bilancio calorico, vino o girovita",
            "ROSSO": "Troppo vino o scostamento netto su girovita/budget"
        }
        testi_all = {
            "VERDE": "Recupero o stimolo adeguato",
            "GIALLO": "Dosare intensita o curare recupero",
            "ROSSO": "Fatica elevata, meglio alleggerire"
        }

        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown('<span class="kpi-equal-row"></span>', unsafe_allow_html=True)
            render_led("Dimagrimento", led_dim, testi_dim[led_dim])
        with c2:
            st.markdown('<span class="kpi-equal-row"></span>', unsafe_allow_html=True)
            render_led("Allenamento", led_all, testi_all[led_all])
        with c3:
            st.markdown('<span class="kpi-equal-row"></span>', unsafe_allow_html=True)
            render_batteria_stress(col_stress_reale, perc_stress_reale, desc_stress_reale)

        if st.session_state.get('salute_oggi'):
            s_oggi = st.session_state['salute_oggi']
            ha_corso = st.session_state.get('corsa_oggi_trovata', False)
            cal_att = to_int_sicuro(s_oggi.get("calorie_attive"), 0)
            kcal_v = (vino_pranzo_default + vino_cena_default) * KCAL_PER_BICCHIERE_VINO
            cal_eff_curr, _, _, _ = calcola_calorie_effettive_giorno(cal_att, calorie_hw_eff, hw_attivo)
            cnt_oggi = calcola_contatore_calorie_e_deficit(deficit_attuale, cal_eff_curr, kcal_v)
            riepilogo_txt = (
                f"{now_it.date().isoformat()} ({now_it.strftime('%H:%M')}) • "
                f"Caricate: {cnt_oggi['calorie_caricate_totali_kcal']} kcal • "
                f"Saldo netto: {cnt_oggi['saldo_rispetto_1600_kcal']:+d} • "
                f"{quadro_stress_oggi['dettaglio_breve']} • "
                f"Corsa oggi: {'Si' if ha_corso else 'No'}"
            )
            st.markdown(f'<div class="badge-info">{riepilogo_txt}</div>', unsafe_allow_html=True)

        if box_post_corsa and box_post_corsa.upper() != "NESSUNO":
            st.markdown(
                f'<div class="box-post-corsa"><b>Post-Corsa Oggi:</b><br>{box_post_corsa}</div>',
                unsafe_allow_html=True
            )

        if testo:
            with st.container(border=True):
                st.markdown(testo)

        # =========================================================
        # 8. INFO UTILI DIMAGRIMENTO & ARCHIVIO MISURE
        # =========================================================
        render_info_dimagrimento(
            confronto_peso, stima_24h, modello_stress_peso,
            deficit_attuale, vino_pranzo_default, vino_cena_default
        )

        with st.expander("Storico misure, grafici, apprendimento stress-peso e backup", expanded=False):
            st.caption("Stima massa grassa indicativa basata su BMI, eta (49 anni) e sesso (166 cm).")
            if modello_stress_peso.get("campioni_verificati", 0) > 0:
                st.info(modello_stress_peso.get("sintesi_apprendimento", ""))
                if modello_stress_peso.get("storico_recente_stress_peso"):
                    st.markdown("**Ultime verifiche sera -> mattino:**")
                    st.dataframe(modello_stress_peso["storico_recente_stress_peso"], use_container_width=True)
            if storico_misure:
                if len(storico_misure) >= 2:
                    dati_peso = {
                        m.get("data"): m.get("peso_kg")
                        for m in sorted(storico_misure, key=lambda x: x.get("data", ""))
                        if m.get("data") and m.get("peso_kg") is not None
                    }
                    if dati_peso:
                        st.markdown("**Peso (kg):**")
                        st.line_chart(dati_peso)

                    dati_addome = {
                        m.get("data"): m.get("addome_cm")
                        for m in sorted(storico_misure, key=lambda x: x.get("data", ""))
                        if m.get("data") and m.get("addome_cm") is not None
                    }
                    if len(dati_addome) >= 2:
                        st.markdown("**Addome (cm):**")
                        st.line_chart(dati_addome)

                st.dataframe(storico_misure[:10], use_container_width=True)
                st.download_button(
                    label="Scarica misure.json",
                    data=json.dumps(storico_misure, indent=2, ensure_ascii=False),
                    file_name="misure.json",
                    mime="application/json"
                )
            else:
                st.caption("Nessuna misurazione salvata finora.")

            file_caricato = st.file_uploader("Ripristina misure.json", type=["json"])
            if file_caricato is not None:
                try:
                    dati_ripristinati = json.load(file_caricato)
                    if isinstance(dati_ripristinati, list):
                        dati_ripristinati.sort(key=lambda x: x.get("data", "") if isinstance(x, dict) else "", reverse=True)
                        st.session_state["storico_misure_mem"] = dati_ripristinati
                        try:
                            with open(MISURE_FILE, "w", encoding="utf-8") as f:
                                json.dump(dati_ripristinati, f, indent=2, ensure_ascii=False)
                        except Exception:
                            pass
                        salva_stato_remoto_gist({"misure": dati_ripristinati})
                        storico_misure = dati_ripristinati
                        aggiorna_analisi_dopo_inserimento("Ripristino misure e aggiorno analisi...")
                        st.session_state["messaggio_aggiornamento"] = "Backup ripristinato."
                        st.rerun()
                    else:
                        st.error("Il file deve contenere una lista di misurazioni.")
                except Exception:
                    st.error("File non valido.")

        # =========================================================
        # 9. CHIEDI AL COACH
        # =========================================================
        st.markdown(
            '<div class="sec-head">'
            '<span class="sec-title">Chiedi al Coach</span>'
            '<span class="sec-meta">Domande rapide</span>'
            '</div>',
            unsafe_allow_html=True
        )
        domanda = st.text_input("Domanda su calorie, vino, girovita, stress o corsa:")
        if st.button("Invia domanda", type="primary"):
            if domanda.strip():
                with st.spinner("Risposta in corso..."):
                    dati_json = st.session_state.get('dati_json_correnti') or costruisci_json_base_minimo()
                    analisi_prec = st.session_state.get('ultima_analisi', 'Nessuna')
                    risp = ask_followup(dati_json, analisi_prec, domanda)
                    st.session_state['risposta_domanda'] = risp
            else:
                st.warning("Scrivi prima una domanda.")

        if st.session_state.get('risposta_domanda'):
            with st.container(border=True):
                st.markdown(st.session_state['risposta_domanda'])

        # =========================================================
        # 10. CHIUSURA GIORNATA + PREVISIONE
        # =========================================================
        if is_notte_curr:
            ora_cl_msg = st.session_state.get('ora_chiusura_giornata') or ""
            domani_str_rif = (now_it.date() + timedelta(days=1)).isoformat()
            prev_chiusura = st.session_state.get("previsione_chiusura_corrente") or {}
            prev_map_all = carica_previsioni_peso()
            prev_domani_obj = prev_chiusura if prev_chiusura.get("data_bersaglio") == domani_str_rif else (prev_map_all.get(domani_str_rif) or {})
            peso_prev_dom = to_float_sicuro(prev_domani_obj.get("peso_previsto_kg"), None)
            var_prev_dom = to_float_sicuro(prev_domani_obj.get("variazione_stimata_24h_kg"), None)

            if peso_prev_dom is not None:
                var_part = f" ({var_prev_dom:+.2f} kg)" if var_prev_dom is not None else ""
                stringa_prev_chiusura = (
                    f"Chiusura giornata alle {ora_cl_msg} — Previsione peso per domani ({domani_str_rif}): "
                    f"{peso_prev_dom:.2f} kg{var_part}"
                )
            else:
                stringa_prev_chiusura = (
                    f"Chiusura giornata alle {ora_cl_msg} — Previsione peso per domani ({domani_str_rif}): non disponibile"
                )

            st.markdown(
                f'<div class="box-chiusura-previsione">{stringa_prev_chiusura}</div>',
                unsafe_allow_html=True
            )

        col_fg1, col_fg2 = st.columns(2)
        with col_fg1:
            if st.button(
                "Chiudi Giornata",
                type="primary" if not is_notte_curr else "secondary",
                key="btn_chiudi_giornata_fondo"
            ):
                with st.spinner("Chiudo la giornata e calcolo il peso previsto per domattina..."):
                    try:
                        chiudi_giornata_ora()
                        st.rerun()
                    except Exception as e:
                        st.session_state['giornata_conclusa'] = False
                        st.session_state['ora_chiusura_giornata'] = None
                        st.error(f"Errore nella chiusura giornata: {e}")
        with col_fg2:
            if st.button(
                "Annulla Giornata",
                type="primary" if is_notte_curr else "secondary",
                key="btn_annulla_giornata_fondo"
            ):
                if is_notte_curr:
                    try:
                        annulla_fine_giornata()
                        st.rerun()
                    except Exception as e:
                        st.error(f"Errore nell'annullamento chiusura giornata: {e}")
                else:
                    st.info("La giornata non e attualmente chiusa.")

    except Exception as e:
        st.error(f"Errore imprevisto nell'app: {e}")
        st.code(traceback.format_exc())


avvia_app()
