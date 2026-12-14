# BK-46/Sisu YJ T2014 calendar

Public event calendar for the BK-46/Siuntion Sisu T13 YJ girls' team (born 2014), a joint team of two village clubs. Players and parents read it on their phones, in Finnish or Swedish.

## How it works
- `build.py` downloads the team's myClub `.ics` feed (address in the `ICS_URL` secret), turns events into JSON and inserts them into `template.html` at `/*DATA*/null`. The result is `site/index.html`.
- `.github/workflows/update.yml` runs the build hourly during the day, on every push to `main` and on demand, then deploys to GitHub Pages.
- `translations.json` holds Swedish versions of event titles and descriptions, keyed by the myClub event id. A Swedish text is shown only while the Finnish original is unchanged, so a stale translation is never shown.
- Event types (`kind()` in build.py): treeni, harkka, peli, turnaus, helmari, muu. Each type has a colour in `template.html`.
- Standard library only: no dependencies, no build tools.

## Rules
- The page is public. Never commit the `.ics` link, `.ics` files, e-mail addresses, phone numbers or other personal data. Keep `scrub()` working on every text field that reaches the page.
- Every text visible to users needs both Finnish and Swedish.
- Mobile first, readable in light and dark mode, accessible (contrast, focus states, real buttons).
- Times are Europe/Helsinki.

## Testing locally
There is no feed here. To test, write a small sample `.ics` file outside the repo, serve it or point `ICS_URL` at a `file://` URL, run `python3 build.py`, and open `site/index.html`.

## Workflow
- Work on a branch and open a pull request. The maintainer reviews everything before merge; never push to `main`.
- Commit messages in English, short and descriptive.
