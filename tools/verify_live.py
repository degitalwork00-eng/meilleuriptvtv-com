#!/usr/bin/env python3
"""Vérifie le site déployé : python3 tools/verify_live.py [URL]   (défaut : live_url de site-config.json)

- chaque page 200, même <title> et même H1 que content/pages.json (copiés du live WordPress)
- 301 des doublons -2 et des redirections de site-config.json
- sitemap.xml, robots.txt, favicon.ico, favicon.svg en 200
- fichiers privés (tools/, site-config.json, content/, CLAUDE.md…) en 404
"""
import html, json, os, re, sys, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "site-config.json"), encoding="utf-8"))
PAGES = json.load(open(os.path.join(ROOT, "content/pages.json"), encoding="utf-8"))
BASE = (sys.argv[1] if len(sys.argv) > 1 else CFG["live_url"]).rstrip("/")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "verify-live"})
    try:
        r = OPENER.open(req, timeout=30)
        return r.status, r.headers.get("Location"), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location"), e.read().decode("utf-8", "replace")


def text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


ok = bad = 0
def check(cond, msg):
    global ok, bad
    if cond:
        ok += 1
    else:
        bad += 1
        print("ÉCHEC", msg)


for p in PAGES:
    st, _, body = get(p["path"])
    check(st == 200, "%s -> %s" % (p["path"], st))
    if st == 200:
        t = re.search(r"<title>(.*?)</title>", body, re.S)
        check(t and text(t.group(1)) == p["meta"]["title"], "%s title %r" % (p["path"], t and text(t.group(1))))
        main = open(os.path.join(ROOT, "content/main/%s.html" % p["key"]), encoding="utf-8").read()
        h_src = re.search(r"<h1[^>]*>(.*?)</h1>", main, re.S)
        h_live = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
        check(h_src and h_live and text(h_src.group(1)) == text(h_live.group(1)), "%s H1" % p["path"])
# aucune adresse e-mail (texte ou mailto:) : le seul contact est WhatsApp
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z.]{2,}|mailto:", re.I)
for path in [p["path"] for p in PAGES] + ["/404-introuvable/", "/assets/js/site.js", "/sitemap.xml", "/robots.txt"]:
    st, _, body = get(path)
    found = sorted(set(EMAIL.findall(body)))
    check(not found, "e-mail sur %s : %s" % (path, found))
for r in CFG["redirects"]:
    st, loc, _ = get(r["from"])
    check(st == 301 and loc and urllib.parse.urlsplit(loc).path == r["to"], "301 %s -> %s (%s %s)" % (r["from"], r["to"], st, loc))
for f in ("/sitemap.xml", "/robots.txt", "/favicon.ico", "/favicon.svg"):
    st, _, _ = get(f)
    check(st == 200, "%s -> %s" % (f, st))
for f in ("/tools/build.py", "/site-config.json", "/content/pages.json", "/templates/header.html", "/content/main/index.html", "/CLAUDE.md", "/README.md", "/keywords.csv"):
    st, loc, _ = get(f)
    hops = 0
    while st in (301, 308) and loc and hops < 3:  # cleanUrls : /x.html -> /x/ (308), puis 404
        st, loc, _ = get(urllib.parse.urlsplit(loc).path)
        hops += 1
    check(st == 404, "privé %s -> %s" % (f, st))
st, loc, _ = get("/panne-iptv")
check(st in (301, 308) and loc and loc.endswith("/panne-iptv/"), "slash final /panne-iptv -> %s %s" % (st, loc))
# www -> apex (uniquement quand on vérifie le vrai domaine)
apex = CFG["domain"].rstrip("/")
if BASE == apex:
    www = apex.replace("://", "://www.", 1)
    expected = {r["from"]: r["to"] for r in CFG["redirects"]}
    for path in ["/", "/panne-iptv/", "/category/essai/", "/sitemap.xml", "/blog/page/2/"] + list(expected):
        req = urllib.request.Request(www + path, headers={"User-Agent": "verify-live"})
        try:
            r = OPENER.open(req, timeout=30); st, loc = r.status, r.headers.get("Location")
        except urllib.error.HTTPError as e:
            st, loc = e.code, e.headers.get("Location")
        want = apex + expected.get(path, "/blog/" if path.startswith("/blog/page/") else path)
        check(st == 301 and loc == want, "www %s -> %s %s (attendu une seule 301 vers %s)" % (path, st, loc, want))
print("%s : %d OK, %d échec(s)" % (BASE, ok, bad))
sys.exit(1 if bad else 0)
