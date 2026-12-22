import json
import logging
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QIntValidator, QPixmap
from PySide6.QtWidgets import QFileDialog, QGridLayout, QVBoxLayout, QWidget
from qfluentwidgets import (
	BodyLabel,
	CardWidget,
	LineEdit,
	ScrollArea,
	SettingCardGroup,
	StrongBodyLabel,
)
from qfluentwidgets import FluentIcon as FIF

from properties.config import basePATH, cfg
from properties.storage import save_json
from scraping.utils.common import itemsID
from ui.custom_widgets.widget import MultiplePushSettingCard

logger = logging.getLogger('InventoryInterface')

def unique_items(pairs):
	data = dict(pairs)
	if len(data) != len(pairs):
		raise ValueError("Duplicate inventory ID")
	return data


class ItemCard(CardWidget):
	"""A widget representing an item with an image, name, and quantity input field."""
	
	def __init__(self, image_path, name, quantity, parent=None):
		super().__init__(parent)
		self.itemName = name
		self.quantity = quantity

		self.imageLabel = BodyLabel(self)
		self.nameLabel = StrongBodyLabel(name if len(name) < 19 else name[:16] + '...', self)
		self.quantityLineEdit = LineEdit(self)
		
		self.setupQuantityLineEdit(quantity)
		self.setupImage(image_path)
		self.setupLayout()

	def setupQuantityLineEdit(self, quantity):
		"""Configure the quantity input field."""
		self.quantityLineEdit.setText(str(quantity))
		self.quantityLineEdit.setValidator(QIntValidator(0, 999999999, self))
		self.quantityLineEdit.setAlignment(Qt.AlignCenter)

	def setupImage(self, image_path):
		"""Load and display the item's image."""
		pixmap = QPixmap(image_path)
		if pixmap.isNull():
			self.imageLabel.setText("No icon")
		else:
			self.imageLabel.setPixmap(pixmap.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
		self.imageLabel.setFixedSize(64, 64)
		self.imageLabel.setAlignment(Qt.AlignCenter)

	def setupLayout(self):
		"""Arrange widgets within the layout."""
		vBoxLayout = QVBoxLayout(self)
		vBoxLayout.addWidget(self.imageLabel, alignment=Qt.AlignCenter)
		vBoxLayout.addWidget(self.nameLabel, alignment=Qt.AlignCenter)
		vBoxLayout.addWidget(self.quantityLineEdit, alignment=Qt.AlignCenter)
		vBoxLayout.setSpacing(5)
		vBoxLayout.setContentsMargins(5, 5, 5, 5)
		self.setToolTip(f"{self.itemName}")

	def getItemName(self):
		"""Return the name of the item."""
		return self.itemName

	def getQuantity(self):
		"""Return the quantity from the input field, or 0 if there's an error."""
		try:
			return int(self.quantityLineEdit.text())
		except ValueError:
			return 0

class InventoryInterface(ScrollArea):
	"""A scrollable area displaying and managing an inventory of items."""
	
	def __init__(self, parent=None):
		super().__init__(parent=parent)
		self.setObjectName("inventoryUI")
		self.setStyleSheet("""
			QScrollArea { background: transparent; }
			QScrollArea > QWidget > QWidget { background: transparent; }
			QScrollArea > QScrollBar { background: transparent; }
		""")

		self.scrollWidget = QWidget()
		self.scrollWidget.setStyleSheet("background: transparent;")
		self.mainLayout = QVBoxLayout(self.scrollWidget)

		self.inventoryGroup = SettingCardGroup(self.tr("Inventory"), self.scrollWidget)
		self.inventoryFileCard = MultiplePushSettingCard(
			[self.tr('Load file'), self.tr('Save file')],
			FIF.DOWNLOAD,
			self.tr("Inventory file"),
			parent=self.inventoryGroup
		)

		self.loadedPath = None
		self.inventoryFileCard.buttons[1].setEnabled(False)
		self.gridWidget = QWidget(self)
		self.gridLayout = QGridLayout(self.gridWidget)

		self.__initWidget()

	def __initWidget(self):
		"""Initialize the widget and set up layout and signals."""
		self.setWidget(self.scrollWidget)
		self.setWidgetResizable(True)
		self.__initLayout()
		self.__connectSignalToSlot()

	def __initLayout(self):
		"""Set up the layout for the inventory interface."""
		self.inventoryGroup.addSettingCard(self.inventoryFileCard)
		self.mainLayout.setSpacing(28)
		self.mainLayout.setContentsMargins(60, 10, 60, 0)
		self.mainLayout.addWidget(self.inventoryGroup)
		self.mainLayout.addWidget(self.gridWidget)
		self.mainLayout.addStretch(1)
		self.gridLayout.setSpacing(10)

	def __connectSignalToSlot(self):
		"""Connect signals from the file card to the appropriate slot."""
		self.inventoryFileCard.buttonClicked.connect(self.__onInventoryFileCardClicked)

	def __onInventoryFileCardClicked(self, index):
		"""Handle button clicks on the inventory file card."""
		if index == 0:  # Load file
			self.__loadInventoryFile()
		elif index == 1:  # Save file
			self.__saveInventoryFile()

	def __loadInventoryFile(self):
		"""Load inventory data from a JSON file and populate the grid."""
		file_path, _ = QFileDialog.getOpenFileName(
			self,
			self.tr("Choose file to load"),
			cfg.get(cfg.exportFolder),
			"JSON Files (*.json)"
		)

		if not file_path:
			return
		self.loadedPath = None
		self.inventoryFileCard.buttons[1].setEnabled(False)
		try:
			data = json.loads(Path(file_path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_items)
			if not isinstance(data, dict) or not data or not all(
				key.isascii() and key.isdecimal() and 0 < int(key)
				and type(value) is int and 0 <= value <= 999999999
				for key, value in data.items()
			):
				raise ValueError("Expected positive item IDs and non-negative quantities")
			self.__populateGrid(data)
		except (OSError, ValueError, RecursionError):
			logger.exception("Invalid inventory file")
			self.inventoryFileCard.setContent("Unable to load inventory. Check item IDs and quantities.")
			return
		self.loadedPath = Path(file_path)
		self.inventoryFileCard.setContent(file_path)
		self.inventoryFileCard.buttons[1].setEnabled(True)

	def __saveInventoryFile(self):
		if not self.loadedPath:
			return
		data = {}
		for i in range(self.gridLayout.count()):
			card = self.gridLayout.itemAt(i).widget()
			if not card.quantityLineEdit.hasAcceptableInput() or not card.quantityLineEdit.text().isdecimal():
				self.inventoryFileCard.setContent("Enter a valid quantity for every item before saving.")
				return
			data[card.item_id] = card.getQuantity()
		if data:
			try:
				save_json(self.loadedPath, data)
				self.inventoryFileCard.setContent(str(self.loadedPath))
			except OSError:
				logger.exception("Inventory save failed")
				self.inventoryFileCard.setContent("Unable to save inventory. Check folder permissions.")

	def __populateGrid(self, inventory_file):
		"""Populate the grid layout with ItemCard widgets based on the inventory data."""
		columns = 6
		# Clear existing items from the grid
		for i in reversed(range(self.gridLayout.count())): 
			widget = self.gridLayout.itemAt(i).widget()
			if widget:
				widget.setParent(None)

		for index, item_id in enumerate(inventory_file):
			image, name = self._getItemInfoByID(item_id)
			card = ItemCard(str(basePATH / 'assets' / image), name, inventory_file[item_id])
			card.item_id = item_id
			self.gridLayout.addWidget(card, index // columns, index % columns)

	def _getItemInfoByID(self, item_id: int):
		"""Retrieve item image and name by its ID."""
		for _, info in itemsID.items():
			if info['id'] == int(item_id):
				image = info.get("image")
				if not isinstance(image, str) or Path(image).anchor or ".." in Path(image).parts or "\x00" in image:
					image = ""
				return image, info['name']
		return "", f"Item {item_id}"
