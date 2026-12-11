"""Membangun Laporan UAS (.docx) dari hasil uji yang sebenarnya.

Semua angka dibaca dari folder hasil/ (ringkasan_*.csv, info_*.json, hitungan_manual.json),
dan potongan kode diambil langsung dari src/. Jalankan ulang setelah hitungan manual diisi:
    python src/evaluate.py --manual-file hasil/hitungan_manual.json
    python laporan/build_figures.py
    python laporan/build_report.py
Di Windows dengan Microsoft Word terpasang, daftar isi/gambar/tabel dan nomor halaman
diperbarui otomatis. Tanpa Word: buka file, tekan Ctrl+A lalu F9.
"""
import csv
import inspect
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import cv2
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import counter  # noqa: E402
import detection  # noqa: E402
import preprocessing  # noqa: E402
import tracker  # noqa: E402
from config import IMAGES_DIR, RESULTS_DIR, Config  # noqa: E402
from utils import read_summary_csv  # noqa: E402

IDENTITY = {
    "nama": "KUSUMA YUDA MUBAROK",
    "nim": "241011402348",
    "kelas": "05TPLE004",
    "dosen": "HARDIANSYAH, S.Kom., M.M., M.Kom.",
}
# Ganti dengan link asli setelah video diunggah (YouTube PUBLIK) dan source code dipublikasikan.
VIDEO_LINK = "[LINK_VIDEO]"
SOURCE_CODE_LINK = "[LINK_SOURCE_CODE]"
TITLE = "APLIKASI PENGHITUNG KENDARAAN PADA VIDEO LALU LINTAS MENGGUNAKAN YOLOv8, BYTETRACK, DAN BACKGROUND SUBTRACTION"
OUTPUT_PATH = ROOT / "laporan" / f"Laporan_UAS_{IDENTITY['nim']}.docx"
FONT = "Times New Roman"
FIGURE_STYLE = "Caption Gambar"
TABLE_STYLE = "Caption Tabel"
PLACEHOLDER_PATTERN = re.compile(r"(\[(?:ISI|LINK|BELUM)[^\]]*\])")
VIDEOS = ["siang", "malam", "padat"]
CLASSES = ["mobil", "motor", "bus", "truk"]
SCENARIO_LABELS = {"siang": "1. Siang, lancar", "malam": "2. Malam", "padat": "3. Padat/macet"}


# ----------------------------------------------------------------- data hasil uji
def load_run(run_name):
    summary_path = RESULTS_DIR / f"ringkasan_{run_name}.csv"
    if not summary_path.exists():
        return None
    with open(RESULTS_DIR / f"info_{run_name}.json", encoding="utf-8") as file:
        info = json.load(file)
    with open(summary_path, encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    directions = {row["kelas"]: (int(row["masuk"]), int(row["keluar"])) for row in rows}
    return {"counts": read_summary_csv(summary_path), "directions": directions, "info": info}


RUNS = {path.stem.removeprefix("ringkasan_"): load_run(path.stem.removeprefix("ringkasan_"))
        for path in sorted(RESULTS_DIR.glob("ringkasan_*.csv"))}
with open(RESULTS_DIR / "hitungan_manual.json", encoding="utf-8") as _file:
    MANUAL = json.load(_file)


def manual_count(video, class_name="total"):
    per_class = {name: value for name, value in MANUAL.get(video, {}).items() if value is not None}
    if class_name == "total":
        return per_class.get("total", sum(per_class.values()) if per_class else None)
    return per_class.get(class_name)


def total(run_name):
    return RUNS[run_name]["counts"].get("total", 0)


def count(run_name, class_name):
    return RUNS[run_name]["counts"].get(class_name, 0)


def direction(run_name, class_name="total"):
    return RUNS[run_name]["directions"].get(class_name, (0, 0))


def fps(run_name):
    return RUNS[run_name]["info"]["average_fps"]


def accuracy(predicted, manual):
    if manual is None:
        return None
    if manual == 0:
        return 100.0 if predicted == 0 else None
    return max(0.0, 1 - abs(predicted - manual) / manual) * 100


def number(value, decimals=1):
    """Format angka gaya Indonesia (koma desimal)."""
    return f"{value:.{decimals}f}".replace(".", ",")


def manual_text(video, class_name="total"):
    value = manual_count(video, class_name)
    return "[ISI MANUAL]" if value is None else str(value)


def accuracy_text(run_name, video, class_name="total"):
    manual = manual_count(video, class_name)
    if manual is None:
        return "[BELUM ADA]"
    value = accuracy(count(run_name, class_name) if class_name != "total" else total(run_name), manual)
    return "-" if value is None else f"{number(value)}%"


MANUAL_FILLED = all(manual_count(video) is not None for video in VIDEOS)


def mean_lightness_malam():
    frame = cv2.VideoCapture(str(ROOT / "dataset" / "malam.mp4"))
    frame.set(cv2.CAP_PROP_POS_FRAMES, 450)
    _, image = frame.read()
    resized = preprocessing.resize_frame(image, 960)
    enhanced = preprocessing.apply_clahe(resized, preprocessing.create_clahe(2.0, (8, 8)))
    return (cv2.cvtColor(resized, cv2.COLOR_BGR2LAB)[:, :, 0].mean(),
            cv2.cvtColor(enhanced, cv2.COLOR_BGR2LAB)[:, :, 0].mean())


# ----------------------------------------------------------------- helper dokumen
class Report:
    def __init__(self):
        self.document = Document()
        self.figure_numbers = {}
        self.table_numbers = {}
        self.chapter = 0
        self._setup_styles()
        self._setup_page(self.document.sections[0])

    # --- gaya & halaman
    def _setup_styles(self):
        styles = self.document.styles
        normal = styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(12)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        normal.paragraph_format.line_spacing = 1.5
        normal.paragraph_format.space_after = Pt(0)
        for level, size in [(1, 14), (2, 12), (3, 12)]:
            style = styles[f"Heading {level}"]
            style.font.name = FONT
            style.font.size = Pt(size)
            style.font.bold = True
            style.font.italic = False
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
            style.element.rPr.rFonts.set(qn("w:ascii"), FONT)
            style.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
            for theme_attribute in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                style.element.rPr.rFonts.attrib.pop(qn(theme_attribute), None)
            style.paragraph_format.space_before = Pt(18 if level == 1 else 12)
            style.paragraph_format.space_after = Pt(12 if level == 1 else 6)
            style.paragraph_format.line_spacing = 1.5
            style.paragraph_format.keep_with_next = True
            if level == 1:
                style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for name in (FIGURE_STYLE, TABLE_STYLE):
            style = styles.add_style(name, 1)  # 1 = paragraph style
            style.base_style = normal
            style.font.size = Pt(11)
            style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            style.paragraph_format.line_spacing = 1.0
            style.paragraph_format.space_before = Pt(4)
            style.paragraph_format.space_after = Pt(10)
        code = styles.add_style("Kode", 1)
        code.base_style = normal
        code.font.name = "Courier New"
        code.font.size = Pt(8)
        code.element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
        code.paragraph_format.line_spacing = 1.0
        code.paragraph_format.left_indent = Cm(0.5)

    @staticmethod
    def _setup_page(section):
        section.page_height, section.page_width = Cm(29.7), Cm(21.0)
        section.left_margin, section.top_margin = Cm(4), Cm(3)
        section.right_margin, section.bottom_margin = Cm(3), Cm(3)

    def new_section(self, page_format=None, start=1):
        """Section baru (halaman baru). page_format: None (tanpa nomor), 'lowerRoman', atau 'decimal'."""
        section = self.document.add_section(WD_SECTION.NEW_PAGE)
        self._setup_page(section)
        section.footer.is_linked_to_previous = False
        footer_paragraph = section.footer.paragraphs[0]
        footer_paragraph.text = ""
        for old_page_number_type in section._sectPr.findall(qn("w:pgNumType")):
            section._sectPr.remove(old_page_number_type)  # disalin dari section sebelumnya
        if page_format:
            page_number_type = OxmlElement("w:pgNumType")
            page_number_type.set(qn("w:fmt"), page_format)
            page_number_type.set(qn("w:start"), str(start))
            columns = section._sectPr.find(qn("w:cols"))  # urutan skema: pgNumType sebelum cols
            if columns is not None:
                columns.addprevious(page_number_type)
            else:
                section._sectPr.append(page_number_type)
            footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self.add_field(footer_paragraph, "PAGE", "1")
        return section

    @staticmethod
    def add_field(paragraph, instruction, placeholder=""):
        run = paragraph.add_run()
        begin = OxmlElement("w:fldChar")
        begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = instruction
        separate = OxmlElement("w:fldChar")
        separate.set(qn("w:fldCharType"), "separate")
        run._r.extend([begin, instr, separate])
        paragraph.add_run(placeholder)
        end_run = paragraph.add_run()
        end = OxmlElement("w:fldChar")
        end.set(qn("w:fldCharType"), "end")
        end_run._r.append(end)

    # --- teks
    def add_runs(self, paragraph, text, bold=False, italic=False):
        """Tulis teks; potongan [ISI ...]/[LINK ...]/[BELUM ...] diberi stabilo kuning."""
        for part in PLACEHOLDER_PATTERN.split(text):
            if not part:
                continue
            run = paragraph.add_run(part)
            run.bold = bold
            run.italic = italic
            if PLACEHOLDER_PATTERN.fullmatch(part):
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        return paragraph

    def paragraph(self, text, indent=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, italic=False, space_after=6):
        paragraph = self.document.add_paragraph()
        paragraph.alignment = align
        paragraph.paragraph_format.space_after = Pt(space_after)
        if indent:
            paragraph.paragraph_format.first_line_indent = Cm(1.25)
        return self.add_runs(paragraph, text, bold, italic)

    def bullets(self, items, numbered=False):
        for index, item in enumerate(items, 1):
            paragraph = self.document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            paragraph.paragraph_format.left_indent = Cm(1.0)
            paragraph.paragraph_format.first_line_indent = Cm(-0.6)
            paragraph.paragraph_format.space_after = Pt(3)
            self.add_runs(paragraph, f"{index}.\t" if numbered else "•\t")
            if isinstance(item, tuple):  # (judul tebal, penjelasan)
                self.add_runs(paragraph, item[0], bold=True)
                self.add_runs(paragraph, item[1])
            else:
                self.add_runs(paragraph, item)

    def chapter_heading(self, roman, title):
        self.chapter += 1
        paragraph = self.document.add_heading(level=1)
        paragraph.add_run(f"BAB {roman}")
        paragraph.add_run().add_break()
        paragraph.add_run(title)

    def heading(self, text, level=2):
        self.document.add_heading(text, level=level)

    def unnumbered_heading(self, text):
        self.document.add_heading(text, level=1)

    def page_break(self):
        self.document.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # --- gambar, tabel, kode
    def figure(self, image_path, caption, width_cm=14.5, key=None):
        number_in_chapter = sum(1 for value in self.figure_numbers.values() if value.startswith(f"{self.chapter}.")) + 1
        label = f"{self.chapter}.{number_in_chapter}"
        self.figure_numbers[key or caption] = label
        paragraph = self.document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.space_before = Pt(6)
        paragraph.add_run().add_picture(str(image_path), width=Cm(width_cm))
        caption_paragraph = self.document.add_paragraph(style=FIGURE_STYLE)
        self.add_runs(caption_paragraph, f"Gambar {label} ", bold=True)
        self.add_runs(caption_paragraph, caption)
        return label

    def table(self, header, rows, caption, column_widths=None, key=None, font_size=10):
        number_in_chapter = sum(1 for value in self.table_numbers.values() if value.startswith(f"{self.chapter}.")) + 1
        label = f"{self.chapter}.{number_in_chapter}"
        self.table_numbers[key or caption] = label
        caption_paragraph = self.document.add_paragraph(style=TABLE_STYLE)
        caption_paragraph.paragraph_format.keep_with_next = True
        self.add_runs(caption_paragraph, f"Tabel {label} ", bold=True)
        self.add_runs(caption_paragraph, caption)
        table = self.document.add_table(rows=1, cols=len(header))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for row_index, values in enumerate([header] + rows):
            cells = table.rows[0].cells if row_index == 0 else table.add_row().cells
            for cell, value in zip(cells, values):
                cell.text = ""
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.line_spacing = 1.0
                paragraph.paragraph_format.first_line_indent = Cm(0)
                self.add_runs(paragraph, str(value), bold=row_index == 0)
                for run in paragraph.runs:
                    run.font.size = Pt(font_size)
                if row_index == 0:
                    shading = OxmlElement("w:shd")
                    shading.set(qn("w:val"), "clear")
                    shading.set(qn("w:fill"), "D9E2F3")
                    cell._tc.get_or_add_tcPr().append(shading)
        # Lebar kolom diskalakan ke lebar area teks (21 - 4 - 3 = 14 cm); Word membaca gridCol + lebar sel.
        column_widths = column_widths or [1] * len(header)
        scale = 14.0 / sum(column_widths)
        table.autofit = False
        for column, width in zip(table.columns, column_widths):
            column.width = Cm(width * scale)
            for cell in column.cells:
                cell.width = Cm(width * scale)
        self.document.add_paragraph().paragraph_format.space_after = Pt(0)
        return label

    def code(self, source_code, caption=None):
        if caption:
            self.paragraph(caption, indent=False, italic=True, space_after=2)
        for line in source_code.rstrip().splitlines():
            paragraph = self.document.add_paragraph(style="Kode")
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.add_run(line.replace("\t", "    ") or " ")
        self.document.add_paragraph().paragraph_format.space_after = Pt(0)

    def save(self, path):
        self.document.save(path)


def source_of(obj):
    return inspect.getsource(obj)


# ----------------------------------------------------------------- isi laporan
def build_cover(report):
    document = report.document
    for text, size, bold, space in [
        ("LAPORAN PROJECT UJIAN AKHIR SEMESTER", 14, True, 6),
        ("MATA KULIAH PENGOLAHAN CITRA DIGITAL", 14, True, 36),
        (TITLE, 14, True, 60),
        ("Disusun oleh:", 12, False, 6),
        (f"Nama\t: {IDENTITY['nama']}", 12, False, 0),
        (f"NIM\t: {IDENTITY['nim']}", 12, False, 0),
        (f"Kelas\t: {IDENTITY['kelas']}", 12, False, 24),
        ("Dosen Pengampu:", 12, False, 0),
        (IDENTITY["dosen"], 12, True, 90),
        ("PROGRAM STUDI TEKNIK INFORMATIKA S-1", 14, True, 0),
        ("FAKULTAS ILMU KOMPUTER", 14, True, 0),
        ("UNIVERSITAS PAMULANG", 14, True, 0),
        ("TANGERANG SELATAN", 14, True, 0),
        ("2026", 14, True, 0),
    ]:
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(space)
        if text.startswith(("Nama", "NIM", "Kelas\t")):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.left_indent = Cm(3.5)
            paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(6))
        run = paragraph.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)


