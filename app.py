"""
app.py — Backend Python (Flask Pure Python) untuk DSS Prioritas Penanganan Kecelakaan Lalu Lintas
Mengimplementasikan Pocket Algorithm (Lampiran 2.A), praproses Sin-Cos & One-Hot (Tabel 2.3),
aturan Fail-Safe (Tabel 2.5), dan API REST tanpa dependensi eksternal berat (kompatibel Python 3.10–3.15+).
"""

import copy
import os
import time
import math
import random
from pymongo import MongoClient
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

app = Flask(__name__, static_folder=".")
CORS(app)

CLASSES = ["Rendah", "Sedang", "Tinggi"]  # 0: Rendah, 1: Sedang, 2: Tinggi
FAILSAFE_MARGIN = 0.35

FEATURE_SCHEMA = [
    {"key": "bias", "label": "Bias Model"},
    {"key": "hour_sin", "label": "Jam (Sin)"},
    {"key": "hour_cos", "label": "Jam (Cos)"},
    {"key": "day_sin", "label": "Hari (Sin)"},
    {"key": "day_cos", "label": "Hari (Cos)"},
    {"key": "month_sin", "label": "Bulan (Sin)"},
    {"key": "month_cos", "label": "Bulan (Cos)"},
    {"key": "weather_Cerah", "label": "Cuaca: Cerah"},
    {"key": "weather_Hujan", "label": "Cuaca: Hujan"},
    {"key": "weather_Berawan", "label": "Cuaca: Berawan"},
    {"key": "weather_Kabut/Asap", "label": "Cuaca: Kabut/Asap"},
    {"key": "weather_Angin Kencang", "label": "Cuaca: Angin Kencang"},
    {"key": "weather_Lainnya", "label": "Cuaca: Lainnya"},
    {"key": "lighting_Siang Hari", "label": "Cahaya: Siang Hari"},
    {"key": "lighting_Gelap - Lampu Nyala", "label": "Cahaya: Gelap (Lampu Nyala)"},
    {"key": "lighting_Gelap - Tanpa Lampu", "label": "Cahaya: Gelap (Tanpa Lampu)"},
    {"key": "lighting_Senja/Fajar", "label": "Cahaya: Senja/Fajar"},
    {"key": "trafficway_Jalan Terbagi Median", "label": "Jalur: Terbagi Median"},
    {"key": "trafficway_Jalan Tidak Terbagi", "label": "Jalur: Tidak Terbagi"},
    {"key": "trafficway_Jalan Satu Arah", "label": "Jalur: Satu Arah"},
    {"key": "trafficway_Persimpangan/Simpang", "label": "Jalur: Persimpangan"},
    {"key": "trafficway_Lainnya", "label": "Jalur: Lainnya"},
    {"key": "alignment_Lurus & Datar", "label": "Kontur: Lurus & Datar"},
    {"key": "alignment_Lurus & Menanjak", "label": "Kontur: Lurus & Menanjak"},
    {"key": "alignment_Tikungan & Datar", "label": "Kontur: Tikungan & Datar"},
    {"key": "alignment_Tikungan & Menanjak", "label": "Kontur: Tikungan & Menanjak"},
    {"key": "control_Lampu Lalu Lintas", "label": "Kontrol: Lampu Lalin"},
    {"key": "control_Rambu Berhenti/Prioritas", "label": "Kontrol: Rambu Prioritas"},
    {"key": "control_Tidak Ada Kontrol", "label": "Kontrol: Tanpa Kontrol"},
    {"key": "control_Lainnya", "label": "Kontrol: Lainnya"},
    {"key": "defect_Tidak Ada Cacat", "label": "Jalan: Tidak Ada Cacat"},
    {"key": "defect_Jalan Berlubang/Rusak", "label": "Jalan: Berlubang/Rusak"},
    {"key": "defect_Permukaan Licin/Basah", "label": "Jalan: Licin/Basah"},
    {"key": "defect_Lainnya", "label": "Jalan: Cacat Lainnya"},
    {"key": "intersection", "label": "Terikat Persimpangan"},
]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def argmax(vals):
    best_i = 0
    best_v = vals[0]
    for i, v in enumerate(vals):
        if v > best_v:
            best_v = v
            best_i = i
    return best_i


