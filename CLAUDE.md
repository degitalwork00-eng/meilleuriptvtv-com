# CLAUDE.md — meilleuriptvtv.com

Site statique généré (migration WordPress). URL de test : https://meilleuriptvtv-com.vercel.app — domaine canonique : https://meilleuriptvtv.com

Invariants :
- Éditer seulement `site-config.json`, `content/`, `templates/`, `tools/build.py` ; puis `python3 tools/build.py`. Jamais le HTML généré.
- Mêmes URLs (slash final), mêmes `<title>` et H1 que le live WordPress. Les doublons `-2` sont des 301 (site-config.json → redirects).
- Ne jamais inventer avis, chiffres, prix ou mentions légales. Prix : 12 / 25 / 30 / 60 € (site-config.json → plans).
- WhatsApp : 212727866871 ; messages pré-remplis « Bonjour Meilleuriptv… ». Seul moyen de contact : aucune adresse e-mail sur le site (ni texte ni mailto:).
- favicon.ico + favicon.svg présents ; titres sans saut de niveau (fix_heading_order) ; contraste ≥ 4,5:1 (assets/css/a11y.css généré).
- Fichiers privés exclus via `.vercelignore` (doivent répondre 404 en ligne).
