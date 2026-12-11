"""Fungsi menggambar anotasi di atas frame."""
import cv2

from counter import DIRECTION_IN, DIRECTION_OUT

CLASS_COLORS = {  # BGR
    "mobil": (0, 200, 0),
    "motor": (255, 160, 0),
    "bus": (0, 165, 255),
    "truk": (200, 0, 200),
    "kendaraan": (0, 220, 220),
}
LINE_COLOR = (0, 0, 255)
LINE_FLASH_COLOR = (0, 255, 0)
ROI_COLOR = (255, 255, 0)
FLASH_DURATION_FRAMES = 5
FONT = cv2.FONT_HERSHEY_SIMPLEX


def draw_detections(frame, detections):
    for detection in detections:
        x1, y1, x2, y2 = detection.bbox
        color = CLASS_COLORS.get(detection.class_name, (255, 255, 255))
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        label = f"#{detection.track_id} {detection.class_name}"
        if detection.confidence is not None:
            label += f" {detection.confidence:.2f}"
        (text_width, text_height), _ = cv2.getTextSize(label, FONT, 0.45, 1)
        cv2.rectangle(frame, (x1, y1 - text_height - 6), (x1 + text_width + 4, y1), color, -1)
        cv2.putText(frame, label, (x1 + 2, y1 - 4), FONT, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
        center_x, center_y = detection.center
        cv2.circle(frame, (round(center_x), round(center_y)), 3, color, -1)


def draw_counting_line(frame, line_start, line_end, frame_index, last_crossing_frame):
    """Garis merah, berubah hijau sesaat setelah ada kendaraan yang melintas."""
    flashing = frame_index - last_crossing_frame <= FLASH_DURATION_FRAMES
    cv2.line(frame, tuple(map(round, line_start)), tuple(map(round, line_end)),
             LINE_FLASH_COLOR if flashing else LINE_COLOR, 3)


def draw_roi(frame, roi_polygon):
    cv2.polylines(frame, [roi_polygon], True, ROI_COLOR, 1)


def draw_count_panel(frame, counts, fps, mode_label):
    """Panel semi-transparan di kiri atas: jumlah per kelas & arah, total, dan FPS."""
    table = [("Kelas", "Masuk", "Keluar")]
    total_in = total_out = 0
    for class_name in sorted(counts):
        count_in, count_out = counts[class_name][DIRECTION_IN], counts[class_name][DIRECTION_OUT]
        total_in += count_in
        total_out += count_out
        table.append((class_name, str(count_in), str(count_out)))
    table.append(("TOTAL", str(total_in), str(total_out)))
    rows = [(f"Mode: {mode_label}",)] + table + [(f"FPS: {fps:.1f}",)]

    line_height = 22
    column_x = (12, 120, 200)
    overlay = frame.copy()
    cv2.rectangle(overlay, (5, 5), (275, 15 + line_height * len(rows)), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, dst=frame)
    for row_index, cells in enumerate(rows):
        y = 26 + row_index * line_height
        for x, text in zip(column_x, cells):
            cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_PLAIN, 1.2, (255, 255, 255), 1, cv2.LINE_AA)
