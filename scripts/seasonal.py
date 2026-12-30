"""Pure, repeatable changes to the profile header before the Russian edition is embedded."""
from datetime import datetime
import html
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
BEGIN = "<!-- seasonal:start -->"
END = "<!-- seasonal:end -->"
BANNER = re.compile(r'(?<=/profile/assets/)(?:winter/[a-z0-9_-]+/)?banner\.png(?=")')
ANCHORS = {
    "en": re.compile(r"<!-- inline-en:start -->\n<details[^>]*>\n<summary>[^\n]*</summary>\n\n"),
    "ru": re.compile(r'(?m)^<p [^>]*>[^\n]*<strong>Русский</strong>[^\n]*</p>\n\n'),
}


def day(value):
    """Check MM-DD, including leap day. Lexical order then equals calendar order."""
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Season dates must use MM-DD")
    datetime.strptime("2000-" + value, "%Y-%m-%d")
    return value


def choose(config, now=None):
    if type(config["enabled"]) is not bool:
        raise ValueError("enabled must be true or false")
    if not config["enabled"]:
        return None
    tz = ZoneInfo(config["timezone"])
    if now is not None and now.tzinfo is None:
        raise ValueError("Expected a timezone-aware timestamp")
    today = (now.astimezone(tz) if now is not None else datetime.now(tz)).strftime("%m-%d")
    for item in config["seasons"]:
        start, end = day(item["start"]), day(item["end"])
        if (start <= today <= end if start <= end else today >= start or today <= end):
            return item
    return None


def render(text, lang, theme):
    # Only replace our own top-level banner. Never touch links in the catalog.
    header, sep, body = text.partition("\n")
    if len(BANNER.findall(header)) != 1 or "<img " not in header:
        raise ValueError("Expected the NGR profile banner on the first line")
    name = theme["banner"] if theme is not None else None
    if theme is not None and (not isinstance(name, str) or not re.fullmatch("[a-z0-9_-]+", name)):
        raise ValueError("Invalid seasonal banner folder")
    relative = f"winter/{name}/banner.png" if name else "banner.png"
    if not (ROOT / "profile/assets" / relative).is_file():
        raise ValueError("Missing profile asset: " + relative)
    text = BANNER.sub(relative, header) + sep + body
    # Limit the English search to its own section. The embedded Russian copy
    # also contains seasonal markers and is replaced by catalog.embed_language.
    matches = list(ANCHORS[lang].finditer(text))
    if len(matches) != 1:
        raise ValueError("Cannot locate greeting position in " + lang)
    pos = matches[0].end()
    tail = text[pos:]
    if BEGIN in tail or END in tail:
        if (not tail.startswith(BEGIN + "\n") or tail.count(BEGIN) != 1
                or tail.count(END) != 1 or END + "\n\n" not in tail):
            raise ValueError("Check seasonal markers in " + lang)
        old, _, tail = tail.partition(END + "\n\n")
        if len(old.splitlines()) != 2 or not old.splitlines()[1].startswith("> "):
            raise ValueError("Unexpected content inside seasonal markers")
    block = ""
    if theme is not None:
        message = theme[lang]
        if not isinstance(message, str) or not message.strip() or len(message.strip().splitlines()) != 1:
            raise ValueError("Expected one line for the " + lang + " greeting")
        block = BEGIN + "\n> " + html.escape(message.strip(), quote=False) + "\n" + END + "\n\n"
    return text[:pos] + block + tail


def apply(en, ru, now=None):
    config = json.loads((ROOT / "scripts/seasons.json").read_text(encoding="utf-8"))
    theme = choose(config, now)
    return render(en, "en", theme), render(ru, "ru", theme)