def build_front_matter(report):
    report.new_section("lowerRoman", 1)
    report.unnumbered_heading("KATA PENGANTAR")
    report.paragraph("Puji syukur penulis panjatkan ke hadirat Tuhan Yang Maha Esa karena atas rahmat dan karunia-Nya "
                     "laporan project Ujian Akhir Semester mata kuliah Pengolahan Citra Digital yang berjudul "
                     "“Aplikasi Penghitung Kendaraan pada Video Lalu Lintas Menggunakan YOLOv8, ByteTrack, dan "
                     "Background Subtraction” "
                     "dapat diselesaikan.")
    report.paragraph("Laporan ini membahas perancangan, implementasi, dan pengujian aplikasi yang menghitung jumlah "
                     "kendaraan dari video lalu lintas. Aplikasi menggabungkan beberapa teknik pengolahan citra, yaitu "
                     "resize, konversi ruang warna, CLAHE, masking ROI, Gaussian blur, background subtraction, "
                     "thresholding, operasi morfologi, deteksi contour, deteksi objek berbasis deep learning (YOLOv8), "
                     "dan pelacakan objek, ke dalam satu pipeline yang diuji pada tiga skenario kondisi jalan.")
    report.paragraph("Penulis mengucapkan terima kasih kepada Bapak Hardiansyah, S.Kom., M.M., M.Kom. "
                     "selaku dosen pengampu mata kuliah Pengolahan Citra Digital atas bimbingan selama perkuliahan, "
                     "serta kepada para pembuat video berlisensi terbuka yang dipakai sebagai data uji. Penulis menyadari "
                     "laporan ini masih memiliki kekurangan sehingga kritik dan saran sangat diharapkan.")
    paragraph = report.paragraph("Tangerang Selatan, Desember 2026", indent=False, align=WD_ALIGN_PARAGRAPH.RIGHT)
    paragraph.paragraph_format.space_before = Pt(24)
    report.paragraph("Penulis", indent=False, align=WD_ALIGN_PARAGRAPH.RIGHT)

    for title, instruction in [("DAFTAR ISI", 'TOC \\o "1-3" \\h \\z \\u'),
                               ("DAFTAR GAMBAR", f'TOC \\h \\z \\t "{FIGURE_STYLE},1"'),
                               ("DAFTAR TABEL", f'TOC \\h \\z \\t "{TABLE_STYLE},1"')]:
        report.page_break()
        heading = report.document.add_paragraph()
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        heading.paragraph_format.space_after = Pt(12)
        run = heading.add_run(title)
        run.bold = True
        run.font.size = Pt(14)
        report.add_field(report.document.add_paragraph(), instruction,
                         "Klik kanan lalu pilih Update Field (atau Ctrl+A, F9) untuk menampilkan daftar.")


