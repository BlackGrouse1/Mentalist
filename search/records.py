import csv
import hashlib
import re
from io import BytesIO
from html.parser import HTMLParser
from itertools import combinations
from pathlib import Path
from unicodedata import normalize
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("profiles", "athletes", "olympiads")


def key(value):
    return " ".join(normalize("NFKC", value).casefold().replace("ё", "е").split())


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = {}

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            data = dict(attrs)
            name = data.get("property") or data.get("name") or ""
            self.fields[name.lower()] = data.get("content") or ""


def asset(root, name):
    if Path(name).anchor or ".." in Path(name).parts:
        raise ValueError("Expected a relative asset path")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Invalid local asset: {name}")
    if path.stat().st_size > 10_000_000:
        raise ValueError("Asset exceeds 10 MB")
    return path.read_bytes()


def enrich(root, row):
    if row.get("html"):
        parser = Metadata()
        parser.feed(asset(root, row["html"]).decode("utf-8-sig"))
        fields = parser.fields
        row["description"] = (row["description"] or fields.get("og:description")
                              or fields.get("description", ""))
    if row.get("avatar"):
        data = asset(root, row["avatar"])
        if not data:
            return
        row["digest"] = hashlib.sha256(data).hexdigest()
        try:
            with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP", "GIF"]) as image:
                if image.width * image.height > 8000000 or getattr(image, "is_animated", False):
                    return
                pixels = ImageOps.exif_transpose(image).convert("RGBA")
                digest = hashlib.sha256(str(pixels.size).encode())
                digest.update(pixels.tobytes())
                row["pixels"] = digest.hexdigest()
        except (OSError, ValueError, Image.DecompressionBombError):
            return


def investigate(root, name="", username="", source="all"):
    words = set(key(name).split())
    handle = key(username).lstrip("@")
    if not words and not handle:
        raise ValueError("Enter a name or username")
    nodes, loaded = [], []
    for group in SOURCES if source == "all" else (source,):
        path = root / f"{group}.csv"
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("Invalid CSV location")
        if not path.exists():
            continue
        loaded.append(group)
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not {"name", "username"}.issubset(reader.fieldnames or []):
                raise ValueError(f"Missing name or username column in {path.name}")
            for line, record in enumerate(reader, 2):
                row = {k: (record.get(k) or "").strip() for k in
                       ("name", "username", "description", "url", "avatar", "html", "site")}
                if not words.issubset(key(row["name"]).split()):
                    continue
                if handle and handle != key(row["username"]).lstrip("@"):
                    continue
                if len(nodes) >= 200:
                    raise ValueError("Over 200 results. Narrow the query.")
                try:
                    enrich(root, row)
                except (ValueError, OSError):
                    row["warning"] = "Не удалось прочитать вложение"
                nodes.append(dict(row, id=f"{group}_{line}", source=group))
    return {"loaded": loaded, "nodes": nodes, "edges": connections(nodes)}


def connections(nodes):
    edges = []
    for a, b in combinations(nodes, 2):
        reasons = []
        if (a.get("pixels") and a["pixels"] == b.get("pixels")
                and a.get("digest") != b.get("digest")):
            reasons.append("identical_pixels")
        if (a["description"].strip() and
                key(a["description"]) == key(b["description"])):
            reasons.append("same_bio")
        for field, label in (("username", "username"), ("name", "full_name"),
                             ("digest", "identical_avatar")):
            x, y = (key(item.get(field, "")).lstrip("@") for item in (a, b))
            if x and x == y:
                reasons.append(label)
        for x, y in ((a, b), (b, a)):
            nick = y["username"].lstrip("@")
            if nick and key(nick) != key(x["username"].lstrip("@")) and re.search(r"(?<!\w)@" + re.escape(nick) + r"(?![\w.-])",
                                  x["description"], re.I):
                reasons.append(f"mention:{x['id']}")
        if reasons:
            edges.append({"from": a["id"], "to": b["id"], "reasons": reasons})
    return edges

