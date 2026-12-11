"""Evaluasi akurasi hitungan aplikasi terhadap hitungan manual.

Akurasi = 1 - |prediksi - manual| / manual  (dibatasi 0-100%).

Contoh:
    # satu run, hanya total
    python src/evaluate.py --pred hasil/ringkasan_siang_yolo.csv --manual 42
    # satu run, per kelas
    python src/evaluate.py --pred hasil/ringkasan_siang_yolo.csv --manual "mobil=30,truk=8,bus=1,motor=0"
    # semua run di folder hasil/ memakai hasil/hitungan_manual.json
    python src/evaluate.py --manual-file hasil/hitungan_manual.json
"""
import argparse
import csv
import json
from pathlib import Path

from config import CLASSIC_CLASS_NAME, COCO_VEHICLE_CLASSES, RESULTS_DIR
from utils import read_summary_csv

EVALUATION_CSV = RESULTS_DIR / "evaluasi.csv"
EVALUATION_COLUMNS = ["run", "video", "kelas", "prediksi", "manual", "akurasi_persen", "fps"]


def compute_accuracy(predicted, manual):
    """Akurasi dalam persen, atau None bila tidak terdefinisi (manual 0 tetapi prediksi > 0)."""
    if manual == 0:
        return 100.0 if predicted == 0 else None
    return max(0.0, 1 - abs(predicted - manual) / manual) * 100


def parse_manual_argument(text):
    """'42' → {'total': 42}; 'mobil=30,truk=5' → {'mobil': 30, 'truk': 5, 'total': 35}."""
    if "=" not in text:
        return {"total": int(text)}
    manual = {name.strip(): int(value) for name, value in (pair.split("=") for pair in text.split(","))}
    manual["total"] = sum(manual.values())
    return manual


def run_name_from_summary(summary_path):
    return Path(summary_path).stem.removeprefix("ringkasan_")


def load_run_info(run_name):
    info_path = RESULTS_DIR / f"info_{run_name}.json"
    if not info_path.exists():
        return {}
    with open(info_path, encoding="utf-8") as file:
        return json.load(file)


def evaluate_run(summary_path, manual_counts):
    """Bandingkan satu CSV ringkasan dengan hitungan manual. Mengembalikan baris-baris evaluasi."""
    run_name = run_name_from_summary(summary_path)
    info = load_run_info(run_name)
    predicted = read_summary_csv(summary_path)
    is_classic = CLASSIC_CLASS_NAME in predicted or info.get("config", {}).get("mode") == "classic"
    # Mode klasik tidak membedakan jenis kendaraan, jadi hanya total yang bisa dibandingkan.
    class_names = [] if is_classic else [name for name in COCO_VEHICLE_CLASSES.values() if name in manual_counts]
    rows = []
    for class_name in class_names + ["total"]:
        predicted_count = predicted.get(class_name, 0)
        manual_count = manual_counts.get(class_name)
        accuracy = None if manual_count is None else compute_accuracy(predicted_count, manual_count)
        rows.append({
            "run": run_name,
            "video": Path(info.get("source", "")).stem,
            "kelas": class_name,
            "prediksi": predicted_count,
            "manual": "" if manual_count is None else manual_count,
            "akurasi_persen": "" if accuracy is None else f"{accuracy:.1f}",
            "fps": info.get("average_fps", ""),
        })
    return rows


def manual_counts_for_video(manual_file_data, video_name):
    """Ambil hitungan manual sebuah video dari JSON; kelas yang masih null diabaikan."""
    per_class = {name: value for name, value in manual_file_data.get(video_name, {}).items() if value is not None}
    if not per_class:
        return {}
    per_class.setdefault("total", sum(per_class.values()))
    return per_class


def save_rows(rows):
    """Simpan ke evaluasi.csv; baris lama dengan nama run yang sama diganti."""
    existing_rows = []
    if EVALUATION_CSV.exists():
        with open(EVALUATION_CSV, newline="", encoding="utf-8") as file:
            existing_rows = list(csv.DictReader(file))
    updated_runs = {row["run"] for row in rows}
    merged_rows = [row for row in existing_rows if row["run"] not in updated_runs] + rows
    merged_rows.sort(key=lambda row: row["run"])
    with open(EVALUATION_CSV, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=EVALUATION_COLUMNS)
        writer.writeheader()
        writer.writerows(merged_rows)


def print_table(rows):
    print(f"{'Run':<28}{'Kelas':<11}{'Prediksi':>9}{'Manual':>8}{'Akurasi':>10}{'FPS':>7}")
    for row in rows:
        accuracy_text = f"{row['akurasi_persen']}%" if row["akurasi_persen"] else "-"
        manual_text = str(row["manual"]) if row["manual"] != "" else "?"
        print(f"{row['run']:<28}{row['kelas']:<11}{row['prediksi']:>9}{manual_text:>8}{accuracy_text:>10}{row['fps']!s:>7}")


def main():
    parser = argparse.ArgumentParser(description="Hitung akurasi hitungan kendaraan vs hitungan manual")
    parser.add_argument("--pred", help="CSV ringkasan hasil aplikasi (hasil/ringkasan_<run>.csv)")
    parser.add_argument("--manual", help="hitungan manual: total ('42') atau per kelas ('mobil=30,truk=5')")
    parser.add_argument("--manual-file", help="JSON hitungan manual per video; evaluasi semua ringkasan di hasil/")
    args = parser.parse_args()

    if args.manual_file:
        with open(args.manual_file, encoding="utf-8") as file:
            manual_file_data = json.load(file)
        rows = []
        for summary_path in sorted(RESULTS_DIR.glob("ringkasan_*.csv")):
            video_name = Path(load_run_info(run_name_from_summary(summary_path)).get("source", "")).stem
            rows += evaluate_run(summary_path, manual_counts_for_video(manual_file_data, video_name))
    elif args.pred and args.manual:
        rows = evaluate_run(args.pred, parse_manual_argument(args.manual))
    else:
        parser.error("gunakan --pred dan --manual, atau --manual-file")

    print_table(rows)
    save_rows(rows)
    print(f"\nDisimpan ke {EVALUATION_CSV}")
    if any(row["manual"] == "" for row in rows):
        print("Catatan: '?' = hitungan manual belum diisi di file JSON.")


if __name__ == "__main__":
    main()