def build_chapter_1(report):
    report.new_section("decimal", 1)
    report.chapter_heading("I", "PENDAHULUAN")
    report.heading("1.1 Latar Belakang")
    report.paragraph("Kemacetan lalu lintas merupakan masalah sehari-hari di kota besar di Indonesia, termasuk di wilayah "
                     "Jabodetabek. Penanganannya, mulai dari pengaturan durasi lampu lalu lintas, rekayasa arus, hingga "
                     "perencanaan pelebaran jalan, membutuhkan data volume kendaraan yang akurat dan terus diperbarui: "
                     "berapa kendaraan yang lewat, jenisnya apa, ke arah mana, dan pada jam berapa.")
    report.paragraph("Selama ini data volume lalu lintas banyak dikumpulkan dengan penghitungan manual oleh petugas di "
                     "lapangan atau dengan menonton ulang rekaman. Cara ini lambat, mahal, melelahkan, dan rawan salah "
                     "hitung ketika arus padat atau ketika pengamatan berlangsung berjam-jam. Di sisi lain, kamera "
                     "pengawas (CCTV) sudah banyak terpasang di jalan, tetapi rekamannya umumnya hanya dipakai untuk "
                     "pemantauan visual, belum diolah menjadi data kuantitatif.")
    report.paragraph("Pengolahan citra digital memungkinkan komputer mengekstrak informasi dari setiap frame video. Teknik "
                     "klasik seperti background subtraction, thresholding, dan operasi morfologi dapat memisahkan objek "
                     "bergerak dari latar belakang dengan komputasi ringan. Sementara itu, metode deep learning seperti "
                     "YOLO (You Only Look Once) mampu mendeteksi dan mengklasifikasikan kendaraan secara langsung. Jika "
                     "hasil deteksi dilacak antar frame dan dihitung ketika melintasi garis virtual, rekaman video dapat "
                     "diubah menjadi data jumlah kendaraan per jenis dan per arah secara otomatis.")
    report.paragraph("Berdasarkan hal tersebut, project ini membangun aplikasi penghitung kendaraan berbasis Python yang "
                     "berjalan pada laptop tanpa GPU. Aplikasi menyediakan dua mode, yaitu mode YOLO (YOLOv8n + ByteTrack) "
                     "dan mode klasik (MOG2 + morfologi + centroid tracker), agar kelebihan dan keterbatasan kedua "
                     "pendekatan dapat dibandingkan secara langsung pada kondisi siang, malam, dan padat.")
    report.heading("1.2 Identifikasi Masalah")
    report.bullets([
        "Penghitungan kendaraan secara manual lambat, membutuhkan banyak tenaga, dan rawan kesalahan.",
        "Rekaman kamera lalu lintas belum dimanfaatkan sebagai sumber data volume kendaraan.",
        "Kondisi pencahayaan (siang/malam) dan kepadatan (oklusi antarkendaraan) memengaruhi keberhasilan deteksi.",
        "Perangkat yang tersedia hanya laptop dengan CPU, sehingga metode yang dipilih harus cukup ringan untuk "
        "diproses mendekati waktu nyata.",
        "Satu kendaraan dapat terhitung lebih dari sekali bila tidak ada mekanisme pelacakan identitas objek.",
    ], numbered=True)
    report.heading("1.3 Rumusan Masalah")
    report.bullets([
        "Bagaimana merancang pipeline pengolahan citra yang mengintegrasikan preprocessing, deteksi, pelacakan, dan "
        "penghitungan untuk menghitung kendaraan per jenis dan per arah dari file video?",
        "Seberapa akurat dan seberapa cepat (FPS) aplikasi tersebut ketika dijalankan di CPU pada kondisi siang, malam, "
        "dan padat?",
        "Bagaimana pengaruh CLAHE serta perubahan parameter (luas contour minimum, kernel morfologi, kernel blur, "
        "ambang MOG2, confidence YOLO) terhadap hasil hitungan?",
        "Bagaimana perbandingan kinerja mode YOLO (deep learning) dengan mode klasik (background subtraction)?",
    ], numbered=True)
    report.heading("1.4 Tujuan")
    report.bullets([
        "Membangun aplikasi yang menggabungkan resize, CLAHE, ROI, deteksi (YOLOv8 atau MOG2 + morfologi + contour), "
        "pelacakan (ByteTrack atau centroid tracker), dan penghitungan garis virtual dalam satu pipeline (menjawab "
        "rumusan masalah 1).",
        "Mengukur jumlah hitungan, akurasi terhadap hitungan manual, dan FPS pada tiga skenario uji (menjawab rumusan "
        "masalah 2).",
        "Menganalisis pengaruh CLAHE pada video malam dan pengaruh variasi parameter terhadap hasil hitungan (menjawab "
        "rumusan masalah 3).",
        "Membandingkan mode YOLO dan mode klasik dari sisi jumlah hitungan, kecepatan, dan kondisi kegagalannya "
        "(menjawab rumusan masalah 4).",
    ], numbered=True)
    report.heading("1.5 Batasan Masalah")
    report.bullets([
        "Aplikasi dijalankan hanya dengan CPU (tanpa GPU) memakai model YOLOv8n pretrained COCO tanpa pelatihan ulang.",
        "Input berupa file video dari kamera statis (tidak bergerak/zoom); webcam didukung tetapi tidak diuji formal.",
        "Kelas kendaraan yang dihitung: mobil, motor, bus, dan truk (kelas COCO 2, 3, 5, 7). Mode klasik hanya "
        "menghitung “kendaraan” tanpa membedakan jenis.",
        "Pengujian memakai tiga video berlisensi terbuka dari Wikimedia Commons dan Mixkit dengan durasi 13–30 detik.",
        "Akurasi diukur dari selisih jumlah total (dan per kelas) terhadap hitungan manual, bukan dari ketepatan "
        "posisi bounding box.",
    ], numbered=True)
    report.heading("1.6 Manfaat")
    report.bullets([
        ("Bagi penulis: ", "menerapkan dan memahami secara langsung teknik pengolahan citra yang dipelajari di kelas "
                           "serta perbedaan metode klasik dengan deep learning."),
        ("Bagi pengelola lalu lintas: ", "memberi gambaran bahwa rekaman kamera dapat diolah menjadi data volume "
                                         "kendaraan secara otomatis dengan perangkat sederhana."),
        ("Bagi pembaca: ", "menjadi referensi implementasi pipeline penghitung kendaraan lengkap dengan kode sumber, "
                           "parameter yang dapat diubah, dan hasil pengujian yang dapat diulang."),
    ])


def build_chapter_2(report):
    report.chapter_heading("II", "DASAR TEORI")
    report.heading("2.1 Citra Digital, Ruang Warna, dan Video")
    report.paragraph("Citra digital adalah fungsi dua dimensi f(x, y) yang telah didiskretkan, baik koordinat spasialnya "
                     "maupun nilai intensitasnya; setiap elemen disebut piksel (Gonzalez & Woods, 2018). Citra berwarna "
                     "umumnya disimpan dalam tiga kanal merah, hijau, dan biru (RGB). OpenCV menyimpan urutan kanal "
                     "sebagai BGR, sehingga konversi ruang warna harus memakai kode yang sesuai (OpenCV, t.t.).")
    report.paragraph("Citra grayscale hanya memiliki satu kanal intensitas. OpenCV menghitungnya sebagai kombinasi bobot "
                     "Y = 0,299R + 0,587G + 0,114B. Ruang warna CIE L*a*b* (LAB) memisahkan kecerahan (L) dari informasi "
                     "warna (a dan b), sehingga kontras dapat diperbaiki pada kanal L tanpa menggeser warna. Video adalah "
                     "urutan citra (frame) yang ditampilkan dengan laju tertentu (frame per second, FPS); setiap frame "
                     "diproses sebagai citra tunggal, sedangkan informasi gerak diperoleh dengan membandingkan frame "
                     "yang berurutan.")
    report.heading("2.2 Resize dan Masking ROI")
    report.paragraph("Resize mengubah resolusi citra melalui interpolasi. Pada aplikasi ini lebar frame diperkecil menjadi "
                     "960 piksel dengan interpolasi area (INTER_AREA) yang menghasilkan citra halus saat memperkecil, "
                     "sekaligus mengurangi jumlah piksel yang diproses. Region of Interest (ROI) adalah bagian citra yang "
                     "relevan. ROI dibuat sebagai mask biner berbentuk poligon (255 di dalam, 0 di luar) lalu digabung "
                     "dengan operasi AND bitwise sehingga area di luar jalan, seperti langit atau pepohonan, tidak ikut "
                     "diproses.")
    report.heading("2.3 Histogram dan CLAHE")
    report.paragraph("Histogram citra menyatakan frekuensi kemunculan setiap tingkat intensitas. Histogram equalization "
                     "meratakan sebaran intensitas dengan fungsi transformasi berbasis distribusi kumulatif s_k = (L − 1) "
                     "Σ p(r_j) (Gonzalez & Woods, 2018). Pada citra malam, pemerataan global cenderung membuat lampu "
                     "kendaraan makin silau dan noise ikut menguat.")
    report.paragraph("Contrast Limited Adaptive Histogram Equalization (CLAHE) membagi citra menjadi petak-petak kecil "
                     "(tile), melakukan equalization di setiap petak, lalu menggabungkannya dengan interpolasi bilinear. "
                     "Histogram setiap petak dipotong pada batas clip limit dan kelebihannya disebar merata, sehingga "
                     "penguatan kontras dan noise dapat dikendalikan (Zuiderveld, 1994). Aplikasi ini menerapkan CLAHE "
                     "pada kanal L ruang warna LAB dengan clip limit 2,0 dan tile 8×8 sebagai nilai awal.")
    report.heading("2.4 Gaussian Blur")
    report.paragraph("Gaussian blur adalah filter penghalus (low-pass) yang mengonvolusi citra dengan kernel Gaussian "
                     "dua dimensi G(x, y) = (1 / 2πσ²) · exp(−(x² + y²) / 2σ²). Piksel di dekat pusat kernel memiliki "
                     "bobot terbesar. Filter ini meredam noise frekuensi tinggi (misalnya noise sensor dan getaran "
                     "daun) sebelum background subtraction. Kernel yang terlalu besar membuat tepi objek kabur dan objek "
                     "yang berdekatan menyatu. Jika σ diberi nilai 0, OpenCV menghitung σ otomatis dari ukuran kernel "
                     "(OpenCV, t.t.).")
    report.heading("2.5 Background Subtraction (MOG2)")
    report.paragraph("Background subtraction memisahkan objek bergerak (foreground) dari latar belakang dengan "
                     "membandingkan frame saat ini terhadap model latar. Stauffer dan Grimson (1999) memodelkan setiap "
                     "piksel sebagai campuran beberapa distribusi Gaussian (Gaussian Mixture Model). MOG2 adalah "
                     "pengembangan oleh Zivkovic (2004) serta Zivkovic dan van der Heijden (2006) yang memilih jumlah "
                     "komponen Gaussian per piksel secara adaptif dan memperbarui model secara rekursif.")
    report.paragraph("Parameter history menentukan berapa frame yang membentuk model latar, sedangkan varThreshold adalah "
                     "ambang jarak Mahalanobis kuadrat yang menentukan apakah sebuah piksel cocok dengan model latar. "
                     "Dengan detectShadows aktif, piksel bayangan diberi nilai 127, foreground 255, dan latar 0.")
    report.heading("2.6 Thresholding")
    report.paragraph("Thresholding mengubah citra menjadi citra biner: g(x, y) = 255 jika f(x, y) > T dan 0 jika tidak. "
                     "Pada aplikasi ini ambang T = 200 diterapkan pada keluaran MOG2 sehingga bayangan bernilai 127 "
                     "dibuang dan hanya foreground (255) yang dipertahankan.")
    report.heading("2.7 Operasi Morfologi")
    report.paragraph("Operasi morfologi memproses bentuk objek pada citra biner memakai elemen penstruktur (kernel) "
                     "(Gonzalez & Woods, 2018):")
    report.bullets([
        ("Erosi (A ⊖ B): ", "piksel bernilai 1 hanya jika seluruh kernel berada di dalam objek; objek menyusut dan "
                           "bintik kecil hilang."),
        ("Dilasi (A ⊕ B): ", "piksel bernilai 1 jika kernel menyentuh objek; objek menebal dan celah kecil tertutup."),
        ("Opening (A ∘ B = (A ⊖ B) ⊕ B): ", "erosi lalu dilasi; membuang noise kecil tanpa banyak mengubah ukuran "
                                            "objek besar."),
        ("Closing (A • B = (A ⊕ B) ⊖ B): ", "dilasi lalu erosi; menutup lubang dan menyambung bagian objek yang "
                                            "terputus, misalnya kaca mobil yang tidak terdeteksi sebagai foreground."),
    ])
    report.heading("2.8 Deteksi Contour")
    report.paragraph("Contour adalah kurva yang menghubungkan titik-titik batas suatu objek pada citra biner. OpenCV "
                     "menemukan contour dengan algoritma border following dari Suzuki dan Abe (1985). Dari setiap contour "
                     "dihitung luas (contourArea) dan kotak pembatas (boundingRect); contour dengan luas di bawah ambang "
                     "dianggap noise.")
    report.heading("2.9 Object Detection, CNN, dan YOLOv8")
    report.paragraph("Convolutional Neural Network (CNN) mempelajari fitur citra secara bertingkat melalui lapisan "
                     "konvolusi, mulai dari tepi dan tekstur hingga bentuk objek. Object detection berbasis CNN "
                     "menghasilkan kotak pembatas, kelas, dan skor keyakinan (confidence) untuk setiap objek. YOLO "
                     "memandang deteksi sebagai satu masalah regresi: citra diproses satu kali oleh jaringan untuk "
                     "memprediksi seluruh kotak dan kelas sekaligus, sehingga cepat (Redmon dkk., 2016).")
    report.paragraph("YOLOv8 dari Ultralytics adalah generasi YOLO yang memakai kepala deteksi anchor-free dan tersedia "
                     "dalam beberapa ukuran (Jocher dkk., 2023). Varian terkecil, YOLOv8n, dipilih agar dapat berjalan di "
                     "CPU. Model pretrained dilatih pada dataset COCO (Lin dkk., 2014) yang memiliki 80 kelas, termasuk "
                     "car (2), motorcycle (3), bus (5), dan truck (7). Hanya keempat kelas ini yang dipakai. Deteksi "
                     "dengan confidence di bawah conf_threshold dibuang; ukuran input imgsz menentukan resolusi citra "
                     "yang diolah jaringan.")
    report.heading("2.10 Object Tracking")
    report.paragraph("Object tracking memberi identitas (ID) yang konsisten pada objek yang sama di frame yang berbeda. "
                     "Tanpa tracking, sebuah kendaraan yang terlihat di puluhan frame akan terhitung berkali-kali. Dua "
                     "metode dipakai:")
    report.bullets([
        ("ByteTrack ", "(Zhang dkk., 2022): mengembangkan pendekatan SORT (Bewley dkk., 2016) yang memprediksi posisi "
                       "objek dengan Kalman filter lalu mencocokkannya dengan deteksi baru berdasarkan Intersection over "
                       "Union memakai algoritma Hungarian. Kelebihan ByteTrack adalah ikut memakai deteksi berconfidence "
                       "rendah pada tahap asosiasi kedua, sehingga objek yang tertutup sebagian tidak cepat kehilangan "
                       "ID."),
        ("Centroid tracker: ", "metode sederhana yang menghitung titik tengah (centroid) setiap kotak, lalu mencocokkan "
                               "centroid lama dengan centroid baru berdasarkan jarak Euclidean terdekat "
                               "d = √((x₁ − x₂)² + (y₁ − y₂)²). Pasangan dengan jarak di atas max_distance tidak "
                               "dicocokkan, dan objek yang tidak terlihat selama lebih dari max_disappeared frame "
                               "dihapus."),
    ])
    report.heading("2.11 Perpotongan Garis dengan Cross Product")
    report.paragraph("Untuk garis hitung AB dan titik P, nilai cross product dua dimensi c = (B_x − A_x)(P_y − A_y) − "
                     "(B_y − A_y)(P_x − A_x) bertanda positif jika P berada di satu sisi garis dan negatif jika di sisi "
                     "lainnya. Sebuah objek dianggap melintas jika tanda c untuk titik tengahnya berubah antara frame "
                     "sebelumnya dan frame sekarang, dan lintasannya memotong ruas garis AB (uji perpotongan dua ruas "
                     "garis). Arah perubahan tanda (negatif ke positif atau sebaliknya) menentukan arah lintasan.")
    report.heading("2.12 Penelitian Terkait")
    report.bullets([
        "Baş, Tekalp, dan Salman (2007) menghitung kendaraan dari video lalu lintas di Istanbul memakai background "
        "subtraction adaptif dan Kalman filter, dengan ukuran kotak pembatas yang disesuaikan menurut perkiraan jarak "
        "objek ke kamera. Penelitian ini menunjukkan bahwa pendekatan klasik dapat dipakai untuk analisis arus lalu "
        "lintas, sekaligus peka terhadap perubahan pencahayaan.",
        "Song dkk. (2019) membangun sistem deteksi dan penghitung kendaraan untuk jalan tol memakai YOLOv3, membagi "
        "permukaan jalan menjadi area jauh dan dekat, serta merilis dataset kendaraan jalan tol. Hasilnya menunjukkan "
        "bahwa objek kecil di area jauh merupakan sumber kesalahan utama, sehingga posisi area hitung berpengaruh "
        "terhadap akurasi.",
        "Mandal dan Adu-Gyamfi (2020) membandingkan beberapa kombinasi detektor (antara lain YOLO dan CenterNet) dengan "
        "tracker (SORT, DeepSORT, dan lainnya) untuk menghitung kendaraan, dan menemukan bahwa pemilihan pasangan "
        "detektor-tracker memengaruhi akurasi hitungan dan kecepatan secara nyata.",
    ], numbered=True)
    report.paragraph("Project ini mengikuti pola yang sama (deteksi → tracking → garis hitung), tetapi menyediakan dua "
                     "mode dalam satu aplikasi dan mengujinya di CPU, sehingga dampak setiap parameter dapat diamati "
                     "langsung.")


