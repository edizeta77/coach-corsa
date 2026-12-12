<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Tabella Unica - Peso e Bicchieri di Vino</title>
  <style>
    :root {
      --bg: #f1f5f9;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #64748b;
      --accent: #0f766e;
      --accent-hover: #115e59;
      --row-input: #f0fdfa;
      --border: #cbd5e1;
      --ok-bg: #dcfce7;
      --ok-text: #14532d;
    }

    * {
      box-sizing: border-box;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    }

    body {
      margin: 0;
      padding: 20px;
      background: var(--bg);
      color: var(--text);
    }

    .box {
      max-width: 1120px;
      margin: 0 auto;
      background: var(--card);
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06);
    }

    h1 {
      margin: 0 0 6px;
      font-size: 1.35rem;
    }

    .info {
      margin: 0 0 16px;
      color: var(--muted);
      font-size: 0.92rem;
    }

    .table-scroll {
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 8px;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      min-width: 820px;
    }

    th, td {
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: middle;
    }

    th {
      background: #f8fafc;
      font-size: 0.84rem;
      font-weight: 700;
      color: #334155;
    }

    tr.entry-row td {
      background: var(--row-input);
    }

    input[type="date"],
    input[type="number"],
    input[type="text"] {
      width: 100%;
      padding: 7px 9px;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: 0.92rem;
      background: #ffffff;
      color: var(--text);
    }

    .wine-control {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .wine-control input {
      width: 66px;
      text-align: center;
      font-weight: 600;
    }

    .btn-step {
      width: 30px;
      height: 32px;
      border: 1px solid var(--border);
      background: #ffffff;
      border-radius: 6px;
      font-size: 1rem;
      font-weight: 700;
      cursor: pointer;
    }

    .btn-step:hover {
      background: #e2e8f0;
    }

    .btn-save {
      background: var(--accent);
      color: #ffffff;
      border: none;
      padding: 9px 16px;
      border-radius: 7px;
      font-size: 0.92rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }

    .btn-save:hover {
      background: var(--accent-hover);
    }

    .btn-remove {
      background: #ffffff;
      color: #b91c1c;
      border: 1px solid #fecaca;
      padding: 5px 9px;
      border-radius: 6px;
      font-size: 0.82rem;
      cursor: pointer;
    }

    .btn-remove:hover {
      background: #fef2f2;
    }

    .feedback {
      margin-top: 12px;
      padding: 9px 12px;
      border-radius: 7px;
      font-size: 0.88rem;
      background: var(--ok-bg);
      color: var(--ok-text);
      display: none;
    }

    .feedback.visible {
      display: block;
    }
  </style>
</head>
<body>
  <div class="box">
    <h1>Registro giornaliero in tabella unica</h1>
    <p class="info">
      Inserisci il peso al mattino e premi <strong>Salva</strong>. A cena imposta i bicchieri di vino sulla stessa data e premi di nuovo <strong>Salva</strong>: il peso resta memorizzato per tutta la giornata.
    </p>

    <div class="table-scroll">
      <table>
        <thead>
          <tr>
            <th style="width: 155px;">Data</th>
            <th style="width: 125px;">Peso (kg)</th>
            <th style="width: 175px;">Bicchieri di vino</th>
            <th style="width: 135px;">Calorie (kcal)</th>
            <th>Note</th>
            <th style="width: 115px;">Salvataggio</th>
          </tr>
        </thead>
        <tbody>
          <tr class="entry-row">
            <td><input type="date" id="inp-date" /></td>
            <td><input type="number" id="inp-weight" step="0.1" min="0" placeholder="es. 76.4" /></td>
            <td>
              <div class="wine-control">
                <button type="button" class="btn-step" id="btn-wine-dec" aria-label="Diminuisci bicchieri">-</button>
                <input type="number" id="inp-wine" step="1" min="0" value="0" />
                <button type="button" class="btn-step" id="btn-wine-inc" aria-label="Aumenta bicchieri">+</button>
              </div>
            </td>
            <td><input type="number" id="inp-kcal" step="1" min="0" placeholder="es. 1800" /></td>
            <td><input type="text" id="inp-note" placeholder="es. Mattina peso / Cena vino" /></td>
            <td><button type="button" class="btn-save" id="btn-save">Salva</button></td>
          </tr>
        </tbody>
        <tbody id="saved-rows"></tbody>
      </table>
    </div>

    <div id="feedback" class="feedback"></div>
  </div>

  <script>
    const STORAGE_KEY = "tabella_unica_giornaliera_v2";

    const inpDate = document.getElementById("inp-date");
    const inpWeight = document.getElementById("inp-weight");
    const inpWine = document.getElementById("inp-wine");
    const inpKcal = document.getElementById("inp-kcal");
    const inpNote = document.getElementById("inp-note");
    const btnWineDec = document.getElementById("btn-wine-dec");
    const btnWineInc = document.getElementById("btn-wine-inc");
    const btnSave = document.getElementById("btn-save");
    const savedRows = document.getElementById("saved-rows");
    const feedback = document.getElementById("feedback");

    function getTodayString() {
      const now = new Date();
      const year = now.getFullYear();
      const month = String(now.getMonth() + 1).padStart(2, "0");
      const day = String(now.getDate()).padStart(2, "0");
      return `${year}-${month}-${day}`;
    }

    function readStore() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        const parsed = raw ? JSON.parse(raw) : {};
        return parsed && typeof parsed === "object" ? parsed : {};
      } catch {
        return {};
      }
    }

    function writeStore(data) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    }

    function notify(msg) {
      feedback.textContent = msg;
      feedback.classList.add("visible");
    }

    function escapeText(value) {
      return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function loadDayIntoForm(dateKey) {
      const store = readStore();
      const entry = store[dateKey];
      if (!entry) {
        inpWeight.value = "";
        inpWine.value = 0;
        inpKcal.value = "";
        inpNote.value = "";
        return;
      }
      inpWeight.value = entry.weight !== null && entry.weight !== "" ? entry.weight : "";
      inpWine.value = Number.isFinite(Number(entry.wine)) ? Number(entry.wine) : 0;
      inpKcal.value = entry.kcal !== null && entry.kcal !== "" ? entry.kcal : "";
      inpNote.value = entry.note || "";
    }

    function renderRows() {
      const store = readStore();
      const keys = Object.keys(store).sort((a, b) => b.localeCompare(a));

      savedRows.innerHTML = "";

      if (keys.length === 0) {
        savedRows.innerHTML = `
          <tr>
            <td colspan="6" style="text-align:center; color:#64748b; padding:18px;">
              Nessun giorno salvato. Compila la riga in alto e premi <strong>Salva</strong>.
            </td>
          </tr>
        `;
        return;
      }

      for (const dateKey of keys) {
        const item = store[dateKey];
        const tr = document.createElement("tr");
        tr.style.cursor = "pointer";
        tr.title = "Clicca per caricare questa data e aggiornarla";

        const weightText = item.weight !== null && item.weight !== "" ? `${item.weight} kg` : "—";
        const wineCount = Number.isFinite(Number(item.wine)) ? Number(item.wine) : 0;
        const kcalText = item.kcal !== null && item.kcal !== "" ? `${item.kcal} kcal` : "—";
        const noteText = item.note && item.note.trim() !== "" ? escapeText(item.note) : "—";

        tr.innerHTML = `
          <td><strong>${escapeText(dateKey)}</strong></td>
          <td>${escapeText(weightText)}</td>
          <td>🍷 ${wineCount} ${wineCount === 1 ? "bicchiere" : "bicchieri"}</td>
          <td>${escapeText(kcalText)}</td>
          <td>${noteText}</td>
          <td><button type="button" class="btn-remove" data-delete="${escapeText(dateKey)}">Elimina</button></td>
        `;

        tr.addEventListener("click", (event) => {
          if (event.target.closest("[data-delete]")) return;
          inpDate.value = dateKey;
          loadDayIntoForm(dateKey);
          notify(`Caricati i dati del ${dateKey}. Puoi aggiungere vino o modificare i campi e premere Salva.`);
        });

        tr.querySelector("[data-delete]").addEventListener("click", (event) => {
          event.stopPropagation();
          const updated = readStore();
          delete updated[dateKey];
          writeStore(updated);
          renderRows();
          if (inpDate.value === dateKey) {
            loadDayIntoForm(dateKey);
          }
          notify(`Eliminato il salvataggio del ${dateKey}.`);
        });

        savedRows.appendChild(tr);
      }
    }

    function saveCurrentDay() {
      const dateKey = inpDate.value || getTodayString();
      inpDate.value = dateKey;

      const store = readStore();
      const prev = store[dateKey] || {
        date: dateKey,
        weight: "",
        wine: 0,
        kcal: "",
        note: ""
      };

      const rawWeight = inpWeight.value.trim();
      const parsedWeight = rawWeight === "" ? prev.weight : parseFloat(rawWeight);
      const cleanWeight = rawWeight === "" ? prev.weight : (Number.isNaN(parsedWeight) ? "" : parsedWeight);

      const rawWine = inpWine.value.trim();
      const parsedWine = rawWine === "" ? (Number(prev.wine) || 0) : parseInt(rawWine, 10);
      const cleanWine = Number.isNaN(parsedWine) ? 0 : Math.max(0, parsedWine);

      const rawKcal = inpKcal.value.trim();
      const parsedKcal = rawKcal === "" ? prev.kcal : parseInt(rawKcal, 10);
      const cleanKcal = rawKcal === "" ? prev.kcal : (Number.isNaN(parsedKcal) ? "" : Math.max(0, parsedKcal));

      const rawNote = inpNote.value.trim();
      const cleanNote = rawNote === "" ? (prev.note || "") : rawNote;

      store[dateKey] = {
        date: dateKey,
        weight: cleanWeight,
        wine: cleanWine,
        kcal: cleanKcal,
        note: cleanNote
      };

      writeStore(store);
      renderRows();
      loadDayIntoForm(dateKey);

      const wLabel = cleanWeight !== "" && cleanWeight !== null ? `${cleanWeight} kg` : "non inserito";
      notify(`Salvato ${dateKey} — Peso: ${wLabel} | Vino: ${cleanWine} bicchieri.`);
    }

    btnWineDec.addEventListener("click", () => {
      const current = parseInt(inpWine.value || "0", 10);
      inpWine.value = Math.max(0, (Number.isNaN(current) ? 0 : current) - 1);
    });

    btnWineInc.addEventListener("click", () => {
      const current = parseInt(inpWine.value || "0", 10);
      inpWine.value = Math.max(0, (Number.isNaN(current) ? 0 : current) + 1);
    });

    inpDate.addEventListener("change", () => {
      loadDayIntoForm(inpDate.value || getTodayString());
    });

    btnSave.addEventListener("click", saveCurrentDay);

    // Avvio
    inpDate.value = getTodayString();
    loadDayIntoForm(inpDate.value);
    renderRows();
  </script>
</body>
</html>
