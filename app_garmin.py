from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st

ROME_TZ = ZoneInfo("Europe/Rome")


def ora_roma_adesso() -> str:
    return datetime.now(ROME_TZ).strftime("%H:%M")


def calcola_quadro_stress_huawei(rilevazioni_stress_huawei: list) -> dict:
    """
    Gestisce esclusivamente i valori di stress provenienti da Huawei Health.
    Poiché l'app Huawei calcola già la media aggiornata, restituisce l'ultimo
    valore inviato nella giornata (quello cronologicamente più recente).
    """
    if not rilevazioni_stress_huawei:
        return {
            "fonte": "huawei",
            "stress_huawei_attivo": None,
            "ultimo_valore": None,
            "ultimo_orario": None,
            "totale_rilevazioni": 0,
            "cronologia": [],
        }

    normalizzate = []
    for item in rilevazioni_stress_huawei:
        if isinstance(item, dict):
            ora = item.get("ora") or item.get("timestamp") or ""
            val = item.get("valore")
        else:
            ora, val = item

        if val is not None:
            normalizzate.append((str(ora), int(val)))

    if not normalizzate:
        return {
            "fonte": "huawei",
            "stress_huawei_attivo": None,
            "ultimo_valore": None,
            "ultimo_orario": None,
            "totale_rilevazioni": 0,
            "cronologia": [],
        }

    normalizzate.sort(key=lambda x: x[0])
    ultimo_orario, ultimo_valore = normalizzate[-1]

    return {
        "fonte": "huawei",
        "stress_huawei_attivo": ultimo_valore,
        "ultimo_valore": ultimo_valore,
        "ultimo_orario": ultimo_orario,
        "totale_rilevazioni": len(normalizzate),
        "cronologia": normalizzate,
    }


def inizializza_stato() -> None:
    if "cena_effettuata" not in st.session_state:
        st.session_state.cena_effettuata = False
    if "ora_cena" not in st.session_state:
        st.session_state.ora_cena = None
    if "storico_stress_huawei" not in st.session_state:
        st.session_state.storico_stress_huawei = []
    if "ultimo_sinc_garmin" not in st.session_state:
        st.session_state.ultimo_sinc_garmin = None
    if "dati_garmin" not in st.session_state:
        st.session_state.dati_garmin = {
            "passi": None,
            "calorie_attive": None,
            "sonno_ore": None,
            "ritmo_ultima_corsa": None,
        }
    if "misure_salvate" not in st.session_state:
        st.session_state.misure_salvate = {}


def registra_cena_adesso() -> None:
    st.session_state.cena_effettuata = True
    st.session_state.ora_cena = ora_roma_adesso()


def annulla_cena() -> None:
    st.session_state.cena_effettuata = False
    st.session_state.ora_cena = None


def sincronizza_garmin_placeholder() -> None:
    """
    Aggancia qui la tua chiamata reale a Garmin Connect se necessario.
    """
    st.session_state.ultimo_sinc_garmin = ora_roma_adesso()