def build_chapter_3(report):
    report.chapter_heading("III", "PERANCANGAN DAN IMPLEMENTASI")
    report.heading("3.1 Arsitektur Sistem dan Flowchart")
    report.paragraph("Aplikasi disusun dari modul-modul terpisah dengan satu struktur data bersama, Detection(track_id, "
                     "class_name, confidence, bbox). Kedua detektor menghasilkan list Detection yang sudah memiliki "
                     "track ID, sehingga modul penghitung dan visualisasi tidak bergantung pada mode yang dipakai. "
                     "Gambar 3.1 menunjukkan alur lengkapnya.")
    report.figure(ROOT / "laporan" / "flowchart.png", "Flowchart sistem penghitung kendaraan (mode YOLO dan mode klasik)",
                  width_cm=12.5)
    report.table(["Modul", "Tanggung jawab"], [
        ["config.py", "Dataclass Config berisi seluruh parameter beserta efeknya"],
        ["preprocessing.py", "resize_frame, apply_clahe, build_roi_mask, apply_roi_mask, to_grayscale, apply_gaussian_blur, kelas Preprocessor"],
        ["detection.py", "Detection, YoloVehicleDetector (YOLOv8n + ByteTrack), ClassicVehicleDetector (MOG2 s.d. contour)"],
        ["tracker.py", "CentroidTracker untuk mode klasik"],
        ["counter.py", "cross_product_sign, segments_intersect, LineCounter"],
        ["visualization.py", "Menggambar kotak, ID, garis hitung, ROI, dan panel jumlah"],
        ["utils.py", "FpsMeter, EventLogger (CSV), penyimpanan ringkasan dan info run"],
        ["main.py", "Argumen CLI, loop video, kontrol keyboard, penyimpanan output"],
        ["evaluate.py", "Akurasi terhadap hitungan manual"],
    ], "Pembagian modul aplikasi", column_widths=[3.5, 10.5])

    report.heading("3.2 Input dan Dataset")
    report.paragraph("Data uji berupa tiga video lalu lintas dari kamera statis yang diunduh dari Wikimedia Commons dan "
                     "Mixkit. Ketiganya dikonversi ke MP4 1280×720 dengan OpenCV agar formatnya seragam; video malam "
                     "dipotong 30 detik (frame 600–1499) dari video asli berdurasi 160 detik. Rincian lisensi tercantum "
                     "di dataset/SUMBER.md dan Lampiran.")
    report.table(["Video", "Skenario", "Sumber & lisensi", "Resolusi, FPS, durasi"], [
        ["siang.mp4", "Siang, lancar, 2 arah", "“Motorway A40 - on bridge above the traffic”, Kathinka Engels, Wikimedia Commons, CC BY 3.0", "1280×720, 30 fps, 24,5 s (735 frame)"],
        ["malam.mp4", "Malam, jalan bebas hambatan", "“Cars driving at night”, Wikimedia Commons, CC BY 3.0", "1280×720, 30 fps, 30,0 s (900 frame)"],
        ["padat.mp4", "Macet, saling menutupi", "“Traffic jam on a highway in a pine forest”, Mixkit #3304, Mixkit Free License", "1280×720, 25 fps, 13,1 s (328 frame)"],
    ], "Dataset video pengujian", column_widths=[2.2, 3.0, 6.0, 3.3])
    report.figure(IMAGES_DIR / "input_dataset.png", "Contoh frame input ketiga video uji (siang, malam, padat)")

    report.heading("3.3 Preprocessing")
    report.paragraph("Setiap frame melewati tiga tahap preprocessing (Gambar 3.3): (1) resize ke lebar 960 piksel dengan "
                     "rasio aspek tetap; (2) CLAHE pada kanal L ruang warna LAB bila opsi --clahe aktif; (3) masking ROI "
                     "berbentuk poligon. ROI dinyatakan dalam koordinat relatif 0–1 sehingga tetap berlaku bila resolusi "
                     "diubah. Pada video malam ROI membuang 30% bagian atas frame (langit dan lampu kota), pada video "
                     "siang membuang 55% bagian atas (langit dan pepohonan). Frame tampilan tidak dihitamkan agar "
                     "pengguna tetap melihat seluruh jalan; hanya frame yang masuk ke detektor yang di-mask.")
    report.figure(IMAGES_DIR / "prep_tahapan.png", "Tahapan preprocessing pada frame video malam: original, resize, CLAHE, ROI")
    lightness_before, lightness_after = mean_lightness_malam()
    report.paragraph(f"Gambar 3.4 memperlihatkan histogram kanal L sebelum dan sesudah CLAHE pada frame yang sama. "
                     f"Rata-rata kecerahan naik dari {number(lightness_before, 0)} menjadi {number(lightness_after, 0)} "
                     "(skala 0–255) dan sebaran intensitas melebar ke kanan, artinya detail di area gelap menjadi lebih "
                     "terlihat.")
    report.figure(IMAGES_DIR / "histogram_clahe.png", "Histogram kanal L frame malam sebelum dan sesudah CLAHE")

    report.heading("3.4 Tahapan Metode")
    report.heading("3.4.1 Mode YOLO (YOLOv8n + ByteTrack)", level=3)
    report.paragraph("Frame hasil preprocessing dikirim ke model.track() milik Ultralytics dengan persist=True agar state "
                     "ByteTrack dipertahankan antar frame, classes=[2, 3, 5, 7] agar hanya kendaraan yang dideteksi, "
                     "conf=0,35, dan imgsz=640. Keluarannya berupa kotak, kelas, confidence, dan track ID, yang lalu "
                     "dikonversi menjadi objek Detection dengan nama kelas bahasa Indonesia (mobil, motor, bus, truk).")
    report.heading("3.4.2 Mode Klasik (MOG2 + Morfologi + Centroid Tracker)", level=3)
    report.paragraph("Mode klasik memproses frame melalui tujuh tahap berurutan (Gambar 3.5):")
    report.bullets([
        "Konversi BGR ke grayscale.",
        "Gaussian blur kernel 5×5 untuk meredam noise.",
        "Background subtraction MOG2 (history 500, varThreshold 50, detectShadows aktif).",
        "Threshold biner 200 untuk membuang bayangan (nilai 127).",
        "Opening 1 iterasi (kernel elips 5×5) untuk membuang bintik noise, closing 2 iterasi untuk menutup lubang, "
        "dan dilasi 1 iterasi untuk menyatukan bagian kendaraan yang terpisah.",
        "Deteksi contour eksternal; contour dengan luas < 800 piksel dibuang, sisanya diubah menjadi kotak pembatas.",
        "Centroid tracker memberi ID pada setiap kotak (max_distance 60 piksel, max_disappeared 15 frame).",
    ], numbered=True)
    report.paragraph("Tiga puluh frame pertama dipakai untuk melatih model latar dan belum dihitung, karena pada awal "
                     "video MOG2 masih menganggap sebagian besar piksel sebagai foreground. Opening sengaja dibatasi 1 "
                     "iterasi: pada uji awal, opening 2 iterasi menggerus mask mobil kecil yang sudah terpecah sehingga "
                     "kendaraan tidak terdeteksi.")
    report.figure(IMAGES_DIR / "klasik_tahapan.png", "Hasil setiap tahap pipeline mode klasik pada frame ke-250 video siang",
                  width_cm=14.5)
    report.figure(IMAGES_DIR / "klasik_sebelum_sesudah_morfologi.png", "Mask sebelum dan sesudah operasi morfologi")
    report.paragraph("Gambar 3.6 memperlihatkan efek morfologi: bintik-bintik kecil hilang dan blob setiap mobil menjadi "
                     "satu wilayah yang lebih utuh, sehingga satu kendaraan menghasilkan satu contour.")

    report.heading("3.5 Algoritma Counting")
    report.paragraph("Penghitungan dilakukan oleh kelas LineCounter. Garis hitung didefinisikan oleh titik awal A dan "
                     "titik akhir B. Untuk setiap deteksi, titik tengah kotak dibandingkan dengan titik tengah track ID "
                     "yang sama pada frame sebelumnya. Pseudocode-nya sebagai berikut:")
    report.code("""UNTUK setiap deteksi d pada frame ini:
    P_baru  <- titik tengah kotak d
    P_lama  <- posisi_sebelumnya[d.track_id]
    posisi_sebelumnya[d.track_id] <- P_baru
    JIKA P_lama tidak ada ATAU d.track_id sudah dihitung: lanjut
    sisi_lama <- tanda(cross(A, B, P_lama))     ; +1 atau -1
    sisi_baru <- tanda(cross(A, B, P_baru))
    JIKA sisi_lama != sisi_baru DAN ruas P_lama-P_baru memotong ruas A-B:
        arah <- "masuk" JIKA sisi_baru = +1 SELAIN ITU "keluar"
        jumlah[d.kelas][arah] += 1
        tandai d.track_id sudah dihitung
        catat event (waktu, frame, track_id, kelas, arah) ke CSV""")
    report.paragraph("Arah “masuk” berarti objek pindah ke sisi kanan garis bila dilihat dari A ke B. Untuk garis "
                     "horizontal kiri ke kanan, sisi kanan adalah bagian bawah frame, sehingga “masuk” berarti "
                     "mendekati kamera. Himpunan ID yang sudah dihitung menjamin satu track ID hanya dihitung sekali "
                     "walaupun kendaraan berhenti atau bergerak bolak-balik di atas garis. Titik yang tepat berada di "
                     "garis (c = 0) dimasukkan ke sisi negatif agar kendaraan yang berhenti tepat di garis tetap "
                     "terhitung saat melanjutkan perjalanan.")

    report.heading("3.6 Library dan Lingkungan")
    import importlib.metadata as metadata

    import numpy
    import torch
    import ultralytics
    report.table(["Komponen", "Versi / spesifikasi"], [
        ["Sistem operasi", "Windows 11 Home Single Language"],
        ["Laptop", "ASUS Zenbook UX5401ZAS, Intel Core i9-12900H (14 core / 20 thread), RAM 32 GB, tanpa GPU NVIDIA"],
        ["Python", platform.python_version()],
        ["OpenCV (opencv-python)", cv2.__version__],
        ["NumPy", numpy.__version__],
        ["Ultralytics", ultralytics.__version__],
        ["PyTorch (CPU)", torch.__version__],
        ["lap", metadata.version("lap")],
        ["python-docx / Matplotlib", f"{metadata.version('python-docx')} / {metadata.version('matplotlib')}"],
        ["Model", "yolov8n.pt (pretrained COCO, 3,2 juta parameter)"],
    ], "Library dan lingkungan pengujian", column_widths=[4.5, 10])
    config = Config()
    report.table(["Parameter", "Default", "Argumen CLI", "Efek bila diubah"], [
        ["conf_threshold", str(config.conf_threshold).replace(".", ","), "--conf", "Naik: deteksi palsu berkurang, kendaraan samar bisa terlewat"],
        ["imgsz", str(config.imgsz), "--imgsz", "Turun: lebih cepat, akurasi objek kecil menurun"],
        ["clahe_clip_limit, tile", "2,0; 8×8", "--clahe-clip, --clahe-tile", "Naik: kontras area gelap meningkat, noise ikut naik"],
        ["blur_kernel", "5×5", "--blur", "Naik: noise berkurang, objek berdekatan menyatu"],
        ["mog2_history, var_threshold", "500; 50", "--mog2-history, --mog2-var", "var turun: lebih sensitif, noise ikut menjadi foreground"],
        ["binary_threshold", "200", "--bin-thresh", "Di bawah 127: bayangan ikut menjadi objek"],
        ["morph_kernel, iterasi", "5×5; 2", "--morph-kernel, --morph-iter", "Naik: lubang tertutup, blob bergabung, objek kecil hilang"],
        ["min_contour_area", "800", "--min-area", "Naik: noise tersaring, kendaraan kecil/jauh terbuang"],
        ["line_pos / line", "0,6", "--line-pos, --line", "Menentukan lokasi hitung; garis di area objek kecil menurunkan hitungan"],
        ["max_distance, max_disappeared", "60; 15", "--max-distance, --max-disappeared", "Terlalu kecil: ID mudah berganti (hitung ganda)"],
    ], "Parameter utama yang dapat diubah", column_widths=[3.6, 2.0, 3.6, 5.3], font_size=9)

    report.heading("3.7 Antarmuka dan Kode Penting")
    report.paragraph("Aplikasi dijalankan dari terminal, misalnya python src/main.py --source dataset/siang.mp4 --mode yolo "
                     "--save. Jendela utama menampilkan kotak deteksi berwarna per kelas dengan label “#ID kelas "
                     "confidence”, titik tengah objek, garis hitung merah yang berkedip hijau saat ada kendaraan "
                     "melintas, garis ROI, serta panel jumlah per kelas dan arah beserta FPS. Pada mode klasik muncul "
                     "jendela kedua berisi foreground mask setelah morfologi. Tombol q untuk keluar, p untuk pause, dan "
                     "s untuk menyimpan screenshot.")
    report.figure(IMAGES_DIR / "hasil_siang_yolo.png", "Antarmuka mode YOLO pada video siang", width_cm=13)
    report.figure(IMAGES_DIR / "antarmuka_klasik.png", "Antarmuka mode klasik: jendela utama dan jendela foreground mask")
    report.paragraph("Berikut potongan kode penting yang diambil langsung dari source code project.")
    report.code(source_of(preprocessing.apply_clahe),
                "a) CLAHE pada kanal L (preprocessing.py). Konversi ke LAB memastikan hanya kecerahan yang diubah:")
    report.code(source_of(detection.ClassicVehicleDetector.extract_foreground_mask),
                "b) Pipeline mask mode klasik (detection.py): grayscale, blur, MOG2, threshold, opening, closing, dilasi:")
    report.code(source_of(detection.YoloVehicleDetector.detect),
                "c) Deteksi + tracking YOLO (detection.py). persist=True mempertahankan ID ByteTrack antar frame:")
    report.code(source_of(counter.cross_product_sign) + "\n" + source_of(counter.LineCounter.update),
                "d) Cross product dan logika penghitungan (counter.py):")
    report.code(source_of(tracker.CentroidTracker.update),
                "e) Pencocokan centroid dengan jarak Euclidean secara greedy (tracker.py):")


