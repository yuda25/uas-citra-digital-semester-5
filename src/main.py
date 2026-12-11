"""Aplikasi penghitung kendaraan dari video.

Contoh:
    python src/main.py --source dataset/siang.mp4 --mode yolo --save
    python src/main.py --source dataset/siang.mp4 --mode classic --min-area 1200

Tombol saat jendela aktif: q = keluar, p = pause/lanjut, s = simpan screenshot.
"""
import argparse
from dataclasses import asdict
from pathlib import Path

import cv2

from config import IMAGES_DIR, RESULTS_DIR, Config
from counter import LineCounter
from detection import ClassicVehicleDetector, YoloVehicleDetector
from preprocessing import Preprocessor, relative_to_pixels
from utils import EventLogger, FpsMeter, ensure_dir, save_json, save_summary_csv
from visualization import draw_count_panel, draw_counting_line, draw_detections, draw_roi

MAIN_WINDOW = "Penghitung Kendaraan"
MASK_WINDOW = "Foreground Mask (setelah morfologi)"


def parse_point_list(text):
    """'x1,y1;x2,y2;...' → [(x1, y1), (x2, y2), ...] (koordinat relatif 0-1)."""
    return [tuple(float(value) for value in pair.split(",")) for pair in text.split(";")]


def parse_args():
    defaults = Config()
    parser = argparse.ArgumentParser(description="Penghitung kendaraan berbasis pengolahan citra")
    parser.add_argument("--source", required=True, help="path video atau indeks webcam (mis. 0)")
    parser.add_argument("--mode", choices=["yolo", "classic"], default=defaults.mode)
    parser.add_argument("--name", help="nama run untuk file output (default: <video>_<mode>[_clahe])")
    parser.add_argument("--save", action="store_true", help="simpan video beranotasi ke hasil/")
    parser.add_argument("--no-show", action="store_true", help="jalankan tanpa jendela (headless)")
    parser.add_argument("--skip-frames", type=int, default=defaults.skip_frames)

    group = parser.add_argument_group("preprocessing")
    group.add_argument("--width", type=int, default=defaults.frame_width)
    group.add_argument("--clahe", action="store_true", help="aktifkan CLAHE (video gelap)")
    group.add_argument("--clahe-clip", type=float, default=defaults.clahe_clip_limit)
    group.add_argument("--clahe-tile", type=int, default=defaults.clahe_tile[0], help="jumlah petak per sisi")
    group.add_argument("--roi", help="poligon ROI relatif, mis. '0,0.3;1,0.3;1,1;0,1'")

    group = parser.add_argument_group("mode YOLO")
    group.add_argument("--model", default=defaults.model_path)
    group.add_argument("--conf", type=float, default=defaults.conf_threshold)
    group.add_argument("--imgsz", type=int, default=defaults.imgsz)

    group = parser.add_argument_group("mode klasik")
    group.add_argument("--blur", type=int, default=defaults.blur_kernel[0], help="ukuran kernel Gaussian (ganjil)")
    group.add_argument("--mog2-history", type=int, default=defaults.mog2_history)
    group.add_argument("--mog2-var", type=float, default=defaults.mog2_var_threshold)
    group.add_argument("--bin-thresh", type=int, default=defaults.binary_threshold)
    group.add_argument("--morph-kernel", type=int, default=defaults.morph_kernel[0])
    group.add_argument("--morph-iter", type=int, default=defaults.morph_iterations)
    group.add_argument("--min-area", type=int, default=defaults.min_contour_area)
    group.add_argument("--max-distance", type=float, default=defaults.max_distance)
    group.add_argument("--max-disappeared", type=int, default=defaults.max_disappeared)

    group = parser.add_argument_group("garis hitung")
    group.add_argument("--line-pos", type=float, default=defaults.line_pos)
    group.add_argument("--line", help="garis custom relatif 'x1,y1;x2,y2' (menggantikan --line-pos)")
    return parser.parse_args()


def build_config(args):
    config = Config(
        mode=args.mode, frame_width=args.width, skip_frames=args.skip_frames,
        use_clahe=args.clahe, clahe_clip_limit=args.clahe_clip, clahe_tile=(args.clahe_tile, args.clahe_tile),
        model_path=args.model, conf_threshold=args.conf, imgsz=args.imgsz,
        blur_kernel=(args.blur, args.blur), mog2_history=args.mog2_history, mog2_var_threshold=args.mog2_var,
        binary_threshold=args.bin_thresh, morph_kernel=(args.morph_kernel, args.morph_kernel),
        morph_iterations=args.morph_iter, min_contour_area=args.min_area,
        max_distance=args.max_distance, max_disappeared=args.max_disappeared, line_pos=args.line_pos,
    )
    if args.roi:
        config.roi_points = parse_point_list(args.roi)
    if args.line:
        config.line_points = tuple(parse_point_list(args.line))
    return config


