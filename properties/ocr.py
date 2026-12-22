import logging
from threading import Lock

_lock = Lock()
_engine = None


class OCRUnavailable(RuntimeError):
    pass


def _create():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def get_engine():
    global _engine
    with _lock:
        if _engine is None:
            try:
                _engine = _create()
            except Exception as exc:
                logging.getLogger(__name__).exception("Cannot initialize RapidOCR. Check ONNX models and runtime.")
                raise OCRUnavailable("OCR unavailable. Check the installed models and logs.") from exc
        return _engine


def ocr(*args, **kwargs):
    return get_engine()(*args, **kwargs)