def scenario_rows():
    rows = []
    for video in VIDEOS:
        for mode, mode_label in [("yolo", "YOLO"), ("classic", "Klasik")]:
            run_name = f"{video}_{mode}"
            if run_name not in RUNS:
                continue
            masuk, keluar = direction(run_name)
            detail = ", ".join(f"{name} {count(run_name, name)}" for name in CLASSES if count(run_name, name)) \
                if mode == "yolo" else "tanpa kelas"
            rows.append([SCENARIO_LABELS[video], mode_label, f"{masuk} / {keluar}", str(total(run_name)), detail or "-",
                         manual_text(video), accuracy_text(run_name, video), number(fps(run_name))])
    return rows


def build_chapter_4(report):
    report.chapter_heading("IV", "HASIL DAN PENGUJIAN")
    report.heading("4.1 Prosedur Pengujian")
    report.paragraph("Setiap skenario dijalankan dalam mode headless (--no-show) dengan --save agar video hasil tersimpan. "
                     "Posisi garis hitung disesuaikan dengan geometri jalan: video siang memakai garis horizontal pada "
                     "80% tinggi frame (pada posisi default 60% garis jatuh dekat cakrawala, tempat kendaraan masih "
                     "terlalu kecil), video malam garis horizontal 60%, dan video padat garis vertikal di tengah frame "
                     "karena kendaraan bergerak mendatar. Hitungan manual dilakukan sendiri oleh penulis dengan menonton "
                     "video hasil dan menghitung kendaraan yang melewati garis yang sama. FPS adalah rata-rata seluruh "
                     "frame, termasuk waktu membaca video, preprocessing, deteksi, penghitungan, dan menggambar anotasi.")
    if not MANUAL_FILLED:
        report.paragraph("[ISI MANUAL: hitungan manual belum diisi di hasil/hitungan_manual.json. Kolom manual dan "
                         "akurasi di bab ini akan terisi otomatis setelah file tersebut diisi dan laporan dibangun "
                         "ulang.]", indent=False)

    report.heading("4.2 Hasil Setiap Skenario")
    report.table(["Skenario", "Mode", "Masuk / Keluar", "Total", "Rincian kelas", "Manual", "Akurasi", "FPS"],
                 scenario_rows(), "Hasil hitungan, akurasi, dan FPS setiap skenario",
                 column_widths=[2.4, 1.5, 1.8, 1.2, 3.4, 1.6, 1.8, 1.2], key="hasil", font_size=9)
    report.paragraph(f"Akurasi dihitung dengan rumus 1 − |prediksi − manual| / manual. Hasil hitungan bersifat "
                     f"deterministik: tiga kali pengulangan mode YOLO pada video siang selalu menghasilkan total "
                     f"{total('siang_yolo')}. Sebaliknya, FPS bervariasi tergantung beban dan mode daya laptop; pada "
                     f"pengulangan tersebut FPS YOLO berkisar antara {number(fps('siang_yolo'))} dan 22,4. Seluruh run "
                     f"YOLO pada lebar 960 piksel tetap di atas target 8 FPS.")

    yolo_rows = []
    for video in VIDEOS:
        run_name = f"{video}_yolo"
        for class_name in CLASSES:
            predicted, manual = count(run_name, class_name), manual_count(video, class_name)
            if predicted == 0 and not manual:
                continue
            yolo_rows.append([SCENARIO_LABELS[video], class_name, str(predicted), manual_text(video, class_name),
                              accuracy_text(run_name, video, class_name)])
    report.table(["Skenario", "Kelas", "Prediksi YOLO", "Manual", "Akurasi"], yolo_rows,
                 "Hasil hitungan mode YOLO per kelas kendaraan", column_widths=[3.5, 2.5, 3, 2.5, 2.5])

    report.heading("4.2.1 Skenario 1: Siang, Lalu Lintas Lancar", level=3)
    siang_ratio = total("siang_classic") / max(total("siang_yolo"), 1) * 100
    report.paragraph(f"Mode YOLO menghitung {total('siang_yolo')} kendaraan ({direction('siang_yolo')[0]} masuk, "
                     f"{direction('siang_yolo')[1]} keluar), sedangkan mode klasik hanya {total('siang_classic')} "
                     f"({number(siang_ratio, 0)}% dari hitungan YOLO). Pengamatan pada video hasil menunjukkan penyebab "
                     "utamanya: mobil berwarna gelap di jalur kiri hampir tidak muncul pada mask MOG2 karena nilai "
                     "grayscale-nya mirip aspal, sedangkan mobil putih dan perak terdeteksi dengan baik (Gambar 3.5). "
                     "Mode YOLO tidak bergantung pada perbedaan intensitas terhadap latar sehingga mobil gelap tetap "
                     "terdeteksi.")
    report.figure(IMAGES_DIR / "hasil_siang_yolo.png", "Output skenario siang, mode YOLO (frame 420)", width_cm=12.5)
    report.figure(IMAGES_DIR / "hasil_siang_classic.png", "Output skenario siang, mode klasik (frame 420)", width_cm=12.5)

    report.heading("4.2.2 Skenario 2: Malam (Pengaruh CLAHE)", level=3)
    lightness_before, lightness_after = mean_lightness_malam()
    report.table(["Run", "Masuk", "Keluar", "Total", "FPS"], [
        [name, *map(str, direction(name)), str(total(name)), number(fps(name))]
        for name in ["malam_yolo", "malam_yolo_clahe", "malam_classic", "malam_classic_clahe"]
    ], "Perbandingan hasil tanpa dan dengan CLAHE pada video malam", column_widths=[4.5, 2, 2, 2, 2])
    difference = total("malam_yolo_clahe") - total("malam_yolo")
    report.paragraph(f"CLAHE menaikkan rata-rata kecerahan kanal L dari {number(lightness_before, 0)} menjadi "
                     f"{number(lightness_after, 0)}. Pada mode YOLO, total hitungan berubah dari {total('malam_yolo')} "
                     f"menjadi {total('malam_yolo_clahe')} ({'+' if difference >= 0 else ''}{difference}). Perubahan "
                     "ini tidak otomatis berarti lebih baik atau lebih buruk; penentunya adalah hitungan manual "
                     f"({manual_text('malam')}): akurasi tanpa CLAHE {accuracy_text('malam_yolo', 'malam')}, dengan "
                     f"CLAHE {accuracy_text('malam_yolo_clahe', 'malam')}. Video malam yang dipakai sudah cukup terang "
                     "di area jalan karena lampu kendaraan dan penerangan jalan, sehingga ruang perbaikan CLAHE kecil, "
                     "sementara CLAHE juga memperkuat silau lampu dan noise yang dapat mengubah bentuk kendaraan yang "
                     "dilihat YOLO. CLAHE juga menambah waktu proses per frame.")
    report.paragraph(f"Mode klasik hanya menghitung {total('malam_classic')} kendaraan tanpa CLAHE dan "
                     f"{total('malam_classic_clahe')} dengan CLAHE, jauh di bawah YOLO. Gambar 4.5 menjelaskan "
                     "penyebabnya: badan mobil yang gelap tidak berbeda dari aspal gelap, sehingga mask hanya berisi "
                     "bercak lampu depan, lampu belakang, dan pantulan cahaya di jalan. Bercak-bercak ini kecil (di "
                     "bawah 800 piksel) dan terpecah, sehingga dibuang oleh filter luas contour. Ini adalah salah satu "
                     "kondisi kegagalan utama mode klasik.")
    report.figure(IMAGES_DIR / "perbandingan_clahe.png", "Output mode YOLO pada video malam tanpa dan dengan CLAHE (frame 450)")
    report.figure(IMAGES_DIR / "hasil_malam_classic.png", "Output mode klasik pada video malam (frame 450)", width_cm=12.5)
    report.figure(IMAGES_DIR / "klasik_malam_mask.png", "Mask mode klasik pada video malam: hanya lampu dan pantulan yang tersisa")

    report.heading("4.2.3 Skenario 3: Padat/Macet (Oklusi)", level=3)
    padat_in, padat_out = direction("padat_yolo")
    report.paragraph(f"Pada video macet, seluruh kendaraan bergerak perlahan dari kiri ke kanan dan sering berhenti. "
                     f"Mode YOLO menghitung {total('padat_yolo')} kendaraan ({padat_in} masuk, {padat_out} keluar). "
                     "Karena arus hanya satu arah, setiap hitungan “keluar” adalah kesalahan. Kesalahan ini "
                     "berasal dari kendaraan yang tertutup sebagian oleh kendaraan di depannya: kotak deteksinya "
                     "berconfidence rendah dan ukurannya berubah-ubah, sehingga titik tengahnya bergeser mundur melewati "
                     "garis. Mode klasik tidak menghitung satu pun kendaraan "
                     f"({total('padat_classic')}): kendaraan sudah ada sejak frame pertama sehingga ikut menjadi bagian "
                     "model latar, dan karena bergerak sangat lambat serta berdempetan, foreground yang muncul hanya "
                     "berupa tepi-tepi kecil yang tidak lolos filter luas contour.")
    report.figure(IMAGES_DIR / "hasil_padat_yolo.png", "Output skenario padat, mode YOLO dengan garis hitung vertikal (frame 250)",
                  width_cm=12.5)
    report.figure(IMAGES_DIR / "hasil_padat_classic.png", "Output skenario padat, mode klasik (frame 250)", width_cm=12.5)

    report.heading("4.3 Skenario 4: Pengaruh Perubahan Parameter", level=2)
    report.paragraph("Parameter mode klasik diubah satu per satu pada video siang, sementara parameter lain tetap di "
                     "nilai default. Hasilnya ditunjukkan pada Tabel 4.4 dan Gambar 4.8.")
    default_total = total("siang_classic")
    rows = []
    for parameter, items in [("min_contour_area", [("300", "area300"), ("800 (default)", None), ("1600", "area1600"), ("3000", "area3000")]),
                             ("morph_kernel", [("3×3", "morph3"), ("5×5 (default)", None), ("9×9", "morph9"), ("15×15", "morph15")]),
                             ("blur_kernel", [("3×3", "blur3"), ("5×5 (default)", None), ("11×11", "blur11"), ("21×21", "blur21")]),
                             ("mog2_var_threshold", [("16", "var16"), ("50 (default)", None), ("100", "var100")])]:
        for value_label, suffix in items:
            run_name = f"siang_classic_{suffix}" if suffix else "siang_classic"
            change = total(run_name) - default_total
            rows.append([parameter, value_label, str(total(run_name)), f"{'+' if change > 0 else ''}{change}" if suffix else "-",
                         number(fps(run_name))])
    report.table(["Parameter", "Nilai", "Total", "Selisih vs default", "FPS"], rows,
                 "Pengaruh variasi parameter mode klasik (video siang)", column_widths=[4, 3, 2, 3, 2], key="param")
    report.figure(IMAGES_DIR / "grafik_parameter.png", "Total hitungan mode klasik untuk setiap variasi parameter", width_cm=15)
    report.bullets([
        ("min_contour_area ", f"paling berpengaruh. Menurunkan ke 300 menaikkan hitungan menjadi "
                              f"{total('siang_classic_area300')} karena mobil kecil dan mask yang terpecah ikut lolos; "
                              f"menaikkan ke 1600 dan 3000 menurunkan hitungan menjadi {total('siang_classic_area1600')} dan "
                              f"{total('siang_classic_area3000')} karena mobil biasa ikut terbuang dan hanya truk/kendaraan "
                              "besar yang tersisa. Nilai kecil juga berisiko menghitung noise atau satu mobil yang terpecah "
                              "menjadi dua blob."),
        ("morph_kernel: ", f"kernel 3×3 menghasilkan {total('siang_classic_morph3')}, sedangkan 15×15 hanya "
                           f"{total('siang_classic_morph15')}. Kernel besar membuat opening menghapus mobil kecil dan "
                           "closing/dilasi menggabungkan kendaraan yang berdekatan menjadi satu blob, sehingga dua mobil "
                           "terhitung satu."),
        ("blur_kernel: ", f"3×3 sampai 11×11 menghasilkan hitungan yang sama ({total('siang_classic_blur3')}), "
                          f"sedangkan 21×21 turun menjadi {total('siang_classic_blur21')} karena tepi kendaraan terlalu "
                          "kabur sehingga perbedaan terhadap latar melemah dan kendaraan berdekatan menyatu."),
        ("mog2_var_threshold: ", f"nilai 16 dan 100 menghasilkan {total('siang_classic_var16')} dan "
                                 f"{total('siang_classic_var100')}, sedikit di bawah default. Nilai kecil membuat noise "
                                 "ikut menjadi foreground sehingga blob saling menempel; nilai besar membuat bagian "
                                 "kendaraan yang kontrasnya rendah hilang dari mask."),
    ])
    report.paragraph("Parameter mode YOLO juga diuji pada video siang (Tabel 4.5).")
    report.table(["Variasi", "Total", "Masuk / Keluar", "FPS"], [
        [label, str(total(name)), "{} / {}".format(*direction(name)), number(fps(name))]
        for label, name in [("Default (conf 0,35; imgsz 640)", "siang_yolo"), ("conf 0,2", "siang_yolo_conf0.2"),
                            ("conf 0,6", "siang_yolo_conf0.6"), ("imgsz 416", "siang_yolo_imgsz416"),
                            ("skip-frames 1 (proses 1 dari 2 frame)", "siang_yolo_skip1")]
    ], "Pengaruh variasi parameter mode YOLO (video siang)", column_widths=[6, 2, 3, 2])
    report.paragraph(f"Total hitungan YOLO relatif stabil ({min(total(n) for n in ['siang_yolo_conf0.2', 'siang_yolo_conf0.6', 'siang_yolo_imgsz416', 'siang_yolo_skip1', 'siang_yolo'])}"
                     f"–{max(total(n) for n in ['siang_yolo_conf0.2', 'siang_yolo_conf0.6', 'siang_yolo_imgsz416', 'siang_yolo_skip1', 'siang_yolo'])}) "
                     "terhadap perubahan parameter pada video siang yang terang. Menaikkan confidence ke 0,6 menghilangkan "
                     "satu hitungan truk karena truk yang jauh terdeteksi dengan confidence rendah. imgsz 416 mengurangi "
                     "hitungan karena objek kecil kehilangan detail, tetapi mempercepat proses. Melewati satu frame "
                     "(skip-frames 1) mempercepat proses dengan hasil hampir sama, karena pada 30 fps kendaraan hanya "
                     "berpindah beberapa piksel antar frame. Perbedaan FPS antarbaris juga dipengaruhi variasi beban "
                     "laptop, sehingga hanya perbedaan besar yang dapat ditafsirkan.")

    report.heading("4.4 Perbandingan Mode YOLO dan Mode Klasik")
    report.figure(IMAGES_DIR / "grafik_mode.png", "Perbandingan total hitungan dan FPS mode YOLO dan klasik per skenario",
                  width_cm=15)
    report.table(["Aspek", "Mode YOLO", "Mode Klasik"], [
        ["Total hitungan (siang / malam / padat)", f"{total('siang_yolo')} / {total('malam_yolo')} / {total('padat_yolo')}",
         f"{total('siang_classic')} / {total('malam_classic')} / {total('padat_classic')}"],
        ["Rata-rata FPS (siang / malam / padat)", f"{number(fps('siang_yolo'))} / {number(fps('malam_yolo'))} / {number(fps('padat_yolo'))}",
         f"{number(fps('siang_classic'))} / {number(fps('malam_classic'))} / {number(fps('padat_classic'))}"],
        ["Jenis kendaraan", "Mobil, motor, bus, truk", "Tidak dibedakan"],
        ["Kendaraan gelap / malam", "Tetap terdeteksi", "Sering terlewat"],
        ["Kendaraan diam / macet", "Tetap terdeteksi; oklusi dapat menimbulkan arah salah", "Gagal (ikut menjadi latar)"],
        ["Kebutuhan model", "Bobot pretrained 6 MB + PyTorch", "Tidak ada, cukup OpenCV"],
        ["Parameter yang perlu disetel", "Sedikit (conf, imgsz)", "Banyak dan peka per video"],
    ], "Perbandingan mode YOLO dan mode klasik", column_widths=[4.8, 5, 4.7])
    report.paragraph(f"Mode klasik 2–4 kali lebih cepat (sekitar {number(fps('siang_classic'), 0)} FPS) karena hanya "
                     "memakai operasi citra sederhana, tetapi hitungannya jauh lebih rendah di ketiga skenario dan "
                     "sangat bergantung pada kontras kendaraan terhadap latar. Mode YOLO lebih lambat namun tetap di "
                     "atas 8 FPS, mampu membedakan jenis kendaraan, dan jauh lebih tahan terhadap kendaraan gelap, "
                     "malam hari, dan kendaraan yang berhenti.")

    report.heading("4.5 Analisis Keberhasilan, Kegagalan, dan Keterbatasan")
    report.paragraph("Aplikasi berhasil menjalankan seluruh pipeline dari input video hingga output video beranotasi, "
                     "CSV event, dan CSV ringkasan pada kedua mode, di CPU, tanpa error. Mekanisme himpunan ID yang sudah "
                     "dihitung mencegah satu track ID terhitung dua kali. Kondisi saat aplikasi gagal atau kurang akurat "
                     "yang teramati selama pengujian:")
    report.bullets([
        ("Kendaraan gelap pada mode klasik: ", "kontras grayscale terhadap aspal terlalu kecil sehingga tidak muncul di mask."),
        ("Malam hari pada mode klasik: ", "hanya lampu dan pantulan yang tersegmentasi; badan kendaraan tidak terlihat."),
        ("Lalu lintas macet pada mode klasik: ", "kendaraan yang diam atau merayap terserap ke model latar sehingga "
                                                 "tidak terdeteksi sama sekali."),
        ("Oklusi pada mode YOLO: ", "kendaraan yang tertutup sebagian menghasilkan kotak tidak stabil; titik tengahnya "
                                    "dapat melompat sehingga arah tercatat salah, dan bila ID berganti (ID switch) satu "
                                    "kendaraan dapat terhitung dua kali."),
        ("Objek kecil di kejauhan: ", "garis hitung yang diletakkan dekat cakrawala membuat kendaraan masih terlalu kecil "
                                     "untuk dideteksi; posisi garis harus disesuaikan untuk setiap video."),
        ("Kamera bergerak: ", "pada uji awal, video yang kameranya bergeser/zoom menghasilkan banyak hitungan palsu "
                              "karena garis hitung ikut bergeser terhadap jalan. Video tersebut tidak dipakai, dan "
                              "aplikasi dibatasi untuk kamera statis."),
        ("Klasifikasi: ", "YOLOv8n pretrained COCO kadang tertukar antara bus dan truk atau antara mobil besar dan truk."),
    ])
    report.paragraph("Keterbatasan lain: FPS bergantung pada spesifikasi dan kondisi laptop; video uji relatif pendek "
                     "(13–30 detik); garis hitung dan ROI ditentukan manual per video; dan mode klasik tidak membedakan "
                     "jenis kendaraan.")


