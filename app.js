

let incidents = [];
let selectedId = null;
let contribChart = null;
let ambulansCount = 2;
let patroliCount = 3;

function showToast(msg) {
  const toast = document.getElementById("toast");
  document.getElementById("toast-msg").textContent = msg;
  toast.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => toast.classList.add("hidden"), 3500);
}

function updateClock() {
  document.getElementById("live-clock").textContent =
    new Date().toLocaleTimeString("id-ID", { hour12: false }) + " WIB";
}
setInterval(updateClock, 1000);
updateClock();

async function fetchIncidents() {
  const res = await fetch("/api/incidents");
  incidents = await res.json();
  incidents.forEach((inc, idx) => {
    if (!inc.statusRespon) {
      inc.statusRespon = inc.status === "Ditangani" ? "Selesai Ditangani" : (idx === 1 ? "Ambulans Menuju Lokasi" : "Menunggu Konfirmasi");
    }
  });
  if (!selectedId && incidents.length > 0) selectedId = incidents[0].id;
  renderAllDashboard();
}

function getPriorityBadgeHtml(pred) {
  if (pred.isFailsafe) {
    return `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-red-600 text-white">KRITIS / FAIL-SAFE</span>`;
  }
  if (pred.rawClass === "Tinggi") return `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-red-600 text-white">KRITIS / TINGGI</span>`;
  if (pred.rawClass === "Sedang") return `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500 text-white">SEDANG</span>`;
  return `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-600 text-white">RINGAN</span>`;
}

function renderIncidentList() {
  const filter = document.getElementById("filter-priority").value;
  const query = (document.getElementById("search-incident").value || "").toLowerCase();
  const tbody = document.getElementById("incident-table-body");
  tbody.innerHTML = "";

  const filtered = incidents.filter(inc => {
    const matchPrio = filter === "ALL" || inc.prediction.rawClass === filter;
    const matchText = !query || inc.lokasi.toLowerCase().includes(query) || inc.id.toLowerCase().includes(query);
    return matchPrio && matchText;
  });

  document.getElementById("incident-count-badge").textContent = `${filtered.length} insiden`;
  document.getElementById("kpi-total").textContent = incidents.filter(i => i.status !== "Ditangani").length;
  document.getElementById("kpi-tinggi").textContent = incidents.filter(i => i.prediction.rawClass === "Tinggi" || i.prediction.isFailsafe).length;
  document.getElementById("kpi-ambulans").textContent = ambulansCount;
  document.getElementById("kpi-patroli").textContent = patroliCount;

  filtered.forEach(inc => {
    const isSel = inc.id === selectedId;
    const tr = document.createElement("tr");
    tr.className = `cursor-pointer transition ${isSel ? "bg-blue-50/90 border-l-4 border-l-blue-900" : "hover:bg-slate-50"}`;
    tr.innerHTML = `
      <td class="py-2.5 px-3">
        <div class="font-mono-num font-bold text-slate-900">#${inc.id}</div>
        <div class="text-[10px] text-slate-500">${inc.waktu} WIB</div>
      </td>
      <td class="py-2.5 px-2">
        <div class="font-bold text-slate-900 max-w-[160px] truncate">${inc.lokasi}</div>
        <div class="text-[10px] text-slate-500">${inc.trafficway}</div>
      </td>
      <td class="py-2.5 px-2 text-slate-700">
        <div>${inc.weather}</div>
        <div class="text-[10px] text-slate-500">${inc.lighting}</div>
      </td>
      <td class="py-2.5 px-2">${getPriorityBadgeHtml(inc.prediction)}</td>
      <td class="py-2.5 px-2 text-[11px] font-medium text-slate-700">${inc.statusRespon || inc.status}</td>
      <td class="py-2.5 px-3 text-right">
        <button class="text-slate-500 hover:text-blue-900 font-bold" title="Pilih Insiden">✎</button>
      </td>
    `;
    tr.addEventListener("click", () => {
      selectedId = inc.id;
      renderAllDashboard();
    });
    tbody.appendChild(tr);
  });
}

