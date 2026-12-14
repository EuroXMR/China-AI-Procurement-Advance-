---
description: Start a sourcing project for a product: research suppliers, benchmarks and compliance, then write the procurement pack
argument-hint: <product spec, quantity, destination>
---
Start a sourcing project for: $ARGUMENTS

1. Read `config/profile.json`. If it is missing, ask the user once for the fields in `config/profile.example.json`, write `config/profile.json` and continue.
2. Extract the spec, accept/reject criteria, quantity and destination (default: profile destination). Ask ONE question only if a critical detail is missing (CLAUDE.md §3.1).
3. Pick a short kebab-case slug and run `python3 tools/new_project.py <slug> "<product>" --destination <code>`. Fill `brief.md`.
4. Run the saved workflow: `Workflow({name: "sourcing-sweep", args: {product, destination, quantity, today}})`. It runs in the background; tell the user in 2–3 lines what is being researched. If the Workflow tool is not available, run the same four research tracks (marketplaces, direct factories, price benchmarks, compliance) as parallel Agent subagents, then verify the shortlist with one more agent.
5. When it finishes, write `projects/<slug>/procurement-pack.md` (the `pack` field) and `projects/<slug>/research-data.json` (everything else except `internal`). Write the `internal` field (target prices, walk-away ceiling) to `projects/<slug>/internal.md`, which is git-ignored and never shown to suppliers. Pre-fill `quotes.csv` with one row per shortlisted supplier, using `status=listing` and the listing price as `unit_price`.
6. Ask the user before committing: the project files can contain their business details. Commit only once they agree; `projects/*` is git-ignored by default, so add it with `git add -f projects/<slug>` (never `internal.md`).
7. Report in the user's language using the CLAUDE.md §10 format: shortlist (top 8), target prices, compliance caveats. End with the approval needed: **which suppliers may be contacted** (Level 2 autonomy starts only after this) and the sender identity.
