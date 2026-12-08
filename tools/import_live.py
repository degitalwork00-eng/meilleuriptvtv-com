#!/usr/bin/env python3
"""Import ponctuel du site WordPress live (https://meilleuriptvtv.com) vers les sources statiques.

Ce script a servi UNE fois pour la migration WordPress -> statique. Il copie FIDÈLEMENT
le contenu rendu du live (rien n'est inventé) :

  content/pages.json        métadonnées SEO de chaque URL gardée (title, description, og, dates…)
  content/main/<clé>.html   le contenu <main> de chaque page, tel que rendu sur le live
  content/cards.json        les cartes d'articles (blog / catégories) telles que rendues sur le live
  templates/header.html     bandeau + en-tête du thème
  templates/footer.html     pied de page du thème
  assets/css, assets/js, assets/fonts   CSS / JS / polices du thème et des blocs WordPress
  wp-content/uploads/…      toutes les images utilisées (mêmes chemins que sur le live)

Les valeurs pilotées par site-config.json (numéro WhatsApp, e-mail, grille des prix…) sont
remplacées par des marqueurs {{…}} que tools/build.py remplit.

Usage : python3 tools/import_live.py [dossier_cache_html]
Ensuite : python3 tools/build.py
"""
import json, os, re, sys, urllib.parse, urllib.request, html as htmlmod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = "https://meilleuriptvtv.com"
CACHE = sys.argv[1] if len(sys.argv) > 1 else None
CFG = json.load(open(os.path.join(ROOT, "site-config.json"), encoding="utf-8"))
REDIRECTS = {r["from"]: r["to"] for r in CFG["redirects"]}
DUP_POST_IDS = set()
WA = CFG["whatsapp"]


