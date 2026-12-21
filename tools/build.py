#!/usr/bin/env python3
"""Générateur statique de meilleuriptvtv.com (migration WordPress -> GitHub + Vercel).

URL de test Vercel (live_url dans site-config.json) : https://meilleuriptvtv-com.vercel.app
Domaine canonique (domain dans site-config.json)     : https://meilleuriptvtv.com

Sources (jamais publiées, cf. .vercelignore) :
  site-config.json        marque, domaine, WhatsApp, e-mail, prix, messages, redirections 301
  content/pages.json      titres / descriptions / Open Graph copiés du live
  content/main/*.html     contenu de chaque page copié du live (marqueurs {{…}} remplis ici)
  content/cards.json      cartes des articles (blog + catégories)
  templates/*.html        en-tête et pied de page du thème

Sorties : index.html, <slug>/index.html, category/<slug>/index.html, 404.html,
          sitemap.xml, robots.txt, vercel.json, favicon.svg, favicon.ico

Usage : python3 tools/build.py
Ne jamais éditer le HTML généré : modifier site-config.json / content / templates / ce fichier.
"""
import html, json, os, re, shutil, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "site-config.json"), encoding="utf-8"))
PAGES = json.load(open(os.path.join(ROOT, "content/pages.json"), encoding="utf-8"))
CARDS = json.load(open(os.path.join(ROOT, "content/cards.json"), encoding="utf-8"))
HEADER = open(os.path.join(ROOT, "templates/header.html"), encoding="utf-8").read()
FOOTER = open(os.path.join(ROOT, "templates/footer.html"), encoding="utf-8").read()
DOMAIN = CFG["domain"].rstrip("/")
ASSET_VER = "7"


def esc(s):
    return html.escape(s, quote=False)


def attr(s):
    return html.escape(s, quote=False).replace('"', "&quot;")


def wa_link(msg):
    return "https://wa.me/%s?text=%s" % (CFG["whatsapp"], urllib.parse.quote(msg, safe=""))


ICONS = {
    "gem": '<path d="M6 3h12l3 6-9 12L3 9l3-6Z"/><path d="M3 9h18"/>',
    "tv": '<rect x="2" y="5" width="20" height="13" rx="2"/><path d="M8 21h8"/>',
    "film": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7 3v18M17 3v18M3 8h4M3 16h4M17 8h4M17 16h4"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    "shield": '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6l-8-3Z"/>',
    "headset": '<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/>',
}
SVG_OPEN = '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
PAY_LOGOS = (
    '<div class="pay"><svg class="pay-logo" width="34" height="22" viewBox="0 0 60 38" role="img" aria-label="Visa"><rect width="60" height="38" rx="5" fill="#fff" stroke="#d9d9d9"/><text x="30" y="25.5" text-anchor="middle" font-family="Arial Black,Arial,sans-serif" font-weight="900" font-style="italic" font-size="15" letter-spacing="-.5" fill="#1a1f71">VISA</text><path d="M8 30h44" stroke="#f7b600" stroke-width="2.4" stroke-linecap="round"/></svg>'
    '<svg class="pay-logo" width="34" height="22" viewBox="0 0 60 38" role="img" aria-label="Mastercard"><rect width="60" height="38" rx="5" fill="#fff" stroke="#d9d9d9"/><circle cx="24" cy="19" r="10.5" fill="#eb001b"/><circle cx="36" cy="19" r="10.5" fill="#f79e1b"/><path d="M30 10.4a10.5 10.5 0 0 1 0 17.2 10.5 10.5 0 0 1 0-17.2Z" fill="#ff5f00"/></svg>'
    '<svg class="pay-logo" width="34" height="22" viewBox="0 0 60 38" role="img" aria-label="Stripe"><rect width="60" height="38" rx="5" fill="#635bff"/><text x="30" y="24.5" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="14" letter-spacing="-.3" fill="#fff">stripe</text></svg></div>'
)


