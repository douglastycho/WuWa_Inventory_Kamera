import logging
import multiprocessing
import os
import signal
import sys
import time
from datetime import datetime

from game.foreground import WindowManager
from game.menu import MainMenuController
from game.screenInfo import ScreenInfo
from game.stopKey import KeyPressChecker
from properties.catalogs import CATALOGS, available, install_catalogs
from properties.config import FAILED, INVENTORY
from scraping.achievementsScraper import achievementScraper
from scraping.charactersScraper import resonatorScraper
from scraping.echoesScraper import echoScraper
from scraping.itemsScraper import itemsScraper
from scraping.shellScraper import getShell
from scraping.utils import WindowsInputController, savingScraped
from scraping.weaponsScraper import weaponScraper

logger = logging.getLogger('ScraperManager')

def managerStart(scraperEnabled: list):
	if not scraperEnabled or not all(map(available, scraperEnabled)):
		return ("error", "Data unavailable", "Missing required game catalogs.")
	gameManager = WindowManager()
	result = MainMenuController().isInMainMenu()
	if result[0] == 'error':
		return result

	time.sleep(1.2)
	date = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
	complete = multiprocessing.Event()
	reader, writer = multiprocessing.Pipe(duplex=False)
	process = multiprocessing.Process(
		target=scrapers,
		args=(scraperEnabled, gameManager.getScreenInfo(), complete, writer, date, CATALOGS)
	)
	process.start()
	writer.close()
	monitor = multiprocessing.Process(target=needToStop, args=(process.pid, complete))
	monitor.start()
	try:
		# Drain before joining. Publish only a complete, successful session.
		result = reader.recv()
	except (EOFError, OSError):
		logger.exception("Scan interrupted before a complete result arrived")
		return ("error", "Scan interrupted", "No new inventory was saved.")
	finally:
		reader.close()
		process.join()
		complete.set()
		monitor.join()
	if process.exitcode or "error" in result:
		logger.error("Scan failed: %s", result.get("error", process.exitcode))
		return ("error", "Scan failed", "No new inventory was saved. Check the logs.")
	try:
		savingScraped(result["exports"], date)
	except (ValueError, TypeError, OSError):
		logger.exception("Could not save scan results")
		return ("error", "Export failed", "Check the export folder and logs.")
	INVENTORY.update(date=date, items=result["exports"]["inventory_wuwainventorykamera.json"][0])
	FAILED[:] = result["failed"]
	if FAILED:
		result = ('failed', 'Failed to recognize', f'Failed to recognize {len(FAILED)} items.')
	else:
		result = ('success', 'Complete', 'Scan completed without errors.')

	WindowManager('WuWa Inventory Kamera', 'WuWa Inventory Kamera.exe').setForeground()
	return result


def needToStop(tPID, completeFLAG):
	keyPress = KeyPressChecker()
	gameManager = WindowManager()

	while not completeFLAG.is_set():
		# Check if the game is no longer in the foreground or if the key is pressed
		if not gameManager.isForeground() or keyPress.isPressed():
			try:
				os.kill(tPID, signal.SIGTERM)
				logger.debug("Terminated scraper process due to key press or game not in foreground.")
			except Exception as e:
				logger.error(f"Error terminating process: {e}", exc_info=True)
			sys.exit(0)
		time.sleep(.1)

def scrapers(scraperEnabled: list, screenInfo: ScreenInfo, FLAG, writer, START_DATE: str, catalogs):
	try:
		install_catalogs(catalogs)
		controller = WindowsInputController(screenInfo.monitor)
		resonator = dict()
		inventory = dict()
		failed = list()
		weapons = list()
		echoes = list()
		achievements = list()

		for scraper in scraperEnabled:
			controller.pressKey('esc', .5)

			match(scraper):
				case 'characters':
					resonator = resonatorScraper(controller, screenInfo)
				case 'weapons':
					i, w = weaponScraper(controller, screenInfo.scrapers.weapons.x, screenInfo.scrapers.weapons.y, screenInfo)
					inventory.update(i)
					weapons.extend(w)
				case 'echoes':
					echoes = echoScraper(controller, screenInfo.scrapers.echoes.x, screenInfo.scrapers.echoes.y, screenInfo)
				case 'devItems':
					i, f = itemsScraper(START_DATE, controller, screenInfo.scrapers.devItems.x, screenInfo.scrapers.devItems.y, screenInfo)
					inventory.update(i)
					failed.extend(f)
				case 'resources':
					i, f = itemsScraper(START_DATE, controller, screenInfo.scrapers.resources.x, screenInfo.scrapers.resources.y, screenInfo)
					inventory.update(i)
					failed.extend(f)
				case 'achievements':
					achievements = achievementScraper(controller, screenInfo)

			if scraper not in ['characters', 'achievements']:
				if '2' not in inventory or inventory.get('2') == 0:
					shell = getShell(screenInfo)
					inventory = {**shell, **inventory}

		controller.pressKey('esc')

		exports = {
			'inventory_wuwainventorykamera.json': (inventory, dict),
			'characters_wuwainventorykamera.json': (resonator, dict),
			'weapons_wuwainventorykamera.json': (weapons, list),
			'echoes_wuwainventorykamera.json': (echoes, list),
			'achievements_wuwainventorykamera.json': (achievements, list),
		}
		FLAG.set()
		writer.send({"exports": exports, "failed": failed})
	except Exception as exc:
		logger.exception("Error in scrapers")
		writer.send({"error": str(exc)})
	finally:
		FLAG.set()
		writer.close()
