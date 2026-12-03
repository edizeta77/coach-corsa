from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo
import streamlit as st

# ==============================================================================
# COSTANTI DI CONFIGURAZIONE
# ==============================================================================
FUSO_ORARIO_ROMA = ZoneInfo("Europe/Rome")
LIMITE_KCAL_GIORNALIERO = 1600
KCAL_PER_BICCHIERE_VINO = 100
SOGLIA_STRESS_MODERATO = 45
SOGLIA_STRESS_ALTO = 70


# ==============================================================================
# FUNZIONI DI UTILITÀ TEMPORALE
# ==============================================================================
def data_oggi_roma() -> str:
    """Restituisce la data odierna nel fuso orario Europe/Rome (YYYY-MM-DD)."""
    return datetime.now(FUSO_ORARIO_ROMA).strftime("%Y-%m-%d")


def ora_roma_adesso() -> str:
    """Restituisce l'orario attuale nel fuso orario Europe/Rome (HH:MM)."""
    return datetime.now(FUSO_ORARIO_ROMA).strftime("%H:%M")


# ==============================================================================
# LOGICA STRESS HUAWEI (ESCLUSIVAMENTE HUAWEI -> ULTIMO VALORE INVIATO)
# ==============================================================================
def calcola_quadro_stress_huawei(rilevazioni_stress_huawei: list[Any]) -> dict[str, Any]:
    """
    Gestisce esclusivamente i valori di stress provenienti dall'app Huawei Health.
    Poiché l'app Huawei calcola già la media aggiornata, prende sempre l'ultimo
    valore inviato nella giornata (quello cronologicamente più recente) e non
    esegue medie tra invii successivi.
    """
    if not rilevazioni_stress_huawei:
        return {
            "fonte": "huawei",
            "stress_huawei_attivo": None,
            "ultimo_valore": None,
            "ultimo_orario": None,
            "livello": "nessun_dato",
            "totale_invii": 0,
            "cronologia": [],
        }

    rilevazioni_valide: list[tuple[str, int]] = []
    for elemento in rilevazioni_stress_huawei:
        if isinstance(elemento, dict):
            ora_str = str(elemento.get("ora") or elemento.get("timestamp") or "00:00")
            valore_grezzo = elemento.get("valore")
        elif isinstance(elemento, (tuple, list)) and len(elemento) >= 2:
            ora_str = str(elemento[0] or "00:00")
            valore_grezzo = elemento[1]
        else:
            continue

        if valore_grezzo is not None:
            valore_int = max(1, min(100, int(valore_grezzo)))
            rilevazioni_valide.append((ora_str, valore_int))

    if not rilevazioni_valide:
        return {
            "fonte": "huawei",
            "stress_huawei_attivo": None,
            "ultimo_valore": None,
            "ultimo_orario": None,
            "livello": "nessun_dato",
            "totale_invii": 0,
            "cronologia": [],
        }

    rilevazioni_ordinate = sorted(rilevazioni_valide, key=lambda item: item[0])
    ultimo_orario, ultimo_valore = rilevazioni_ordinate[-1]

    if ultimo_valore >= SOGLIA_STRESS_ALTO:
        livello = "alto"
    elif ultimo_valore >= SOGLIA_STRESS_MODERATO:
        livello = "moderato"
    else:
        livello = "basso_o_normale"

    return {
        "fonte": "huawei",
        "stress_huawei_attivo": ultimo_valore,
        "ultimo_valore": ultimo_valore,
        "ultimo_orario": ultimo_orario,
        "livello": livello,
        "totale_invii": len(rilevazioni_ordinate),
        "cronologia": rilevazioni_ordinate,
    }


