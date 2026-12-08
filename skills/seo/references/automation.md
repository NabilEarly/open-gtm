# Make the checks run themselves

A check that runs only when someone remembers lets a regression sit on the main branch unnoticed until it blocks the next guide or costs a week of indexing. Run the site checker on every push, and once a day against the live site.

## On every push: a pre-push hook

`templates/pre-push` builds the site, runs `seo_check.py dist`, and runs `revisions_guard.py` to catch a template change without a revision bump. Copy `scripts/seo_check.py` and `scripts/revisions_guard.py` into the company's repository (for example `tools/seo/`), so teammates and CI have them, then install the hook:

```bash
mkdir -p .githooks && cp <this skill>/templates/pre-push .githooks/pre-push && chmod +x .githooks/pre-push
```

```bash
git config core.hooksPath .githooks
```

Edit the three settings at the top of the hook (the build command, the build folder, the site URL). A fresh clone does not run the hook until `core.hooksPath` is set, so add that line to the repository's setup instructions.

## Every day: against the live site

```bash
python3 <this skill>/scripts/seo_check.py live --sitemap https://<site>/sitemap.xml --limit 300 --revisions gtm/seo/page-revisions.json
```

```bash
python3 <this skill>/scripts/indexnow.py --site https://<site>
```

The pipelines skill has a recipe that runs both and reports only when something failed.

## In CI

If the repository has CI, run the same build and `seo_check.py dist` there too, so a pull request that breaks a title or a date fails before it merges.

## Hygiene

- Load production settings for the build without printing them.
- Delete build output and caches after local builds.
- After a backend change that the site reads, warm it with one request before the site builds against it.