def build_chapter_5(report):
    report.chapter_heading("V", "KESIMPULAN DAN SARAN")
    report.heading("5.1 Kesimpulan")
    accuracy_summary = ", ".join(f"{label} {accuracy_text(f'{video}_yolo', video)}" for video, label in
                                 [("siang", "siang"), ("malam", "malam"), ("padat", "padat")])
    report.bullets([
        "Pipeline yang mengintegrasikan resize, CLAHE, masking ROI, deteksi (YOLOv8n atau grayscale-blur-MOG2-"
        "threshold-morfologi-contour), tracking (ByteTrack atau centroid tracker), dan counting dengan cross product "
        "berhasil dibangun dan menghasilkan hitungan per kelas dan per arah, video beranotasi, serta file CSV.",
        f"Pada CPU Intel Core i9-12900H, mode YOLO menghitung {total('siang_yolo')}, {total('malam_yolo')}, dan "
        f"{total('padat_yolo')} kendaraan pada skenario siang, malam, dan padat dengan {number(fps('siang_yolo'))}–"
        f"{number(max(fps('malam_yolo'), fps('padat_yolo'), fps('siang_yolo')))} FPS (di atas target 8 FPS). Akurasi "
        f"mode YOLO terhadap hitungan manual: {accuracy_summary}.",
        f"CLAHE menaikkan kecerahan rata-rata video malam, tetapi mengubah hitungan YOLO dari {total('malam_yolo')} "
        f"menjadi {total('malam_yolo_clahe')} dan menurunkan FPS, sehingga CLAHE hanya bermanfaat bila video benar-benar "
        f"gelap. Pada mode klasik, min_contour_area adalah parameter paling berpengaruh (hitungan "
        f"{total('siang_classic_area300')} hingga {total('siang_classic_area3000')}), diikuti ukuran kernel morfologi.",
        f"Mode YOLO lebih andal di ketiga skenario, sedangkan mode klasik 2–4 kali lebih cepat namun hanya menghitung "
        f"{total('siang_classic')} kendaraan pada siang hari, {total('malam_classic')} pada malam hari, dan gagal total "
        f"({total('padat_classic')}) pada kondisi macet.",
    ], numbered=True)
    report.heading("5.2 Saran")
    report.bullets([
        "Melatih ulang (fine-tuning) YOLO dengan data kendaraan Indonesia, terutama sepeda motor dan angkutan kota, agar "
        "klasifikasi lebih tepat.",
        "Menambahkan zona hitung berbentuk poligon atau dua garis berurutan untuk mengurangi kesalahan arah akibat oklusi.",
        "Menerapkan CLAHE secara adaptif, misalnya hanya bila rata-rata kecerahan frame di bawah ambang tertentu.",
        "Menambahkan antarmuka grafis untuk menggambar garis hitung dan ROI langsung di atas video.",
        "Menguji pada video berdurasi lebih panjang dari CCTV lalu lintas di Indonesia dan memakai GPU atau model "
        "terkuantisasi (ONNX/OpenVINO) untuk meningkatkan FPS.",
    ], numbered=True)


