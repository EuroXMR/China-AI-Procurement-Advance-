#!/usr/bin/env python3
"""Deploy a static site folder to Cloudflare Pages (free *.pages.dev subdomain).

    python3 tools/deploy_pages.py --dir projects/<slug>/site --project <pages-project-name> [--create]

ONLY run after the user explicitly approves the deployment (CLAUDE.md section 7).

Why not `wrangler pages deploy`? In Claude Code cloud sessions the network proxy injects the
Cloudflare API token into every request to api.cloudflare.com. That overwrites the short-lived
JWT that Pages' asset-upload endpoints need, so wrangler fails with "Authorization failed".
This script bundles every file into one advanced-mode `_worker.js` and uploads it through the
deployments endpoint, which accepts the worker inline. Keep the site small (Pages Functions
limit, about 3 MB compressed on the free plan): compress images to ~1920px JPEG q75.

On your own machine (no proxy) you can use plain `npx wrangler pages deploy <dir>` instead.

Auth: in a cloud session the proxy supplies the token. Locally, export CLOUDFLARE_API_TOKEN
(needs Account > Cloudflare Pages: Edit) and this script will send it.
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import subprocess
import tempfile

API = "https://api.cloudflare.com/client/v4"

WORKER_TAIL = """;
const C={};
function get(p){if(!(p in F))return null;if(!C[p]){const s=atob(F[p][1]);const u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);C[p]=u}return C[p]}
export default{async fetch(req){const url=new URL(req.url);let p;
try{p=decodeURIComponent(url.pathname)}catch(e){return new Response('Bad request',{status:400})}
if(!p.endsWith('/')&&!p.split('/').pop().includes('.')&&(p+'/index.html') in F)return Response.redirect(url.origin+url.pathname+'/'+url.search,301);
if(p.endsWith('/'))p+='index.html';
const b=get(p);
if(!b)return new Response('Not found',{status:404,headers:{'content-type':'text/plain'}});
const html=p.endsWith('.html');
return new Response(b,{headers:{'content-type':F[p][0],'cache-control':html?'public, max-age=300':'public, max-age=3600','x-content-type-options':'nosniff','referrer-policy':'strict-origin-when-cross-origin'}})}}
"""


def curl(*args: str) -> dict:
    hdr = []
    tok = os.environ.get("CLOUDFLARE_API_TOKEN")
    if tok and tok != "proxy-injected":
        hdr = ["-H", f"Authorization: Bearer {tok}"]
    r = subprocess.run(["curl", "-sS", *hdr, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"curl failed ({r.returncode}): {r.stderr.strip()}")
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"Unexpected response from Cloudflare: {r.stdout[:300]}")


def bundle(site_dir: str, verbose: bool = True) -> str:
    """Embed every file of site_dir except dotfiles/dot-directories (.git, .env, .DS_Store...)."""
    files = {}
    for d, dirs, fs in os.walk(site_dir):
        dirs[:] = sorted(x for x in dirs if not x.startswith("."))
        for f in sorted(fs):
            if f.startswith("."):
                continue
            p = os.path.join(d, f)
            rel = "/" + os.path.relpath(p, site_dir).replace(os.sep, "/")
            t = mimetypes.guess_type(p)[0] or "application/octet-stream"
            if t.startswith("text/") or t in ("application/javascript", "application/json", "image/svg+xml"):
                t += "; charset=utf-8"
            files[rel] = [t, base64.b64encode(open(p, "rb").read()).decode()]
    if "/index.html" not in files:
        raise SystemExit(f"{site_dir} has no index.html")
    if verbose:
        for k in files:
            print("  +", k)
    return "const F=" + json.dumps(files) + WORKER_TAIL


def ok(r: dict, what: str) -> dict:
    if not r.get("success"):
        raise SystemExit(f"{what} failed: {r.get('errors')}")
    return r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="site folder (required unless --redirect-to)")
    ap.add_argument("--project", required=True, help="Pages project name, becomes <name>.pages.dev")
    ap.add_argument("--account", help="Cloudflare account id (default: the token's first account)")
    ap.add_argument("--create", action="store_true", help="create the Pages project if missing")
    ap.add_argument("--redirect-to", help="instead of the site, deploy a 301 redirect to this origin")
    a = ap.parse_args()
    if not a.dir and not a.redirect_to:
        ap.error("--dir is required unless --redirect-to is given")

    acc = a.account
    if not acc:
        accs = ok(curl(f"{API}/accounts"), "list accounts")["result"]
        if not accs:
            raise SystemExit("token can see no accounts")
        if len(accs) > 1:
            print("several accounts; using", accs[0]["name"], "- pass --account to choose")
        acc = accs[0]["id"]
    if a.create:
        r = curl("-X", "POST", f"{API}/accounts/{acc}/pages/projects", "-H", "Content-Type: application/json",
                 "-d", json.dumps({"name": a.project, "production_branch": "main"}))
        print("create:", "ok" if r.get("success") else r.get("errors"))
    if a.redirect_to:
        target = json.dumps(a.redirect_to.rstrip("/"))
        js = f"export default{{fetch(r){{const u=new URL(r.url);return Response.redirect({target}+u.pathname+u.search,301)}}}}\n"
    else:
        js = bundle(a.dir)
    print(f"bundle: {len(js) // 1024} KB")
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "_worker.js"), "w").write(js)
        open(os.path.join(tmp, "m.json"), "w").write("{}")
        r = ok(curl("-X", "POST", f"{API}/accounts/{acc}/pages/projects/{a.project}/deployments",
                    "-F", f"manifest=<{tmp}/m.json", "-F", "branch=main",
                    "-F", f"_worker.js=@{tmp}/_worker.js;filename=_worker.js;type=application/javascript+module"),
               "deploy")
    print("deployment:", (r.get("result") or {}).get("url"))
    print(f"production: https://{a.project}.pages.dev (allow ~30 s to propagate)")


if __name__ == "__main__":
    main()
