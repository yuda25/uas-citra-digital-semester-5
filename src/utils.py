"""Utilitas: pengukur FPS, penyimpanan CSV/JSON, dan helper path."""
import csv
import json
import time
from pathlib import Path

from counter import DIRECTION_IN, DIRECTION_OUT

EVENT_COLUMNS = ["timestamp", "frame", "track_id", "kelas", "arah"]
SUMMARY_COLUMNS = ["kelas", "masuk", "keluar", "total"]


class FpsMeter:
    """FPS dihaluskan dengan exponential moving average supaya angka di layar tidak loncat-loncat."""

    def __init__(self, smoothing=0.9):
        self.smoothing = smoothing
        self.fps = 0.0
        self.last_time = None
        self.frame_count = 0
        self.start_time = None

    def tick(self):
        now = time.perf_counter()
        if self.last_time is None:
            self.start_time = now
        else:
            instant_fps = 1.0 / max(now - self.last_time, 1e-6)
            self.fps = instant_fps if self.fps == 0 else self.smoothing * self.fps + (1 - self.smoothing) * instant_fps
        self.last_time = now
        self.frame_count += 1
        return self.fps

    @property
    def average_fps(self):
        if self.frame_count < 2:
            return 0.0
        return (self.frame_count - 1) / (self.last_time - self.start_time)


def ensure_dir(path):
    Path(path).mkdir(parents=True, exist_ok=True)
    return Path(path)


class EventLogger:
    """Menulis setiap kejadian kendaraan melintas ke CSV secara langsung (tidak menunggu video selesai)."""

    def __init__(self, csv_path):
        self.file = open(csv_path, "w", newline="", encoding="utf-8")
        self.writer = csv.writer(self.file)
        self.writer.writerow(EVENT_COLUMNS)

    def log(self, event):
        self.writer.writerow([f"{event.timestamp:.2f}", event.frame_index, event.track_id,
                              event.class_name, event.direction])
        self.file.flush()

    def close(self):
        self.file.close()


def save_summary_csv(csv_path, counts):
    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(SUMMARY_COLUMNS)
        total_in = total_out = 0
        for class_name in sorted(counts):
            count_in, count_out = counts[class_name][DIRECTION_IN], counts[class_name][DIRECTION_OUT]
            total_in += count_in
            total_out += count_out
            writer.writerow([class_name, count_in, count_out, count_in + count_out])
        writer.writerow(["total", total_in, total_out, total_in + total_out])


def read_summary_csv(csv_path):
    """Kembalikan {kelas: total} dari CSV ringkasan (termasuk baris 'total')."""
    with open(csv_path, newline="", encoding="utf-8") as file:
        return {row["kelas"]: int(row["total"]) for row in csv.DictReader(file)}


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