def build_references(report):
    report.page_break()
    report.unnumbered_heading("DAFTAR PUSTAKA")
    references = [
        "Baş, E., Tekalp, A. M., & Salman, F. S. (2007). Automatic vehicle counting from video for traffic flow analysis. "
        "Dalam 2007 IEEE Intelligent Vehicles Symposium. IEEE.",
        "Bewley, A., Ge, Z., Ott, L., Ramos, F., & Upcroft, B. (2016). Simple online and realtime tracking. Dalam 2016 IEEE "
        "International Conference on Image Processing (ICIP) (hlm. 3464–3468). IEEE.",
        "Bradski, G. (2000). The OpenCV library. Dr. Dobb's Journal of Software Tools, 25(11), 120–125.",
        "Gonzalez, R. C., & Woods, R. E. (2018). Digital image processing (Edisi ke-4). Pearson.",
        "Jocher, G., Chaurasia, A., & Qiu, J. (2023). Ultralytics YOLOv8 (Versi 8.0.0) [Perangkat lunak]. "
        "https://github.com/ultralytics/ultralytics",
        "Lin, T.-Y., Maire, M., Belongie, S., Hays, J., Perona, P., Ramanan, D., Dollár, P., & Zitnick, C. L. (2014). "
        "Microsoft COCO: Common objects in context. Dalam Computer Vision – ECCV 2014 (hlm. 740–755). Springer.",
        "Mandal, V., & Adu-Gyamfi, Y. (2020). Object detection and tracking algorithms for vehicle counting: A comparative "
        "analysis. arXiv. https://arxiv.org/abs/2007.16198",
        "OpenCV. (t.t.). OpenCV documentation (4.x). Diakses 8 Desember 2026, dari https://docs.opencv.org/4.x/",
        "Redmon, J., Divvala, S., Girshick, R., & Farhadi, A. (2016). You only look once: Unified, real-time object "
        "detection. Dalam Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR) "
        "(hlm. 779–788).",
        "Song, H., Liang, H., Li, H., Dai, Z., & Yun, X. (2019). Vision-based vehicle detection and counting system using "
        "deep learning in highway scenes. European Transport Research Review, 11, Artikel 51. "
        "https://doi.org/10.1186/s12544-019-0390-4",
        "Stauffer, C., & Grimson, W. E. L. (1999). Adaptive background mixture models for real-time tracking. Dalam "
        "Proceedings of the IEEE Computer Society Conference on Computer Vision and Pattern Recognition (Vol. 2, "
        "hlm. 246–252). IEEE.",
        "Suzuki, S., & Abe, K. (1985). Topological structural analysis of digitized binary images by border following. "
        "Computer Vision, Graphics, and Image Processing, 30(1), 32–46.",
        "Ultralytics. (t.t.). Ultralytics YOLO docs: Multi-object tracking. Diakses 8 Desember 2026, dari "
        "https://docs.ultralytics.com/modes/track/",
        "Zhang, Y., Sun, P., Jiang, Y., Yu, D., Weng, F., Yuan, Z., Luo, P., Liu, W., & Wang, X. (2022). ByteTrack: "
        "Multi-object tracking by associating every detection box. Dalam Computer Vision – ECCV 2022 (hlm. 1–21). "
        "Springer.",
        "Zivkovic, Z. (2004). Improved adaptive Gaussian mixture model for background subtraction. Dalam Proceedings of "
        "the 17th International Conference on Pattern Recognition (ICPR) (Vol. 2, hlm. 28–31). IEEE.",
        "Zivkovic, Z., & van der Heijden, F. (2006). Efficient adaptive density estimation per image pixel for the task "
        "of background subtraction. Pattern Recognition Letters, 27(7), 773–780.",
        "Zuiderveld, K. (1994). Contrast limited adaptive histogram equalization. Dalam P. S. Heckbert (Ed.), Graphics "
        "Gems IV (hlm. 474–485). Academic Press.",
    ]
    for reference in references:
        paragraph = report.paragraph(reference, indent=False, space_after=6)
        paragraph.paragraph_format.left_indent = Cm(1.25)
        paragraph.paragraph_format.first_line_indent = Cm(-1.25)
        paragraph.paragraph_format.line_spacing = 1.0


