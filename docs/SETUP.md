# Setup

The system is a Claude Code project. Claude reads `CLAUDE.md`, uses the slash commands in `.claude/commands/`, and runs the research workflow in `.claude/workflows/`. Everything below is optional except step 1. Each step unlocks more of the pipeline.

| Capability | Needs | Works in cloud session | Works in desktop / local |
|---|---|:-:|:-:|
| Supplier research, benchmarks, compliance (`/source`) | Web search | ✅ | ✅ |
| Gmail drafts, reading replies (`/draft-emails`, `/quotes`) | Gmail connector | ✅ | ✅ |
| Alibaba / Made-in-China chat (read and reply) | Claude in Chrome + your logged-in browser | ❌ | ✅ |
| Project website + deploy (`/site`) | Cloudflare API token (free) | ✅ | ✅ |
| AI images for the site | Image connector (e.g. Higgsfield) and credits | ✅ | ✅ |

## 1. Get the project
Open the repository in Claude Code: on the web at claude.ai/code, in the desktop app, or with `claude` in a terminal inside the clone. Then:
```bash
cp config/profile.example.json config/profile.json
```
Fill in your name, title, brand, sending email and destination. This file is git-ignored, so your identity never lands in the repo.

## 2. Gmail connector
On claude.ai go to Settings → Connectors → Gmail → Connect. Claude **creates drafts and never sends**. You review and press Send.

## 3. Send from your own domain (Gmail "Send mail as")
If your sending address is on your own domain (for example `sourcing@yourdomain.com`):
1. **Receiving.** Forward the address to your Gmail, for example with Cloudflare Email Routing (free) if your DNS is on Cloudflare.
2. **SPF.** Your domain's SPF record must include Google: `v=spf1 include:_spf.google.com ~all`. Add any other includes your domain already needs.
3. **App password.** Create a Google app password at https://myaccount.google.com/apppasswords. Two-step verification must be on.
4. **Gmail settings.** Go to Gmail → Settings → **Accounts and Import** → **Send mail as** → *Add another email address*. Enter:
   - SMTP server `smtp.gmail.com`, port `587`, TLS
   - Username: your Gmail address
   - Password: the app password
5. **Verify.** Confirm with the code Gmail sends to the new address.
6. **Reply settings.** Tick *Reply from the same address the message was sent to*.
7. **DMARC (recommended).** Add a DMARC record so Chinese mail servers (qq.com, 163.com) trust you: `_dmarc TXT "v=DMARC1; p=none; rua=mailto:you@yourdomain.com"`.

## 4. Cloudflare (website hosting on a free `*.pages.dev`)
1. In the Cloudflare dashboard go to My Profile → API Tokens → Create Token. Give it **Account › Cloudflare Pages › Edit** (add Zone › DNS › Edit only if you want Claude to manage DNS).
2. **Cloud session:** when Claude asks, paste the token into the secure credential form. It is stored as a network secret and never shown to Claude. **Local:** `export CLOUDFLARE_API_TOKEN=...`.
3. Claude deploys only after you approve. See `tools/deploy_pages.py` for why it doesn't use `wrangler pages deploy` in cloud sessions.

## 5. Alibaba and other marketplaces (optional, desktop only)
Marketplace sites block cloud servers and need your login, so marketplace chat runs in **your** browser:
1. Install the **Claude in Chrome** extension and sign in to Alibaba in that Chrome profile yourself.
2. Run Claude Code from the **desktop app** on that computer, or connect this cloud session to your computer through Remote Control (desktop app → Settings → Claude Code → Remote Control).
3. Claude reads and replies at a human pace, only to the suppliers you approved. It stops at any CAPTCHA or verification and never handles your password (CLAUDE.md §8).

**Faster alternative:** use the marketplace only to find suppliers and post the RFQ, then move each conversation to email with the "Moving a marketplace chat to email" message in `templates/messages.md`. Email is where Claude works fastest and in parallel. If you want Trade Assurance protection, still place the final order through the marketplace.

**Forward Alibaba notifications to Gmail**: Alibaba → Account Settings → Notifications, so `/quotes` can see new supplier messages even without the browser.

## 6. Run the tests
```bash
python3 -m unittest discover tests
```

## Without the Workflow tool

`/source` uses the saved `sourcing-sweep` workflow when the Workflow tool is available. Without it, Claude runs the same four research tracks (marketplaces, direct factories, benchmarks, compliance) as parallel subagents and verifies the shortlist afterwards. The result is the same files; only the speed differs.
