import json
from datetime import date
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Registro Giornaliero", layout="wide")

DATA_FILE = Path("registro_giornaliero.json")


def load_records() -> dict:
    if not DATA_FILE.exists():
        return {}
    try:
        content = DATA_FILE.read_text(encoding="utf-8").strip()
        if not content:
            return {}
        data = json.loads(content)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def save_records(records: dict) -> None:
    DATA_FILE.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def merge_day_record(existing: dict | None, new_values: dict) -> dict:
    prev = existing or {
        "data": new_values["data"],
        "peso_kg": None,
        "vino_bicchieri": 0,
        "calorie_kcal": None,
        "note": "",
    }

    peso_nuovo = new_values["peso_kg"]
    vino_nuovo = new_values["vino_bicchieri"]
    kcal_nuove = new_values["calorie_kcal"]
    nota_nuova = (new_values["note"] or "").strip()

    return {
        "data": new_values["data"],
        "peso_kg": peso_nuovo if peso_nuovo is not None else prev.get("peso_kg"),
        "vino_bicchieri": max(0, int(vino_nuovo if vino_nuovo is not None else prev.get("vino_bicchieri", 0))),
        "calorie_kcal": kcal_nuove if kcal_nuove is not None else prev.get("calorie_kcal"),
        "note": nota_nuova if nota_nuova != "" else (prev.get("note") or ""),
    }


def build_unified_dataframe(records: dict, active_row: dict) -> pd.DataFrame:
    rows = []

    # Prima riga: inserimento / aggiornamento del giorno selezionato
    rows.append({
        "Stato": "Inserimento / Aggiorna",
        "Data": active_row["data"],
        "Peso (kg)": active_row["peso_kg"],
        "Bicchieri di vino": active_row["vino_bicchieri"],
        "Calorie (kcal)": active_row["calorie_kcal"],
        "Note": active_row["note"],
    })

    # Righe storiche ordinate dalla data più recente
    for d_key in sorted(records.keys(), reverse=True):
        rec = records[d_key]
        rows.append({
            "Stato": "Salvato",
            "Data": rec.get("data", d_key),
            "Peso (kg)": rec.get("peso_kg"),
            "Bicchieri di vino": rec.get("vino_bicchieri", 0),
            "Calorie (kcal)": rec.get("calorie_kcal"),
            "Note": rec.get("note", ""),
        })

    return pd.DataFrame(rows)


st.title("Registro giornaliero — Tabella unica")
st.caption(
    "Salva il peso al mattino, poi a cena aggiorna i bicchieri di vino sulla stessa data con l'unico pulsante Salva."
)

records = load_records()

col_data, col_peso, col_vino, col_kcal, col_nota, col_btn = st.columns([1.3, 1.1, 1.3, 1.2, 2.2, 1.1])

with col_data:
    selected_date = st.date_input("Data", value=date.today(), key="inp_data")

date_str = selected_date.isoformat()
saved_today = records.get(date_str, {})

with col_peso:
    default_peso = float(saved_today["peso_kg"]) if saved_today.get("peso_kg") is not None else None
    peso_input = st.number_input(
        "Peso (kg)",
        min_value=0.0,
        max_value=300.0,
        step=0.1,
        value=default_peso,
        placeholder="es. 76.5",
        key=f"peso_{date_str}",
    )

with col_vino:
    default_vino = int(saved_today.get("vino_bicchieri", 0) or 0)
    vino_input = st.number_input(
        "Bicchieri di vino",
        min_value=0,
        max_value=30,
        step=1,
        value=default_vino,
        key=f"vino_{date_str}",
    )

with col_kcal:
    default_kcal = int(saved_today["calorie_kcal"]) if saved_today.get("calorie_kcal") is not None else None
    kcal_input = st.number_input(
        "Calorie (kcal)",
        min_value=0,
        max_value=15000,
        step=10,
        value=default_kcal,
        placeholder="es. 1800",
        key=f"kcal_{date_str}",
    )

with col_nota:
    default_nota = str(saved_today.get("note", "") or "")
    nota_input = st.text_input(
        "Note",
        value=default_nota,
        placeholder="es. Mattina peso / Cena vino",
        key=f"nota_{date_str}",
    )

with col_btn:
    st.markdown("<br>", unsafe_allow_html=True)
    save_clicked = st.button("Salva", type="primary", use_container_width=True)

if save_clicked:
    updated_day = merge_day_record(
        records.get(date_str),
        {
            "data": date_str,
            "peso_kg": peso_input,
            "vino_bicchieri": vino_input,
            "calorie_kcal": kcal_input,
            "note": nota_input,
        },
    )
    records[date_str] = updated_day
    save_records(records)
    st.success(
        f"Salvato il {date_str} — Peso: {updated_day['peso_kg'] if updated_day['peso_kg'] is not None else '—'} kg | "
        f"Vino: {updated_day['vino_bicchieri']} bicchieri."
    )
    st.rerun()

active_preview = {
    "data": date_str,
    "peso_kg": peso_input if peso_input is not None else saved_today.get("peso_kg"),
    "vino_bicchieri": vino_input if vino_input is not None else saved_today.get("vino_bicchieri", 0),
    "calorie_kcal": kcal_input if kcal_input is not None else saved_today.get("calorie_kcal"),
    "note": nota_input if nota_input.strip() != "" else saved_today.get("note", ""),
}

df_unica = build_unified_dataframe(records, active_preview)
st.dataframe(df_unica, use_container_width=True, hide_index=True)
