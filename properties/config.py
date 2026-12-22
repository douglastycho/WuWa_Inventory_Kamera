import logging
import string

from qfluentwidgets import (
	BoolValidator,
	ConfigItem,
	ConfigValidator,
	OptionsConfigItem,
	OptionsValidator,
	QConfig,
	RangeValidator,
	Signal,
	qconfig,
)

from properties.ocr import ocr as ocr
from properties.storage import ROOT, loadFile

basePATH = ROOT

# Default values
PROCESS_NAME = 'Client-Win64-Shipping.exe'
WINDOW_NAME = 'Wuthering Waves'
INVENTORY = {'date': str(), 'items': dict()}
FAILED: list[dict] = list()
maxLength = 12
LANGUAGES = {'English': 'en'}
LANGUAGES.update(loadFile('data/languages.json', validate=lambda data: all(
	key.strip() and isinstance(code, str) and code.replace('-', '').isalnum()
	for key, code in data.items()
)))


class ExportFolder(ConfigValidator):
	def correct(self, value):
		return str(ROOT / (value if isinstance(value, str) and value else 'export'))


def alphabethList() -> list[str]:
	"""Generate a list of uppercase letters, digits, and punctuation."""
	return list(string.ascii_uppercase + string.digits + string.punctuation)

class TextValidator(ConfigValidator):
	"""Text validator with optional length constraint."""

	def __init__(self, max_length: int = None):
		"""
		Parameters
		----------
		max_length: int, optional
			Maximum allowed length for the text. If None, no length limit is applied.
		"""
		if max_length is not None and max_length <= 0:
			raise ValueError("The `max_length` must be a positive integer.")
		
		self.max_length = max_length

	def validate(self, value: str) -> bool:
		"""
		Validate the text against the criteria.

		Parameters
		----------
		value: str
			The text to validate.

		Returns
		-------
		bool
			True if the text is valid, False otherwise.
		"""
		if not isinstance(value, str) or not value:
			return False

		if self.max_length is not None and len(value) > self.max_length:
			return False

		return True

	def correct(self, value: str) -> str:
		"""
		Correct the text if it does not meet the validation criteria.

		Parameters
		----------
		value: str
			The text to correct.

		Returns
		-------
		str
			The corrected text.
		"""
		if not isinstance(value, str) or not value:
			value = 'Rover'

		if self.max_length is not None:
			value = value[:self.max_length]

		return value

class Config(QConfig):
	"""Configuration for the application."""

	configChanged = Signal()

	def save(self):
		"""Save configuration and emit change signal."""
		super().save()
		self.configChanged.emit()

	# Configuration items
	exportFolder = ConfigItem("Folders", "Export", str(ROOT / "export"), ExportFolder())
	checkUpdateAtStartUp = ConfigItem("Update", "CheckUpdateAtStartUp", True, BoolValidator())
	gameLanguage = OptionsConfigItem('InGame', 'Language', 'English', OptionsValidator(list(LANGUAGES)))
	inventoryKeybind = OptionsConfigItem('InGame', 'InventoryKeybind', 'B', OptionsValidator(alphabethList()))
	resonatorKeybind = OptionsConfigItem('InGame', 'ResonatorKeybind', 'C', OptionsValidator(alphabethList()))
	roverName = ConfigItem('InGame', 'RoverName', 'Rover', TextValidator(max_length=maxLength))

	# LControlPanel settings
	scanCharacters = ConfigItem("Scanner", "ScanCharacters", False, BoolValidator())
	scanWeapons = ConfigItem("Scanner", "ScanWeapons", False, BoolValidator())
	scanEchoes = ConfigItem("Scanner", "ScanEchoes", False, BoolValidator())
	scanDevItems = ConfigItem("Scanner", "ScanDevItems", False, BoolValidator())
	scanResources = ConfigItem("Scanner", "ScanResources", False, BoolValidator())
	scanAchievements = ConfigItem("Scanner", "scanAchievements", False, BoolValidator())

	# TControlPanel settings
	echoMinRarity = ConfigItem("Scanner", "EchoMinRarity", 1, RangeValidator(1, 5))
	echoMinLevel = ConfigItem("Scanner", "EchoMinLevel", 0, RangeValidator(0, 25))
	weaponsMinRarity = ConfigItem("Scanner", "WeaponsMinRarity", 1, RangeValidator(1, 5))
	weaponsMinLevel = ConfigItem("Scanner", "WeaponsMinLevel", 1, RangeValidator(1, 90))

# Application metadata
HELP_URL = "https://discord.gg/y6b2kMqs"
FEEDBACK_URL = "https://github.com/Psycho-Marcus/WuWa_Inventory_Kamera/issues"
RELEASE_URL = "https://github.com/Psycho-Marcus/WuWa_Inventory_Kamera/releases/latest"

# Load configuration
cfg = Config()
try:
	qconfig.load(ROOT / 'config/config.json', cfg)
except (TypeError, ValueError, AttributeError, OSError, KeyError, RecursionError):
	logging.getLogger(__name__).exception("Invalid preferences. Using available defaults.")
