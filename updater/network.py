"""Bounded reads for the two existing GitHub providers."""

import hashlib
import json
from urllib.parse import urlsplit
from urllib.request import urlopen

API = "https://api.github.com/repos/"
TIMEOUT = 5


def fetch(url, stop, limit=8 << 20):
    if stop.is_set():
        raise InterruptedError("Update cancelled")
    with urlopen(url, timeout=TIMEOUT) as response:
        chunks = []
        remaining = limit + 1
        while remaining > 0:
            if stop.is_set():
                raise InterruptedError("Update cancelled")
            chunk = response.read(min(remaining, 256 * 1024))
            if not chunk:
                break
            remaining -= len(chunk)
            chunks.append(chunk)
    if remaining <= 0 or not chunks:
        raise ValueError("Empty or oversized provider response")
    return b"".join(chunks)


def metadata(path, stop):
    return json.loads(fetch(API + path, stop))


def blob_id(content):
    header = f"blob {len(content)}\0".encode()
    return hashlib.sha1(header + content, usedforsecurity=False).hexdigest()


def download(info, stop, limit):
    if not isinstance(info, dict) or info.get("type") != "file":
        raise ValueError("Invalid GitHub file metadata")
    url = info.get("download_url")
    if not isinstance(url, str) or urlsplit(url).netloc != "raw.githubusercontent.com" or not url.startswith("https://"):
        raise ValueError("Unexpected download URL")
    content = fetch(url, stop, limit)
    if len(content) != info.get("size") or blob_id(content) != info.get("sha"):
        raise ValueError("Incomplete or inconsistent GitHub download")
    return content
