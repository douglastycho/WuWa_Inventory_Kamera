import logging
import multiprocessing
from logging.handlers import TimedRotatingFileHandler

from properties.storage import ROOT


def main():
	configure_logging()
	logger = logging.getLogger('WuWaInventoryKamera')
	logger.info("WuWa Inventory Kamera initialized")
	try:
		from app import start

		start()
	except Exception:
		logger.critical("Main application crashed", exc_info=True)
		raise
	logger.info("Application closed")

def configure_logging():
	directory = ROOT / "logs"
	formatter = logging.Formatter("%(asctime)s|%(levelname)s|%(name)s|%(message)s")
	root = logging.getLogger()
	root.setLevel(logging.DEBUG)
	console = logging.StreamHandler()
	console.setFormatter(formatter)
	root.addHandler(console)
	for filename, level in (("WuWaInventoryKamera.debug.log", logging.DEBUG),
	                        ("WuWaInventoryKamera.log", logging.INFO)):
		try:
			directory.mkdir(parents=True, exist_ok=True)
			handler = TimedRotatingFileHandler(
				directory / filename, when="midnight", backupCount=4, encoding="utf-8"
			)
		except OSError:
			root.exception("Cannot open %s in %s. Check folder permissions.", filename, directory)
			continue
		handler.setFormatter(formatter)
		handler.setLevel(level)
		root.addHandler(handler)


if __name__ == '__main__':
	multiprocessing.freeze_support()
	main()
