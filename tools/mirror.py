#!/usr/bin/env python3
"""Keep your own copy of CardCorpus: the dataset and every picture.

    python3 mirror.py <folder> [--base-url https://cards.example.com]

It needs Python 3.9 or later and nothing else. The first run downloads the
newest dataset release and every picture it names. Run it again whenever you
like (once a day is plenty): it fetches only what is new.

The folder can be served as it is by any web server, with the same paths as
the CardCorpus hosts:

    <folder>/v1/...                    https://pokemon.cardcorpus.com/v1/...
    <folder>/s1/<width>/<id>.avif      https://img.cardcorpus.com/s1/<width>/<id>.avif

--base-url is the address you serve the folder at. It is written into your
copy of v1/index.json (`pictures`), so apps that build picture urls from it
use your server. Without it index.json still names img.cardcorpus.com.

A picture's id always means the same picture, so one you have is never
fetched again. The new data replaces the old only once all its pictures are
here, and a run that is stopped picks up where it left off.

Daily prices aren't part of the dataset releases, so they aren't copied.
index.json's `prices` still names our host.

More: https://www.cardcorpus.com/docs/self-host
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import http.client
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

RELEASE = "https://github.com/cardcorpus/pokemon-card-dataset/releases/latest/download/"
ZIP = "cardcorpus-dataset.zip"
USER_AGENT = "cardcorpus-mirror/1.0 (+https://www.cardcorpus.com/docs/self-host)"
# Every picture in the data is an id of 32 hex digits, and nothing else is.
PICTURE = re.compile(rb'"([0-9a-f]{32})"')
TRIES = 6


def die(message: str) -> None:
    sys.exit(f"mirror.py: {message}")


# --- the dataset -----------------------------------------------------------


def open_url(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}), timeout=60)


def latest_sha() -> str:
    """The newest release's zip, named by its SHA-256."""
    with open_url(RELEASE + "SHA256SUMS") as r:
        for line in r.read().decode().splitlines():
            sha, _, name = line.partition("  ")
            if name == ZIP:
                return sha
    die(f"the newest release's SHA256SUMS doesn't list {ZIP}")


def sha_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def download_release(work: Path) -> tuple[str, Path]:
    """The newest release's zip, checked against its SHA256SUMS."""
    path = work / ZIP
    for _ in range(3):
        sha = latest_sha()
        if path.exists() and sha_of(path) == sha:
            return sha, path
        part = path.with_suffix(".part")
        with open_url(RELEASE + ZIP) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        part.replace(path)
        # a release made between the two downloads doesn't match: ask again
        if sha_of(path) == sha:
            return sha, path
    die("the dataset zip doesn't match its SHA256SUMS; try again later")


def unpack(path: Path, work: Path) -> Path:
    """The zip's files, without the dated folder they are in."""
    out = work / "new"
    shutil.rmtree(out, ignore_errors=True)
    with zipfile.ZipFile(path) as z:
        z.extractall(out)
    inner = [p for p in out.iterdir() if (p / "v1" / "index.json").exists()]
    if len(inner) != 1:
        die("the dataset zip isn't laid out as expected; is there a newer mirror.py?")
    return inner[0]


# --- which pictures --------------------------------------------------------


def picture_ids(v1: Path, catalogs: list[str] | None) -> set[str]:
    """Every picture the data names, or only the given catalogs' and Pokémon's."""
    if catalogs is None:
        files = v1.rglob("*.json")
    else:
        files = [v1 / "pokemon.json", *(v1 / "pokemon-families").rglob("*.json")]
        for c in catalogs:
            if not (v1 / "sets" / f"{c}.json").exists():
                known = ", ".join(sorted(p.stem for p in (v1 / "sets").glob("*.json")))
                die(f"there is no catalog {c!r}. The catalogs: {known}")
            files += [v1 / "sets" / f"{c}.json", *(v1 / "sets" / c).rglob("*.json")]
    ids: set[bytes] = set()
    for f in files:
        ids.update(PICTURE.findall(f.read_bytes()))
    return {i.decode() for i in ids}


def held(folder: Path) -> set[str]:
    if not folder.is_dir():
        return set()
    with os.scandir(folder) as entries:
        return {e.name[:-5] for e in entries if e.name.endswith(".avif")}


# --- fetching them ---------------------------------------------------------


class Gone(Exception):
    """The image host has no such picture."""


