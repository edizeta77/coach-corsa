
def get_fitatu_today_data():
    risultato = {
        "attivo": False,
        "errore": None,
        "calorie_mangiate_kcal": 0,
        "carboidrati_g": "N/D",
        "proteine_g": "N/D",
        "grassi_g": "N/D",
        "calorie_attivita_fitatu_kcal": 0,
        "peso_fitatu_kg": None,
        "misure_fitatu": {}
    }

    if not FITATU_LIB_DISPONIBILE:
        risultato["errore"] = (
            "Libreria fitatu-api non installata. "
            "Controlla requirements.txt."
        )
        return risultato

    if not FITATU_EMAIL or not FITATU_PASSWORD:
        risultato["errore"] = (
            "Credenziali Fitatu mancanti nei Secrets."
        )
        return risultato

    api = None

    try:
        from datetime import date
        from fitatu_api import FitatuApiClient

        api = FitatuApiClient()
        api.login(FITATU_EMAIL, FITATU_PASSWORD)

        user_id = api.auth.fitatu_user_id
        oggi = get_now_italia().date()

        # Lettura del diario giornaliero
        giorno = api.planner.get_day(user_id, oggi)

        if not isinstance(giorno, dict):
            raise ValueError(
                "Fitatu non ha restituito un diario valido."
            )

        calorie = 0.0
        carboidrati = 0.0
        proteine = 0.0
        grassi = 0.0
        calorie_attivita = 0.0

        macro_disponibili = False

        piano = giorno.get("dietPlan", {})

        for nome_pasto, pasto in piano.items():
            if not isinstance(pasto, dict):
                continue

            alimenti = pasto.get("items", [])

            for alimento in alimenti:
                if not isinstance(alimento, dict):
                    continue

                calorie += float(alimento.get("energy") or 0)

                if any(
                    k in alimento
                    for k in ("carbohydrate", "protein", "fat")
                ):
                    macro_disponibili = True

                carboidrati += float(
                    alimento.get("carbohydrate") or 0
                )
                proteine += float(
                    alimento.get("protein") or 0
                )
                grassi += float(
                    alimento.get("fat") or 0
                )

        # Lettura delle attività registrate direttamente su Fitatu
        for attivita in giorno.get("activities", []):
            if isinstance(attivita, dict):
                calorie_attivita += float(
                    attivita.get("energy") or 0
                )

        risultato["calorie_mangiate_kcal"] = round(calorie)
        risultato["calorie_attivita_fitatu_kcal"] = round(
            calorie_attivita
        )

        if macro_disponibili:
            risultato["carboidrati_g"] = round(carboidrati, 1)
            risultato["proteine_g"] = round(proteine, 1)
            risultato["grassi_g"] = round(grassi, 1)

        risultato["attivo"] = True

        # Lettura del peso: da verificare rispetto alla versione
        # installata della libreria.
        try:
            storico_peso = api.measurements.get_weight_history(
                user_id,
                oggi,
                oggi
            )
            risultato["peso_fitatu_kg"] = storico_peso
        except Exception as e:
            risultato["errore_peso"] = str(e)

    except Exception as e:
        risultato["errore"] = (
            f"{type(e).__name__}: {str(e)}"
        )

    finally:
        if api is not None:
            try:
                api.close()
            except Exception:
                pass

    return risultato
