"""Reads the myClub calendar feed and writes site/index.html.

The feed address comes from the ICS_URL environment variable and is never saved.
"""
import json, os, re, shutil, urllib.request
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
    links = re.findall(r"https://[^\s<>\"]+", description)
    extra = next((u for u in links if "myclub.fi" not in u), "")
    note = scrub(" ".join(re.sub(r"https?://\S+", "", description).split()))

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
    events = [convert(e, translations) for e in parse(text) if e.get("STATUS") != "CANCELLED"]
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
    # Optional OneDrive embed for viewing the material inside the app (secret TREENIT_EMBED).
    # Accepts the whole <iframe> code from OneDrive's Embed dialog, or just its src address.
    embed = os.environ.get("TREENIT_EMBED", "").strip()
    found = re.search(r'src="([^"]+)"', embed)
    embed = (found[1] if found else embed).replace("&amp;", "&")
    if not embed.startswith("https://"):
        embed = ""
    data = {"updated": f"{now.day}.{now.month}.{now.year} klo {now:%H.%M}", "events": events,
            "material": material, "embed": embed, "feedback": feedback}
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
