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

## Hosting: GitHub Pages + Cloudflare DNS (same setup as passwateroperator.com)

1. Push to `main` → `.github/workflows/pages.yml` publishes `public/`.
   Repo must be public; Settings → Pages → Source: **GitHub Actions**,
   Custom domain `cfotprep.com`, then **Enforce HTTPS** once it can be ticked.
2. Cloudflare DNS for `cfotprep.com`, **DNS only** (grey cloud):
   `A @` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`;
   `CNAME www` → `htquandev2026.github.io`.
3. `build.py` writes `public/CNAME` and `public/.nojekyll`.
4. Google Search Console → add Domain property → submit
   `https://cfotprep.com/sitemap.xml`. Same in Bing Webmaster Tools.

## App Store Connect

- Support URL: `https://cfotprep.com/support/`
- Privacy Policy URL: `https://cfotprep.com/privacy/`
- Marketing URL: `https://cfotprep.com/`
