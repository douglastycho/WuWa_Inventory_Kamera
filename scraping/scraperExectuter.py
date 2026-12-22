from properties.catalogs import available
from properties.config import cfg
from properties.ocr import OCRUnavailable, get_engine
from scraping.utils.common import isUserAdmin


def startScraper(selected=None):
    if isUserAdmin():
        scanners = {
            'characters': cfg.get(cfg.scanCharacters),
            'weapons': cfg.get(cfg.scanWeapons),
            'echoes': cfg.get(cfg.scanEchoes),
            'devItems': cfg.get(cfg.scanDevItems),
            'resources': cfg.get(cfg.scanResources),
            'achievements': cfg.get(cfg.scanAchievements),
        }
        enabled = selected if selected is not None else [key for key, value in scanners.items() if value]
        enabled = ['achievements'] if 'achievements' in enabled else enabled

        if enabled:
            if not all(map(available, enabled)):
                return ("warning", "Catalogs unavailable", "Restore the required game data before scanning.")
            try:
                get_engine()
            except OCRUnavailable as exc:
                return ("error", "OCR unavailable", str(exc))
            from scraping.scraperManager import managerStart

            return managerStart(enabled)
        else:
            return ('warning', 'Warning', 'Select at least one scanner.')
    else:
        # type, Title, Content
        return ('warning', 'Warning', 'Administrator privileges not granted.\nTo use the scanner, administrator rights must be granted.')
