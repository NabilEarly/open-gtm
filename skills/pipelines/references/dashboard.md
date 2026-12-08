# The go-to-market dashboard

One page with the numbers the skills already keep: how often AI answers recommend and cite you, Search Console, signups by first-touch source, every buyer question and who wins it, the scheduled runs, and the tracking gates and holds. It is built into a single HTML file that opens with a double-click, works offline, and can be sent as an attachment.

The template is in `dashboard/` (Vite, React and TypeScript). Its charts, gauge, sparklines, table and badges are free components from Arc UI (MIT, `dashboard/src/components/arc/`). A sample for a made-up company ships in `dashboard/data/data.json`, so `npm run dev` shows a full page before any real data exists.

## Where the numbers come from

| On the page | Read from | Written by |
|---|---|---|
| Recommended by AI, citing your site, AI answers by engine, who AI recommends | `gtm/aeo/panel/<monday>.jsonl` | `aeo-panel-weekly` |
| In the apps buyers use | `gtm/aeo/runs/<month>-monthly/results.json` | `aeo-recheck-monthly` |
| Brave rank per question | `gtm/aeo/brave-ranks.csv` | `brave_rank.py` |
| Search: clicks, impressions, position, indexing | the metrics table in `gtm/seo/search-console/<date>.md` | `search-console-weekly` |
| Signups by first touch | the accounts export in `gtm/private/scoreboard/` (counts only) | `scoreboard-weekly` |
| Scheduled runs | `gtm/private/runs/<task>/` | every recipe |
| Tracking gates and holds | `gtm/profile.md` | start and tracking |

`scripts/dashboard_data.py` turns these into `data.json`. It estimates nothing: a section with no source shows "Not read yet" with the reason and the recipe that fills it. Only weekly counts leave the accounts export, never a row, a name or an email.

## Set it up once

The dashboard lives in `gtm/private/`, so it is never committed: its data includes signup counts.

```bash
mkdir -p gtm/private/dashboard
```

```bash
rsync -a --exclude node_modules --exclude dist <path to open-gtm>/skills/pipelines/dashboard/ gtm/private/dashboard/
```

```bash
npm ci --prefix gtm/private/dashboard
```

Then build it once by hand and open it:

```bash
python3 <path to open-gtm>/skills/pipelines/scripts/dashboard_data.py
```

```bash
npm run build --prefix gtm/private/dashboard
```

The page is `gtm/private/dashboard/dist/dashboard.html`. Add `?theme=light` to its address for the light theme, or use the switch in the top bar. Then schedule the `dashboard-daily` recipe.

Needs Node 20.19 or later. Nothing is sent anywhere: the page loads no fonts, scripts or images from the network.

## Change it

- `src/sections.tsx` holds the cards; `src/App.tsx` the layout and sidebar; `src/theme.css` the colors. The accent is the open-gtm cobalt; change `--accent` and `--series-1` to your brand's color. The chart colors were checked for colorblind separation in both themes; keep their order, and check again if you change them.
- More free Arc components: each is at `https://uiarc.dev/r/<name>.json` for the shadcn CLI, or an agent can browse them through Arc's MCP server (`https://uiarc.dev/api/mcp`, which asks the founder to sign in on first use). Arc Pro components are not allowed in this template: their licence forbids shipping them in an open-source template.
- A new card reads only from `data.json`. Add the field in `dashboard_data.py` first, with its source and date, then the card.
- `npm run dev` serves the page with live reload while you work.
