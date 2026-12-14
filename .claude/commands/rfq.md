---
description: Produce the Alibaba RFQ and per-supplier chat messages for a project
argument-hint: <project slug>
---
For project `projects/$ARGUMENTS`:

1. Read `brief.md`, `procurement-pack.md` and `config/profile.json`.
2. Write `projects/$ARGUMENTS/supplier-messages.md` containing:
   - The **Alibaba "Post Buying Request"** text: product name, quantity, requirement, and what to provide. Use no budget and no commitment, and end with the CLAUDE.md §4 conditional sentence.
   - One **shared chat message** of 4–6 lines, signed `{{name}}, {{brand}}, {{email}}` from the profile.
   - A table with one **first line per approved chat-only supplier**, naming their exact listing.
3. Marketplace chats can't be sent from a cloud session (alibaba.com isn't reachable and there is no logged-in browser). Tell the user to paste the messages, or to run this from the desktop app with Claude in Chrome. If Claude in Chrome is available, follow CLAUDE.md §8: verify the recipient and listing before each send, never get around a CAPTCHA, send at a human pace, and send only to the approved scope.
