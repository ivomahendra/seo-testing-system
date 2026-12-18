"""Local OCR adapter using the Tesseract executable (no cloud service)."""

import csv
import io
import shutil
import subprocess
from pathlib import Path


def extract_ocr_text(image_path: str | Path, *, language: str = "ind+eng") -> tuple[str, float]:
    """Return recognized text and mean word confidence in the 0..1 range."""
    executable = shutil.which("tesseract")
    if executable is None:
        raise RuntimeError(
            "Tesseract OCR belum terpasang. Arch Linux: sudo pacman -S tesseract "
            "tesseract-data-ind tesseract-data-eng."
        )
    try:
        completed = subprocess.run(
            [executable, str(image_path), "stdout", "-l", language, "tsv"],
            check=False,
            capture_output=True,
            text=True,
            timeout=90,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Tesseract OCR melewati batas waktu 90 detik.") from exc
    if completed.returncode != 0:
        raise RuntimeError(f"Tesseract gagal: {completed.stderr.strip()[:500]}")
    rows = csv.DictReader(io.StringIO(completed.stdout), delimiter="\t")
    words, confidences = [], []
    for row in rows:
        word = (row.get("text") or "").strip()
        try:
            confidence = float(row.get("conf", "-1"))
        except ValueError:
            confidence = -1
        if word and confidence >= 0:
            words.append(word)
            confidences.append(confidence / 100)
    mean = sum(confidences) / len(confidences) if confidences else 0.0
    return " ".join(words), round(mean, 4)
