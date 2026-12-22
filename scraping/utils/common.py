import ctypes
import logging
import re
from pathlib import Path

import win32clipboard

from properties.catalogs import CATALOGS
from properties.config import INVENTORY, cfg, ocr
from properties.storage import loadFile as loadFile
from properties.storage import save_json

logger = logging.getLogger(__name__)

itemsID = CATALOGS["items"]
charactersID = CATALOGS["characters"]
weaponsID = CATALOGS["weapons"]
echoesID = CATALOGS["echoes"]
achievementsID = CATALOGS["achievements"]
echoStats = CATALOGS["echoStats"]
definedText = CATALOGS["definedText"]
sonataName = CATALOGS["sonataName"]


def savingScraped(scannedData=None, START_DATE: str = ''):
    if scannedData is None:
        scannedData = {'inventory_wuwainventorykamera.json': (INVENTORY['items'], dict)}
    savePATH = Path(cfg.get(cfg.exportFolder)) / START_DATE
    for filename, (data, expected) in scannedData.items():
        if not isinstance(data, expected):
            raise ValueError(f"Unexpected export type for {filename}")
        if filename == "inventory_wuwainventorykamera.json":
            ids = [str(key) for key in data]
            if len(set(ids)) != len(ids) or not all(
                key.isascii() and key.isdecimal() and int(key) > 0 for key in ids
            ) or not all(type(count) is int and count >= 0 for count in data.values()):
                raise ValueError("Invalid or duplicate inventory IDs or quantities")
    for filename, (data, _) in scannedData.items():
        if data:
            save_json(savePATH / filename, data)


def screenshot(left: int = 0, top: int = 0, width: int = 0, height: int = 0, monitor: int = 1, bw: bool = False):

    import cv2
    import mss
    import numpy as np

    with mss.mss() as sct:
        mon = sct.monitors[monitor]
        if all(coord == 0 for coord in [top, left, width, height]):
            left, top, width, height = tuple(coord for coord in mon.values())

        region = {
            'left': mon['left'] + left,
            'top': mon['top'] + top,
            'width': width,
            'height': height,
            'mon': monitor
        }
        image = np.array(sct.grab(region))
        image = cv2.cvtColor(image, cv2.COLOR_RGBA2RGB)
    
    if bw:
        image = convertToBlackWhite(image)

    return image

def convertToBlackWhite(image):
    import cv2
    import numpy as np

    if len(image.shape) == 3 and image.shape[2] == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    elif len(image.shape) == 2:
        gray = image
    else:
        raise ValueError(f"Unsupported image format. Image shape: {image.shape}")
    
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    contrasted = clahe.apply(gray)
    
    blurred = cv2.GaussianBlur(contrasted, (3, 3), 0)
    
    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    if np.mean(thresh) > 127:
        thresh = cv2.bitwise_not(thresh)
    
    kernel = np.ones((2,2), np.uint8)
    morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    
    sharpen_kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
    sharpened = cv2.filter2D(morph, -1, sharpen_kernel)

    return sharpened

def imageToString(
    image,
    divisor: str = ' ', 
    allowedChars: str = None, 
    bannedChars: str = None
) -> str:
    try:
        ocrResults = ocr(image)[0]
        
        if not ocrResults:
            return ''
        banned_pattern = re.compile(f"[{re.escape(bannedChars)}]") if bannedChars else None
        allowed_pattern = re.compile(f"[^{re.escape(allowedChars)}]") if allowedChars else None
        
        lines = []
        for bbox, text, _ in ocrResults:
            if banned_pattern:
                text = banned_pattern.sub('', text)
            
            if allowed_pattern:
                text = allowed_pattern.sub('', text)
                
            lines.append((bbox, text))

        groupedLines = []
        currentRow = []
        lastY = None

        for bbox, text in lines:
            yMin = min(point[1] for point in bbox)
            yMax = max(point[1] for point in bbox)

            if lastY is None or (yMin < lastY + 10):
                currentRow.append(text)
            else:
                groupedLines.append(currentRow)
                currentRow = [text]
                
            lastY = yMax

        if currentRow:
            groupedLines.append(currentRow)

        finalOutput = []
        for row in groupedLines:
            finalOutput.append(divisor.join(row))
        
        return '\n'.join(finalOutput).strip()

    except Exception:
        logger.exception('OCR recognition failed')
        raise

def isUserAdmin():
    return ctypes.windll.shell32.IsUserAnAdmin()

def copyToClipboard(text):
    try:
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardText(text)
    finally:
        win32clipboard.CloseClipboard()