def main() -> None:
    st.set_page_config(page_title="Monitoraggio Garmin & Huawei", layout="centered")
    inizializza_stato()

    st.title("Monitoraggio Quotidiano")
    st.caption("Profilo: 49 anni • 166 cm • Obiettivo: riduzione girovita e peso • Max 1600 kcal • Zero carne bianca")

    # --- 1. CENA ---
    st.subheader("Cena")
    col_cena1, col_cena2 = st.columns(2)
    with col_cena1:
        st.button("Ho Cenato", on_click=registra_cena_adesso, use_container_width=True)
    with col_cena2:
        st.button("Annulla Cena", on_click=annulla_cena, use_container_width=True)

    if st.session_state.cena_effettuata:
        st.success(f"Cena registrata alle {st.session_state.ora_cena} (Europe/Rome)")
    else:
        st.info("Cena non ancora registrata (cena_effettuata = False, ora_cena = None)")

    st.divider()

    # --- 2. PESO E MISURE (INCLUSA COSCIA, IN CM) ---
    st.subheader("Peso e Misure")
    with st.form("form_peso_misure"):
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            peso_kg = st.number_input("Peso (kg)", min_value=40.0, max_value=200.0, step=0.1, value=None, placeholder="es. 78.5")
            girovita_cm = st.number_input("Girovita (cm)", min_value=50.0, max_value=180.0, step=0.5, value=None, placeholder="cm")
        with col_m2:
            coscia_cm = st.number_input("Coscia (cm)", min_value=30.0, max_value=120.0, step=0.5, value=None, placeholder="cm")
            fianchi_cm = st.number_input("Fianchi (cm)", min_value=50.0, max_value=180.0, step=0.5, value=None, placeholder="cm")

        salva_misure = st.form_submit_button("Salva peso e misure")
        if salva_misure:
            st.session_state.misure_salvate = {
                "ora": ora_roma_adesso(),
                "peso_kg": peso_kg,
                "girovita_cm": girovita_cm,
                "coscia_cm": coscia_cm,
                "fianchi_cm": fianchi_cm,
            }
            st.success(f"Misure aggiornate alle {st.session_state.misure_salvate['ora']}")

    # --- 3. HUAWEI HEALTH (STRESS HUAWEI, CALORIE, VINO) ---
    st.subheader("Dati Huawei Health")
    with st.form("form_huawei"):
        col_h1, col_h2, col_h3 = st.columns(3)
        with col_h1:
            stress_huawei_input = st.number_input(
                "Stress Huawei (media app)",
                min_value=1,
                max_value=100,
                step=1,
                value=None,
                placeholder="1–100",
            )
        with col_h2:
            calorie_huawei = st.number_input(
                "Calorie Huawei (kcal)",
                min_value=0,
                max_value=6000,
                step=10,
                value=None,
                placeholder="kcal",
            )
        with col_h3:
            bicchieri_vino = st.number_input(
                "Bicchieri di vino (~100 kcal/cad.)",
                min_value=0,
                max_value=10,
                step=1,
                value=0,
            )

        salva_huawei = st.form_submit_button("Registra dati Huawei")
        if salva_huawei and stress_huawei_input is not None:
            st.session_state.storico_stress_huawei.append(
                (ora_roma_adesso(), int(stress_huawei_input))
            )
            st.success(f"Stress Huawei ({int(stress_huawei_input)}) registrato alle {ora_roma_adesso()}")

    quadro_stress_huawei = calcola_quadro_stress_huawei(st.session_state.storico_stress_huawei)
    if quadro_stress_huawei["stress_huawei_attivo"] is not None:
        st.metric(
            label="Stress Huawei attivo (ultimo valore inviato)",
            value=f"{quadro_stress_huawei['stress_huawei_attivo']}",
            delta=f"Ultimo invio: {quadro_stress_huawei['ultimo_orario']}",
        )
    else:
        st.caption("Nessun valore di stress Huawei inserito oggi.")

    kcal_vino = int(bicchieri_vino) * 100
    if kcal_vino > 0:
        st.warning(f"Vino conteggiato: {int(bicchieri_vino)} bicchieri = {kcal_vino} kcal (attenzione a ritenzione/girovita e qualità del sonno).")

    st.divider()

    # --- 4. SINCRONIZZAZIONE GARMIN ---
    st.subheader("Garmin Connect")
    st.button("Sincronizza Garmin", on_click=sincronizza_garmin_placeholder, use_container_width=True)
    if st.session_state.ultimo_sinc_garmin:
        st.caption(f"Ultima sincronizzazione Garmin: {st.session_state.ultimo_sinc_garmin}")
    else:
        st.caption("Sincronizzazione Garmin non ancora eseguita in questa sessione.")


if __name__ == "__main__":
    main()
