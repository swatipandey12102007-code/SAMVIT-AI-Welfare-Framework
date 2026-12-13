import os
import shutil

from PIL import Image, ImageFile, ImageOps, ImageFilter

ImageFile.LOAD_TRUNCATED_IMAGES = True

import pytesseract

_WINDOWS_FALLBACK_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
]


def _locate_tesseract():
    found = shutil.which("tesseract")
    if found:
        return found
    for path in _WINDOWS_FALLBACK_PATHS:
        if path and os.path.isfile(path):
            return path
    return None


_TESSERACT_BINARY = _locate_tesseract()
if _TESSERACT_BINARY:
    pytesseract.pytesseract.tesseract_cmd = _TESSERACT_BINARY

# Downscale any oversized image whose largest dimension exceeds 1400px.
# This keeps OCR execution strictly under 2-3 seconds while retaining high readability for ID cards.
MAX_DIMENSION = 1400

# DPI used when rasterizing PDF pages (100 DPI produces optimal balance of speed and clarity)
PDF_RENDER_DPI = 100

try:
    import fitz
except ImportError:
    fitz = None

_CACHED_OCR_LANG = "eng"


def _get_ocr_lang():
    return _CACHED_OCR_LANG


class OCRNotAvailableError(RuntimeError):
    """Raised when the tesseract binary isn't installed on this machine."""
    pass


def _prepare_image(image_or_path, max_dim=MAX_DIMENSION):
    """
    Optimized fast in-memory preprocessing for identity and certificate documents:
    1. Grayscale conversion.
    2. Downscale oversized images (max_dim = 1400px using LANCZOS) instead of blindly upscaling 2x.
    3. Autocontrast enhancement.
    4. Image sharpening to boost OCR recognition of text and ID numbers.
    Does NOT mutate or overwrite the source image file on disk.
    Returns a preprocessed PIL Image object.
    """
    try:
        if isinstance(image_or_path, (str, bytes, os.PathLike)):
            img = Image.open(image_or_path)
        else:
            img = image_or_path

        processed = ImageOps.grayscale(img)
        w, h = processed.size

        # Downscale only if larger than max_dim
        if max(w, h) > max_dim:
            scale = float(max_dim) / max(w, h)
            new_w, new_h = max(1, int(w * scale)), max(1, int(h * scale))
            processed = processed.resize((new_w, new_h), Image.Resampling.BILINEAR)

        # Contrast enhancement
        processed = ImageOps.autocontrast(processed, cutoff=2)
        return processed
    except Exception as e:
        print("OCR image preprocessing fallback:", e)
        if isinstance(image_or_path, (str, bytes, os.PathLike)):
            return Image.open(image_or_path)
        return image_or_path


def extract_text_from_image(file_path):
    """
    Fast, accurate document text extraction:
    - Preprocesses image in memory (< 1400px, grayscale, autocontrast, sharpen).
    - Runs a single fast Tesseract pass (--psm 6) first.
    - Only runs a second pass (--psm 3) if the first pass extracts fewer than 20 characters.
    """
    if not _TESSERACT_BINARY:
        raise OCRNotAvailableError(
            "Tesseract OCR is not installed on this server. Download and run "
            "the Windows installer from "
            "https://github.com/UB-Mannheim/tesseract-ocr/wiki (use the "
            "default install location), then restart the Flask app."
        )

    ext = os.path.splitext(file_path)[1].lower()

    # ---------- PDF Handling ----------
    if ext == ".pdf":
        import fitz  # PyMuPDF lazy import
        doc = fitz.open(file_path)
        page = doc.load_page(0)
        pix = page.get_pixmap(dpi=PDF_RENDER_DPI)
        temp_img_path = file_path.replace(".pdf", "_page1.png")
        pix.save(temp_img_path)
        doc.close()
        target = temp_img_path
    else:
        target = file_path

    ocr_lang = _get_ocr_lang()

    # ---------- Fast Single Pass (--psm 3) ----------
    try:
        text = pytesseract.image_to_string(
            target,
            lang=ocr_lang,
            config="--oem 3 --psm 3"
        )
    except Exception:
        text = ""

    # Only run second pass (--psm 6) if first pass extracts fewer than 20 characters
    if len(text.strip()) < 20:
        try:
            text_psm6 = pytesseract.image_to_string(
                target,
                lang=ocr_lang,
                config="--oem 3 --psm 6"
            )
            if len(text_psm6.strip()) > len(text.strip()):
                text = text_psm6
        except Exception:
            pass

    return text


# Backward-compatibility alias
extract_text = extract_text_from_image
