# CLAUDE.md — meilleuriptvtv.com

Site statique généré (migration WordPress). URL de test : https://meilleuriptvtv-com.vercel.app — domaine canonique : https://meilleuriptvtv.com

Invariants :
- Éditer seulement `site-config.json`, `content/`, `templates/`, `tools/build.py` ; puis `python3 tools/build.py`. Jamais le HTML généré.
- Mêmes URLs (slash final) que le live WordPress. Les doublons `-2` sont des 301 (site-config.json → redirects).
- Titres / meta : ceux de `content/pages.json`. SEO Phase 1 (14 déc. 2026, validée par le propriétaire) : nouveaux titres/meta (accueil, blog, contact, à propos, 3 villes, 5 guides, 4 pages légales, 7 catégories) et H1 français des 7 catégories. Les autres H1 restent ceux du live.
- Schema accueil : FAQPage généré depuis la FAQ visible + Product/Offer depuis site-config.json → plans. Jamais d'AggregateRating ni d'avis sans vrais avis fournis.
- SEO Phase 2 (14 déc. 2026) : les 7 pages /category/ sont en `noindex, follow` (build.py → NOINDEX_TYPES), en ligne (200), hors sitemap (26 URLs), jamais bloquées dans robots.txt ni redirigées. Pages villes : sections locales + FAQ `city-faq` → FAQPage JSON-LD (uniquement ces 3 Q/R).
- Phase 3 (14 déc. 2026) : page /tarifs/ (content/main/tarifs.html, {{plans}} = mêmes cartes que l'accueil) avec FAQPage (5 Q/R visibles) + Product/Offer (url /tarifs/) + fil d'Ariane Accueil > Tarifs (pages.json → crumb). Menu « Offres » et footer « Offres »/« Tarifs » → /tarifs/ ; les boutons « Commander » restent sur /#offres.
- Image de partage : pages indexables sans og:image propre → `default_og_image` (héro de l'accueil, site-config.json) ; les pages qui ont leur propre image la gardent. Product (/ et /tarifs/) : image = og:image, description = `product_description`.
- Support : « 24h/7j » partout (Phase 4, 15 déc. 2026 — remplace « 12 h/7 j »). « Essai gratuit 24 h » = essai, ne pas confondre.
- Design Phase 4 D1 : CSS dans `templates/design-d1.css` (publié en assets/css/design.css par build.py ; ASSET_VER à incrémenter à chaque changement de CSS). En-tête collant en verre sombre (`.wp-block-template-part` en display: contents), pilule « → Commander », menu mobile. Héro accueil : `.hero-home` + `.hero-panel` + `.hero-chips` (4 pastilles). Le héro du blog (.hero-has-photo) n'est pas concerné. D2 (cartes de prix en verre) : en attente, ne pas toucher aux cartes. D3 (confort de lecture, 15 déc. 2026) : `templates/design-d3.css`, concaténé après D1 dans design.css — tout est limité à `.site-main` ; `.hero-home` et `.plans` y sont remis à leurs valeurs d'origine (15 px, gris #8d929b). Corps 16 px / 1,7, gris secondaire #b3ada4 dans le contenu, lignes ≈ 38rem (≈ 70–75 caractères), liens soulignés, petits textes essentiels ≥ 13 px. D4 (15 déc. 2026) : barre « Essai gratuit 24 h · Sans engagement · Essayer » mobile seulement (≤ 700 px), `templates/design-d4.css` + `templates/design-d4.js`, injectée par build.py (`has_trial_bar`) sur accueil, /tarifs/, /blog/, guides sauf /essai-gratuit/, villes, /a-propos/ — jamais sur légales, /contact/, /essai-gratuit/, catégories. Lien WhatsApp extrait de content/main/essai-gratuit.html (même message). Cachée sur le héro / premier écran et quand #offres, #formules, .plans, .end-cta, .cta-inline, .cta-box, boutons .split-text ou le pied de page sont visibles ; le bouton WhatsApp flottant remonte au-dessus. D5–D6 : pas encore commencés.
- `modified` dans pages.json = date réelle de la dernière modification de la page (lastmod du sitemap).
- Ne jamais inventer avis, chiffres, prix ou mentions légales. Prix : 12 / 25 / 30 / 60 € (site-config.json → plans).
- WhatsApp : 212727866871 ; messages pré-remplis « Bonjour Meilleuriptv… ». Seul moyen de contact : aucune adresse e-mail sur le site (ni texte ni mailto:).
- favicon.ico + favicon.svg présents ; titres sans saut de niveau (fix_heading_order) ; contraste ≥ 4,5:1 (assets/css/a11y.css généré).
- Fichiers privés exclus via `.vercelignore` (doivent répondre 404 en ligne).

## Glass style (owner rule, 2026-12-15)

Whenever the owner asks for something glassy/transparent, build it like the homepage hero panel live in commit 6d98439: panel background only 16-22% dark, backdrop blur 10px with saturation 155%, thin light border, soft top/left edge highlights, the photo/subject clearly visible through the glass and never hidden behind it, gradient overlay stopping before the subject, text kept readable with a soft text shadow instead of a darker panel, chips/pills translucent dark, contrast at least 4.5:1. Lower the blur to 4-6px only if the owner wants the subject sharper.
