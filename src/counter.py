"""Penghitung kendaraan berbasis perpotongan garis virtual."""
from collections import defaultdict
from dataclasses import dataclass

DIRECTION_IN = "masuk"
DIRECTION_OUT = "keluar"


def cross_product_sign(line_start, line_end, point):
    """Tanda cross product (B - A) x (P - A).

    Positif dan negatif menandakan titik P berada di sisi yang berbeda dari garis AB;
    nol berarti P tepat di garis.
    """
    (ax, ay), (bx, by), (px, py) = line_start, line_end, point
    value = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    return (value > 0) - (value < 0)


def side_of_line(line_start, line_end, point):
    """+1 untuk sisi positif, -1 untuk sisi lainnya (titik tepat di garis ikut -1
    supaya objek yang berhenti tepat di garis tetap terhitung saat melanjutkan)."""
    return 1 if cross_product_sign(line_start, line_end, point) > 0 else -1


def segments_intersect(p1, p2, q1, q2):
    """True bila lintasan objek p1-p2 berpindah sisi garis hitung q1-q2 di dalam ruas garisnya."""
    return (side_of_line(q1, q2, p1) != side_of_line(q1, q2, p2)
            and cross_product_sign(p1, p2, q1) * cross_product_sign(p1, p2, q2) <= 0)


@dataclass
class CountEvent:
    frame_index: int
    timestamp: float
    track_id: int
    class_name: str
    direction: str


class LineCounter:
    """Menghitung objek saat titik tengahnya berpindah sisi garis hitung.

    Arah "masuk" = berpindah ke sisi positif cross product, yaitu sisi KANAN garis bila
    dilihat dari titik awal ke titik akhir (koordinat gambar, sumbu y ke bawah).
    Contoh: garis horizontal kiri→kanan, sisi kanannya adalah bawah garis, sehingga
    "masuk" = bergerak ke bawah (mendekati kamera). Tukar urutan titik garis untuk
    membalik arah. Setiap track_id hanya dihitung satu kali.
    """

    def __init__(self, line_start, line_end):
        self.line_start = line_start
        self.line_end = line_end
        self.previous_centers = {}
        self.counted_ids = set()
        self.counts = defaultdict(lambda: {DIRECTION_IN: 0, DIRECTION_OUT: 0})
        self.last_crossing_frame = -1000

    def update(self, detections, frame_index, timestamp):
        """Proses deteksi satu frame dan kembalikan list CountEvent yang baru terjadi."""
        events = []
        for detection in detections:
            current_center = detection.center
            previous_center = self.previous_centers.get(detection.track_id)
            self.previous_centers[detection.track_id] = current_center
            if previous_center is None or detection.track_id in self.counted_ids:
                continue
            if not segments_intersect(previous_center, current_center, self.line_start, self.line_end):
                continue
            moved_to_positive = side_of_line(self.line_start, self.line_end, current_center) > 0
            direction = DIRECTION_IN if moved_to_positive else DIRECTION_OUT
            self.counted_ids.add(detection.track_id)
            self.counts[detection.class_name][direction] += 1
            self.last_crossing_frame = frame_index
            events.append(CountEvent(frame_index, timestamp, detection.track_id, detection.class_name, direction))
        return events

    @property
    def total(self):
        return sum(sum(per_direction.values()) for per_direction in self.counts.values())
