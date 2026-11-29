import os
import json
import math
from datetime import date, timedelta
import streamlit as st
from garminconnect import Garmin
from google import genai

st.set_page_config(page_title="Dietologo e Coach Corsa", layout="centered")

# --- BLOCCO DI SICUREZZA ALL'INGRESSO ---
def verifica_accesso():
    if st.session_state.get("autenticato"):
        return True
    st.title("Accesso Riservato")
    pwd = st.text_input("Inserisci la password dell'app:", type="password")
    if st.button("Entra"):
        if pwd == st.secrets["APP_PASSWORD"]:
            st.session_state["autenticato"] = True
            st.rerun()
        else:
            st.error("Password errata.")
    return False

if not verifica_accesso():
    st.stop()

# --- LETTURA CREDENZIALI DALLA CASSAFORTE DI STREAMLIT CLOUD ---
GARMIN_EMAIL = st.secrets["GARMIN_EMAIL"]
GARMIN_PASSWORD = st.secrets["GARMIN_PASSWORD"]
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

SESSION_DIR = ".garmin_session"
MISURE_FILE = "misure.json"

PROFILO_UTENTE = """
- Sesso ed eta: Uomo, 49 anni
- Altezza: 166 cm
- Obiettivo primario: Dimagrimento e riduzione del girovita (controllo cortisolo).
- Obiettivo secondario: Miglioramento graduale del passo.
- Preferenze alimentari: Non mangia carne bianca (pollo, tacchino, coniglio).
"""

st.title("Dietologo e Coach Corsa - Garmin + Gemini")

# --- GESTIONE STORICO MISURE CORPOREE ---
def carica_misure():
    if "storico_misure_mem" in st.session_state:
        return st.session_state["storico_misure_mem"]
    if os.path.exists(MISURE_FILE):
        try:
            with open(MISURE_FILE, "r", encoding="utf-8") as f:
                dati = json.load(f)
                st.session_state["storico_misure_mem"] = dati
                return dati
        except Exception:
            return []
    return []

def calcola_massa_grassa(addome_cm, collo_cm, altezza_cm=166):
    try:
        diff = addome_cm - collo_cm
        if diff <= 0:
            return "N/D"
        bf = (
            495 / (
                1.0324
                - 0.19077 * math.log10(diff)
                + 0.15456 * math.log10(altezza_cm)
            )
            - 450
        )
        return round(bf, 1)
    except Exception:
        return "N/D"