function renderDetailPanel(inc) {
  document.getElementById("selected-incident-id").textContent = `#${inc.id}`;
  document.getElementById("detail-location").textContent = inc.lokasi;
  document.getElementById("detail-status-pill").textContent = inc.statusRespon || inc.status;

  document.getElementById("feat-hour").value = inc.hour;
  document.getElementById("feat-day").value = inc.day;
  document.getElementById("feat-month").value = inc.month;
  document.getElementById("feat-weather").value = inc.weather;
  document.getElementById("feat-lighting").value = inc.lighting;
  document.getElementById("feat-trafficway").value = inc.trafficway;
  document.getElementById("feat-alignment").value = inc.alignment;
  document.getElementById("feat-control").value = inc.control;
  document.getElementById("feat-defect").value = inc.defect;
  document.getElementById("feat-intersection").value = String(inc.intersection);
}

function renderPredictionAndActions(pred) {
  const box = document.getElementById("pred-priority-box");
  const lbl = document.getElementById("pred-priority-label");
  const sub = document.getElementById("pred-priority-sub");

  if (pred.isFailsafe) {
    box.className = "rounded-lg border border-red-300 bg-red-50 text-red-900 px-3.5 py-2.5 flex items-center gap-2.5 font-extrabold text-sm";
    lbl.textContent = `NAIK 1 TINGKAT / FAIL-SAFE (Margin: ${pred.diffTinggiSedang.toFixed(2)})`;
    sub.textContent = "Level 1 - Inspeksi Visual CCTV Wajib & Siaga Patroli";
  } else if (pred.rawClass === "Tinggi") {
    box.className = "rounded-lg border border-red-300 bg-red-50 text-red-900 px-3.5 py-2.5 flex items-center gap-2.5 font-extrabold text-sm";
    lbl.textContent = `PRIORITAS TINGGI / HIGH PRIORITY (Skor: ${pred.scores.Tinggi.toFixed(2)})`;
    sub.textContent = "Level 1 - Emergency Dispatch (119 & Blokade 2 Lajur)";
  } else if (pred.rawClass === "Sedang") {
    box.className = "rounded-lg border border-amber-300 bg-amber-50 text-amber-900 px-3.5 py-2.5 flex items-center gap-2.5 font-extrabold text-sm";
    lbl.textContent = `PRIORITAS SEDANG / MEDIUM (Skor: ${pred.scores.Sedang.toFixed(2)})`;
    sub.textContent = "Level 2 - Kirim Mobil Derek & Pengamanan Bahu Jalan";
  } else {
    box.className = "rounded-lg border border-emerald-300 bg-emerald-50 text-emerald-900 px-3.5 py-2.5 flex items-center gap-2.5 font-extrabold text-sm";
    lbl.textContent = `PRIORITAS RENDAH / LOW (Skor: ${pred.scores.Rendah.toFixed(2)})`;
    sub.textContent = "Level 3 - Instruksi Menepi Mandiri & Pantau CCTV";
  }

  // Rationale bullets from top Pocket Algorithm feature contributions
  const ratList = document.getElementById("pred-rationale-list");
  const top3 = pred.contributions.slice(0, 3);
  ratList.innerHTML = top3.map(c => {
    const sign = c.val >= 0 ? "+" : "";
    return `<li>${c.label} (kontribusi bobot: <span class="font-mono-num">${sign}${c.val.toFixed(2)}</span>)</li>`;
  }).join("");

  document.getElementById("score-tinggi").textContent = pred.scores.Tinggi.toFixed(2);
  document.getElementById("score-sedang").textContent = pred.scores.Sedang.toFixed(2);
  document.getElementById("score-rendah").textContent = pred.scores.Rendah.toFixed(2);
  document.getElementById("margin-value").textContent = pred.diffTinggiSedang.toFixed(2);

  const mBadge = document.getElementById("margin-badge");
  if (pred.isFailsafe) {
    mBadge.className = "px-1.5 py-0.5 rounded font-bold text-[10px] bg-red-600 text-white";
    mBadge.textContent = "< 0.35 (Fail-Safe)";
  } else {
    mBadge.className = "px-1.5 py-0.5 rounded font-bold text-[10px] bg-emerald-100 text-emerald-800";
    mBadge.textContent = "≥ 0.35 (Stabil)";
  }

  // Chart Panel 4
  const ctx = document.getElementById("feature-contrib-chart").getContext("2d");
  if (contribChart) contribChart.destroy();
  contribChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels: pred.contributions.map(c => c.label),
      datasets: [{
        data: pred.contributions.map(c => c.val),
        backgroundColor: pred.contributions.map(c => c.val >= 0 ? "rgba(220,38,38,0.85)" : "rgba(37,99,235,0.85)"),
        borderRadius: 4
      }]
    },
    options: { indexAxis: "y", responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
  });

  // Panel 5 Warning / Recommendation
  const recText = document.getElementById("action-recommendation-text");
  const warnBox = document.getElementById("failsafe-warning-box");
  if (pred.isFailsafe) {
    warnBox.className = "border border-dashed border-red-400 bg-red-50 text-red-900 rounded p-2 text-[11px] flex items-center gap-2";
    recText.textContent = "FAIL-SAFE: Selisih skor tipis, wajib konfirmasi CCTV atau kirim patroli PJR!";
  } else if (pred.rawClass === "Tinggi") {
    warnBox.className = "border border-dashed border-red-300 bg-red-50/60 text-red-900 rounded p-2 text-[11px] flex items-center gap-2";
    recText.textContent = "Justifikasi instan terpenuhi: Hubungi 119 & koordinasikan blokade 2 lajur.";
  } else if (pred.rawClass === "Sedang") {
    warnBox.className = "border border-dashed border-amber-300 bg-amber-50 text-amber-900 rounded p-2 text-[11px] flex items-center gap-2";
    recText.textContent = "Kirim mobil Derek & amankan sisi lajur bahu jalan.";
  } else {
    warnBox.className = "border border-dashed border-slate-300 bg-slate-50 text-slate-700 rounded p-2 text-[11px] flex items-center gap-2";
    recText.textContent = "Tidak perlu unit darurat; instruksikan menepi mandiri & pantau CCTV.";
  }
}

