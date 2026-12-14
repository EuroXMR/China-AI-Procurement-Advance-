---
description: Create Gmail drafts (never send) of opening enquiries to approved suppliers that have a published email
argument-hint: <project slug> [supplier names...]
---
For project `projects/$ARGUMENTS`:

1. Read `config/profile.json`, `brief.md` (the approved supplier scope) and `research-data.json`. Only suppliers in the approved scope qualify.
2. Take each email address exactly as recorded from the supplier's own site, preferring the verified `corrected_contact`. Never guess an address. Skip any supplier whose address wasn't verified and say so.
3. For each supplier, call the Gmail `create_draft` tool. Write one short email per supplier:
   - Name their exact model or listing.
   - Ask for: manufacturer status, the spec or test data for the actual unit, the price EXW and DAP to the destination separately, kit contents, lead time, warranty, payment terms, price breaks, and confirmation of lawful export.
   - Include the CLAUDE.md §4 conditional sentence.
   - Sign it with the profile signature and website.
4. Do NOT send. The user sends the drafts, and switches From to `profile.email` if it is a Gmail send-as alias (see docs/SETUP.md §3).
5. Log each draft in the `brief.md` log table and add a row with `status=drafted` to `quotes.csv`. Report the list of drafts in 3–5 lines.
