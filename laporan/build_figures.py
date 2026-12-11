"""Membuat seluruh gambar untuk laporan dari dataset dan hasil uji yang sebenarnya.

Jalankan setelah semua skenario uji selesai (lihat README bagian "Reproduksi hasil uji"):
    python laporan/build_figures.py
Output: gambar di images/ dan laporan/flowchart.png.
"""
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from config import IMAGES_DIR, RESULTS_DIR, Config  # noqa: E402
from detection import ClassicVehicleDetector  # noqa: E402
from preprocessing import (apply_clahe, apply_roi_mask, build_roi_mask, create_clahe,  # noqa: E402
                           resize_frame)
from utils import read_summary_csv  # noqa: E402

DATASET_DIR = ROOT / "dataset"
COLOR_YOLO = "#257de0"
COLOR_CLASSIC = "#f47230"
TEXT_COLOR = "#333333"
GRID_COLOR = "#e5e5e5"
ROI_SIANG = [(0, 0.55), (1, 0.55), (1, 1), (0, 1)]
ROI_MALAM = [(0, 0.3), (1, 0.3), (1, 1), (0, 1)]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#999999",
                     "axes.labelcolor": TEXT_COLOR, "xtick.color": TEXT_COLOR, "ytick.color": TEXT_COLOR})


def read_frame(video_path, frame_index):
    capture = cv2.VideoCapture(str(video_path))
    capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ok, frame = capture.read()
    capture.release()
    if not ok:
        raise RuntimeError(f"Frame {frame_index} tidak terbaca dari {video_path}")
    return frame


def label_image(image, text):
    """Tambahkan judul kecil di pojok kiri atas sebuah panel."""
    image = image.copy() if image.ndim == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    cv2.rectangle(image, (0, 0), (12 + 13 * len(text), 34), (0, 0, 0), -1)
    cv2.putText(image, text, (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    return image


def grid(images, columns, cell_width=640):
    cells = [cv2.resize(image, (cell_width, round(image.shape[0] * cell_width / image.shape[1]))) for image in images]
    cell_height = cells[0].shape[0]
    while len(cells) % columns:
        cells.append(np.full((cell_height, cell_width, 3), 255, np.uint8))
    rows = [np.hstack(cells[i:i + columns]) for i in range(0, len(cells), columns)]
    return np.vstack(rows)


def save(name, image):
    cv2.imwrite(str(IMAGES_DIR / name), image)
    print("  ", IMAGES_DIR / name)


def preprocessing_figures():
    """Gambar tahapan preprocessing (original → resize → CLAHE → ROI) dan histogram CLAHE."""
    original = read_frame(DATASET_DIR / "malam.mp4", 450)
    resized = resize_frame(original, 960)
    enhanced = apply_clahe(resized, create_clahe(2.0, (8, 8)))
    roi_applied = apply_roi_mask(enhanced, build_roi_mask(enhanced.shape, ROI_MALAM))
    for name, image in [("prep_1_original.png", original), ("prep_2_resize.png", resized),
                        ("prep_3_clahe.png", enhanced), ("prep_4_roi.png", roi_applied)]:
        save(name, image)
    save("prep_tahapan.png", grid([label_image(original, "1. Original 1280x720"), label_image(resized, "2. Resize 960x540"),
                                   label_image(enhanced, "3. CLAHE (clip 2.0, tile 8x8)"),
                                   label_image(roi_applied, "4. Masking ROI")], 2))

    lightness_before = cv2.cvtColor(resized, cv2.COLOR_BGR2LAB)[:, :, 0]
    lightness_after = cv2.cvtColor(enhanced, cv2.COLOR_BGR2LAB)[:, :, 0]
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    for axis, lightness, title, color in [(axes[0], lightness_before, "Sebelum CLAHE", "#6b6b6b"),
                                          (axes[1], lightness_after, "Sesudah CLAHE", COLOR_YOLO)]:
        histogram = cv2.calcHist([lightness], [0], None, [256], [0, 256]).ravel() / lightness.size * 100
        axis.fill_between(range(256), histogram, color=color, alpha=0.85, linewidth=0)
        axis.set_title(f"{title} (rata-rata L = {lightness.mean():.0f})", color=TEXT_COLOR)
        axis.set_xlim(0, 255)
        axis.set_xlabel("Intensitas kanal L (0 = gelap, 255 = terang)")
        axis.grid(axis="y", color=GRID_COLOR)
        axis.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Persentase piksel (%)")
    figure.tight_layout()
    figure.savefig(IMAGES_DIR / "histogram_clahe.png", dpi=200)
    plt.close(figure)
    print("  ", IMAGES_DIR / "histogram_clahe.png")


def classic_stage_figures():
    """Gambar setiap tahap pipeline klasik pada frame video siang."""
    config = Config(mode="classic")
    detector = ClassicVehicleDetector(config)
    roi_mask = None
    target_frame = 250
    capture = cv2.VideoCapture(str(DATASET_DIR / "siang.mp4"))
    for _ in range(target_frame + 1):
        ok, frame = capture.read()
        resized = resize_frame(frame, config.frame_width)
        if roi_mask is None:
            roi_mask = build_roi_mask(resized.shape, ROI_SIANG)
        detections = detector.detect(apply_roi_mask(resized, roi_mask))
    capture.release()

    stages = detector.stage_images
    annotated = resized.copy()
    for detection in detections:
        x1, y1, x2, y2 = detection.bbox
        cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 220, 220), 2)
    titles = [("gray", "1. Grayscale"), ("blur", "2. Gaussian blur 5x5"), ("mog2", "3. MOG2 (abu-abu = bayangan)"),
              ("threshold", "4. Threshold 200"), ("opening", "5. Opening"), ("closing", "6. Closing"),
              ("final", "7. Dilasi (mask akhir)")]
    panels = [label_image(stages[key], title) for key, title in titles]
    panels.append(label_image(annotated, f"8. Contour > 800 px ({len(detections)} objek)"))
    for (key, _), panel in zip(titles, panels):
        save(f"klasik_{key}.png", panel)
    save("klasik_tahapan.png", grid(panels, 2))
    save("klasik_sebelum_sesudah_morfologi.png",
         grid([label_image(stages["threshold"], "Sebelum morfologi"), label_image(stages["final"], "Sesudah morfologi")], 2))
    # Tampilan antarmuka mode klasik: jendela utama + jendela mask berdampingan.
    main_window = read_frame(RESULTS_DIR / "video_siang_classic.mp4", target_frame)
    save("antarmuka_klasik.png", grid([label_image(main_window, "Jendela utama"),
                                       label_image(stages["final"], "Jendela Foreground Mask")], 2))