# ==============================================================================
# GESTIONE STATO DI SESSIONE STREAMLIT
# ==============================================================================
def inizializza_stato_sessione() -> None:
    """Inizializza tutte le chiavi necessarie in st.session_state."""
    if "data_riferimento" not in st.session_state:
        st.session_state.data_riferimento = data_oggi_roma()

    # Stato cena: impostato solo tramite clic esplicito su 'Ho Cenato' o 'Annulla Cena'
    if "cena_effettuata" not in st.session_state:
        st.session_state.cena_effettuata = False
    if "ora_cena" not in st.session_state:
        st.session_state.ora_cena = None

    # Stato peso e misure corporee (in kg e cm, inclusa coscia)
    if "misure_salvate" not in st.session_state:
        st.session_state.misure_salvate = {
            "ora_aggiornamento": None,
            "peso_kg": None,
            "girovita_cm": None,
            "coscia_cm": None,
            "fianchi_cm": None,
        }

    # Stato Huawei Health (stress ultimo valore inviato, calorie, bicchieri di vino)
    if "storico_stress_huawei" not in st.session_state:
        st.session_state.storico_stress_huawei = []
    if "calorie_huawei" not in st.session_state:
        st.session_state.calorie_huawei = None
    if "bicchieri_vino" not in st.session_state:
        st.session_state.bicchieri_vino = 0
    if "ultimo_aggiornamento_huawei" not in st.session_state:
        st.session_state.ultimo_aggiornamento_huawei = None

    # Stato sincronizzazione Garmin Connect
    if "ultimo_sinc_garmin" not in st.session_state:
        st.session_state.ultimo_sinc_garmin = None
    if "dati_garmin" not in st.session_state:
        st.session_state.dati_garmin = {
            "passi": None,
            "calorie_attive": None,
            "sonno_ore": None,
            "ritmo_ultima_corsa": None,
            "fc_riposo": None,
        }


# ==============================================================================
# CALLBACK AZIONI CENA E GARMIN
# ==============================================================================
def callback_ho_cenato() -> None:
    """Registra l'orario esatto del clic in fuso orario Europe/Rome."""
    st.session_state.cena_effettuata = True
    st.session_state.ora_cena = ora_roma_adesso()


def callback_annulla_cena() -> None:
    """Annulla la registrazione della cena e azzera l'orario."""
    st.session_state.cena_effettuata = False
    st.session_state.ora_cena = None


def callback_sincronizza_garmin() -> None:
    """
    Aggancia qui la tua integrazione reale con Garmin Connect (es. garminconnect).
    Aggiorna l'orario di ultima sincronizzazione.
    """
    st.session_state.ultimo_sinc_garmin = ora_roma_adesso()


# ==============================================================================
# SEZIONI DELL'INTERFACCIA UTENTE
# ==============================================================================
def render_intestazione() -> None:
    """Mostra titolo, data operativa e promemoria sintetico dei parametri."""
    st.title("Monitoraggio Quotidiano — Garmin & Huawei")
    st.caption(
        f"Data: {st.session_state.data_riferimento} (Europe/Rome) • "
        f"49 anni • 166 cm • Obiettivo: riduzione girovita e peso • "
        f" tetto {LIMITE_KCAL_GIORNALIERO} kcal • Zero carne bianca"
    )


def render_sezione_cena() -> None:
    """Renderizza i pulsanti dedicati per la cena."""
    st.subheader("1. Cena")
    st.write(
        "Premi **Ho Cenato** nel momento in cui ceni per salvare l'orario esatto del clic. "
        "Se non premi nulla, resta non registrata (`False` / `None`)."
    )

    col_sinistra, col_destra = st.columns(2)
    with col_sinistra:
        st.button(
            "Ho Cenato",
            key="btn_ho_cenato",
            on_click=callback_ho_cenato,
            use_container_width=True,
        )
    with col_destra:
        st.button(
            "Annulla Cena",
            key="btn_annulla_cena",
            on_click=callback_annulla_cena,
            use_container_width=True,
        )

    if st.session_state.cena_effettuata:
        st.success(f"Cena registrata alle **{st.session_state.ora_cena}** (ora del clic).")
    else:
        st.info("Cena non registrata (`cena_effettuata = False`, `ora_cena = None`).")


