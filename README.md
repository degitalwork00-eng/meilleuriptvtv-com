# meilleuriptvtv.com — site statique (GitHub + Vercel)

Migration du site WordPress https://meilleuriptvtv.com vers un site statique, **mêmes URLs, mêmes titres, même contenu**.

## Rebuild

```bash
python3 tools/build.py
```

Puis commit + push sur `main` : Vercel redéploie tout seul (Framework « Other », aucune commande de build).

## Où modifier quoi

| Quoi | Fichier |
|---|---|
| Marque, domaine, WhatsApp, e-mail, prix, messages WhatsApp, redirections 301, couleurs a11y | `site-config.json` |
| Texte d'une page (copié du live) | `content/main/<page>.html` |
| Titre / description / Open Graph d'une page | `content/pages.json` |
| Cartes des articles (blog + catégories) | `content/cards.json` |
| En-tête / pied de page | `templates/header.html`, `templates/footer.html` |
| Gabarit, SEO, sitemap, robots, vercel.json, favicons | `tools/build.py` |

Ne jamais éditer le HTML généré (`index.html`, `*/index.html`, `404.html`, `sitemap.xml`, `robots.txt`, `vercel.json`).

`tools/import_live.py` a servi une seule fois à copier le site WordPress (contenu, images, CSS/JS du thème).

## Fichiers privés

`tools/`, `content/`, `templates/`, `site-config.json`, `README.md`, `CLAUDE.md` ne sont pas publiés (`.vercelignore`).

## Bascule DNS (seulement après validation)

1. Vercel → projet → Settings → Domains : ajouter `meilleuriptvtv.com` et `www.meilleuriptvtv.com`.
2. Chez le registrar : `A @ → 76.76.21.21` et `CNAME www → cname.vercel-dns.com`.
3. Search Console : soumettre `https://meilleuriptvtv.com/sitemap.xml`.