def night_mask_figure():
    """Mask mode klasik pada video malam: hanya lampu & pantulan yang tersisa."""
    config = Config(mode="classic")
    detector = ClassicVehicleDetector(config)
    capture = cv2.VideoCapture(str(DATASET_DIR / "malam.mp4"))
    roi_mask = None
    for _ in range(301):
        ok, frame = capture.read()
        resized = resize_frame(frame, config.frame_width)
        if roi_mask is None:
            roi_mask = build_roi_mask(resized.shape, ROI_MALAM)
        detector.detect(apply_roi_mask(resized, roi_mask))
    capture.release()
    save("klasik_malam_mask.png", grid([label_image(resized, "Frame malam"),
                                        label_image(detector.stage_images["threshold"], "Threshold"),
                                        label_image(detector.stage_images["final"], "Mask akhir")], 3, cell_width=480))


def result_screenshots():
    """Screenshot video hasil tiap skenario & mode."""
    shots = {"siang_yolo": 420, "siang_classic": 420, "malam_yolo": 450, "malam_yolo_clahe": 450,
             "malam_classic": 450, "padat_yolo": 250, "padat_classic": 250}
    frames = {}
    for run_name, frame_index in shots.items():
        frames[run_name] = read_frame(RESULTS_DIR / f"video_{run_name}.mp4", frame_index)
        save(f"hasil_{run_name}.png", frames[run_name])
    save("perbandingan_clahe.png", grid([label_image(frames["malam_yolo"], "Tanpa CLAHE"),
                                         label_image(frames["malam_yolo_clahe"], "Dengan CLAHE")], 2))
    save("input_dataset.png", grid([label_image(read_frame(DATASET_DIR / f"{name}.mp4", 200), name)
                                    for name in ("siang", "malam", "padat")], 3, cell_width=480))


def total_count(run_name):
    return read_summary_csv(RESULTS_DIR / f"ringkasan_{run_name}.csv").get("total", 0)