def plans_html():
    feats = "".join(
        '<li class="wp-block-meilleuriptv-icon">%s%s</svg><span>%s</span></li>' % (SVG_OPEN, ICONS[f["icon"]], esc(f["text"]))
        for f in CFG["plan_features"]
    )
    out = []
    for p in CFG["plans"]:
        msg = CFG["messages"]["order_link"].format(duration=p["duration"], price=p["price"], currency=CFG["currency"])
        out.append(
            '<article class="plan%s wp-block-meilleuriptv-plan" data-months="%d" data-price="%s">%s'
            '<p class="p-name">%s</p><div class="p-head"><p class="p-dur">%s</p>%s</div>'
            '<div class="p-cost"><p class="p-price">%s %s</p><p class="p-per">%s</p></div><ul>%s</ul>%s\n'
            '<div class="wp-block-buttons is-layout-flex wp-block-buttons-is-layout-flex">\n'
            '<div class="wp-block-button"><a class="wp-block-button__link wp-element-button" href="%s" target="_blank" rel="noopener" data-order-dur="%s" data-order-price="%s">%s</a></div>\n'
            "</div>\n</article>"
            % (
                " hot" if p.get("hot") else "", p["months"], attr(p["price"]),
                '<span class="ribbon">%s</span>' % esc(p["ribbon"]) if p.get("ribbon") else "",
                esc(p["name"]), esc(p["duration"]),
                '<span class="badge">%s</span>' % esc(p["badge"]) if p.get("badge") else "",
                esc(p["price"]), esc(CFG["currency"]), esc(p["per_month"]), feats, PAY_LOGOS,
                attr(wa_link(msg)), attr(p["duration"]), attr(p["price"]), esc(p["button"]),
            )
        )
    return '<div class="wp-block-group plans is-layout-flow wp-block-group-is-layout-flow">' + "\n".join(out) + "</div>"


def post_grid(cat_slug=None, heading_tag="h3"):
    items = []
    for pid in CARDS["order"]:
        card = CARDS["cards"][str(pid)]
        if cat_slug and ("category-%s " % cat_slug) not in card and ('category-%s"' % cat_slug) not in card:
            continue
        if heading_tag != "h3":
            card = card.replace('<h3 class="wp-block-post-title">', '<%s class="wp-block-post-title">' % heading_tag).replace("</h3>", "</%s>" % heading_tag)
        items.append(card)
    return '<ul class="post-grid wp-block-post-template is-layout-flow wp-block-post-template-is-layout-flow">' + "".join(items) + "</ul>"


def fill(s, page=None):
    s = s.replace("{{whatsapp}}", CFG["whatsapp"])
    s = s.replace("{{whatsapp_display}}", esc(CFG["whatsapp_display"]))
    s = s.replace("{{price_from}}", esc(CFG["price_from"]))
    if "{{plans}}" in s:
        s = s.replace("{{plans}}", plans_html())
    if "{{post_grid}}" in s:
        if page and page["type"] == "category":
            # Pas de saut de niveau : sur les archives de catégorie, les titres d'articles suivent directement le H1
            s = s.replace("{{post_grid}}", post_grid(page["category"]["slug"], "h2"))
        else:
            s = s.replace("{{post_grid}}", post_grid())
    # WhatsApp : sauts de ligne perdus sur le live (« 👋Je ») -> on les rétablit
    def fix_wa(m):
        msg = urllib.parse.unquote(m.group(1))
        msg = re.sub(r"(👋)(?=\S)", r"\1\n", msg)
        msg = re.sub(r"([.)])(?=(Mon appareil|Application utilisée|Merci))", r"\1\n", msg)
        return 'href="' + attr(wa_link(msg)) + '"'
    s = re.sub(r'href="https://wa\.me/%s\?text=([^"]*)"' % CFG["whatsapp"], fix_wa, s)
    s = s.replace("https://meilleuriptvtv.com/", "/")
    return s



def dedupe_device_list(s):
    """Encadré « Guides par appareil » : le contenu WordPress répétait certains liens (Smart TV, MAG…).
    On garde le premier lien de chaque URL, dans le même ordre (21 déc. 2026)."""
    def fix(m):
        seen = set()
        def li(x):
            href = re.search(r'href="([^"]+)"', x.group(0))
            if href and href.group(1) in seen:
                return ""
            if href:
                seen.add(href.group(1))
            return x.group(0)
        return re.sub(r"<li>.*?</li>", li, m.group(0), flags=re.S)
    return re.sub(r'<div class="toc-devices[^"]*">.*?</ul>', fix, s, flags=re.S)

