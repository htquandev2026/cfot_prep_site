# cfotprep.com

Static marketing + SEO site for the CFOT Prep app (`../cfot_prep`). Same setup as
`water_prep_site` (passwateroperator.com).

```
python build.py                            # regenerates ./public (needs Pillow)
python -m http.server -d public 8001       # preview at http://localhost:8001
```

`build.py` reads questions, concept cards and the reference sheet from
`../cfot_prep/assets/data`; rebuild after content changes. Only questions from the
app's **free set** are published (same rule as `freeQuestionIds`), each on one page.

## Pages

| URL | Target search |
|---|---|
| `/` | CFOT exam prep |
| `/cfot-exam/` + 8 topic pages | CFOT exam, CFOT practice questions, per topic |
| `/cfot-practice-test/` | free CFOT practice test |
| `/fiber-optic-loss-budget/` | fiber optic loss budget calculation, dB math |
| `/otdr-trace-reading/` | how to read an OTDR trace, OTDR gainer |
| `/fiber-optic-formula-sheet/` | fiber optic formula sheet, color code |
| `/support/`, `/privacy/` | App Store support + privacy URLs |

## Settings (top of `build.py`)

- `DOMAIN`: `https://cfotprep.com`; feeds canonical URLs, sitemap, robots,
  og image text and JSON-LD.
- `APP_STORE`: set when the app is live → "Coming soon" becomes "Download".
- `PRICE`, `CONTACT`, `SITE_UPDATED`.

## Hosting

Cloudflare Pages, exactly as in `water_prep_site/README.md`: no build command,
output directory `public`, add the custom domain, www → apex redirect rule, then
submit `sitemap.xml` in Google Search Console.
