<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Registro Giornaliero</title>
  <style>
    :root {
      --bg: #f4f6f9;
      --card: #ffffff;
      --text: #1e293b;
      --muted: #64748b;
      --primary: #2563eb;
      --primary-hover: #1d4ed8;
      --border: #cbd5e1;
      --success-bg: #dcfce7;
      --success-text: #166534;
    }

    * {
      box-sizing: border-box;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
    }

    body {
      margin: 0;
      padding: 20px;
      background: var(--bg);
      color: var(--text);
    }

    .container {
      max-width: 1100px;
      margin: 0 auto;
      background: var(--card);
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
    }

    h1 {
      margin: 0 0 6px;
      font-size: 1.4rem;
    }

    .subtitle {
      margin: 0 0 18px;
      color: var(--muted);
      font-size: 0.92rem;
    }

    .table-wrap {
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 8px;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      min-width: 780px;
    }

    th, td {
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: middle;
    }

    th {
      background: #f8fafc;
      font-size: 0.85rem;
      font-weight: 600;
      color: #334155;
    }

    .input-row td {
      background: #eff6ff;
    }

    input[type="date"],
    input[type="number"],
    input[type="text"] {
      width: 100%;
      padding: 7px 9px;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: 0.92rem;
      background: #fff;
      color: var(--text);
    }

    .wine-box {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .wine-box input {
      width: 68px;
      text-align: center;
    }

    .btn-mini {
      padding: 5px 9px;
      border: 1px solid var(--border);
      background: #fff;
      border-radius: 6px;
      cursor: pointer;
      font-weight: 600;
    }

    .btn-mini:hover {
      background: #f1f5f9;
    }

    .btn-save {
      background: var(--primary);
      color: #fff;
      border: none;
      padding: 9px 16px;
      border-radius: 7px;
      font-size: 0.92rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }

    .btn-save:hover {
      background: var(--primary-hover);
    }

    .btn-del {
      background: transparent;
      color: #dc2626;
      border: 1px solid #fecaca;
      padding: 5px 9px;
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.82rem;
    }

    .btn-del:hover {
      background: #fef2f2;
    }

    .status {
      margin-top: 12px;
      padding: 9px 12px;
      border-radius: 7px;
      font-size: 0.88rem;
      display: none;
    }

    .status.ok {
      display: block;
      background: var(--success-bg);
      color: var(--success-text);
    }
  </style>
</head>
<body>
  <div class="container">
    <h1>Registro giornaliero unico</h1>
    <p class="subtitle">
      Salva il peso al mattino e aggiorna i bicchieri di vino a cena sulla stessa data: i dati del giorno restano conservati.
    </p>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th style="width: 150px;">Data</th>
            <th style="width: 120px;">Peso (kg)</th>
            <th style="width: 170px;">Bicchieri di vino</th>
            <th style="width: 130px;">Calorie (kcal)</th>
            <th>Note</th>
            <th style="width: 110px;">Azione</th>
          </tr>
        </thead>
        <tbody>
          <!-- Riga unica di inserimento / aggiornamento -->
          <tr class="input-row">
            <td><input type="date" id="f-date" /></td>
            <td><input type="number" id="f-weight" step="0.1" min="0" placeholder="es. 76.5" /></td>
            <td>
              <div class="wine-box">
                <button type="button" class="btn-mini" id="wine-minus" title="Togli 1">-</button>
                <input type="number" id="f-wine" step="1" min="0" value="0" />
                <button type="button" class="btn-mini" id="wine-plus" title="Aggiungi 1">+</button>
              </div>
            </td>
            <td><input type="number" id="f-kcal" step="1" min="0" placeholder="es. 1850" /></td>
            <td><input type="text" id="f-notes" placeholder="es. Cena, allenamento..." /></td>
            <td><button type="button" class="btn-save" id="btn-save">Salva</button></td>
          </tr>
        </tbody>
        <tbody id="history-body">
          <!-- Righe salvate -->
        </tbody>
      </table>
    </div>

    <div id="status-msg" class="status"></div>
  </div>

  <script>
    const STORAGE_KEY = "registro_giornaliero_unico_v1";

    const elDate = document.getElementById("f-date");
    const elWeight = document.getElementById("f-weight");
    const elWine = document.getElementById("f-wine");
    const elKcal = document.getElementById("f-kcal");
    const elNotes = document.getElementById("f-notes");
    const btnSave = document.getElementById("btn-save");
    const btnMinus = document.getElementById("wine-minus");
    const btnPlus = document.getElementById("wine-plus");
    const historyBody = document.getElementById("history-body");
    const statusMsg = document.getElementById("status-msg");

    function todayISO() {
      const now = new Date();
      const y = now.getFullYear();
      const m = String(now.getMonth() + 1).padStart(2, "0");
      const d = String(now.getDate()).padStart(2, "0");
      return `${y}-${m}-${d}`;
    }

    function loadRecords() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        return raw ? JSON.parse(raw) : {};
      } catch {
        return {};
      }
    }

    function saveRecords(records) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(records));
    }

    function showStatus(text) {
      statusMsg.textContent = text;
      statusMsg.className = "status ok";
    }

    // Carica nella riga di input i dati già salvati per la data scelta
    function fillFormForDate(dateStr) {
      const records = loadRecords();
      const rec = records[dateStr];
      if (rec) {
        elWeight.value = rec.weight ?? "";
        elWine.value = rec.wine ?? 0;
        elKcal.value = rec.kcal ?? "";
        elNotes.value = rec.notes ?? "";
      } else {
        elWeight.value = "";
        elWine.value = 0;
        elKcal.value = "";
        elNotes.value = "";
      }
    }

    function renderTable() {
      const records = loadRecords();
      const dates = Object.keys(records).sort((a, b) => b.localeCompare(a));

      historyBody.innerHTML = "";
      if (dates.length === 0) {
        historyBody.innerHTML = `
          <tr>
            <td colspan="6" style="color:#64748b; text-align:center; padding:18px;">
              Nessun dato salvato ancora. Inserisci i valori sopra e clicca su <strong>Salva</strong>.
            </td>
          </tr>
        `;
        return;
      }

      for (const dateStr of dates) {
        const r = records[dateStr];
        const tr = document.createElement("tr");
        tr.style.cursor = "pointer";
        tr.title = "Clicca per caricare e aggiornare questa data";

        tr.innerHTML = `
          <td><strong>${dateStr}</strong></td>
          <td>${r.weight !== "" && r.weight !== null && r.weight !== undefined ? `${r.weight} kg` : "-"}</td>
          <td>🍷 ${r.wine ?? 0}</td>
          <td>${r.kcal !== "" && r.kcal !== null && r.kcal !== undefined ? `${r.kcal} kcal` : "-"}</td>
          <td>${escapeHtml(r.notes || "-")}</td>
          <td><button type="button" class="btn-del" data-del="${dateStr}">Elimina</button></td>
        `;

        tr.addEventListener("click", (e) => {
          if (e.target.matches("[data-del]")) return;
          elDate.value = dateStr;
          fillFormForDate(dateStr);
          showStatus(`Caricati i dati del ${dateStr} per la modifica.`);
        });

        tr.querySelector("[data-del]").addEventListener("click", (e) => {
          e.stopPropagation();
          const updated = loadRecords();
          delete updated[dateStr];
          saveRecords(updated);
          renderTable();
          if (elDate.value === dateStr) fillFormForDate(dateStr);
          showStatus(`Eliminato il registro del ${dateStr}.`);
        });

        historyBody.appendChild(tr);
      }
    }

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    btnMinus.addEventListener("click", () => {
      const current = parseInt(elWine.value || "0", 10);
      elWine.value = Math.max(0, current - 1);
    });

    btnPlus.addEventListener("click", () => {
      const current = parseInt(elWine.value || "0", 10);
      elWine.value = Math.max(0, current + 1);
    });

    elDate.addEventListener("change", () => {
      fillFormForDate(elDate.value || todayISO());
    });

    // Unico pulsante Salva: unisce i nuovi valori con quelli già salvati nella stessa giornata
    btnSave.addEventListener("click", () => {
      const dateStr = elDate.value || todayISO();
      const records = loadRecords();
      const existing = records[dateStr] || {
        date: dateStr,
        weight: "",
        wine: 0,
        kcal: "",
        notes: ""
      };

      const weightVal = elWeight.value.trim() === "" ? existing.weight : parseFloat(elWeight.value);
      const wineVal = elWine.value.trim() === "" ? (existing.wine ?? 0) : Math.max(0, parseInt(elWine.value, 10));
      const kcalVal = elKcal.value.trim() === "" ? existing.kcal : parseInt(elKcal.value, 10);
      const notesVal = elNotes.value.trim() === "" ? existing.notes : elNotes.value.trim();

      records[dateStr] = {
        date: dateStr,
        weight: Number.isNaN(weightVal) ? "" : weightVal,
        wine: Number.isNaN(wineVal) ? 0 : wineVal,
        kcal: Number.isNaN(kcalVal) ? "" : kcalVal,
        notes: notesVal
      };

      saveRecords(records);
      renderTable();
      fillFormForDate(dateStr);
      showStatus(`Salvato per il ${dateStr}: Peso ${records[dateStr].weight || "-"} kg · Vino ${records[dateStr].wine} bicchieri.`);
    });

    // Inizializzazione
    elDate.value = todayISO();
    fillFormForDate(elDate.value);
    renderTable();
  </script>
</body>
</html>
