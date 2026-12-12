# MHS Basketball media page — build source

Live page: https://randyjames.github.io/tm-99hj9ims/k3bq7w2x/ (team pages /gv/ /gjv/ /bv/ /bjv/)
Calendars: https://randyjames.github.io/tm-99hj9ims/k3bq7w2x/cal/{all,gv,gjv,bv,bjv}.ics

Canonical copy lives in RandyJames/tm-99hj9ims under `_build/basketball/` (Jekyll skips `_` folders, so it is not served).
`.github/workflows/basketball.yml` runs twice a day: `arbiter.py` -> `build.py k3bq7w2x` -> commit if changed.

- `arbiter.py` — scrapes Arbiter Live (team ids GV 4439255, GJV 4439254, BV 4532453, BJV 4532469) into `arbiter.txt`
  (date|time|vs/@|opponent|site|subsite|result|type S/N/L/T|opponent team id|game id); opponent ids cached in `opids.json`.
- `extra.json` — hand-added content per team: `vids` {"date|opp": [{l,u,k}]}, `photos`, `thumbs`, `results` overrides, `foot` (scouting links).
- `template.html` — the soccer media page used as the layout.
- `build.py` — writes the pages + ICS feeds; `state.json` keeps the "Updated" date stable when nothing changed.
- `og.py` — makes og.jpg (link preview image); run by hand only.