def encode_incident(inc: dict):
    """Praproses data laporan menjadi vektor fitur numerik (Sin-Cos & One-Hot)."""
    try:
        h = float(inc["hour"])
        d = float(inc["day"])
        m = float(inc["month"])
        inter = 1.0 if int(inc["intersection"]) == 1 else 0.0
    except (KeyError, ValueError, TypeError):
        return None

    direct_map = {
        "bias": 1.0,
        "hour_sin": math.sin((2 * math.pi * h) / 24.0),
        "hour_cos": math.cos((2 * math.pi * h) / 24.0),
        "day_sin": math.sin((2 * math.pi * d) / 7.0),
        "day_cos": math.cos((2 * math.pi * d) / 7.0),
        "month_sin": math.sin((2 * math.pi * m) / 12.0),
        "month_cos": math.cos((2 * math.pi * m) / 12.0),
        "intersection": inter,
    }

    vec = []
    for f in FEATURE_SCHEMA:
        key = f["key"]
        if key in direct_map:
            vec.append(direct_map[key])
        elif key == f"weather_{inc.get('weather')}":
            vec.append(1.0)
        elif key == f"lighting_{inc.get('lighting')}":
            vec.append(1.0)
        elif key == f"trafficway_{inc.get('trafficway')}":
            vec.append(1.0)
        elif key == f"alignment_{inc.get('alignment')}":
            vec.append(1.0)
        elif key == f"control_{inc.get('control')}":
            vec.append(1.0)
        elif key == f"defect_{inc.get('defect')}":
            vec.append(1.0)
        else:
            vec.append(0.0)
    return vec


class PocketAlgorithm:
    """Implementasi Multiclass Pocket Algorithm dengan Class Weights (Lampiran 2.A)."""

    def __init__(self, n_features: int, n_classes: int = 3, learning_rate: float = 0.1, class_weights=None):
        self.n_features = n_features
        self.n_classes = n_classes
        self.learning_rate = learning_rate
        self.class_weights = class_weights or [1.0, 2.0, 15.0]
        self.W = [[0.0] * n_features for _ in range(n_classes)]
        self.W_pocket = [row[:] for row in self.W]

    def _weighted_error(self, W, X, y):
        err = 0.0
        for x_i, yt in zip(X, y):
            yp = argmax([dot(wk, x_i) for wk in W])
            if yp != yt:
                err += self.class_weights[int(yt)]
        return err

    def fit(self, X, y, epochs: int = 25, batch_check: int = 60):
        self.W = [[0.0] * self.n_features for _ in range(self.n_classes)]
        self.W_pocket = [row[:] for row in self.W]
        e_pocket = self._weighted_error(self.W_pocket, X, y)

        history_pocket = []
        history_perceptron = []

        for _ in range(epochs):
            for i, (x_i, y_i) in enumerate(zip(X, y)):
                y_hat = argmax([dot(wk, x_i) for wk in self.W])
                if y_hat != y_i:
                    step = self.learning_rate * (1.5 if y_i == 2 else 1.0)
                    for j in range(self.n_features):
                        self.W[y_i][j] += step * x_i[j]
                        self.W[y_hat][j] -= step * x_i[j]

                if (i + 1) % batch_check == 0:
                    e_baru = self._weighted_error(self.W, X, y)
                    if e_baru < e_pocket:
                        e_pocket = e_baru
                        self.W_pocket = [row[:] for row in self.W]

            history_pocket.append(round(float(e_pocket), 2))
            history_perceptron.append(round(float(self._weighted_error(self.W, X, y)), 2))

        return history_pocket, history_perceptron

    def predict_one(self, x):
        scores = [dot(wk, x) for wk in self.W_pocket]
        best_idx = argmax(scores)
        raw_class = CLASSES[best_idx]
        diff_ts = float(abs(scores[2] - scores[1]))
        is_failsafe = diff_ts < FAILSAFE_MARGIN and best_idx in (1, 2)

        target_w = self.W_pocket[best_idx]
        contributions = []
        for j, f in enumerate(FEATURE_SCHEMA):
            if f["key"] == "bias":
                continue
            val = float(target_w[j] * x[j])
            if abs(val) > 0.001:
                contributions.append({"label": f["label"], "key": f["key"], "val": round(val, 4)})
        contributions.sort(key=lambda c: abs(c["val"]), reverse=True)

        return {
            "scores": {
                "Rendah": round(float(scores[0]), 4),
                "Sedang": round(float(scores[1]), 4),
                "Tinggi": round(float(scores[2]), 4),
            },
            "rawClass": raw_class,
            "diffTinggiSedang": round(diff_ts, 4),
            "isFailsafe": is_failsafe,
            "contributions": contributions[:7],
        }