def resolve_counting_line(config, frame_shape):
    """Titik awal & akhir garis hitung dalam piksel."""
    relative_points = config.line_points or ((0.0, config.line_pos), (1.0, config.line_pos))
    start, end = relative_to_pixels(relative_points, frame_shape)
    return tuple(start.tolist()), tuple(end.tolist())


def default_run_name(source, config):
    stem = f"webcam{source}" if isinstance(source, int) else Path(source).stem
    return f"{stem}_{config.mode}" + ("_clahe" if config.use_clahe else "")


def main():
    args = parse_args()
    config = build_config(args)
    source = int(args.source) if args.source.isdigit() else args.source
    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        raise SystemExit(f"Video tidak bisa dibuka: {args.source}")
    source_fps = capture.get(cv2.CAP_PROP_FPS) or 30.0

    detector = YoloVehicleDetector(config) if config.mode == "yolo" else ClassicVehicleDetector(config)
    preprocessor = Preprocessor(config)
    run_name = args.name or default_run_name(source, config)
    ensure_dir(RESULTS_DIR)
    event_logger = EventLogger(RESULTS_DIR / f"event_{run_name}.csv")
    mode_label = "YOLOv8n + ByteTrack" if config.mode == "yolo" else "Klasik (MOG2)"

    show_windows = not args.no_show
    video_writer = None
    line_counter = None
    fps_meter = FpsMeter()
    frame_index = -1
    paused = False
    annotated_frame = None
    try:
        while True:
            if not paused:
                ok, frame = capture.read()
                if not ok:
                    break
                frame_index += 1
                if frame_index % (config.skip_frames + 1):
                    continue

                display_frame, detection_frame = preprocessor.process(frame)
                if line_counter is None:
                    line_counter = LineCounter(*resolve_counting_line(config, display_frame.shape))
                    roi_polygon = relative_to_pixels(config.roi_points, display_frame.shape)

                detections = detector.detect(detection_frame)
                for event in line_counter.update(detections, frame_index, frame_index / source_fps):
                    event_logger.log(event)
                    print(f"[{event.timestamp:6.2f}s] ID {event.track_id} {event.class_name} {event.direction}")

                current_fps = fps_meter.tick()
                annotated_frame = display_frame.copy()
                draw_roi(annotated_frame, roi_polygon)
                draw_counting_line(annotated_frame, line_counter.line_start, line_counter.line_end,
                                   frame_index, line_counter.last_crossing_frame)
                draw_detections(annotated_frame, detections)
                draw_count_panel(annotated_frame, line_counter.counts, current_fps, mode_label)

                if args.save:
                    if video_writer is None:
                        output_fps = source_fps / (config.skip_frames + 1)
                        height, width = annotated_frame.shape[:2]
                        video_writer = cv2.VideoWriter(str(RESULTS_DIR / f"video_{run_name}.mp4"),
                                                       cv2.VideoWriter_fourcc(*"mp4v"), output_fps, (width, height))
                    video_writer.write(annotated_frame)

            if show_windows and annotated_frame is not None:
                cv2.imshow(MAIN_WINDOW, annotated_frame)
                if config.mode == "classic" and "final" in detector.stage_images:
                    cv2.imshow(MASK_WINDOW, detector.stage_images["final"])
                key = cv2.waitKey(30 if paused else 1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("p"):
                    paused = not paused
                if key == ord("s"):
                    screenshot_path = ensure_dir(IMAGES_DIR) / f"screenshot_{run_name}_{frame_index}.png"
                    cv2.imwrite(str(screenshot_path), annotated_frame)
                    print(f"Screenshot disimpan: {screenshot_path}")
    finally:
        capture.release()
        event_logger.close()
        if video_writer is not None:
            video_writer.release()
        cv2.destroyAllWindows()

    counts = line_counter.counts if line_counter else {}
    save_summary_csv(RESULTS_DIR / f"ringkasan_{run_name}.csv", counts)
    save_json(RESULTS_DIR / f"info_{run_name}.json", {
        "source": str(args.source),
        "frames_read": frame_index + 1,
        "frames_processed": fps_meter.frame_count,
        "average_fps": round(fps_meter.average_fps, 2),
        "total_count": line_counter.total if line_counter else 0,
        "config": asdict(config),
    })
    print(f"\nSelesai: {fps_meter.frame_count} frame diproses, rata-rata {fps_meter.average_fps:.1f} FPS")
    for class_name, per_direction in sorted(counts.items()):
        print(f"  {class_name:<10} masuk={per_direction['masuk']:<4} keluar={per_direction['keluar']}")
    print(f"  TOTAL      {line_counter.total if line_counter else 0}")
    print(f"Hasil disimpan di folder {RESULTS_DIR}")


if __name__ == "__main__":
    main()
