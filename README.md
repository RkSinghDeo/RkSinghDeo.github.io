# rksinghdeo.github.io

Source of my portfolio site, https://rksinghdeo.github.io. It is plain static HTML
served by GitHub Pages from the root of the `main` branch. There is no build step.

## Pages

- `index.html`: home page with the four services
- `finops.html`, `lakehouse.html`, `airflow.html`, `realtime.html`,
  `bedrock-finops.html`, `bedrock-agent.html`: one page per project
- `assets/`: images used by the pages

## Checks

`scripts/check_site.py` fails if a page links to a local file, script, stylesheet or
image that is not in the repo, or if an inline script looks up an element id
(`getElementById`) that the page does not have. External URLs are not fetched.

Run it and its tests from the repo root, with Python 3.12 and no extra packages:

```
python scripts/check_site.py
python -m unittest discover tests
```

CI runs both on every push to `main` and on every pull request.
