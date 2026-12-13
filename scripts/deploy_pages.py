#!/usr/bin/env python3
"""Deploy site/ to Cloudflare Pages project `phosphoraustralia` (override with CF_PAGES_PROJECT).

The cloud session's proxy injects the Cloudflare API token on api.cloudflare.com and
overwrites the JWT that Pages' asset-upload endpoints need, so `wrangler pages deploy`
fails. Instead, this bundles every file in site/ into a single `_worker.js` (advanced-mode
Pages) and uploads it via the deployments endpoint, which accepts the worker inline.
Usage: python3 scripts/deploy_pages.py   (needs curl and the proxy-injected token)
"""
import base64, json, mimetypes, os, subprocess, tempfile

ROOT = os.path.join(os.path.dirname(__file__), '..', 'site')
PROJECT = os.environ.get('CF_PAGES_PROJECT', 'phosphoraustralia')
files = {}
for d, _, fs in os.walk(ROOT):
    for f in fs:
        p = os.path.join(d, f)
        rel = '/' + os.path.relpath(p, ROOT).replace(os.sep, '/')
        t = mimetypes.guess_type(p)[0] or 'application/octet-stream'
        if t.startswith('text/'): t += '; charset=utf-8'
        files[rel] = [t, base64.b64encode(open(p, 'rb').read()).decode()]
js = "const F=" + json.dumps(files) + """;
const C={};
function get(p){if(!(p in F))return null;if(!C[p]){const s=atob(F[p][1]);const u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);C[p]=u}return C[p]}
export default{async fetch(req){const url=new URL(req.url);let p=url.pathname;if(p.endsWith('/'))p+='index.html';
const b=get(p);if(!b)return new Response('Not found',{status:404,headers:{'content-type':'text/plain'}});
const html=p.endsWith('.html');
return new Response(b,{headers:{'content-type':F[p][0],'cache-control':html?'public, max-age=300':'public, max-age=31536000, immutable','x-content-type-options':'nosniff','referrer-policy':'strict-origin-when-cross-origin'}})}}
"""
tmp = tempfile.mkdtemp()
open(os.path.join(tmp, '_worker.js'), 'w').write(js)
open(os.path.join(tmp, 'm.json'), 'w').write('{}')
acc = json.loads(subprocess.check_output(['curl', '-s', 'https://api.cloudflare.com/client/v4/accounts']))['result'][0]['id']
out = subprocess.check_output(['curl', '-s', '-X', 'POST',
    f'https://api.cloudflare.com/client/v4/accounts/{acc}/pages/projects/{PROJECT}/deployments',
    '-F', f'manifest=<{tmp}/m.json', '-F', 'branch=main',
    '-F', f'_worker.js=@{tmp}/_worker.js;filename=_worker.js;type=application/javascript+module'])
d = json.loads(out)
print(d['success'], d.get('errors'), (d.get('result') or {}).get('url'))