def build_appendix(report):
    report.page_break()
    report.chapter = "L"  # nomor tabel/gambar lampiran: L.1, L.2, ...
    report.unnumbered_heading("LAMPIRAN")
    report.heading("Lampiran 1. Link Video Presentasi dan Source Code")
    report.bullets([f"Video presentasi (YouTube, publik): {VIDEO_LINK}",
                    f"Source code: {SOURCE_CODE_LINK}"])
    report.heading("Lampiran 2. Pernyataan Penggunaan Bantuan AI")
    report.paragraph("Dalam pengerjaan project ini penulis menggunakan bantuan AI, yaitu Claude (Anthropic), untuk "
                     "membantu menulis kode program, menyusun laporan, dan menyiapkan naskah video presentasi. Seluruh "
                     "kode telah penulis baca, jalankan, dan uji pada tiga skenario. Penulis memahami cara kerja setiap "
                     "modul, mampu menjelaskan pengaruh setiap parameter, serta mampu memodifikasi dan menjalankan ulang "
                     "program. Angka hasil pengujian dalam laporan ini berasal dari hasil run program yang sebenarnya, "
                     "dan hitungan manual dilakukan sendiri oleh penulis.")
    report.heading("Lampiran 3. Sumber Dataset dan Model Pretrained")
    report.table(["Item", "Sumber", "Lisensi"], [
        ["siang.mp4", "Kathinka Engels, “Motorway A40 - on bridge above the traffic”. "
                      "https://commons.wikimedia.org/wiki/File:Motorway_A40_-_on_bridge_above_the_traffic.webm", "CC BY 3.0"],
        ["malam.mp4", "“Cars driving at night” (detik 20–50). "
                      "https://commons.wikimedia.org/wiki/File:Cars_driving_at_night.webm", "CC BY 3.0"],
        ["padat.mp4", "Mixkit #3304, “Traffic jam on a highway in a pine forest”. "
                      "https://mixkit.co/free-stock-video/traffic-jam-on-a-highway-in-a-pine-forest-3304/", "Mixkit Free License"],
        ["yolov8n.pt", "Ultralytics, https://github.com/ultralytics/assets/releases", "AGPL-3.0"],
    ], "Sumber dataset dan model", column_widths=[2.3, 9.7, 2.5], font_size=9)
    report.heading("Lampiran 4. Perintah Pengujian")
    report.code("""python src/main.py --source dataset/siang.mp4 --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --mode yolo --save
python src/main.py --source dataset/siang.mp4 --line-pos 0.8 --roi "0,0.55;1,0.55;1,1;0,1" --mode classic --save
python src/main.py --source dataset/malam.mp4 --line-pos 0.6 --roi "0,0.3;1,0.3;1,1;0,1" --mode yolo [--clahe] --save
python src/main.py --source dataset/malam.mp4 --line-pos 0.6 --roi "0,0.3;1,0.3;1,1;0,1" --mode classic [--clahe] --save
python src/main.py --source dataset/padat.mp4 --line "0.5,1;0.5,0.55" --mode yolo --save
python src/main.py --source dataset/padat.mp4 --line "0.5,1;0.5,0.55" --mode classic --save
python src/evaluate.py --manual-file hasil/hitungan_manual.json""")


def update_fields_with_word(docx_path):
    """Perbarui daftar isi/gambar/tabel lewat Microsoft Word (hanya Windows). Mengembalikan True bila berhasil."""
    if platform.system() != "Windows":
        return False
    script = (
        "$ErrorActionPreference='Stop';"
        "$word=New-Object -ComObject Word.Application; $word.Visible=$false;"
        f"$doc=$word.Documents.Open('{docx_path}');"
        "foreach($toc in $doc.TablesOfContents){$toc.Update()};"
        "$doc.Fields.Update() | Out-Null;"
        "foreach($toc in $doc.TablesOfContents){$toc.Update()};"
        "$doc.Save(); $doc.Close(); $word.Quit()"
    )
    result = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True)
    return result.returncode == 0


def main():
    report = Report()
    build_cover(report)
    build_front_matter(report)
    build_chapter_1(report)
    build_chapter_2(report)
    build_chapter_3(report)
    build_chapter_4(report)
    build_chapter_5(report)
    build_references(report)
    build_appendix(report)
    report.save(OUTPUT_PATH)
    print(f"Laporan disimpan: {OUTPUT_PATH}")
    if update_fields_with_word(OUTPUT_PATH):
        print("Daftar isi, gambar, tabel, dan nomor halaman diperbarui lewat Microsoft Word.")
    else:
        print("Buka file di Word lalu tekan Ctrl+A, F9 untuk memperbarui daftar isi.")
    if not MANUAL_FILLED:
        print("Catatan: hitungan manual belum lengkap (hasil/hitungan_manual.json); placeholder ditandai kuning.")


if __name__ == "__main__":
    main()