def style_axis(axis):
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.grid(axis="y", color=GRID_COLOR)
    axis.set_axisbelow(True)
    axis.tick_params(axis="y", length=0)


def parameter_chart():
    """Small multiples: total hitungan mode klasik untuk tiap variasi parameter (video siang)."""
    variations = [
        ("min_contour_area (px)", [("300", "area300"), ("800*", ""), ("1600", "area1600"), ("3000", "area3000")]),
        ("morph_kernel", [("3", "morph3"), ("5*", ""), ("9", "morph9"), ("15", "morph15")]),
        ("blur_kernel", [("3", "blur3"), ("5*", ""), ("11", "blur11"), ("21", "blur21")]),
        ("mog2_var_threshold", [("16", "var16"), ("50*", ""), ("100", "var100")]),
    ]
    figure, axes = plt.subplots(1, 4, figsize=(11, 3.2), sharey=True)
    for axis, (title, items) in zip(axes, variations):
        labels = [label for label, _ in items]
        values = [total_count("siang_classic" + (f"_{suffix}" if suffix else "")) for _, suffix in items]
        bars = axis.bar(labels, values, color=COLOR_CLASSIC, width=0.6)
        axis.bar_label(bars, padding=2, color=TEXT_COLOR)
        axis.set_title(title, color=TEXT_COLOR)
        style_axis(axis)
    axes[0].set_ylabel("Total kendaraan terhitung")
    figure.text(0.5, 0.01, "* = nilai default. Video siang, mode klasik.", ha="center", color="#666666", fontsize=9)
    figure.tight_layout(rect=(0, 0.05, 1, 1))
    figure.savefig(IMAGES_DIR / "grafik_parameter.png", dpi=200)
    plt.close(figure)
    print("  ", IMAGES_DIR / "grafik_parameter.png")


def mode_comparison_chart():
    """Total hitungan YOLO vs Klasik per skenario (satu grafik hitungan; FPS di grafik terpisah)."""
    import json

    scenarios = ["siang", "malam", "padat"]
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    positions = np.arange(len(scenarios))
    width = 0.36
    for offset, mode, color, label in [(-width / 2, "yolo", COLOR_YOLO, "YOLO"),
                                       (width / 2, "classic", COLOR_CLASSIC, "Klasik")]:
        counts = [total_count(f"{scenario}_{mode}") for scenario in scenarios]
        fps_values = []
        for scenario in scenarios:
            with open(RESULTS_DIR / f"info_{scenario}_{mode}.json", encoding="utf-8") as file:
                fps_values.append(json.load(file)["average_fps"])
        for axis, values, fmt in [(axes[0], counts, "{:.0f}"), (axes[1], fps_values, "{:.1f}")]:
            bars = axis.bar(positions + offset, values, width - 0.04, color=color, label=label)
            axis.bar_label(bars, labels=[fmt.format(value) for value in values], padding=2, color=TEXT_COLOR)
    for axis, title in [(axes[0], "Total kendaraan terhitung"), (axes[1], "Rata-rata FPS (CPU)")]:
        axis.set_xticks(positions, scenarios)
        axis.set_title(title, color=TEXT_COLOR)
        style_axis(axis)
        axis.legend(frameon=False)
    figure.tight_layout()
    figure.savefig(IMAGES_DIR / "grafik_mode.png", dpi=200)
    plt.close(figure)
    print("  ", IMAGES_DIR / "grafik_mode.png")


def draw_box(axis, x, y, text, width=3.2, height=0.62, color="#eaf2fc", edge=COLOR_YOLO):
    axis.add_patch(FancyBboxPatch((x - width / 2, y - height / 2), width, height, boxstyle="round,pad=0.04,rounding_size=0.12",
                                  facecolor=color, edgecolor=edge, linewidth=1.4))
    axis.text(x, y, text, ha="center", va="center", fontsize=9, color=TEXT_COLOR)


def draw_arrow(axis, start, end, text=None):
    axis.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12, color="#555555", linewidth=1.2))
    if text:
        axis.text((start[0] + end[0]) / 2 + 0.1, (start[1] + end[1]) / 2, text, fontsize=8, color="#555555")


