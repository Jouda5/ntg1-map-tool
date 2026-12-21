"""Downloads of the OpenStreetMap extracts an OSM build needs (docs/APP.md section 12).

Only on the user's click, only the Geofabrik files ``ntg1.osm_country`` names, into
the extracts folder. Each file is checked against the MD5 Geofabrik publishes beside it
and renamed into place only then; a cancel or an error leaves no partial file."""
from __future__ import annotations

import hashlib
import os
import urllib.request

from .errors import ApiError

CHUNK = 1 << 20
TIMEOUT = 60


def _opener():
    # proxies from the environment only: the macOS system proxy lookup loads system
    # frameworks, which the OSM build's forked processes must not inherit
    return urllib.request.build_opener(urllib.request.ProxyHandler(urllib.request.getproxies_environment()))


def _md5_of(text: str) -> str:
    word = text.strip().split()[0] if text.strip() else ""
    if len(word) != 32 or any(c not in "0123456789abcdef" for c in word.lower()):
        raise ValueError("not an MD5 file")
    return word.lower()


def _size(opener, url: str) -> int:
    """The file's size from a HEAD request, 0 when the server doesn't say."""
    try:
        with opener.open(urllib.request.Request(url, method="HEAD"), timeout=TIMEOUT) as r:
            return int(r.headers.get("Content-Length") or 0)
    except (OSError, ValueError):
        return 0                        # the download itself reports the real problem


def fetch(job, items: list) -> dict:
    """Download ``items`` [{name, url, file}] one after the other; returns {files, bytes}.

    The job's progress counts the bytes of all the files together (their sizes are asked
    for first), so its bar and time left are for the whole download."""
    opener = _opener()
    todo = [item for item in items if not os.path.exists(item["file"])]
    sizes = {}
    for item in todo:
        sizes[item["url"]] = _size(opener, item["url"])
        job.check_cancel()
    job.log_line("%d file(s) to download, %.0f MB" % (len(todo), sum(sizes.values()) / 1e6))
    done_bytes, done_files = 0, []
    for i, item in enumerate(items):
        name, url, target = item["name"], item["url"], item["file"]
        if os.path.exists(target):
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        tmp = target + ".download"
        label = "%s (%d/%d)" % (name, i + 1, len(items))
        job.log_line("downloading %s" % url)
        try:
            with opener.open(url + ".md5", timeout=TIMEOUT) as r:
                md5_text = r.read(4096).decode("ascii", "replace")
            want = _md5_of(md5_text)
            h = hashlib.md5()
            with opener.open(url, timeout=TIMEOUT) as r, open(tmp, "wb") as f:
                total = int(r.headers.get("Content-Length") or 0)
                sizes[url] = total or sizes.get(url, 0)
                got = 0

                def report():
                    whole = sum(sizes.values())
                    job.progress(done_bytes + got, max(whole, done_bytes + got), label)
                report()
                while True:
                    chunk = r.read(CHUNK)
                    if not chunk:
                        break
                    f.write(chunk)
                    h.update(chunk)
                    got += len(chunk)
                    report()
            if total and got != total:
                raise ApiError("download_failed", detail="%s: %d of %d bytes" % (url, got, total),
                               vars={"name": name})
            if h.hexdigest() != want:
                raise ApiError("download_failed", detail="%s: MD5 %s, expected %s" % (url, h.hexdigest(), want),
                               vars={"name": name})
            os.replace(tmp, target)
            with open(target + ".md5", "w", encoding="ascii") as f:
                f.write(md5_text)
        except ApiError:
            _remove(tmp)
            raise
        except (OSError, ValueError) as e:
            _remove(tmp)
            raise ApiError("download_failed", detail="%s: %s" % (url, e), vars={"name": name})
        except BaseException:
            _remove(tmp)
            raise
        done_bytes += got
        sizes[url] = got
        done_files.append(name)
        job.log_line("%s: %d bytes, MD5 matches" % (name, got))
    return {"files": done_files, "bytes": done_bytes}


def _remove(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass
