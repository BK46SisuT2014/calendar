# BK-46/Sisu YJ T2014 tapahtumakalenteri

BK-46/Sisu YJ T2014 event calendar for myClub events.

A web page built from the team's myClub calendar feed, updated three times a day by GitHub Actions.

## Setup
1. Settings > Secrets and variables > Actions > New repository secret. Name: `ICS_URL`. Value: the myClub `.ics` link.
2. Settings > Pages > Build and deployment > Source: **GitHub Actions**.
3. Optional: training material. Share the OneDrive training folder (view only) and add its link as a second secret named `TREENIT_URL`. Every training then shows a "Treenimateriaali / Träningsmaterial" link.
   To open the material inside the app, also add a secret `TREENIT_EMBED`: in OneDrive on the web, right-click the folder > Embed > Generate, and paste the whole code.
4. Optional: feedback. Make a form (e.g. Microsoft Forms, anyone can respond) and add its link as a secret named `FEEDBACK_URL`. A feedback button then appears at the bottom of the page.
5. Actions > Update calendar > Run workflow.

Never write the `.ics` link into a file in this repository.

## Good to know
- The page is public. The build removes e-mail addresses and phone numbers, but not names written in event descriptions.
- GitHub pauses scheduled runs after 60 days without repository activity. Re-enable them under Actions.

## Install as an app
The page can be installed on a phone's home screen, where it opens like an app and also works without a connection (it then shows the last saved data).
- Android (Chrome): an "Asenna / Installera" button appears on the page, or use the browser menu > Install app.
- iPhone (Safari): Share > Add to Home Screen. The page shows these instructions.

The app files (manifest, icons, service worker) are in `app/` and are copied into `site/` by `build.py`. The icon is a square crop of the team image (BK46SisuYJ/Kuvat). If you change it, re-create the PNG icons at 512, 192 and 180 px.
