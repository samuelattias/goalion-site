#!/usr/bin/env python3
"""Fabrique le blog de goalion.fr à partir de .github/blog/articles/*.md.

  python3 .github/blog/build.py            # articles dont la date est passée
  python3 .github/blog/build.py --tout     # aperçu, articles programmés compris (NE PAS publier)

Un article = un fichier .md : des lignes « clé: valeur » (title, date, description, image, alt),
une ligne vide, puis le texte (## titres, - listes, **gras**, [liens](…)).
Un article daté dans le futur n'apparaît nulle part avant son jour.
Une ligne « @video nom | Titre | secondes | AAAA-MM-JJ » place site/nom.mp4 (affiche : nom.jpg).
Une ligne « @youtube IDENTIFIANT | Titre | secondes | AAAA-MM-JJ | affiche.jpg » place un aperçu cliquable vers YouTube.
.github/blog/aide.md devient la page /aide/ : une question par « ## ».
Écrit blog/, aide/ et sitemap.xml. Aucune dépendance.
"""
import datetime as dt, html, json, re, shutil, sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://goalion.fr"
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
e = lambda s: html.escape(s, quote=True)


def fr(d): return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', s)


def video(b):
    kind, rest = b[1:].split(None, 1)
    x = [p.strip() for p in rest.split("|")]
    if kind == "youtube":
        v, title, secs, day, img = x
        ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": title, "description": title, "uploadDate": day + "T18:45:00+01:00",
              "duration": f"PT{int(secs)}S", "thumbnailUrl": [f"{SITE}/{img}"], "embedUrl": f"https://www.youtube.com/embed/{v}"}
        return (f'<a class="yt" href="https://youtu.be/{v}" target="_blank" rel="noopener" aria-label="Voir sur YouTube : {e(title)}"><i style="background-image:url(/{img})"></i>'
                '<span aria-hidden="true"><svg viewBox="0 0 24 24" width="30" height="30" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></span></a>'
                f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
    n, title, secs, day = x
    ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": title, "description": title, "uploadDate": day + "T08:00:00+01:00",
          "duration": f"PT{int(secs)}S", "thumbnailUrl": [f"{SITE}/{n}.jpg"], "contentUrl": f"{SITE}/{n}.mp4"}
    return (f'<video class="vid" src="/{n}.mp4" poster="/{n}.jpg" controls playsinline preload="none" aria-label="{e(title)}"></video>'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')


def markdown(text):
    out = []
    for b in re.split(r"\n\s*\n", text.strip()):
        lines = b.strip().split("\n")
        if b.startswith(("@video ", "@youtube ")): out.append(video(b))
        elif b.startswith("## "): out.append(f"<h2>{inline(b[3:].strip())}</h2>")
        elif all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        else: out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out)


def load(f):
    # Espace insécable avant : ; ? ! » % et après « (sinon le signe part seul à la ligne)
    txt = re.sub(r" (?=[:;?!»%])", "\u00a0", f.read_text("utf-8")).replace("« ", "«\u00a0")
    head, body = txt.split("\n\n", 1)
    a = dict(l.split(": ", 1) for l in head.splitlines())
    a.update(slug=f.stem, date=dt.date.fromisoformat(a["date"]), body=body)
    a["url"] = f"{SITE}/blog/{f.stem}/"
    return a