function renderAllDashboard() {
  const inc = incidents.find(i => i.id === selectedId) || incidents[0];
  if (!inc) return;
  selectedId = inc.id;
  renderIncidentList();
  renderDetailPanel(inc);
  renderPredictionAndActions(inc.prediction);
}

// Ubah fitur di Form Detail Insiden -> Kirim ke Python /api/predict
document.querySelectorAll(".feat-input").forEach(el => {
  el.addEventListener("change", async () => {
    const inc = incidents.find(i => i.id === selectedId);
    if (!inc) return;
    inc.hour = Number(document.getElementById("feat-hour").value) || 0;
    inc.day = Number(document.getElementById("feat-day").value);
    inc.month = Number(document.getElementById("feat-month").value);
    inc.weather = document.getElementById("feat-weather").value;
    inc.lighting = document.getElementById("feat-lighting").value;
    inc.trafficway = document.getElementById("feat-trafficway").value;
    inc.alignment = document.getElementById("feat-alignment").value;
    inc.control = document.getElementById("feat-control").value;
    inc.defect = document.getElementById("feat-defect").value;
    inc.intersection = Number(document.getElementById("feat-intersection").value);

    const res = await fetch(`/api/incidents/${inc.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        hour: inc.hour,
        day: inc.day,
        month: inc.month,
        weather: inc.weather,
        lighting: inc.lighting,
        trafficway: inc.trafficway,
        alignment: inc.alignment,
        control: inc.control,
        defect: inc.defect,
        intersection: inc.intersection
      })
    });
    const updated = await res.json();
    if (updated && updated.prediction) inc.prediction = updated.prediction;
    renderAllDashboard();
  });
});

document.getElementById("filter-priority").addEventListener("change", renderIncidentList);
document.getElementById("search-incident").addEventListener("input", renderIncidentList);

// 6 Tombol Tindakan Darurat & Dispatch
async function handleDispatch(statusLabel, toastText, incType) {
  const inc = incidents.find(i => i.id === selectedId);
  if (!inc) return;
  inc.statusRespon = statusLabel;
  if (incType === "ambulans") ambulansCount++;
  if (incType === "patroli") patroliCount++;
  if (incType === "selesai") inc.status = "Ditangani";
  renderAllDashboard();
  showToast(`${toastText} (#${inc.id} - ${inc.lokasi})`);
  await fetch(`/api/incidents/${inc.id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status: inc.status, statusRespon: inc.statusRespon })
  });
}
document.getElementById("btn-dispatch-ambulans").addEventListener("click", () => handleDispatch("Ambulans Menuju Lokasi", "Ambulans & Tim Medis dikirim", "ambulans"));
document.getElementById("btn-dispatch-patroli").addEventListener("click", () => handleDispatch("Patroli PJR Dikirim", "Unit Patroli PJR Polantas dikerahkan", "patroli"));
document.getElementById("btn-dispatch-derek").addEventListener("click", () => handleDispatch("Truk Derek Dikirim", "Truk Derek / Rescue menuju lokasi"));
document.getElementById("btn-dispatch-rekayasa").addEventListener("click", () => handleDispatch("Rekayasa Lalin Aktif", "Rekayasa & pengalihan arus diaktifkan"));
document.getElementById("btn-dispatch-damkar").addEventListener("click", () => handleDispatch("Damkar & SAR Dinotifikasi", "Notifikasi Damkar & SAR dikirim"));
document.getElementById("btn-dispatch-selesai").addEventListener("click", () => handleDispatch("Selesai Ditangani", "Insiden ditandai selesai & log direkam", "selesai"));

// Modal Input Laporan Baru -> Kirim ke Python POST /api/incidents
const modal = document.getElementById("input-modal");
document.getElementById("btn-open-input-modal").addEventListener("click", () => {
  const now = new Date();
  document.getElementById("new-hour").value = now.getHours();
  const dayVal = now.getDay() === 0 ? 7 : now.getDay();
  document.getElementById("new-day").value = String(dayVal);
  document.getElementById("form-error-banner").classList.add("hidden");
  modal.classList.remove("hidden");
  modal.classList.add("flex");
});
const closeModal = () => {
  modal.classList.add("hidden");
  modal.classList.remove("flex");
};
document.getElementById("btn-close-modal").addEventListener("click", closeModal);
document.getElementById("btn-cancel-modal").addEventListener("click", closeModal);

document.getElementById("new-incident-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    lokasi: document.getElementById("new-location").value.trim(),
    waktu: new Date().toLocaleTimeString("id-ID", { hour: "2-digit", minute: "2-digit", hour12: false }),
    hour: document.getElementById("new-hour").value,
    day: document.getElementById("new-day").value,
    month: new Date().getMonth() + 1,
    weather: document.getElementById("new-weather").value,
    lighting: document.getElementById("new-lighting").value,
    trafficway: "Persimpangan/Simpang",
    alignment: "Lurus & Datar",
    control: "Lampu Lalu Lintas",
    defect: "Tidak Ada Cacat",
    intersection: 1
  };
  const res = await fetch("/api/incidents", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    document.getElementById("form-error-banner").classList.remove("hidden");
    return;
  }
  const created = await res.json();
  created.statusRespon = "Menunggu Konfirmasi";
  incidents.unshift(created);
  selectedId = created.id;
  closeModal();
  renderAllDashboard();
  showToast(`Insiden #${created.id} diprediksi oleh backend Python.`);
});

lucide.createIcons();
fetchIncidents();