def render_sezione_peso_e_misure() -> None:
    """Renderizza il form unificato per peso (kg) e misure corporee (cm), inclusa coscia."""
    st.subheader("2. Peso e Misure (cm)")
    misure = st.session_state.misure_salvate

    with st.form(key="form_peso_e_misure"):
        col_1, col_2 = st.columns(2)
        with col_1:
            peso_input = st.number_input(
                "Peso (kg)",
                min_value=40.0,
                max_value=200.0,
                step=0.1,
                value=misure.get("peso_kg"),
                placeholder="es. 78.4",
            )
            girovita_input = st.number_input(
                "Girovita (cm)",
                min_value=50.0,
                max_value=180.0,
                step=0.5,
                value=misure.get("girovita_cm"),
                placeholder="es. 92.0",
            )
        with col_2:
            coscia_input = st.number_input(
                "Coscia (cm)",
                min_value=30.0,
                max_value=120.0,
                step=0.5,
                value=misure.get("coscia_cm"),
                placeholder="es. 56.0",
            )
            fianchi_input = st.number_input(
                "Fianchi (cm)",
                min_value=50.0,
                max_value=180.0,
                step=0.5,
                value=misure.get("fianchi_cm"),
                placeholder="es. 98.0",
            )

        invia_misure = st.form_submit_button("Salva peso e misure")
        if invia_misure:
            ora_salvataggio = ora_roma_adesso()
            st.session_state.misure_salvate = {
                "ora_aggiornamento": ora_salvataggio,
                "peso_kg": peso_input,
                "girovita_cm": girovita_input,
                "coscia_cm": coscia_input,
                "fianchi_cm": fianchi_input,
            }
            st.success(f"Peso e misure salvati alle **{ora_salvataggio}**.")

    if misure.get("ora_aggiornamento"):
        st.caption(
            f"Ultimo aggiornamento misure ({misure['ora_aggiornamento']}): "
            f"Peso: {misure.get('peso_kg')} kg | "
            f"Girovita: {misure.get('girovita_cm')} cm | "
            f"Coscia: {misure.get('coscia_cm')} cm | "
            f"Fianchi: {misure.get('fianchi_cm')} cm"
        )


def render_sezione_huawei() -> tuple[dict[str, Any], int]:
    """
    Renderizza il form Huawei Health (stress come ultimo valore inviato per Huawei,
    calorie e bicchieri di vino a ~100 kcal ciascuno).
    Restituisce il quadro stress Huawei e le kcal del vino.
    """
    st.subheader("3. Huawei Health (Stress, Calorie e Vino)")
    st.caption(
        "Per Huawei Health viene considerato l'ultimo valore inviato nella giornata "
        "(poiché l'app Huawei calcola già la media aggiornata)."
    )

    with st.form(key="form_dati_huawei"):
        col_h1, col_h2, col_h3 = st.columns(3)
        with col_h1:
            stress_huawei_val = st.number_input(
                "Stress Huawei (1–100)",
                min_value=1,
                max_value=100,
                step=1,
                value=None,
                placeholder="es. 36",
            )
        with col_h2:
            calorie_huawei_val = st.number_input(
                "Calorie Huawei (kcal)",
                min_value=0,
                max_value=6000,
                step=10,
                value=st.session_state.calorie_huawei,
                placeholder="es. 1550",
            )
        with col_h3:
            bicchieri_vino_val = st.number_input(
                "Bicchieri di vino (~100 kcal/cad.)",
                min_value=0,
                max_value=12,
                step=1,
                value=int(st.session_state.bicchieri_vino or 0),
            )

        salva_huawei = st.form_submit_button("Registra dati Huawei")
        if salva_huawei:
            ora_invio = ora_roma_adesso()
            st.session_state.ultimo_aggiornamento_huawei = ora_invio
            st.session_state.calorie_huawei = calorie_huawei_val
            st.session_state.bicchieri_vino = int(bicchieri_vino_val)

            if stress_huawei_val is not None:
                st.session_state.storico_stress_huawei.append(
                    {"ora": ora_invio, "valore": int(stress_huawei_val)}
                )

            st.success(f"Dati Huawei registrati alle **{ora_invio}**.")

    quadro_stress = calcola_quadro_stress_huawei(st.session_state.storico_stress_huawei)
    kcal_vino = int(st.session_state.bicchieri_vino or 0) * KCAL_PER_BICCHIERE_VINO

    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
        st.metric(
            label="Stress Huawei attivo (ultimo invio)",
            value=(
                str(quadro_stress["stress_huawei_attivo"])
                if quadro_stress["stress_huawei_attivo"] is not None
                else "—"
            ),
            delta=(
                f"Alle {quadro_stress['ultimo_orario']}"
                if quadro_stress["ultimo_orario"]
                else "Nessun invio"
            ),
        )
    with col_m2:
        st.metric(
            label="Calorie Huawei",
            value=(
                f"{st.session_state.calorie_huawei} kcal"
                if st.session_state.calorie_huawei is not None
                else "—"
            ),
            delta=f"Limite: {LIMITE_KCAL_GIORNALIERO} kcal",
        )
    with col_m3:
        st.metric(
            label="Vino (stima kcal)",
            value=f"{kcal_vino} kcal",
            delta=f"{int(st.session_state.bicchieri_vino or 0)} bicchieri",
        )

    if quadro_stress["cronologia"]:
        st.caption(f"Cronologia invii stress Huawei oggi: {quadro_stress['cronologia']}")

    if kcal_vino > 0:
        st.warning(
            f"Attenzione: {st.session_state.bicchieri_vino} bicchieri di vino (~{kcal_vino} kcal) "
            "possono incidere su girovita, ritenzione idrica e qualità del sonno."
        )

    return quadro_stress, kcal_vino