def flowchart():
    """Diagram alur sistem untuk kedua mode."""
    figure, axis = plt.subplots(figsize=(8.5, 11.5))
    axis.set_xlim(0, 10)
    axis.set_ylim(-0.4, 15)
    axis.axis("off")
    neutral = dict(color="#f2f2f2", edge="#777777")
    classic = dict(color="#fdeee6", edge=COLOR_CLASSIC)

    draw_box(axis, 5, 14.4, "Mulai", width=2, **neutral)
    draw_box(axis, 5, 13.5, "Baca argumen CLI & Config\n(mode, parameter, garis, ROI)", **neutral)
    draw_box(axis, 5, 12.5, "Baca frame dari video", **neutral)
    draw_box(axis, 5, 11.5, "Preprocessing: resize → CLAHE (opsional)\n→ masking ROI", width=4.2)
    draw_box(axis, 5, 10.5, "Mode?", width=1.6, **neutral)

    draw_box(axis, 2.3, 9.4, "YOLOv8n: deteksi kelas\nmobil, motor, bus, truk")
    draw_box(axis, 2.3, 8.3, "ByteTrack: beri track ID\n(persist antar frame)")
    classic_steps = ["Grayscale → Gaussian blur", "Background subtraction MOG2", "Threshold (buang bayangan)",
                     "Morfologi: opening, closing, dilasi", "Contour + filter luas minimum", "Centroid tracker (ID)"]
    for index, text in enumerate(classic_steps):
        draw_box(axis, 7.4, 9.4 - index * 0.85, text, width=3.0, **classic)
        if index:
            draw_arrow(axis, (7.4, 9.4 - (index - 1) * 0.85 - 0.31), (7.4, 9.4 - index * 0.85 + 0.31))

    draw_box(axis, 5, 3.9, "Counting: titik tengah objek berpindah sisi\ngaris (cross product)? ID belum dihitung?", width=5)
    draw_box(axis, 5, 2.8, "Catat event (kelas, arah) ke CSV,\nperbarui jumlah", **neutral)
    draw_box(axis, 5, 1.8, "Visualisasi: box, ID, garis, panel, FPS\n→ tampilkan / simpan video", **neutral)
    draw_box(axis, 8.4, 1.0, "Video habis / tombol q?", width=3, **neutral)
    draw_box(axis, 8.4, 0.2, "Simpan ringkasan CSV → Selesai", width=3, **neutral)

    draw_arrow(axis, (5, 14.09), (5, 13.81))
    draw_arrow(axis, (5, 13.19), (5, 12.81))
    draw_arrow(axis, (5, 12.19), (5, 11.81))
    draw_arrow(axis, (5, 11.19), (5, 10.81))
    draw_arrow(axis, (4.2, 10.5), (2.3, 9.71))
    axis.text(2.9, 10.25, "yolo", fontsize=8, color="#555555")
    draw_arrow(axis, (5.8, 10.5), (7.4, 9.71))
    axis.text(6.8, 10.25, "classic", fontsize=8, color="#555555")
    draw_arrow(axis, (2.3, 9.09), (2.3, 8.61))
    draw_arrow(axis, (2.3, 7.99), (4.0, 4.21))
    draw_arrow(axis, (7.4, 4.84), (6.0, 4.21))
    draw_arrow(axis, (5, 3.59), (5, 3.11), "ya / tidak")
    draw_arrow(axis, (5, 2.49), (5, 2.11))
    draw_arrow(axis, (6.6, 1.6), (7.4, 1.25))
    draw_arrow(axis, (8.4, 0.69), (8.4, 0.51), "ya")
    axis.annotate("", xy=(6.9, 12.5), xytext=(9.9, 1.0),
                  arrowprops=dict(arrowstyle="-|>", color="#555555", connectionstyle="angle,angleA=90,angleB=0"))
    axis.text(8.7, 4.3, "tidak:\nframe\nberikutnya", fontsize=8, color="#555555", ha="center")
    figure.tight_layout()
    output_path = ROOT / "laporan" / "flowchart.png"
    figure.savefig(output_path, dpi=200)
    plt.close(figure)
    print("  ", output_path)


if __name__ == "__main__":
    IMAGES_DIR.mkdir(exist_ok=True)
    print("Membuat gambar laporan:")
    preprocessing_figures()
    classic_stage_figures()
    night_mask_figure()
    result_screenshots()
    parameter_chart()
    mode_comparison_chart()
    flowchart()