class Fetcher:
    """Fetches from one host, each thread over a connection it keeps open."""

    def __init__(self, recipe: str):
        self.recipe = recipe
        url = urllib.parse.urlsplit(recipe)
        self.host, self.secure = url.netloc, url.scheme == "https"
        proxy = urllib.request.getproxies().get("https") if self.secure else None
        self.proxy = urllib.parse.urlsplit(proxy) if proxy and not urllib.request.proxy_bypass(self.host) else None
        self.local = threading.local()

    def connection(self) -> http.client.HTTPConnection:
        c = getattr(self.local, "connection", None)
        if c is None:
            if self.proxy:
                c = http.client.HTTPSConnection(self.proxy.hostname, self.proxy.port or 80, timeout=60)
                headers = {}
                if self.proxy.username:
                    import base64

                    login = urllib.parse.unquote(f"{self.proxy.username}:{self.proxy.password or ''}")
                    headers["Proxy-Authorization"] = "Basic " + base64.b64encode(login.encode()).decode()
                c.set_tunnel(self.host, 443, headers)
            else:
                kind = http.client.HTTPSConnection if self.secure else http.client.HTTPConnection
                c = kind(self.host, timeout=60)
            self.local.connection = c
        return c

    def drop(self) -> None:
        c = getattr(self.local, "connection", None)
        if c is not None:
            c.close()
            self.local.connection = None

    def get(self, url: str) -> bytes:
        path = urllib.parse.urlsplit(url).path
        problem = ""
        for attempt in range(TRIES):
            wait = min(60, 2**attempt)
            try:
                c = self.connection()
                c.request("GET", path, headers={"User-Agent": USER_AGENT})
                r = c.getresponse()
                body = r.read()
                if r.status == 200 and body[4:8] == b"ftyp":
                    return body
                if r.status == 404:
                    raise Gone(url)
                problem = f"status {r.status}" if r.status != 200 else "not a picture"
                after = r.headers.get("Retry-After", "")
                if after.isdigit():
                    wait = min(300, max(wait, int(after)))
            except (OSError, http.client.HTTPException) as e:
                problem = str(e) or type(e).__name__
            self.drop()
            if attempt < TRIES - 1:
                time.sleep(wait)
        raise RuntimeError(f"{url}: {problem}")

    def save(self, width: int, picture: str, folder: Path) -> int:
        body = self.get(self.recipe.replace("{width}", str(width)).replace("{id}", picture))
        path = folder / f"{picture}.avif"
        part = folder / f"{picture}.part"
        part.write_bytes(body)
        part.replace(path)
        return len(body)


def fetch_all(recipe: str, wanted: list[tuple[int, str]], images: Path, workers: int) -> tuple[list[str], list[str]]:
    """Fetches every (width, id). Returns the ones that aren't on the host and the ones that failed."""
    fetcher = Fetcher(recipe)
    gone: list[str] = []
    failed: list[str] = []
    done = size = 0
    started = shown = time.monotonic()
    todo = iter(wanted)
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        running: dict[concurrent.futures.Future, str] = {}
        try:
            while True:
                while len(running) < workers * 4 and (job := next(todo, None)):
                    width, picture = job
                    f = pool.submit(fetcher.save, width, picture, images / str(width))
                    running[f] = f"{width}/{picture}"
                if not running:
                    break
                finished, _ = concurrent.futures.wait(running, return_when=concurrent.futures.FIRST_COMPLETED)
                for f in finished:
                    name = running.pop(f)
                    try:
                        size += f.result()
                    except Gone:
                        gone.append(name)
                    except RuntimeError as e:
                        failed.append(name)
                        print(f"  {e}", file=sys.stderr)
                    done += 1
                now = time.monotonic()
                if now - shown >= 10 or done == len(wanted):
                    shown = now
                    left = (now - started) / done * (len(wanted) - done) / 60
                    print(f"  {done:,} of {len(wanted):,} pictures, {size / 1e9:.2f} GB, about {left:.0f} min left", flush=True)
                # the host is down or refusing us: stop rather than try a million more
                if len(failed) >= 50 and len(failed) * 2 > done:
                    die("most pictures are failing; stopped. Run it again later and it carries on from here")
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    return gone, failed


# --- putting it in place ---------------------------------------------------


