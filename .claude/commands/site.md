---
description: Build (and, only with approval, deploy) a credible project website for a sourcing project
argument-hint: <project slug> [brand name]
---
The first word of the arguments is the project slug (`$1`); any further words are the brand name.

Build a project website for `projects/$1` (CLAUDE.md §5).

1. Use the brand from the arguments or `config/profile.json`. Before settling on a name, run a quick web search for existing companies or government bodies with similar names, to avoid confusion or impersonation.
2. Copy `templates/site/` (a static one-page editorial layout) to `projects/$1/site/`. Rewrite the copy for the product range and market.
3. Truthfulness rules, all mandatory:
   - Present a "project in development" with a planned range.
   - Invent no stock, customers, certifications, offices or sales.
   - Label sample data as illustrative.
   - Add a footer saying products and pricing are planned.
   - Publish no personal data unless the user authorises it.
4. Images:
   - If an image-generation connector is available and the user approved a credit budget, generate up to that budget. Quote the cost first.
   - Compress images to ~1920px JPEG q75, and keep the whole site under 2.5 MB.
   - Otherwise use the template's CSS-only visuals.
5. Check it locally with Playwright screenshots at 1440×900 and 390×844: no horizontal overflow and no console errors. Send the user a preview.
6. **Deploy only after explicit approval**, with `python3 tools/deploy_pages.py --dir projects/$1/site --project <name> --create`. It needs a Cloudflare API token (docs/SETUP.md §4). A free `*.pages.dev` address costs nothing. Buying a domain or changing DNS needs separate approval.