CSS = """:root{color-scheme:dark}*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:#0A0A0C;color:#F2F2F4;font:17px/1.7 "Hanken Grotesk",-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:#C6F24E}img{display:block;max-width:100%}.w{max-width:1080px;margin:0 auto;padding:0 20px}
.top{border-bottom:1px solid rgba(255,255,255,.08)}.top .w{display:flex;align-items:center;justify-content:space-between;height:72px}
.top img{height:38px;width:auto}.top nav{display:flex;gap:22px}.top nav a,footer a{color:#A6A6B0;text-decoration:none;font-weight:600;font-size:15px}.top nav a:hover,footer a:hover{color:#fff}
h1{font:400 clamp(38px,6vw,68px)/1.06 Anton,Impact,sans-serif;text-transform:uppercase;margin:0 0 18px;text-wrap:balance}
h2{font:800 25px/1.25 "Hanken Grotesk",sans-serif;margin:44px 0 10px}p{margin:0 0 18px}time{color:#A6A6B0;font-size:14px;font-weight:700}
main{padding:56px 0 90px}.art{display:grid;grid-template-columns:minmax(0,680px) 260px;gap:70px;align-items:start}.art p,.art li{color:#C9C9D1}.art strong{color:#fff}.art li{margin:8px 0}.art ul{padding-left:20px}
.intro{font-size:20px;line-height:1.55}.ph{position:sticky;top:40px;aspect-ratio:600/1304;border-radius:13.5%/6.2%;box-shadow:0 0 0 4px #2b2d31,0 0 0 5px rgba(255,255,255,.22)}.ph::before{content:"";position:absolute;top:1.4%;left:34%;width:32%;height:4.5%;background:#000;border-radius:99px}.ph img{width:100%;height:100%;object-fit:cover;border-radius:inherit}
.list{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:18px;margin-top:36px}.c{display:block;background:#161618;border:1px solid rgba(255,255,255,.08);border-radius:22px;padding:24px;text-decoration:none;color:#F2F2F4;transition:border-color .2s}.c:hover{border-color:#C6F24E}.c b{display:block;font-size:21px;line-height:1.3;margin:8px 0}.c span{color:#A6A6B0;font-size:15px;line-height:1.5;display:block}
.vid{display:block;width:min(300px,100%);aspect-ratio:886/1920;border-radius:28px;border:1px solid rgba(255,255,255,.16);margin:26px 0;background:#000}.yt{display:block;position:relative;margin:26px 0;border-radius:18px;overflow:hidden;box-shadow:0 0 0 1px rgba(255,255,255,.14)}.yt i{display:block;aspect-ratio:16/9;background:center/cover}.yt span{position:absolute;left:73.6%;top:50%;transform:translate(-50%,-50%);width:70px;height:70px;border-radius:50%;display:grid;place-items:center;background:#C6F24E;color:#14180A}
.box{margin-top:44px;padding:26px;border-radius:22px;background:#161618;border:1px solid rgba(255,255,255,.08)}.box b{display:block;font-size:21px}.art .box p{margin:4px 0 0}.cta{display:inline-block;margin-top:18px;background:#C6F24E;color:#14180A;font-weight:800;text-decoration:none;padding:13px 24px;border-radius:99px}.more{margin-top:70px}
footer{border-top:1px solid rgba(255,255,255,.08);padding:28px 0 44px;font-size:14px;color:#A6A6B0}footer .w{display:flex;flex-wrap:wrap;gap:20px}
@media(max-width:860px){.art{grid-template-columns:1fr;gap:40px}.ph{position:relative;top:0;width:230px;margin:0 auto}}"""


# Mène au site, puis tout seul à l'App Store dès que l'app y est (même contrôle que sur l'accueil).
BOX = """<div class="box"><b>GOALION</b><p>Pronostique les vrais matchs, ouvre des packs, compose ton onze. Sur iPhone.</p><a class="cta" href="/" data-store>Découvrir le jeu</a></div>
<script>fetch('https://itunes.apple.com/lookup?id=6803873959&country=fr').then(r=>r.json()).then(d=>{if(d.results.some(r=>r.trackId===6803873959&&r.bundleId==='app.goalion.goalion'))document.querySelectorAll('[data-store]').forEach(a=>{a.href='https://apps.apple.com/fr/app/goalion/id6803873959';a.textContent="Télécharger sur l'App Store"})}).catch(()=>{})</script>"""


def page(title, desc, url, content, ld, kind):
    ld = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="fr"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" content="#0A0A0C">
<meta property="og:type" content="{kind}"><meta property="og:site_name" content="GOALION"><meta property="og:locale" content="fr_FR">
<meta property="og:url" content="{url}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}/og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="GOALION — Articles" href="/blog/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&amp;family=Hanken+Grotesk:wght@400;600;700;800&amp;display=swap" rel="stylesheet">
<style>{CSS}</style>
<script type="application/ld+json">{ld}</script>
</head><body>
<header class="top"><div class="w"><a href="/" aria-label="GOALION, accueil"><img src="/logo_full.webp" alt="GOALION" width="420" height="253"></a><nav><a href="/">Le jeu</a><a href="/blog/">Articles</a><a href="/aide/">Aide</a></nav></div></header>
<main><div class="w">
{content}
</div></main>
<footer><div class="w"><a href="/">GOALION</a><a href="/blog/">Articles</a><a href="/aide/">Aide</a><a href="/cgu.html">Conditions</a><a href="/confidentialite.html">Confidentialité</a><a href="https://www.youtube.com/@goalion_officiel" target="_blank" rel="noopener">YouTube</a></div></footer>
</body></html>
"""


def cards(arts):
    return '<div class="list">' + "".join(
        f'<a class="c" href="/blog/{a["slug"]}/"><time datetime="{a["date"]}">{fr(a["date"])}</time><b>{e(a["title"])}</b><span>{e(a["description"])}</span></a>'
        for a in arts) + "</div>"


def main():
    today = dt.datetime.now(ZoneInfo("Europe/Paris")).date()
    every = sorted((load(f) for f in (Path(__file__).parent / "articles").glob("*.md")), key=lambda a: (a["date"], a["slug"]), reverse=True)
    arts = every if "--tout" in sys.argv else [a for a in every if a["date"] <= today]
    blog = ROOT / "blog"
    shutil.rmtree(blog, ignore_errors=True); blog.mkdir()
    org = {"@type": "Organization", "name": "GOALION", "url": SITE + "/", "logo": SITE + "/icon.png", "sameAs": ["https://www.youtube.com/@goalion_officiel"]}

    for a in arts:
        first, _, rest = a["body"].strip().partition("\n\n")
        # D'abord les articles plus anciens, puis les plus récents : chacun est relié aux autres.
        others = ([o for o in arts if o["date"] < a["date"]] + [o for o in arts if o["date"] >= a["date"] and o is not a])[:3]
        body = f"""<article class="art"><div>