def create_default_weights():
    idx = {f["key"]: i for i, f in enumerate(FEATURE_SCHEMA)}
    W = [[0.0] * len(FEATURE_SCHEMA) for _ in range(3)]

    W[0][idx["bias"]] = 0.85
    W[0][idx["weather_Cerah"]] = 0.75
    W[0][idx["lighting_Siang Hari"]] = 0.90
    W[0][idx["alignment_Lurus & Datar"]] = 0.70
    W[0][idx["defect_Tidak Ada Cacat"]] = 0.65
    W[0][idx["control_Lampu Lalu Lintas"]] = 0.40
    W[0][idx["weather_Hujan"]] = -0.75
    W[0][idx["lighting_Gelap - Tanpa Lampu"]] = -1.10
    W[0][idx["intersection"]] = -0.45

    W[1][idx["bias"]] = 0.55
    W[1][idx["weather_Berawan"]] = 0.45
    W[1][idx["weather_Hujan"]] = 0.55
    W[1][idx["lighting_Gelap - Lampu Nyala"]] = 0.65
    W[1][idx["lighting_Senja/Fajar"]] = 0.50
    W[1][idx["trafficway_Jalan Tidak Terbagi"]] = 0.55
    W[1][idx["alignment_Tikungan & Datar"]] = 0.65
    W[1][idx["control_Rambu Berhenti/Prioritas"]] = 0.45
    W[1][idx["defect_Permukaan Licin/Basah"]] = 0.60
    W[1][idx["intersection"]] = 0.40
    W[1][idx["lighting_Siang Hari"]] = -0.20

    W[2][idx["bias"]] = -0.35
    W[2][idx["hour_cos"]] = 0.45
    W[2][idx["weather_Hujan"]] = 0.95
    W[2][idx["weather_Kabut/Asap"]] = 1.05
    W[2][idx["weather_Angin Kencang"]] = 0.80
    W[2][idx["lighting_Gelap - Tanpa Lampu"]] = 1.45
    W[2][idx["lighting_Gelap - Lampu Nyala"]] = 0.35
    W[2][idx["lighting_Siang Hari"]] = -0.85
    W[2][idx["trafficway_Persimpangan/Simpang"]] = 0.75
    W[2][idx["trafficway_Jalan Tidak Terbagi"]] = 0.50
    W[2][idx["alignment_Tikungan & Menanjak"]] = 1.15
    W[2][idx["alignment_Lurus & Datar"]] = -0.55
    W[2][idx["control_Tidak Ada Kontrol"]] = 0.90
    W[2][idx["defect_Jalan Berlubang/Rusak"]] = 0.95
    W[2][idx["defect_Permukaan Licin/Basah"]] = 0.65
    W[2][idx["defect_Tidak Ada Cacat"]] = -0.45
    W[2][idx["intersection"]] = 0.85
    return W


model = PocketAlgorithm(n_features=len(FEATURE_SCHEMA))
model.W_pocket = create_default_weights()

