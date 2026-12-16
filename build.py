"""Reads the myClub calendar feed and writes site/index.html.

The feed address comes from the ICS_URL environment variable and is never saved.
"""
import html, json, os, re, shutil, urllib.request
from datetime import datetime, date, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HKI = ZoneInfo("Europe/Helsinki")
HERE = Path(__file__).parent


def unescape(v):
    return re.sub(r"\\([\;,nN])", lambda m: "\n" if m[1] in "nN" else m[1], v)


def parse(text):
    text = re.sub(r"\r?\n[ \t]", "", text)  # join folded lines
    events, cur = [], None
    for line in text.splitlines():
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT":
            events.append(cur)
            cur = None
        elif cur is not None and ":" in line:
            key, value = line.split(":", 1)
            cur[key.split(";")[0]] = value
    return events


def when(v):
    if len(v) == 8:  # all-day event
        return datetime.strptime(v, "%Y%m%d").date()
    if v.endswith("Z"):
        return datetime.strptime(v, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone(HKI)
    return datetime.strptime(v, "%Y%m%dT%H%M%S")


def kind(name):
    n = name.lower()
    for k, words in (
        ("helmari", ("helmari",)),
        ("harkka", ("harkkapeli", "harjoituspeli", "harjoitusottelu", "träningsmatch")),
        ("turnaus", ("cup", "turnaus", "turnering")),
        ("muu", ("palaveri", "möte", "kokous", "kick off")),
        ("treeni", ("treeni", "harjoitukset", "träning")),
        ("peli", ("peli", "ottelu", "match", "liiga")),
    ):
        if any(w in n for w in words):
            return k
    return "muu"


def scrub(text):
    """The page is public: remove e-mail addresses and phone numbers."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[poistettu]", text)
    return re.sub(r"(?<![\w/])(\+358|0)[\s-]?\d{2}([\s-]?\d){4,8}(?!\w)", "[poistettu]", text)


def convert(raw, translations):
    start = when(raw["DTSTART"])
    end = when(raw["DTEND"]) if "DTEND" in raw else start
    time = ""
    if isinstance(start, datetime):
        time = f"{start:%H:%M}–{end:%H:%M}"

    summary = unescape(raw.get("SUMMARY", "Tapahtuma"))
    name = scrub(summary.split(": ", 1)[-1].strip())  # drop the team name prefix

    description = unescape(raw.get("DESCRIPTION", ""))
    # Links in the description: OneDrive links become material buttons ("video" when the
    # text just before the link mentions videos), other links a "more info" link.
    # Short text before a link on the same line ("Videot: https://...") is the button's
    # label and is removed from the note.
    extra = []
    kept = []
    for line in description.split("\n"):
        pos, out = 0, []
        for m in re.finditer(r"https?://[^\s<>\"]+", line):
            before, url = line[pos:m.start()], m.group()
            pos = m.end()
            # The label is the text after the last sentence end: myClub may put the line
            # before it on the same line ("Ilmoittaudu klo 9:00 mennessä! Videot: https://...").
            parts = re.split(r"(?<=[.!?])\s+", before.strip())
            last = parts.pop()
            label = last.rstrip(":").strip()
            out += parts
            if "myclub.fi" in url or not url.startswith("https://") or len(label) > 60:
                out.append(last)
                label = ""
            if "myclub.fi" in url or not url.startswith("https://") or any(l[1] == url for l in extra):
                continue
            if re.search(r"onedrive|1drv\.ms|sharepoint\.com", url, re.I):
                link_kind = "video" if re.search(r"vide", label or before, re.I) else "material"
            else:
                link_kind = "info"
            extra.append([link_kind, url, scrub(label)])
        out.append(line[pos:])
        kept.append(" ".join(out))
    note = "\n".join(kept)

    # myClub can send links as clickable text: the plain description then has only the text,
    # and the address is in the HTML version (X-ALT-DESC). Use the link text as the label.
    alt = unescape(raw.get("X-ALT-DESC", ""))
    for url, text in re.findall(r"<a\b[^>]*?href=[\"']?(https?://[^\"'\s>]+)[^>]*>(.*?)</a>", alt, re.I | re.S):
        url = html.unescape(url)
        label = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
        if "myclub.fi" in url or any(l[1] == url for l in extra):
            continue
        if re.search(r"onedrive|1drv\.ms|sharepoint\.com", url, re.I):
            link_kind = "video" if re.search(r"vide", label, re.I) else "material"
        else:
            link_kind = "info"
        if label and label != url:
            note = note.replace(label, " ")
        extra.append([link_kind, url, scrub(label) if label != url else ""])
    note = scrub(" ".join(note.split()))

    place = unescape(raw.get("LOCATION", ""))
    venue, _, address = place.partition(", ")

    event_id = re.search(r"(\d+)$", raw.get("UID", ""))
    event_id = event_id[1] if event_id else ""

    # A Swedish text is used only while the Finnish original is unchanged.
    sv = None
    t = translations.get(event_id)
    if t and t["fi"] == [name, note]:
        sv = t["sv"]
    elif name == "T13 YJ treenit" and note == "Ilmoittaudu klo 9:00 mennessä!":
        sv = ["T13 YJ träning", "Anmäl dig senast kl. 9:00!"]

    return [f"{start:%Y-%m-%d}", time, kind(name), name, [venue, address], note, extra, event_id, sv]


def main():
    url = os.environ["ICS_URL"].replace("webcal://", "https://")
    with urllib.request.urlopen(url, timeout=30) as response:
        text = response.read().decode("utf-8")
    if "BEGIN:VCALENDAR" not in text:
        raise SystemExit("The feed did not return a calendar. The old page is kept.")

    translations = json.loads((HERE / "translations.json").read_text(encoding="utf-8"))
    raw_events = parse(text)
    # Which fields the feed has, and how many carry links (no content is printed: the log is public).
    fields = {}
    for e in raw_events:
        for k, v in e.items():
            n = fields.setdefault(k, [0, 0])
            n[0] += 1
            n[1] += "http" in v
    print("Feed fields (events, with links):", ", ".join(f"{k} {a}/{b}" for k, (a, b) in sorted(fields.items())))
    events = [convert(e, translations) for e in raw_events if e.get("STATUS") != "CANCELLED"]
    events.sort(key=lambda e: (e[0], e[1]))

    now = datetime.now(HKI)
    # Optional link to the shared training material folder (secret TREENIT_URL, never saved in the repo).
    material = os.environ.get("TREENIT_URL", "").strip()
    if not material.startswith("https://"):
        material = ""
    # Optional feedback form link (secret FEEDBACK_URL), e.g. a Microsoft Forms or Google Forms link.
    feedback = os.environ.get("FEEDBACK_URL", "").strip()
    if not feedback.startswith("https://"):
        feedback = ""
    data = {"updated": f"{now.day}.{now.month}.{now.year} klo {now:%H.%M}", "events": events, "material": material, "feedback": feedback}
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    page = (HERE / "template.html").read_text(encoding="utf-8").replace("/*DATA*/null", blob)

    out = HERE / "site"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    for f in (HERE / "app").iterdir():  # manifest, icons and service worker for the installable app
        shutil.copy(f, out / f.name)
    print(f"Wrote {len(events)} events")


if __name__ == "__main__":
    main()
