import json
from hashlib import sha256
from importlib.resources import files
from urllib.parse import urljoin, urlsplit

from sherlock_project.notify import QueryNotify
from sherlock_project.result import QueryStatus
from sherlock_project.sherlock import sherlock
from search.records import Metadata


def catalog():
    # Sherlock stores request futures in the site records. Load fresh records per search.
    path = files("sherlock_project").joinpath("resources", "data.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    return {name: info for name, info in data.items()
            if name != "$schema" and not info.get("isNSFW")}


def platforms():
    return [{"site": name, "url": info["urlMain"]}
            for name, info in sorted(catalog().items(), key=lambda item: item[0].casefold())]


def lookup(username: str):
    results = sherlock(username, catalog(), QueryNotify(), timeout=8)
    matches, errors, skipped, checked = [], [], [], []
    for site, record in results.items():
        status = record["status"].status
        content = record.get("response_text") or b""
        if isinstance(content, str):
            content = content.encode()
        head = content[:250000].lower()
        if status == QueryStatus.CLAIMED and (
                record.get("http_status") in (401, 403, 404, 410, 429, 500, 502, 503, 504)
                or any(marker in head for marker in (
                    b"<title>just a moment...", b"<title>access denied",
                    b"<title>attention required! | cloudflare", b"<title>robot check"))):
            errors.append({"site": site, "reason": "Unverified response"})
            continue
        if status in (QueryStatus.CLAIMED, QueryStatus.AVAILABLE):
            checked.append(site)
        if status == QueryStatus.CLAIMED:
            match = {"site": site, "url": record["url_user"]}
            if b"<meta" in head:
                parser = Metadata()
                try:
                    parser.feed(content[:250000].decode("utf-8", errors="replace"))
                except (ValueError, AssertionError):
                    pass
                description = parser.fields.get("og:description") or parser.fields.get("description")
                if description:
                    match["description"] = description[:1000]
                image = parser.fields.get("og:image") or parser.fields.get("twitter:image")
                if image:
                    try:
                        url = urljoin(match["url"], image.strip()).split("#")[0]
                        if urlsplit(url).scheme in ("http", "https"):
                            match["image_ref"] = sha256(url.encode()).hexdigest()
                    except ValueError:
                        pass
            matches.append(match)
        elif status == QueryStatus.ILLEGAL:
            skipped.append(site)
        elif status != QueryStatus.AVAILABLE:
            errors.append({"site": site, "reason": status.value})
    return {"username": username, "total": len(results), "matches": matches,
            "match_count": len(matches), "checked": checked,
            "errors": errors, "skipped": skipped}