def fix_heading_order(s, label=""):
    """Titres sans saut de niveau (h2 -> h4 devient h2 -> h3…), en traitant de la même façon les titres frères.
    La classe hN-look garde l'apparence d'origine (cf. a11y_css)."""
    prev, remap, stack = 0, {}, []
    out, pos = [], 0
    for m in re.finditer(r"<(/?)h([1-6])\b([^>]*)>", s):
        out.append(s[pos:m.start()])
        closing, lvl, rest = m.group(1), int(m.group(2)), m.group(3)
        if not closing:
            remap = {k: v for k, v in remap.items() if k <= lvl}
            if lvl in remap:
                new = remap[lvl]
            else:
                new = min(lvl, prev + 1) if prev else lvl
                if new != lvl:
                    remap[lvl] = new
            stack.append(new)
            if new != lvl:
                FIXES.append("%s h%d->h%d" % (label, lvl, new))
                rest = rest.replace('class="', 'class="h%d-look ' % lvl, 1) if 'class="' in rest else ' class="h%d-look"' % lvl + rest
            prev = new
            out.append("<h%d%s>" % (new, rest))
        else:
            out.append("</h%d>" % (stack.pop() if stack else lvl))
        pos = m.end()
    out.append(s[pos:])
    return "".join(out)


FIXES = []


def a11y_css():
    """Contrastes >= 4,5:1 : rouge du thème plus foncé derrière du texte blanc, plus clair comme couleur de texte."""
    css = [":root{--wp--preset--color--red:%s;--red:%s;--red-text:%s}" % (CFG["colors"]["red_bg"], CFG["colors"]["red_bg"], CFG["colors"]["red_text"])]
    sels = []
    for f in ("site.css", "wp.css"):
        src = open(os.path.join(ROOT, "assets/css", f), encoding="utf-8").read()
        src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", src):
            if re.search(r"(^|;)\s*color:\s*var\(--red\)", m.group(2)):
                sel = m.group(1).strip()
                if sel.startswith("@") or re.search(r"background(-color)?:\s*#f", m.group(2)):
                    continue  # texte rouge sur fond clair : garde le rouge foncé
                sels.append(sel)
    css.append(",\n".join(sels) + "{color:var(--red-text)}")
    css.append(".hero-badge b{color:var(--red)}")  # texte rouge sur fond blanc
    css.append(".toc .wp-block-button__link,.toc-devices .wp-block-button__link{color:#fff}")
    css.append(".f-bottom{color:%s}" % CFG["colors"]["muted_text"])
    css.append(".trust-card h2.h3-look{font-size:22px;margin-bottom:12px}")
    css.append(".pros-cons h3.h4-look{font-size:15px;margin-bottom:10px}")
    return "\n".join(css) + "\n"


def abs_url(path):
    return DOMAIN + path


NOINDEX_TYPES = ("category",)  # SEO Phase 2 : catégories en noindex, follow (hors sitemap, toujours en ligne)
CITY_PATHS = ("/iptv-paris/", "/iptv-lyon/", "/iptv-marseille/")