def fetch(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (static-migration)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else data.decode("utf-8")


def get_page(path):
    key = path.strip("/").replace("/", "_") or "index"
    if CACHE and os.path.exists(os.path.join(CACHE, key + ".html")):
        return open(os.path.join(CACHE, key + ".html"), encoding="utf-8").read()
    return fetch(LIVE + path)


def write(rel, data):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    with open(p, mode, **({} if isinstance(data, bytes) else {"encoding": "utf-8"})) as f:
        f.write(data)


def balanced(h, start, tag="div"):
    """Index de fin (après la balise fermante) de l'élément <tag> ouvert à `start`."""
    depth, i = 0, start
    rx = re.compile(r"<(/?)%s\b[^>]*>" % tag)
    for m in rx.finditer(h, start):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m.end()
    raise ValueError("balise non fermée")


def meta_of(h):
    head = h[: h.find("<body")]
    m = {}
    m["title"] = htmlmod.unescape(re.search(r"<title>(.*?)</title>", head, re.S).group(1))
    for name, val in re.findall(r'<meta (?:name|property)="([^"]+)" content="([^"]*)"', head):
        m.setdefault(name, htmlmod.unescape(val))
    m["body_class"] = re.search(r'<body class="([^"]*)"', h).group(1)
    return m


def clean_main(h):
    i = h.find("<main")
    j = h.find("</main>") + len("</main>")
    return h[i:j]


def localize(s):
    """URLs absolues du live -> chemins relatifs ; slugs -2 -> version gardée ; WhatsApp -> marqueur."""
    s = s.replace("https://meilleuriptvtv.com/", "/").replace("http://meilleuriptvtv.com/", "/")
    for src, dst in REDIRECTS.items():
        s = s.replace('href="%s"' % src, 'href="%s"' % dst)
    s = s.replace("wa.me/" + WA, "wa.me/{{whatsapp}}")
    s = s.replace(CFG["whatsapp_display"], "{{whatsapp_display}}")
    s = s.replace("mailto:" + CFG["email"], "mailto:{{email}}").replace(">" + CFG["email"] + "<", ">{{email}}<")
    # Interactivité WordPress (menu) remplacée par un petit JS maison
    s = re.sub(r"\s*data-wp-[a-z-]+(?:=(?:'[^']*'|\"[^\"]*\"))?", "", s)
    return s


def strip_dup_cards(s):
    # supprime les cartes des articles en double (-2) dans les listes / carrousels
    def drop(m):
        return "" if int(m.group(1)) in DUP_POST_IDS else m.group(0)
    s = re.sub(r'<li class="wp-block-post post-(\d+) .*?</li>', drop, s, flags=re.S)
    seen = set()
    def dedupe(m):
        href = m.group(1)
        if href in seen:
            return ""
        seen.add(href)
        return m.group(0)
    s = re.sub(r'<a class="g-card" href="([^"]+)">.*?</a>', dedupe, s, flags=re.S)
    return s


def templatize_prices(s):
    i = s.find('<div class="wp-block-group plans ')
    if i >= 0:
        j = balanced(s, i)
        s = s[:i] + "{{plans}}" + s[j:]
    s = re.sub(r"(dès|Dès|jusqu’à) 5 € par mois", r"\1 {{price_from}} € par mois", s)
    return s


def main():
    pages_api = json.loads(fetch(LIVE + "/wp-json/wp/v2/pages?per_page=100"))
    posts_api = json.loads(fetch(LIVE + "/wp-json/wp/v2/posts?per_page=100"))
    cats_api = json.loads(fetch(LIVE + "/wp-json/wp/v2/categories?per_page=100"))
    cat_by_id = {c["id"]: c for c in cats_api}
    for p in posts_api:
        if "/" + p["slug"] + "/" in REDIRECTS:
            DUP_POST_IDS.add(p["id"])

    urls = []
    for sm in ("post-sitemap.xml", "page-sitemap.xml", "category-sitemap.xml"):
        x = fetch(LIVE + "/" + sm)
        urls += [u for u in re.findall(r"<loc>([^<]+)</loc>", x) if "/wp-content/" not in u]
    paths = [u.replace(LIVE, "") for u in urls]
    kept = [p for p in paths if p not in REDIRECTS]

    out_pages, images, styles = [], set(), {}
    home = get_page("/")

    # Gabarits en-tête / pied de page (identiques sur toutes les pages)
    b = home.find("<body")
    body_open_end = home.find(">", b) + 1
    header = home[body_open_end: home.find("<main")]
    header = header.replace('<div class="wp-site-blocks">', "")
    footer = home[home.find("</main>") + len("</main>"): home.find("</div><!-- wp-site-blocks") if "<!-- wp-site-blocks" in home else home.find('<script type="speculationrules">')]
    footer = footer.rstrip()
    if footer.endswith("</div>"):
        footer = footer[: -len("</div>")]  # ferme .wp-site-blocks, recréé par build.py
    i = home.find('<a class="wa-float"')
    if i >= 0:  # bouton WhatsApp flottant (ajouté par le thème après le pied de page)
        footer = footer.rstrip() + "\n" + home[i: home.find("</a>", i) + 4]
    header, footer = localize(header), localize(footer)
    footer = re.sub(r"Formules dès 5 € par mois", "Formules dès {{price_from}} € par mois", footer)
    write("templates/header.html", header.strip() + "\n")
    write("templates/footer.html", footer.strip() + "\n")

    all_html = {}
    for path in kept:
        h = get_page(path)
        all_html[path] = h
    # pages suivantes du blog (pagination WordPress : 9 articles par page)
    blog_pages = ["/blog/"]
    n = 2
    while True:
        try:
            h = get_page("/blog/page/%d/" % n)
        except Exception:
            break
        if 'class="wp-block-post post-' not in h:
            break
        all_html["/blog/page/%d/" % n] = h
        blog_pages.append("/blog/page/%d/" % n)
        n += 1

    # Cartes d'articles (rendu live du blog)
    cards = {}
    for path in blog_pages:
        for m in re.finditer(r'<li class="wp-block-post post-(\d+) .*?</li>', all_html[path], re.S):
            pid = int(m.group(1))
            if pid not in DUP_POST_IDS:
                cards[pid] = localize(m.group(0))

    post_by_slug = {p["slug"]: p for p in posts_api}
    page_by_link = {p["link"].replace(LIVE, ""): p for p in pages_api}

    for path in kept:
        h = all_html[path]
        meta = meta_of(h)
        main = clean_main(h)
        for m in re.finditer(r'<style id="([^"]+)"[^>]*>(.*?)</style>', h[: h.find("<body")], re.S):
            styles.setdefault(m.group(1), [])
            if m.group(2) not in styles[m.group(1)]:
                styles[m.group(1)].append(m.group(2))
        main = templatize_prices(strip_dup_cards(localize(main)))
        slug = path.strip("/")
        entry = {"path": path, "meta": meta}
        if path.startswith("/category/"):
            entry["type"] = "category"
            cslug = slug.split("/")[1]
            cat = next(c for c in cats_api if c["slug"] == cslug)
            entry["category"] = {"id": cat["id"], "slug": cslug, "name": cat["name"]}
            i = main.find('<ul class="post-grid')
            main = main[:i] + "{{post_grid}}" + main[balanced(main, i, "ul"):]
        elif path == "/blog/":
            entry["type"] = "blog"
            i = main.find('<ul class="post-grid')
            main = main[:i] + "{{post_grid}}" + main[balanced(main, i, "ul"):]
            m = re.search(r'<nav class="[^"]*wp-block-query-pagination', main)
            if m:  # tous les articles sur une seule page : plus de pagination
                main = main[:m.start()] + main[balanced(main, m.start(), "nav"):]
        elif slug in post_by_slug:
            p = post_by_slug[slug]
            entry["type"] = "post"
            entry["id"] = p["id"]
            entry["categories"] = [cat_by_id[c]["slug"] for c in p["categories"]]
            entry["date"] = p["date"]
            entry["modified"] = p["modified"]
        else:
            entry["type"] = "page"
            p = page_by_link.get(path)
            if p:
                entry["id"] = p["id"]
                entry["date"] = p["date"]
                entry["modified"] = p["modified"]
        key = slug.replace("/", "_") or "index"
        entry["key"] = key
        write("content/main/%s.html" % key, main + "\n")
        out_pages.append(entry)
        for u in re.findall(r'/wp-content/uploads/[^"\'\s,)]+', main + json.dumps(meta)):
            images.add(u)
    for c in cards.values():
        images.update(re.findall(r'/wp-content/uploads/[^"\'\s,)]+', c))

    # ordre des articles = ordre du blog live
    order = []
    for path in blog_pages:
        for pid in re.findall(r'<li class="wp-block-post post-(\d+) ', all_html[path]):
            if int(pid) not in DUP_POST_IDS and int(pid) not in order:
                order.append(int(pid))
    write("content/cards.json", json.dumps({"order": order, "cards": {str(k): v for k, v in cards.items()}}, ensure_ascii=False, indent=1))
    write("content/pages.json", json.dumps(out_pages, ensure_ascii=False, indent=1))

    # CSS : blocs WordPress (inline sur le live) + feuilles liées + thème
    css = []
    for sid, blocks in styles.items():
        if sid in ("wp-emoji-styles-inline-css",):
            continue
        if sid == "core-block-supports-inline-css":
            rules = []
            for b in blocks:
                for r in re.findall(r"[^{}]+\{[^{}]*\}", b):
                    if r.strip() not in rules:
                        rules.append(r.strip())
            css.append("/* %s */\n%s" % (sid, "\n".join(rules)))
        else:
            for b in blocks:
                css.append("/* %s */\n%s" % (sid, b.strip()))
    nav_css = fetch(LIVE + "/wp-includes/blocks/navigation/style.min.css?ver=7.1.5")
    fonts_css = re.search(r'<style class="wp-fonts-local">(.*?)</style>', home, re.S).group(1)
    for f in re.findall(r"url\('([^']+)'\)", fonts_css):
        name = f.split("/")[-1]
        write("assets/fonts/" + name, fetch(f, binary=True))
        fonts_css = fonts_css.replace(f, "/assets/fonts/" + name)
    write("assets/css/wp-blocks.css", fonts_css.strip() + "\n" + nav_css + "\n" + "\n".join(css) + "\n")
    for f in ("site.css", "wp.css"):
        write("assets/css/" + f, fetch(LIVE + "/wp-content/themes/meilleuriptv/assets/" + f))
    write("assets/js/site.js", fetch(LIVE + "/wp-content/themes/meilleuriptv/assets/site.js"))

    # Images (mêmes chemins que le live)
    for u in sorted(images):
        u = u.split("?")[0]
        rel = u.lstrip("/")
        if not os.path.exists(os.path.join(ROOT, rel)):
            try:
                write(rel, fetch(LIVE + u, binary=True))
            except Exception as e:  # signalé, pas inventé
                print("IMAGE INACCESSIBLE", u, e)
    print("pages:", len(out_pages), "cartes:", len(cards), "images:", len(images))


if __name__ == "__main__":
    main()
