---
description: Draft the next negotiation move for each live supplier using only genuine leverage
argument-hint: <project slug> [supplier]
---
The first word of the arguments is the project slug (`$1`); any further words are a supplier name to limit the run to.

For project `projects/$1`:

0. **Precondition:** read the "Approved supplier scope" in `brief.md`. If it is empty, or a supplier is marked pending, stop for that supplier and ask the user to approve the scope (CLAUDE.md §7).
1. Read `quotes.csv`, the `brief.md` log and the benchmarks in `procurement-pack.md`, and the internal targets in `internal.md` if it exists.
2. For each live supplier, choose **one** clear commercial request (CLAUDE.md §2, §4):
   - Counteroffer toward the target.
   - Sample at factory cost, or a sample fee credited against a qualifying order.
   - Lower freight or DAP.
   - Volume-tier price on a single unit.
   - Discount for an accepted grade, such as cosmetic defects.
   - Accessories included.
   - Escrow or Trade Assurance payment.
3. Use only real leverage: actual competing quotes from `quotes.csv` and public listings with their URL. Never invent a quote, customer or order. Never reveal the budget or ceiling, or say you're urgent or have no alternatives.
4. Write each message in 2–5 lines.
   - If the user has authorised the campaign (approved scope in `brief.md`): email suppliers create Gmail drafts as replies in the existing thread (`replyToMessageId`); chat suppliers get text to paste.
   - Otherwise show the messages first.
5. Stop and ask before anything that creates a commitment: accepting a quote, ordering a sample, paying, or agreeing to exclusivity or an MOQ (§7).