def home_faq(main, marker="faq-list"):
    """FAQPage : uniquement les questions/réponses visibles de la FAQ (texte exact)."""
    i = main.find(marker)
    if i < 0:
        return None
    items = re.findall(r"<details[^>]*>\s*<summary>(.*?)</summary>(.*?)</details>", main[i:], re.S)
    if not items:
        return None
    return {"@type": "FAQPage", "@id": DOMAIN + "/#faq", "mainEntity": [
        {"@type": "Question", "name": text_of(q),
         "acceptedAnswer": {"@type": "Answer", "text": " ".join(text_of(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", a, re.S)) or text_of(a)}}
        for q, a in items]}


def home_offers(meta, path="/"):
    """Product + Offer : les 4 formules réelles de site-config.json (aucune note, aucun avis)."""
    prod = {"@type": "Product", "@id": abs_url(path) + "#abonnement", "name": "Abonnement IPTV " + CFG["brand"],
            "brand": {"@type": "Brand", "name": CFG["brand"]}, "description": CFG["product_description"],
            "offers": [{"@type": "Offer", "name": "%s — %s" % (p["name"], p["duration"]), "price": p["price"],
                        "priceCurrency": CFG["currency_code"], "url": abs_url(path),
                        "availability": "https://schema.org/InStock"} for p in CFG["plans"]]}
    if meta.get("og:image"):
        prod["image"] = abs_url(meta["og:image"].replace("https://meilleuriptvtv.com", ""))
    return prod


def jsonld(page, meta, h1, main=""):
    path = page["path"]
    graph = []
    org = {"@type": "Organization", "@id": DOMAIN + "/#organization", "name": CFG["brand"], "url": DOMAIN + "/"}
    site = {"@type": "WebSite", "@id": DOMAIN + "/#website", "url": DOMAIN + "/", "name": CFG["site_name"],
            "inLanguage": CFG["language"], "publisher": {"@id": DOMAIN + "/#organization"}}
    if path == "/":
        graph += [org, site]
        faq = home_faq(main)
        if faq:
            graph.append(faq)
        graph.append(home_offers(meta))
    if path == "/tarifs/":  # SEO Phase 3 : FAQ visible (5 Q/R) + les 4 formules réelles
        faq = home_faq(main)
        if faq:
            faq["@id"] = abs_url(path) + "#faq"
            graph.append(faq)
        graph.append(home_offers(meta, path))
    if path in CITY_PATHS:
        faq = home_faq(main, "city-faq")  # uniquement les 3 Q/R locales visibles
        if faq:
            faq["@id"] = abs_url(path) + "#faq"
            graph.append(faq)
    webpage = {"@type": "WebPage", "@id": abs_url(path) + "#webpage", "url": abs_url(path), "name": meta["title"],
               "inLanguage": CFG["language"], "isPartOf": {"@id": DOMAIN + "/#website"}}
    if meta.get("description"):
        webpage["description"] = meta["description"]
    if page["type"] in ("category", "blog"):
        webpage["@type"] = "CollectionPage"
    graph.append(webpage)
    if page["type"] == "post":
        art = {"@type": "Article", "headline": h1 or meta["title"], "datePublished": page.get("date"),
               "dateModified": page.get("modified"), "inLanguage": CFG["language"],
               "author": {"@type": "Organization", "name": CFG["brand"], "url": DOMAIN + "/"},
               "publisher": {"@id": DOMAIN + "/#organization"}, "mainEntityOfPage": {"@id": abs_url(path) + "#webpage"}}
        if meta.get("og:image"):
            art["image"] = abs_url(meta["og:image"].replace("https://meilleuriptvtv.com", ""))
        if meta.get("description"):
            art["description"] = meta["description"]
        graph.append(art)
    if path != "/":
        crumbs = [("Accueil", "/")]
        if page["type"] in ("post", "category"):
            crumbs.append(("Blog", "/blog/"))
        if page["type"] == "post" and page.get("categories"):
            cat = next((p for p in PAGES if p["type"] == "category" and p["category"]["slug"] == page["categories"][0]), None)
            if cat:
                crumbs.append((cat["category"]["name"], cat["path"]))
        crumbs.append((page.get("crumb") or h1 or meta["title"], path))
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": abs_url(u)} for i, (n, u) in enumerate(crumbs)]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)


def text_of(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def head(page, meta, main):
    path = page["path"]
    m = re.search(r"<h1[^>]*>(.*?)</h1>", main, re.S)
    h1 = text_of(m.group(1)) if m else ""
    title = meta["title"]
    desc = meta.get("description", "")
    canonical = abs_url(path)
    og_type = "website" if path == "/" else meta.get("og:type", "article")
    out = [
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>%s</title>" % esc(title),
    ]
    if desc:
        out.append('<meta name="description" content="%s">' % attr(desc))
    out += [
        '<meta name="robots" content="%s">' % ("noindex, follow" if page.get("type") in NOINDEX_TYPES else
                                               "index, follow, max-snippet:-1, max-video-preview:-1, max-image-preview:large"),
        '<link rel="canonical" href="%s">' % attr(canonical),
        '<meta property="og:locale" content="%s">' % CFG["og_locale"],
        '<meta property="og:type" content="%s">' % og_type,
        '<meta property="og:title" content="%s">' % attr(meta.get("og:title", title)),
    ]
    if meta.get("og:description"):
        out.append('<meta property="og:description" content="%s">' % attr(meta["og:description"]))
    out += [
        '<meta property="og:url" content="%s">' % attr(canonical),
        '<meta property="og:site_name" content="%s">' % attr(CFG["site_name"]),
    ]
    for k in ("article:section", "og:updated_time"):
        if meta.get(k):
            out.append('<meta property="%s" content="%s">' % (k, attr(meta[k])))
    if meta.get("og:image"):
        img = abs_url(meta["og:image"].replace("https://meilleuriptvtv.com", ""))
        out.append('<meta property="og:image" content="%s">' % attr(img))
        out.append('<meta property="og:image:secure_url" content="%s">' % attr(img))
        for k in ("og:image:width", "og:image:height", "og:image:alt", "og:image:type"):
            if meta.get(k):
                out.append('<meta property="%s" content="%s">' % (k, attr(meta[k])))
    for k in ("article:published_time", "article:modified_time"):
        if meta.get(k):
            out.append('<meta property="%s" content="%s">' % (k, attr(meta[k])))
    out.append('<meta name="twitter:card" content="summary_large_image">')
    out.append('<meta name="twitter:title" content="%s">' % attr(meta.get("twitter:title", title)))
    if meta.get("twitter:description"):
        out.append('<meta name="twitter:description" content="%s">' % attr(meta["twitter:description"]))
    if meta.get("og:image"):
        out.append('<meta name="twitter:image" content="%s">' % attr(abs_url(meta["og:image"].replace("https://meilleuriptvtv.com", ""))))
    if CFG.get("google_site_verification"):
        out.append('<meta name="google-site-verification" content="%s">' % attr(CFG["google_site_verification"]))
    out += [
        '<link rel="icon" type="image/svg+xml" href="/favicon.svg">',
        '<link rel="icon" href="/favicon.ico" sizes="any">',
        '<link rel="preload" href="/assets/fonts/inter-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>',
        '<link rel="stylesheet" href="/assets/css/wp-blocks.css?v=%s">' % ASSET_VER,
        '<link rel="stylesheet" href="/assets/css/site.css?v=%s">' % ASSET_VER,
        '<link rel="stylesheet" href="/assets/css/wp.css?v=%s">' % ASSET_VER,
        '<link rel="stylesheet" href="/assets/css/a11y.css?v=%s">' % ASSET_VER,
        '<link rel="stylesheet" href="/assets/css/design.css?v=%s">' % ASSET_VER,  # Phase 4 (templates/design-d1.css)
        '<script type="application/ld+json">%s</script>' % jsonld(page, meta, h1, main).replace("</", "<\\/"),
    ]
    return "\n".join(out)


NAV_JS = """(function(){var n=document.querySelector('.site-header .wp-block-navigation');if(!n)return;var c=n.querySelector('.wp-block-navigation__responsive-container'),o=n.querySelector('.wp-block-navigation__responsive-container-open'),x=n.querySelector('.wp-block-navigation__responsive-container-close'),d=n.querySelector('.wp-block-navigation__responsive-dialog');function open(){c.classList.add('has-modal-open','is-menu-open');document.documentElement.classList.add('has-modal-open');d.setAttribute('aria-modal','true');d.setAttribute('role','dialog');o.setAttribute('aria-expanded','true');if(x)x.focus();}function close(){c.classList.remove('has-modal-open','is-menu-open');document.documentElement.classList.remove('has-modal-open');d.removeAttribute('aria-modal');d.removeAttribute('role');o.setAttribute('aria-expanded','false');}o.addEventListener('click',open);if(x)x.addEventListener('click',function(){close();o.focus();});c.addEventListener('keydown',function(e){if(e.key==='Escape'){close();o.focus();}});c.querySelectorAll('a').forEach(function(a){a.addEventListener('click',close);});})();
(function(){var h=document.querySelector('.site-header');if(!h)return;var t=false;function u(){h.classList.toggle('is-scrolled',window.scrollY>8);t=false;}window.addEventListener('scroll',function(){if(!t){t=true;requestAnimationFrame(u);}},{passive:true});u();})();"""


def settings_js():
    s = {"phone": CFG["whatsapp"], "brand": CFG["brand"], "currency": CFG["currency"],
         "order": CFG["messages"]["order_popup"], "contact": CFG["messages"]["contact"],
         "devices": CFG["order_devices"], "popup": True, "contactUrl": DOMAIN + "/contact/"}
    return "window.meilleuriptvSettings = %s;" % json.dumps(s, ensure_ascii=False).replace("</", "<\\/")


# ---------- Phase 4 D4 : barre « Essai gratuit 24 h » (mobile seulement, cf. templates/design-d4.*)
TRIAL_BAR_PAGES = ("/", "/tarifs/", "/blog/", "/a-propos/") + CITY_PATHS
TRIAL_BAR_EXCLUDE = ("/essai-gratuit/",)


def has_trial_bar(page):
    p = page["path"]
    return p not in TRIAL_BAR_EXCLUDE and (p in TRIAL_BAR_PAGES or page.get("type") == "post")


def trial_bar_html():
    """Lien WhatsApp repris tel quel de la page /essai-gratuit/ (même message d'essai), jamais réécrit ici."""
    src = open(os.path.join(ROOT, "content/main/essai-gratuit.html"), encoding="utf-8").read()
    m = re.search(r'href="(https://wa\.me/\{\{whatsapp\}\}\?text=[^"]*essai%20gratuit%20de%2024%20h[^"]*)"', src)
    assert m, "lien d'essai introuvable dans essai-gratuit.html"
    js = open(os.path.join(ROOT, "templates/design-d4.js"), encoding="utf-8").read()
    return fill(
        '<aside class="trial-bar" id="trial-bar" aria-label="Essai gratuit">'
        '<span class="trial-bar__text"><span class="trial-bar__title">Essai gratuit 24 h</span>'
        '<span class="trial-bar__sub">Sans engagement</span></span>'
        '<a class="trial-bar__btn" href="%s" target="_blank" rel="noopener" data-wa="1">Essayer</a></aside>\n' % m.group(1)
    ) + "<script>%s</script>\n" % js


# ---------- Phase 4 D5 : FAQ en accordéon accessible (bouton + aria-expanded), texte inchangé et toujours dans le DOM.
# Le JSON-LD FAQPage est calculé AVANT cette transformation, sur le <details>/<summary> d'origine (même texte).
FAQ_DETAILS_RE = re.compile(r'<details\b([^>]*)>\s*<summary>(.*?)</summary>(.*?)</details>', re.S)


def enhance_faq(main):
    n = [0]

    def item(m):
        n[0] += 1
        k = n[0]
        is_open = re.search(r'\bopen\b', m.group(1)) is not None
        return (
            '<div class="faq-item%s">'
            '<button class="faq-q" type="button" id="faq-q-%d" aria-expanded="%s" aria-controls="faq-a-%d">'
            '<span class="faq-q-text">%s</span><span class="faq-ico" aria-hidden="true"></span></button>'
            '<div class="faq-a" id="faq-a-%d" role="region" aria-labelledby="faq-q-%d"><div class="faq-a-inner">%s</div></div>'
            '</div>' % (" is-open" if is_open else "", k, "true" if is_open else "false", k, m.group(2), k, k, m.group(3).strip())
        )

    out = FAQ_DETAILS_RE.sub(item, main)
    assert "<details" not in out, "FAQ <details> non converti"
    return out


# ---------- Phase 4 D6 : fenêtre « Comment pouvons-nous vous aider ? » (4 choix WhatsApp, site-config.json → wa_popup)
# Ouverte par les liens WhatsApp génériques (message « J’ai une question ») : bouton flottant, pilule du pied de page,
# liens génériques du contenu. Les liens d'essai et de commande par formule restent directs.
GENERIC_WA_RE = re.compile(r'<a ((?:(?!>)[^>])*?href="https://wa\.me/[^"]*une%20question[^"]*"[^>]*)>')


def wa_popup_html(auto):
    import urllib.parse
    P = CFG["wa_popup"]
    assert len(P["options"]) == 4
    icons = ("info", "cart", "help", "bug")
    opts = "".join(
        '<li><a class="wa-pop__opt" href="https://wa.me/%s?text=%s" target="_blank" rel="noopener">'
        '<span class="wa-pop__ico wa-pop__ico--%s" aria-hidden="true"></span>'
        '<span class="wa-pop__label">%s</span><span class="wa-pop__chev" aria-hidden="true"></span></a></li>'
        % (CFG["whatsapp"], urllib.parse.quote(o["message"], safe=""), icons[i], esc(o["label"]))
        for i, o in enumerate(P["options"]))
    js = open(os.path.join(ROOT, "templates/design-d6.js"), encoding="utf-8").read()
    return (
        '<div class="wa-pop" id="wa-pop" data-auto="%s" hidden>'
        '<div class="wa-pop__backdrop" data-wa-close></div>'
        '<div class="wa-pop__panel" role="dialog" aria-modal="true" aria-labelledby="wa-pop-title">'
        '<button class="wa-pop__close" type="button" aria-label="Fermer" data-wa-close></button>'
        '<p class="wa-pop__title" id="wa-pop-title">%s</p>'
        '<ul class="wa-pop__list" role="list">%s</ul>'
        '</div></div>\n<script>%s</script>\n' % ("1" if auto else "0", esc(P["title"]), opts, js)
    )


def mark_generic_wa(html_out):
    """Ajoute data-wa-popup aux liens WhatsApp génériques (le href reste intact : sans JS, WhatsApp s'ouvre directement)."""
    return GENERIC_WA_RE.sub(lambda m: m.group(0) if "data-wa-popup" in m.group(1) else "<a data-wa-popup %s>" % m.group(1), html_out)


def layout(page, meta, main):
    hdr = fill(HEADER).replace(">Skip to content<", ">Aller au contenu<")
    hdr = hdr.replace('aria-label="Open menu"', 'aria-label="Ouvrir le menu" aria-expanded="false"').replace('aria-label="Close menu"', 'aria-label="Fermer le menu"')
    i = hdr.find("</a>") + 4  # après le lien d'évitement
    hdr = hdr[:i] + '<div class="wp-site-blocks">' + hdr[i:]
    head_html = head(page, meta, main)  # JSON-LD à partir du balisage d'origine
    main = enhance_faq(main)
    faq_js = ("<script>%s</script>\n" % open(os.path.join(ROOT, "templates/design-d5.js"), encoding="utf-8").read()) if 'class="faq-item' in main else ""
    bar = has_trial_bar(page)
    # D6 : ouverture automatique de la fenêtre WhatsApp sur la page d'accueil seulement (demande du propriétaire, 20 déc. 2026)
    body_class = meta["body_class"] + (" has-trial-bar" if bar else "")
    return (
        '<!DOCTYPE html>\n<html lang="%s">\n<head>\n<script>document.documentElement.classList.add("js")</script>\n%s\n</head>\n<body class="%s">\n%s\n%s\n%s\n</div>\n%s%s'
        "<script>%s</script>\n<script src=\"/assets/js/site.js?v=%s\" defer></script>\n<script>%s</script>\n</body>\n</html>\n"
        % (CFG["language"], head_html, attr(body_class), hdr, mark_generic_wa(main), mark_generic_wa(fill(FOOTER)),
           (trial_bar_html() if bar else "") + wa_popup_html(auto=(page["path"] == "/")), faq_js, settings_js(), ASSET_VER, NAV_JS)
    )


def out_path(path):
    rel = path.strip("/")
    return os.path.join(ROOT, rel, "index.html") if rel else os.path.join(ROOT, "index.html")


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def favicons():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#111111"/>'
           '<text x="32" y="44" text-anchor="middle" font-family="Archivo,Arial,sans-serif" font-weight="800" font-size="38" fill="#e63946">M</text>'
           '<rect x="14" y="50" width="36" height="3" rx="1.5" fill="#e63946"/></svg>\n')
    write(os.path.join(ROOT, "favicon.svg"), svg)
    try:
        from PIL import Image, ImageDraw, ImageFont
        size = 256
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=48, fill="#111111")
        font = None
        for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
            if os.path.exists(f):
                font = ImageFont.truetype(f, 160)
                break
        font = font or ImageFont.load_default()
        bbox = d.textbbox((0, 0), "M", font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        d.text(((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1] - 12), "M", font=font, fill="#e63946")
        d.rounded_rectangle([56, 200, 200, 212], radius=6, fill="#e63946")
        im.save(os.path.join(ROOT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    except ImportError:
        if not os.path.exists(os.path.join(ROOT, "favicon.ico")):
            raise SystemExit("Pillow requis pour générer favicon.ico (pip install pillow)")


def build():
    sitemap = []
    for page in PAGES:
        meta = page["meta"]
        if not meta.get("og:image") and page["type"] not in NOINDEX_TYPES:
            # Image de partage par défaut (héro de l'accueil) pour les pages indexables sans image propre
            meta = dict(meta, **CFG["default_og_image"])
        main = fill(open(os.path.join(ROOT, "content/main/%s.html" % page["key"]), encoding="utf-8").read(), page)
        main = fix_heading_order(main, page["path"])
        main = dedupe_device_list(main)
        write(out_path(page["path"]), layout(page, meta, main))
        imgs = []
        for src, alt in re.findall(r'<img [^>]*?src="(/wp-content/uploads/[^"]+)"[^>]*?alt="([^"]*)"', main):
            if src not in [i[0] for i in imgs]:
                imgs.append((src, alt))
        lastmod = page.get("modified") or meta.get("article:modified_time") or meta.get("og:updated_time")
        if page["type"] not in NOINDEX_TYPES:  # pages noindex : hors sitemap
            sitemap.append((page["path"], lastmod, imgs))

    # 404
    nf_main = ('<main id="wp--skip-link--target" class="wp-block-group site-main is-layout-flow wp-block-group-is-layout-flow">\n'
               '<section class="wp-block-group notfound is-layout-flow wp-block-group-is-layout-flow">\n'
               '<div class="wp-block-group wrap is-layout-flow wp-block-group-is-layout-flow">\n'
               '<p class="big wp-block-paragraph">404</p>\n<h1 class="wp-block-heading h-lg">Page introuvable</h1>\n'
               '<p class="wp-block-paragraph">La page que vous cherchez n’existe pas ou a été déplacée.</p>\n'
               '<div class="wp-block-buttons is-layout-flex wp-block-buttons-is-layout-flex">\n'
               '<div class="wp-block-button"><a class="wp-block-button__link wp-element-button" href="/">Retour à l’accueil</a></div>\n'
               "</div>\n</div>\n</section>\n</main>")
    nf_page = {"path": "/404/", "type": "page"}
    nf_meta = {"title": "Page Not Found - " + CFG["site_name"], "body_class": "error404 wp-embed-responsive wp-theme-meilleuriptv"}
    nf = layout(nf_page, nf_meta, nf_main)
    nf = nf.replace('<meta name="robots" content="index, follow, max-snippet:-1, max-video-preview:-1, max-image-preview:large">', '<meta name="robots" content="noindex, follow">')
    nf = re.sub(r'<link rel="canonical"[^>]*>\n', "", nf)
    nf = re.sub(r'<script type="application/ld\+json">.*?</script>\n', "", nf)
    write(os.path.join(ROOT, "404.html"), nf)

    # sitemap.xml (mêmes URLs que le live, sans les doublons -2)
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    sitemap.sort(key=lambda x: (x[0] != "/", x[0].startswith("/category/")))
    for path, lastmod, imgs in sitemap:
        xml.append("<url><loc>%s</loc>%s%s</url>" % (
            esc(abs_url(path)),
            "<lastmod>%s</lastmod>" % esc(lastmod if "+" in (lastmod or "") or not lastmod else lastmod + "+00:00") if lastmod else "",
            "".join("<image:image><image:loc>%s</image:loc></image:image>" % esc(abs_url(s)) for s, _ in imgs)))
    xml.append("</urlset>")
    write(os.path.join(ROOT, "sitemap.xml"), "\n".join(xml) + "\n")
    write(os.path.join(ROOT, "robots.txt"), "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % DOMAIN)

    # vercel.json : URLs avec / final (comme WordPress), 301 www -> apex, 301 des doublons -2
    apex_host = DOMAIN.split("://", 1)[1]
    # Redirections du site (doublons -2…). Chacune existe aussi en version www, placée avant la règle
    # www générale, pour aller en UNE seule 301 vers l'URL finale (www/panne-iptv-2/ -> apex/panne-iptv/).
    www_host = [{"type": "host", "value": "www." + apex_host}]
    site_redirects = []
    for r in CFG["redirects"] + CFG.get("extra_redirects", []):
        src = r["from"].rstrip("/") or "/"
        site_redirects.append((src, r["to"]))
        if src != "/" and not src.endswith(".xml"):
            site_redirects.append((src + "/", r["to"]))
    redirects = [{"source": src, "has": www_host, "destination": DOMAIN + dst, "statusCode": 301} for src, dst in site_redirects]
    # www -> apex : "/(.*)" couvre aussi "/" et les chemins avec slash final ("/:path*" ne les couvrait pas)
    redirects.append({"source": "/(.*)", "has": www_host, "destination": DOMAIN + "/$1", "statusCode": 301})
    redirects += [{"source": src, "destination": dst, "statusCode": 301} for src, dst in site_redirects]
    vercel = {"cleanUrls": True, "trailingSlash": True, "redirects": redirects,
              "headers": [
                  {"source": "/assets/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]},
                  {"source": "/wp-content/uploads/(.*)", "headers": [{"key": "Cache-Control", "value": "public, max-age=31536000, immutable"}]}]}
    write(os.path.join(ROOT, "vercel.json"), json.dumps(vercel, ensure_ascii=False, indent=2) + "\n")
    favicons()
    write(os.path.join(ROOT, "assets/css/a11y.css"), a11y_css())
    # Phase 4 : feuilles de design (D1 en-tête + héro, D3 confort de lecture), concaténées dans l'ordre
    write(os.path.join(ROOT, "assets/css/design.css"),
          "\n".join(open(os.path.join(ROOT, "templates", f), encoding="utf-8").read() for f in ("design-d1.css", "design-d3.css", "design-d4.css", "design-d5.css", "design-d6.css")))
    for f in FIXES:
        print("titre corrigé :", f)
    print("OK : %d pages, sitemap %d URLs, %d redirections" % (len(PAGES), len(sitemap), len(redirects)))


if __name__ == "__main__":
    build()