<time datetime="{a['date']}">{fr(a['date'])}</time>
<h1>{e(a['title'])}</h1>
<p class="intro">{inline(' '.join(first.split(chr(10))))}</p>
{markdown(rest)}
{BOX}
</div><div class="ph"><img src="/{a['image']}" alt="{e(a['alt'])}" width="600" height="1304"></div></article>
""" + (f'<section class="more"><h2>À lire aussi</h2>{cards(others)}</section>' if others else "")
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": a["title"], "description": a["description"],
              "datePublished": str(a["date"]), "inLanguage": "fr", "mainEntityOfPage": a["url"],
              "image": [f"{SITE}/apercu.jpg", f"{SITE}/og.jpg"], "author": org, "publisher": org}
        d = blog / a["slug"]; d.mkdir()
        (d / "index.html").write_text(page(f"{a['title']} | GOALION", a["description"], a["url"], body, ld, "article"), "utf-8")

    desc = "Tactique, cotes, postes, compétitions : le foot expliqué simplement par GOALION, le jeu de foot sur iPhone."
    ld = {"@context": "https://schema.org", "@type": "Blog", "name": "Articles GOALION", "url": f"{SITE}/blog/", "inLanguage": "fr", "publisher": org}
    (blog / "index.html").write_text(page("Articles foot : tactique, cotes, postes | GOALION", desc, f"{SITE}/blog/", f"<h1>Articles</h1>{cards(arts)}", ld, "website"), "utf-8")

    # Page d'aide : questions / réponses, avec ou sans vidéo
    txt = re.sub(r" (?=[:;?!»%])", "\u00a0", (Path(__file__).parent / "aide.md").read_text("utf-8")).replace("« ", "«\u00a0")
    qa = [q.split("\n", 1) for q in re.split(r"^## ", txt, flags=re.M)[1:]]
    plain = lambda t: re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<[^>]+>", " ", markdown(t), flags=re.S)).strip()
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "fr", "mainEntity": [
        {"@type": "Question", "name": q.strip(), "acceptedAnswer": {"@type": "Answer", "text": html.unescape(plain(a))}} for q, a in qa]}
    body = '<div class="art"><div><h1>Aide</h1>' + "".join(f"<h2>{inline(q.strip())}</h2>{markdown(a)}" for q, a in qa) + BOX + "</div></div>"
    aide = ROOT / "aide"; aide.mkdir(exist_ok=True)
    (aide / "index.html").write_text(page("Aide GOALION : toutes les questions sur le jeu", "Pronos, packs, équipe, ligue, compte : les réponses aux questions sur GOALION, le jeu de foot sur iPhone.", f"{SITE}/aide/", body, faq, "website"), "utf-8")

    items = "".join(f"<item><title>{e(a['title'])}</title><link>{a['url']}</link><guid>{a['url']}</guid><description>{e(a['description'])}</description>"
                    f"<pubDate>{a['date'].strftime('%a, %d %b %Y')} 06:00:00 +0000</pubDate></item>\n" for a in arts)
    (blog / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>GOALION — Articles</title><link>{SITE}/blog/</link><description>{e(desc)}</description><language>fr</language>\n{items}</channel></rss>\n', "utf-8")

    last = f"<lastmod>{arts[0]['date']}</lastmod>" if arts else ""
    urls = [f"<url><loc>{SITE}/</loc></url>", f"<url><loc>{SITE}/blog/</loc>{last}</url>", f"<url><loc>{SITE}/aide/</loc></url>"]
    urls += [f"<url><loc>{a['url']}</loc><lastmod>{a['date']}</lastmod></url>" for a in arts]
    urls += [f"<url><loc>{SITE}/{p}</loc></url>" for p in ("cgu.html", "confidentialite.html")]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n", "utf-8")
    wait = [a for a in every if a["date"] > today]
    print(f"{len(arts)} article(s) en ligne, {len(wait)} programmé(s)" + (f", prochain le {wait[-1]['date']}" if wait else ""))


main()
