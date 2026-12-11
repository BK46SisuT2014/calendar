# BK-46/Sisu YJ T2014 tapahtumakalenteri

BK-46/Sisu YJ T2014 event calendar for myClub events.

A web page built from the team's myClub calendar feed, updated three times a day by GitHub Actions.

## Setup
1. Settings > Secrets and variables > Actions > New repository secret. Name: `ICS_URL`. Value: the myClub `.ics` link.
2. Settings > Pages > Build and deployment > Source: **GitHub Actions**.
3. Actions > Update calendar > Run workflow.

Never write the `.ics` link into a file in this repository.

## Good to know
- The page is public. The build removes e-mail addresses and phone numbers, but not names written in event descriptions.
- GitHub pauses scheduled runs after 60 days without repository activity. Re-enable them under Actions.