def write_index(v1: Path, published: dict, base_url: str | None, widths: list[int]) -> None:
    """index.json's `pictures`, as published or naming your server."""
    path = v1 / "index.json"
    index = json.loads(path.read_text("utf-8"))
    pictures = dict(published)
    if base_url:
        pictures["sized"] = base_url.rstrip("/") + "/s1/{width}/{id}.avif"
        pictures["widths"] = widths
    if index["pictures"] == pictures:
        return
    index["pictures"] = pictures
    part = path.with_suffix(".part")
    part.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", "utf-8")
    part.replace(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, help="where your copy goes")
    ap.add_argument("--base-url", help="the address you serve the folder at, such as https://cards.example.com")
    ap.add_argument("--widths", help="only these picture widths, such as 960 or 240,960 (default: all of them)")
    ap.add_argument("--catalogs", help="only these catalogs' pictures, such as english,japanese (default: all of them; "
                    "the data itself is always complete)")
    ap.add_argument("--workers", type=int, default=32, help="pictures to fetch at a time (default: 32)")
    ap.add_argument("--prune", action="store_true", help="delete pictures the data no longer names, or that these options leave out")
    a = ap.parse_args()
    if a.base_url and not re.match(r"https?://[^/]", a.base_url):
        die("--base-url is a full address, such as https://cards.example.com")
    catalogs = a.catalogs.split(",") if a.catalogs else None

    root: Path = a.folder.resolve()
    work = root / ".mirror"
    if root.is_dir() and not work.is_dir() and any(root.iterdir()):
        die(f"{root} already holds other files: give a new or empty folder")
    work.mkdir(parents=True, exist_ok=True)
    state_file = work / "state.json"
    state = json.loads(state_file.read_text()) if state_file.exists() else {}

    # the data: a new release is unpacked to one side until its pictures are here
    live = root / "v1"
    new = None
    if state.get("sha256") == latest_sha() and (live / "index.json").exists():
        print(f"The data is up to date ({state['release']}).")
        v1 = live
    else:
        print("Downloading the newest dataset release ...", flush=True)
        sha, path = download_release(work)
        new = unpack(path, work)
        v1 = new / "v1"
        state = {
            "sha256": sha,
            "release": new.name.removeprefix("cardcorpus-dataset-"),
            "pictures": json.loads((v1 / "index.json").read_text("utf-8"))["pictures"],
        }
        print(f"Got release {state['release']}.")
    published = state["pictures"]

    widths = published["widths"]
    if a.widths:
        try:
            chosen = sorted({int(w) for w in a.widths.split(",")})
        except ValueError:
            chosen = []
        if not chosen or not set(chosen) <= set(widths):
            die(f"--widths takes any of {', '.join(map(str, widths))}")
        widths = chosen

    # the pictures it names that aren't here yet
    images = root / "s1"
    ids = picture_ids(v1, catalogs)
    wanted = []
    for w in widths:
        (images / str(w)).mkdir(parents=True, exist_ok=True)
        wanted += [(w, i) for i in sorted(ids - held(images / str(w)))]
    gone: list[str] = []
    if wanted:
        print(f"Fetching {len(wanted):,} pictures ...", flush=True)
        gone, failed = fetch_all(published["sized"], wanted, images, a.workers)
        if failed:
            die(f"{len(failed):,} pictures couldn't be fetched. Run it again and it carries on from here")
    else:
        print("Every picture is here.")

    write_index(v1, published, a.base_url, widths)
    if new:
        old = work / "old"
        shutil.rmtree(old, ignore_errors=True)
        if live.exists():
            live.rename(old)
        v1.rename(live)
        for f in new.iterdir():
            if f.name in ("LICENSE", "NOTICE"):
                f.replace(root / f.name)
        part = state_file.with_suffix(".part")
        part.write_text(json.dumps(state, indent=2) + "\n")
        part.replace(state_file)
        shutil.rmtree(old, ignore_errors=True)
        shutil.rmtree(work / "new", ignore_errors=True)
        (work / ZIP).unlink(missing_ok=True)

    if a.prune:
        removed = 0
        for folder in images.iterdir():
            keep = ids if folder.name in map(str, widths) else set()
            for i in held(folder) - keep:
                (folder / f"{i}.avif").unlink()
                removed += 1
        print(f"Deleted {removed:,} pictures that aren't needed any more.")

    if gone:
        print(f"{len(gone):,} pictures the data names aren't on the image host, such as {gone[0]}.")
    print(f"Done: {root} has release {state['release']} and its pictures.")
    if not a.base_url:
        print("index.json still sends apps to our image host: give --base-url to name your server.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nmirror.py: stopped. Run it again and it carries on from here")
    except urllib.error.URLError as e:
        die(f"couldn't reach {getattr(e, 'url', None) or 'the release'}: {e.reason}")