def salva_misura(peso, addome, vita, collo):
    storico = carica_misure()
    massa_grassa = calcola_massa_grassa(addome, collo, 166)
    nuovo_record = {
        "data": date.today().isoformat(),
        "peso_kg": round(peso, 1),
        "addome_cm": round(addome, 1),
        "vita_cm": round(vita, 1),
        "collo_cm": round(collo, 1),
        "massa_grassa_stima_perc": massa_grassa
    }
    storico = [m for m in storico if m.get("data") != nuovo_record["data"]]
    storico.append(nuovo_record)
    storico.sort(key=lambda x: x["data"], reverse=True)
    st.session_state["storico_misure_mem"] = storico
    try:
        with open(MISURE_FILE, "w", encoding="utf-8") as f:
            json.dump(storico, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return storico

# --- SEZIONE MISURE CORPOREE NELL'INTERFACCIA ---
storico_misure = carica_misure()
ultima_misura = storico_misure[0] if storico_misure else {}

with st.expander("Misure Corporee (Peso, Addome, Vita, Collo)", expanded=False):
    c_m1, c_m2 = st.columns(2)
    with c_m1:
        in_peso = st.number_input(
            "Peso (kg)",
            min_value=40.0,
            max_value=150.0,
            value=float(ultima_misura.get("peso_kg", 77.0)),
            step=0.1
        )
        in_addome = st.number_input(
            "Addome / Ombelico (cm)",
            min_value=50.0,
            max_value=160.0,
            value=float(ultima_misura.get("addome_cm", 90.0)),
            step=0.5
        )
    with c_m2:
        in_vita = st.number_input(
            "Vita stretta (cm)",
            min_value=50.0,
            max_value=160.0,
            value=float(ultima_misura.get("vita_cm", 86.0)),
            step=0.5
        )
        in_collo = st.number_input(
            "Collo (cm)",
            min_value=25.0,
            max_value=60.0,
            value=float(ultima_misura.get("collo_cm", 39.0)),
            step=0.5
        )

    if st.button("Salva misure di oggi"):
        storico_misure = salva_misura(in_peso, in_addome, in_vita, in_collo)
        st.success("Misure salvate!")

    if storico_misure:
        st.markdown("**Storico misurazioni:**")
        st.table(storico_misure[:10])
        st.download_button(
            label="Scarica backup misure (misure.json)",
            data=json.dumps(storico_misure, indent=2, ensure_ascii=False),
            file_name="misure.json",
            mime="application/json"
        )

    file_caricato = st.file_uploader(
        "Ripristina backup misure (misure.json)", type=["json"]
    )
    if file_caricato is not None:
        try:
            dati_ripristinati = json.load(file_caricato)
            st.session_state["storico_misure_mem"] = dati_ripristinati
            storico_misure = dati_ripristinati
            st.success("Backup misure ripristinato con successo!")
        except Exception:
            st.error("File non valido.")

# --- GESTIONE CONNESSIONE GARMIN ---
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

def get_recent_runs(client, limit=60):
    activities = client.get_activities(0, limit)
    out = []
    for act in activities:
        if act.get('activityType', {}).get('typeKey') == 'running':
            out.append(act)
    return out

def get_daily_wellness(client, data_str):
    dati = {"data": data_str}
    try:
        summary = client.get_user_summary(data_str)
        dati["passi_totali"] = summary.get("totalSteps", 0)
        dati["obiettivo_passi"] = summary.get("dailyStepGoal", 0)
        dati["calorie_attive"] = summary.get("activeKilocalories", 0)
        dati["fc_riposo_bpm"] = summary.get("restingHeartRate", "N/D")
        dati["stress_medio"] = summary.get("averageStressLevel", "N/D")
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
            dati["sonno_profondo_min"] = round(
                (dto.get("deepSleepSeconds", 0) or 0) / 60
            )
            dati["sonno_rem_min"] = round(
                (dto.get("remSleepSeconds", 0) or 0) / 60
            )
            scores = dto.get("sleepScores", {})
            overall = scores.get("overall", {})
            dati["punteggio_sonno"] = overall.get("value", "N/D")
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
    except Exception:
        pass

    return dati

def get_last_7_days_steps(client):
    oggi = date.today()
    storico = []
    for i in range(7):
        giorno = (oggi - timedelta(days=i)).isoformat()
        try:
            s = client.get_user_summary(giorno)
            storico.append({
                "data": giorno,
                "passi": s.get("totalSteps", 0),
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
        fc_media = (
            round(m["somma_fc"] / m["conteggio_fc"])
            if m["conteggio_fc"] > 0 else "N/D"
        )
        vel_media = (
            m["somma_vel"] / m["conteggio_vel"]
            if m["conteggio_vel"] > 0 else 0
        )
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

def build_today_only_json(salute_oggi, passi_7gg, all_runs):
    pacchetto = {
        "data_odierna": date.today().isoformat(),
        "tipo_analisi": "Solo giornata di oggi (passi, stress, sonno, recupero)",
        "salute_sonno_hrv_oggi": salute_oggi,
        "ultimi_7_giorni_passi_e_stress": passi_7gg,
        "confronto_mensile_corse": build_monthly_summary(all_runs),
        "storico_misure_corporee": carica_misure()[:10]
    }
    return json.dumps(pacchetto, ensure_ascii=False)

def get_clean_run_data(client, run_summary, all_runs):
    act_id = run_summary.get('activityId')
    data_corsa = run_summary.get('startTimeLocal', '')[:10]

    corsa_pulita = {
        "nome": run_summary.get('activityName', 'Corsa'),
        "data": data_corsa,
        "distanza_km": round(run_summary.get('distance', 0) / 1000, 2),
        "durata_minuti": round(run_summary.get('duration', 0) / 60, 1),
        "passo_medio": format_passo(run_summary.get('averageSpeed', 0)),
        "fc_media_bpm": run_summary.get('averageHR', 'N/D'),
        "fc_max_bpm": run_summary.get('maxHR', 'N/D'),
        "calorie_corsa": run_summary.get('calories', 'N/D'),
        "cadenza_media": round(
            run_summary.get('averageRunningCadenceInStepsPerMinute', 0)
        ),
        "potenza_media_watt": run_summary.get('avgPower', 'N/D'),
        "lunghezza_passo_cm": run_summary.get('avgStrideLength', 'N/D'),
        "oscillazione_verticale_cm": run_summary.get(
            'avgVerticalOscillation', 'N/D'
        ),
        "tempo_contatto_suolo_ms": run_summary.get(
            'avgGroundContactTime', 'N/D'
        ),
        "impatto_aerobico": run_summary.get('aerobicTrainingEffect', 'N/D'),
        "impatto_anaerobico": run_summary.get('anaerobicTrainingEffect', 'N/D'),
        "vo2_max_stimato": run_summary.get('vO2MaxValue', 'N/D'),
        "dislivello_m": round(run_summary.get('elevationGain', 0))
    }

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

    pacchetto = {
        "data_odierna": date.today().isoformat(),
        "corsa_da_analizzare": corsa_pulita,
        "parziali_km": parziali_puliti,
        "zone_cardiache_minuti": zone_pulite,
        "salute_sonno_hrv_giorno_corsa": get_daily_wellness(client, data_corsa),
        "ultimi_7_giorni_passi_e_stress": get_last_7_days_steps(client),
        "confronto_mensile_corse": build_monthly_summary(all_runs),
        "storico_misure_corporee": carica_misure()[:10]
    }
    return json.dumps(pacchetto, ensure_ascii=False)

def call_gemini_with_fallback(prompt):
    client_ai = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options={'timeout': 20000}
    )
    modelli = [
        "gemini-3-flash-preview",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite"
    ]
    ultimo_errore = ""
    for nome_modello in modelli:
        try:
            response = client_ai.models.generate_content(
                model=nome_modello,
                contents=prompt,
            )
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

def render_termometro_stress(colore, descrizione):
    mappa = {
        "VERDE": ("#22c55e", "#166534", "30%"),
        "GIALLO": ("#eab308", "#854d0e", "62%"),
        "ROSSO": ("#ef4444", "#991b1b", "95%")
    }
    luce, bordo, livello = mappa.get(
        colore.upper(), ("#9ca3af", "#4b5563", "50%")
    )
    box = (
        f'<div style="border:2px solid {bordo};border-radius:10px;'
        f'padding:12px;height:100%;">'
        f'<div style="display:flex;align-items:center;gap:8px;'
        f'margin-bottom:6px;">'
        f'<div style="width:14px;height:14px;min-width:14px;'
        f'border-radius:50%;background:{luce};box-shadow:0 0 8px {luce};">'
        f'</div><b>Termometro Stress</b></div>'
        f'<div style="width:100%;height:12px;background:#e5e7eb;'
        f'border-radius:999px;overflow:hidden;border:1px solid {bordo};'
        f'margin-bottom:6px;">'
        f'<div style="width:{livello};height:100%;background:{luce};'
        f'border-radius:999px;"></div></div>'
        f'<span style="font-size:13px;">{descrizione}</span></div>'
    )
    st.markdown(box, unsafe_allow_html=True)

def estrai_led_e_testo(risposta_grezza):
    led_dim = "GIALLO"
    led_all = "GIALLO"
    term_stress = "GIALLO"
    righe_pulite = []
    for riga in risposta_grezza.splitlines():
        riga_up = riga.strip().upper()
        if riga_up.startswith("LED_DIMAGRIMENTO:"):
            val = riga_up.split(":", 1)[1].strip()
            if "VERDE" in val:
                led_dim = "VERDE"
            elif "ROSSO" in val:
                led_dim = "ROSSO"
            else:
                led_dim = "GIALLO"
        elif riga_up.startswith("LED_ALLENAMENTO:"):
            val = riga_up.split(":", 1)[1].strip()
            if "VERDE" in val:
                led_all = "VERDE"
            elif "ROSSO" in val:
                led_all = "ROSSO"
            else:
                led_all = "GIALLO"
        elif riga_up.startswith("TERMOMETRO_STRESS:"):
            val = riga_up.split(":", 1)[1].strip()
            if "VERDE" in val:
                term_stress = "VERDE"
            elif "ROSSO" in val:
                term_stress = "ROSSO"
            else:
                term_stress = "GIALLO"
        else:
            righe_pulite.append(riga)
    return led_dim, led_all, term_stress, "\n".join(righe_pulite).strip()

def analyze_today_wellness(dati_json):
    prompt = (
        "Agisci esplicitamente come un esperto dietologo sportivo e coach "
        "di corsa.\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n"
        "Usa un linguaggio semplice, diretto e concreto, senza termini tecnici.\n\n"
        "L'atleta oggi NON ha selezionato una corsa ma vuole valutare la "
        "giornata di oggi (passi quotidiani, calorie attive, stress medio, "
        "FC a riposo, sonno/HRV se presenti, andamento ultimi 7 giorni e "
        "misure corporee):\n"
        f"{dati_json}\n\n"
        "PRIME TRE RIGHE OBBLIGATORIE (scegli solo VERDE, GIALLO o ROSSO):\n"
        "LED_DIMAGRIMENTO: [VERDE se i passi di oggi e il movimento "
        "aiutano il dimagrimento, GIALLO se nella media, ROSSO se pochi "
        "passi o troppo stress]\n"
        "LED_ALLENAMENTO: [VERDE se il recupero muscolare/cardiaco oggi e "
        "ottimo per preparare la prossima corsa, GIALLO se discreto, ROSSO "
        "se serve ancora riposo]\n"
        "TERMOMETRO_STRESS: [VERDE se stress basso e buon recupero, GIALLO "
        "se stress medio, ROSSO se stress alto nella giornata con rischio "
        "cortisolo]\n\n"
        "Subito dopo, rispondi in 3 punti brevi e chiari:\n"
        "1. **Bilancio di oggi (Passi e Dimagrimento):** Valuta i passi "
        "fatti oggi rispetto al suo obiettivo di perdere pancia e allo "
        "storico degli ultimi 7 giorni.\n"
        "2. **Livello di Stress e Recupero:** Commenta lo stress giornaliero, "
        "la frequenza cardiaca a riposo ed eventuali dati notturni.\n"
        "3. **Consiglio pratico per stasera e per la prossima corsa:** "
        "Indica cosa mangiare/fare stasera per abbassare il cortisolo (no "
        "carne bianca) e se e pronto per correre domani o deve riposare."
    )
    return call_gemini_with_fallback(prompt)

def analyze_run(dati_json):
    prompt = (
        "Agisci esplicitamente come un esperto dietologo sportivo e coach "
        "di corsa.\n"
        f"Profilo atleta:\n{PROFILO_UTENTE}\n"
        "Usa un linguaggio semplice, diretto e concreto, senza termini tecnici.\n\n"
        "Dati completi (corsa attuale, dinamiche, passi, sonno, HRV, stress, "
        "prontezza allenamento, riepilogo mensile e misure corporee):\n"
        f"{dati_json}\n\n"
        "PRIME TRE RIGHE OBBLIGATORIE (scegli solo VERDE, GIALLO o ROSSO):\n"
        "LED_DIMAGRIMENTO: [VERDE se giornata positiva per dimagrire tra "
        "corsa, passi e recupero, GIALLO se a meta, ROSSO se negativa o "
        "rischio cortisolo]\n"
        "LED_ALLENAMENTO: [VERDE se allenamento positivo per i 49 anni, "
        "GIALLO se a meta, ROSSO se scarso o troppo tassante]\n"
        "TERMOMETRO_STRESS: [VERDE se stai recuperando bene tra corsa "
        "controllata e stress/sonno/HRV giornalieri bassi, GIALLO se stress "
        "medio o sforzo moderato, ROSSO se stress alto nella corsa e/o nella "
        "giornata con rischio accumulo cortisolo]\n\n"
        "Subito dopo, scrivi l'analisi seguendo rigorosamente questi 4 punti:\n\n"
        "1. **Verdetto sulla giornata (Positiva o Negativa):**\n"
        "Dichiara subito se la giornata nel complesso (sommando corsa, passi "
        "quotidiani e, se presenti, sonno/HRV/stress) e stata POSITIVA o "
        "NEGATIVA sia per il dimagrimento che per l'allenamento.\n\n"
        "2. **Confronto Mensile, Misure Corporee e Dimagrimento (Dietologo):**\n"
        "Incrocia le misure corporee (peso, addome, vita, stima massa grassa) "
        "con il confronto mensile delle corse (km, calorie, passo a parita di "
        "battiti). Analizza i minuti nelle zone cardiache (rischio cortisolo), "
        "i passi degli ultimi 7 giorni e gli eventuali dati notturni (sonno, "
        "HRV, stress, Body Battery; se sono N/D perche non indossato di notte, "
        "non criticare ma ricorda brevemente quanto saranno utili).\n\n"
        "3. **Consigli per il recupero e alimentazione:**\n"
        "Spiega come recuperare al meglio (idratazione, riposo, gestione "
        "cortisolo e alimentazione mirata al dimagrimento ricordando che non "
        "mangia carne bianca).\n\n"
        "4. **Piano per la prossima corsa (Data e Ritmo):**\n"
        "Indica chiaramente:\n"
        "- **Quando andare a correre di nuovo:** fornisci la data esatta "
        "lasciando i giusti giorni di recupero.\n"
        "- **Che ritmo avere:** indica il passo consigliato (in min/km) e la "
        "fascia di frequenza cardiaca (in bpm) da mantenere nella prossima "
        "uscita per dimagrire e migliorare senza sovraccaricare."
    )
    return call_gemini_with_fallback(prompt)

def ask_followup(dati_json, prima_analisi, domanda):
    prompt = (
        "Sei un esperto dietologo sportivo e coach di corsa.\n"
        f"Atleta:\n{PROFILO_UTENTE}\n"
        "Rispondi in modo semplice e diretto, senza termini tecnici.\n"
        f"Dati completi:\n{dati_json}\n"
        f"Analisi precedente (se presente):\n{prima_analisi}\n"
        f"Domanda dell'atleta: {domanda}"
    )
    return call_gemini_with_fallback(prompt)

if st.button("Scarica corse (ultimi mesi) e dati salute da Garmin"):
    with st.spinner("Scarico corse, passi, sonno, HRV e stress da Garmin..."):
        try:
            garmin = get_garmin_client()
            runs_scaricate = get_recent_runs(garmin, limit=60)
            salute_oggi = get_daily_wellness(garmin, date.today().isoformat())
            passi_7gg = get_last_7_days_steps(garmin)

            st.session_state['runs'] = runs_scaricate
            st.session_state['salute_oggi'] = salute_oggi
            st.session_state['passi_7gg'] = passi_7gg
            st.session_state['ultima_analisi'] = None
            st.session_state['risposta_domanda'] = None
            st.session_state['dati_json_correnti'] = build_today_only_json(
                salute_oggi, passi_7gg, runs_scaricate
            )
            st.success("Dati Garmin aggiornati!")
        except Exception as e:
            st.error(f"Errore di connessione: {e}")

if st.session_state.get('salute_oggi'):
    s_oggi = st.session_state['salute_oggi']
    st.info(
        f"Oggi -> Passi: {s_oggi.get('passi_totali', 'N/D')} | "
        f"FC Riposo: {s_oggi.get('fc_riposo_bpm', 'N/D')} bpm | "
        f"Stress: {s_oggi.get('stress_medio', 'N/D')} | "
        f"Sonno: {s_oggi.get('ore_sonno_totali', 'N/D')} ore | "
        f"HRV Notte: {s_oggi.get('hrv_media_notte', 'N/D')}"
    )

    if st.button("Analizza giornata di oggi (Passi, Stress e Recupero)"):
        with st.spinner("Analisi della giornata di oggi in corso..."):
            dati_oggi_json = build_today_only_json(
                s_oggi,
                st.session_state.get('passi_7gg', []),
                st.session_state.get('runs', [])
            )
            st.session_state['dati_json_correnti'] = dati_oggi_json
            st.session_state['ultima_analisi'] = analyze_today_wellness(
                dati_oggi_json
            )
            st.session_state['risposta_domanda'] = None

if st.session_state.get('runs'):
    runs = st.session_state['runs']

    with st.expander("Vedi tabella confronto mensile"):
        tabella_mesi = build_monthly_summary(runs)
        st.table(tabella_mesi)

    run_options = {}
    for r in runs:
        d_str = r['startTimeLocal'][:10]
        km = round(r['distance'] / 1000, 2)
        label = f"{d_str} - {r['activityName']} ({km} km)"
        run_options[label] = r

    selected_label = st.selectbox("Seleziona una corsa:", list(run_options.keys()))
    selected_run = run_options[selected_label]

    if st.session_state.get('corsa_corrente') != selected_label:
        st.session_state['corsa_corrente'] = selected_label
        st.session_state['ultima_analisi'] = None
        st.session_state['risposta_domanda'] = None

    passo_display = format_passo(selected_run.get('averageSpeed', 0)).replace(" min", "")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Distanza", f"{round(selected_run['distance']/1000, 2)} km")
    col2.metric("Passo Medio", passo_display)
    col3.metric("FC Media", f"{selected_run.get('averageHR', 'N/D')} bpm")
    col4.metric("Calorie", f"{selected_run.get('calories', 'N/D')} kcal")

    if st.button("Analizza giornata, corsa, misure e confronto mensile"):
        with st.spinner("Analisi completa in corso..."):
            garmin = get_garmin_client()
            dati_json = get_clean_run_data(garmin, selected_run, runs)
            st.session_state['dati_json_correnti'] = dati_json
            st.session_state['ultima_analisi'] = analyze_run(dati_json)
            st.session_state['risposta_domanda'] = None

if st.session_state.get('ultima_analisi'):
    led_dim, led_all, term_stress, testo = estrai_led_e_testo(
        st.session_state['ultima_analisi']
    )
    st.markdown("### Risultato dell'analisi")

    testi_dim = {
        "VERDE": "Giornata positiva per dimagrire",
        "GIALLO": "Giornata discreta (a meta)",
        "ROSSO": "Negativa / Rischio cortisolo"
    }
    testi_all = {
        "VERDE": "Allenamento positivo",
        "GIALLO": "Allenamento a meta",
        "ROSSO": "Allenamento negativo"
    }
    testi_stress = {
        "VERDE": "Stai recuperando bene",
        "GIALLO": "Stress medio",
        "ROSSO": "Stress alto (corsa e giornata)"
    }

    c1, c2, c3 = st.columns(3)
    with c1:
        render_led("Dimagrimento", led_dim, testi_dim[led_dim])
    with c2:
        render_led("Allenamento", led_all, testi_all[led_all])
    with c3:
        render_termometro_stress(term_stress, testi_stress[term_stress])

    st.markdown("")
    st.write(testo)

# --- CHAT SEMPRE DISPONIBILE DOPO LA SINCRONIZZAZIONE ---
if st.session_state.get('salute_oggi') or st.session_state.get('runs'):
    st.markdown("---")
    st.markdown("### Fai una domanda al Dietologo / Coach")
    domanda = st.text_input(
        "Chiedi qualsiasi cosa su passi, stress, alimentazione o corsa:"
    )
    if st.button("Invia domanda"):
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