DEFAULT_INCIDENTS = [
    {
        "id": "INC-2601", "waktu": "19:42", "lokasi": "Simpang Bundaran Waru", "status": "Aktif",
        "statusRespon": "Menunggu Konfirmasi", "created_order": 5,
        "hour": 23, "day": 6, "month": 12, "weather": "Hujan", "lighting": "Gelap - Tanpa Lampu",
        "trafficway": "Persimpangan/Simpang", "alignment": "Tikungan & Menanjak",
        "control": "Tidak Ada Kontrol", "defect": "Jalan Berlubang/Rusak", "intersection": 1,
    },
    {
        "id": "INC-2602", "waktu": "19:35", "lokasi": "Jl. Ahmad Yani KM 8", "status": "Aktif",
        "statusRespon": "Ambulans Menuju Lokasi", "created_order": 4,
        "hour": 20, "day": 5, "month": 12, "weather": "Hujan", "lighting": "Gelap - Lampu Nyala",
        "trafficway": "Jalan Tidak Terbagi", "alignment": "Tikungan & Datar",
        "control": "Rambu Berhenti/Prioritas", "defect": "Permukaan Licin/Basah", "intersection": 1,
    },
    {
        "id": "INC-2603", "waktu": "19:18", "lokasi": "Jl. Raya Darmo No. 45", "status": "Aktif",
        "statusRespon": "Menunggu Konfirmasi", "created_order": 3,
        "hour": 13, "day": 3, "month": 11, "weather": "Cerah", "lighting": "Siang Hari",
        "trafficway": "Jalan Terbagi Median", "alignment": "Lurus & Datar",
        "control": "Lampu Lalu Lintas", "defect": "Tidak Ada Cacat", "intersection": 0,
    },
    {
        "id": "INC-2604", "waktu": "18:54", "lokasi": "Tol Surabaya–Gempol KM 14", "status": "Aktif",
        "statusRespon": "Menunggu Konfirmasi", "created_order": 2,
        "hour": 18, "day": 4, "month": 12, "weather": "Kabut/Asap", "lighting": "Gelap - Tanpa Lampu",
        "trafficway": "Jalan Terbagi Median", "alignment": "Tikungan & Menanjak",
        "control": "Tidak Ada Kontrol", "defect": "Permukaan Licin/Basah", "intersection": 0,
    },
    {
        "id": "INC-2605", "waktu": "18:20", "lokasi": "Jl. Basuki Rahmat", "status": "Ditangani",
        "statusRespon": "Selesai Ditangani", "created_order": 1,
        "hour": 17, "day": 2, "month": 12, "weather": "Berawan", "lighting": "Senja/Fajar",
        "trafficway": "Jalan Satu Arah", "alignment": "Lurus & Datar",
        "control": "Lampu Lalu Lintas", "defect": "Tidak Ada Cacat", "intersection": 1,
    },
]

# ==========================================================================
# KONFIGURASI MONGODB
# Ganti MONGO_URI di bawah ini jika memakai MongoDB Atlas (cloud) atau
# atur lewat environment variable MONGO_URI sebelum menjalankan python app.py
# ==========================================================================
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.environ.get("MONGO_DB", "sigap_lantas")
MONGO_COLLECTION_NAME = "incidents"

incidents_col = None
MEMORY_INCIDENTS = copy.deepcopy(DEFAULT_INCIDENTS)

try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    mongo_client.admin.command("ping")
    db = mongo_client[MONGO_DB_NAME]
    incidents_col = db[MONGO_COLLECTION_NAME]
    if incidents_col.count_documents({}) == 0:
        incidents_col.insert_many(copy.deepcopy(DEFAULT_INCIDENTS))
    print(f"[MongoDB] Terhubung ke database '{MONGO_DB_NAME}' -> collection '{MONGO_COLLECTION_NAME}'")
except Exception as exc:
    incidents_col = None
    print(f"[MongoDB WARNING] Tidak bisa terhubung ke {MONGO_URI} ({exc}). Menggunakan memori sementara.")


def load_all_incidents():
    if incidents_col is not None:
        return list(incidents_col.find({}, {"_id": 0}).sort("created_order", -1))
    return sorted(MEMORY_INCIDENTS, key=lambda x: x.get("created_order", 0), reverse=True)