def render_sezione_garmin() -> None:
    """Renderizza la sezione dedicata alla sincronizzazione Garmin Connect."""
    st.subheader("4. Garmin Connect")
    st.button(
        "Sincronizza Garmin",
        key="btn_sincronizza_garmin",
        on_click=callback_sincronizza_garmin,
        use_container_width=True,
    )

    if st.session_state.ultimo_sinc_garmin:
        st.caption(f"Ultima sincronizzazione Garmin: **{st.session_state.ultimo_sinc_garmin}**")
    else:
        st.caption("Sincronizzazione Garmin non ancora effettuata in questa sessione.")


def render_riepilogo_json(quadro_stress: dict[str, Any], kcal_vino: int) -> None:
    """Mostra il riepilogo strutturato dello stato corrente della giornata."""
    st.subheader("5. Riepilogo Stato Giornaliero")
    st.json(
        {
            "data_riferimento": st.session_state.data_riferimento,
            "cena": {
                "cena_effettuata": st.session_state.cena_effettuata,
                "ora_cena": st.session_state.ora_cena,
            },
            "misure": st.session_state.misure_salvate,
            "huawei": {
                "ultimo_aggiornamento": st.session_state.ultimo_aggiornamento_huawei,
                "stress": quadro_stress,
                "calorie_kcal": st.session_state.calorie_huawei,
                "bicchieri_vino": st.session_state.bicchieri_vino,
                "kcal_vino_stimate": kcal_vino,
            },
            "garmin": {
                "ultimo_sinc": st.session_state.ultimo_sinc_garmin,
                "dati": st.session_state.dati_garmin,
            },
        }
    )


# ==============================================================================
# ENTRYPOINT APPLICAZIONE
# ==============================================================================
def main() -> None:
    st.set_page_config(
        page_title="Monitoraggio Garmin & Huawei",
        page_icon="⏱️",
        layout="centered",
    )
    inizializza_stato_sessione()
    render_intestazione()
    st.divider()

    render_sezione_cena()
    st.divider()

    render_sezione_peso_e_misure()
    st.divider()

    quadro_stress_huawei, kcal_vino = render_sezione_huawei()
    st.divider()

    render_sezione_garmin()
    st.divider()

    render_riepilogo_json(quadro_stress_huawei, kcal_vino)


if __name__ == "__main__":
    main()