@app.route("/")
def serve_index():
    return send_from_directory(".", "index.html")



@app.route("/<path:filename>")
def serve_static(filename):
    return send_from_directory(".", filename)


@app.route("/api/incidents", methods=["GET"])
def get_incidents():
    docs = load_all_incidents()
    enriched = []
    for inc in docs:
        x = encode_incident(inc)
        pred = model.predict_one(x)
        enriched.append({**inc, "prediction": pred})
    return jsonify(enriched)


@app.route("/api/predict", methods=["POST"])
def api_predict():
    data = request.get_json(silent=True) or {}
    x = encode_incident(data)
    if x is None:
        return jsonify({"error": "Mohon lengkapi data!"}), 400
    return jsonify(model.predict_one(x))


@app.route("/api/incidents", methods=["POST"])
def add_incident():
    data = request.get_json(silent=True) or {}
    x = encode_incident(data)
    if x is None or not str(data.get("lokasi", "")).strip():
        return jsonify({"error": "Mohon lengkapi data!"}), 400

    existing = load_all_incidents()
    next_num = 2601 + len(existing)
    existing_ids = {item.get("id") for item in existing}
    while f"INC-{next_num}" in existing_ids:
        next_num += 1

    new_inc = {
        "id": f"INC-{next_num}",
        "waktu": data.get("waktu", "00:00"),
        "lokasi": data["lokasi"].strip(),
        "status": "Aktif",
        "statusRespon": "Menunggu Konfirmasi",
        "created_order": int(time.time() * 1000),
        "hour": int(data["hour"]),
        "day": int(data["day"]),
        "month": int(data["month"]),
        "weather": data["weather"],
        "lighting": data["lighting"],
        "trafficway": data["trafficway"],
        "alignment": data["alignment"],
        "control": data["control"],
        "defect": data["defect"],
        "intersection": int(data["intersection"]),
    }

    if incidents_col is not None:
        incidents_col.insert_one(copy.deepcopy(new_inc))
    else:
        MEMORY_INCIDENTS.insert(0, copy.deepcopy(new_inc))

    pred = model.predict_one(x)
    if pred["isFailsafe"] or pred["rawClass"] == "Tinggi":
        eta_min, eta_text = "5–8 menit", "Unit Darurat & Ambulans Prioritas 1 sedang disiapkan."
    elif pred["rawClass"] == "Sedang":
        eta_min, eta_text = "12–15 menit", "Unit Patroli PJR & Derek sedang dijadwalkan menuju lokasi."
    else:
        eta_min, eta_text = "20–30 menit", "Petugas terdekat akan melakukan pemeriksaan & pengamanan arus."

    return jsonify({
        **new_inc,
        "prediction": pred,
        "etaMinutes": eta_min,
        "etaText": eta_text,
    }), 201


@app.route("/api/incidents/<inc_id>", methods=["PATCH"])
def update_incident(inc_id):
    data = request.get_json(silent=True) or {}
    allowed_fields = [
        "status", "statusRespon", "hour", "day", "month", "weather",
        "lighting", "trafficway", "alignment", "control", "defect", "intersection"
    ]
    updates = {k: data[k] for k in allowed_fields if k in data}
    if not updates:
        return jsonify({"error": "Tidak ada field yang diperbarui."}), 400

    for int_key in ("hour", "day", "month", "intersection"):
        if int_key in updates:
            updates[int_key] = int(updates[int_key])

    if incidents_col is not None:
        doc = incidents_col.find_one_and_update(
            {"id": inc_id},
            {"$set": updates},
            projection={"_id": 0},
            return_document=True,
        )
        if not doc:
            return jsonify({"error": "Insiden tidak ditemukan."}), 404
    else:
        doc = next((i for i in MEMORY_INCIDENTS if i["id"] == inc_id), None)
        if not doc:
            return jsonify({"error": "Insiden tidak ditemukan."}), 404
        doc.update(updates)

    x = encode_incident(doc)
    return jsonify({**doc, "prediction": model.predict_one(x)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    app.run(debug=True, host="0.0.0.0", port=port)
