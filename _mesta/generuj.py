"""Vygeneruje stránky „Tvorba webových stránek <město>“ podle _mesta/mesta.py.

Šablonou je stránka tvorba-webovych-stranek-breclav (hlavička, ceník, recenze, patička).
Texty se berou z mesta.py, reference pak doplní _reference/vygeneruj.py.
Do všech tvorba-webovych-stranek-* stránek vloží odkazy na ostatní města
(blok mezi <!-- MESTA:START --> a <!-- MESTA:END -->) a doplní sitemap.xml.

Spuštění z kořene repa:
  python3 _mesta/generuj.py && python3 _reference/vygeneruj.py
"""
import json, re, sys
from html import escape
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOREN / "_mesta"))
from mesta import MESTA, W  # noqa: E402

SABLONA = (KOREN / "tvorba-webovych-stranek-breclav" / "index.html").read_text(encoding="utf-8")
MS, ME = "<!-- MESTA:START -->", "<!-- MESTA:END -->"
SABLONA = re.sub(r"\n?\s*" + re.escape(MS) + r".*?" + re.escape(ME), "", SABLONA, flags=re.S)

VSECHNA = [("Břeclav", "tvorba-webovych-stranek-breclav"), ("Hodonín", "tvorba-webovych-stranek-hodonin")] + \
          [(m["mesto"], m["slug"]) for m in MESTA]


def nahrad(text, stare, nove, pocet=1):
    n = text.count(stare)
    if n != pocet:
        raise SystemExit(f"Šablona se změnila: čekám {pocet}× {stare[:70]!r}, našel jsem {n}×")
    return text.replace(stare, nove)


def sekce(text, h2_text):
    """Vrátí celou <section>…</section>, která obsahuje daný nadpis h2."""
    i = text.index(h2_text)
    a = text.rindex("<section", 0, i)
    b = text.index("</section>", i) + len("</section>")
    return text[a:b]


def bez_html(s):
    return re.sub(r"<[^>]+>", "", s)


def mesta_blok(slug):
    odkazy = ", ".join(f'<a href="{W}/{s}/">{escape(n)}</a>' for n, s in VSECHNA if s != slug)
    return f'\n    {MS}\n    <p class="c264 mesta-odkazy">Weby dělám i v dalších městech na jižní Moravě: {odkazy}.</p>\n    {ME}'


def stranka(m):
    t = SABLONA
    url = f"{W}/{m['slug']}/"
    nazev = f"Tvorba webových stránek {m['mesto']}"

    # --- hlavička
    t = nahrad(t, "<title>Tvorba webových stránek Břeclav | Zdeněk Matuška</title>", f"<title>{escape(m['title'])}</title>")
    stary_popis = re.search(r'<meta name="description" content="([^"]*)">', t).group(1)
    t = nahrad(t, f'content="{stary_popis}"', f'content="{escape(m["desc"])}"', 2)
    t = nahrad(t, 'content="Tvorba webových stránek Břeclav | Zdeněk Matuška"', f'content="{escape(m["title"])}"')
    t = nahrad(t, f"{W}/tvorba-webovych-stranek-breclav/\">", f"{url}\">", 2)  # canonical + og:url

    # --- strukturovaná data
    faq = ",\n".join(json.dumps({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": bez_html(a)}}, ensure_ascii=False) for q, a in m["faq"])
    sluzba = {"@type": "ProfessionalService", "name": f"{nazev} – Zdeněk Matuška", "url": url, "email": "jsem@zdenekmatuska.cz",
              "telephone": "+420737462274", "priceRange": "od 20 000 Kč",
              "address": {"@type": "PostalAddress", "addressLocality": "Břeclav", "addressCountry": "CZ"},
              "areaServed": [{"@type": "City", "name": c} for c in m["area"]],
              "provider": {"@id": f"{W}/#zdenek"}}
    a = t.index('<script type="application/ld+json">')
    b = t.index("</script>", a)
    stare_ld = t[a:b]
    osoba = re.search(r'\{"@type":"Person".*?\},\n', stare_ld, flags=re.S).group(0)
    ld = ('<script type="application/ld+json">\n{"@context":"https://schema.org","@graph":[\n'
          + json.dumps(sluzba, ensure_ascii=False) + ",\n" + osoba
          + '{"@type":"BreadcrumbList","itemListElement":[\n'
          + f'{{"@type":"ListItem","position":1,"name":"Domů","item":"{W}/"}},\n'
          + f'{{"@type":"ListItem","position":2,"name":"Služby","item":"{W}/#sluzby"}},\n'
          + f'{{"@type":"ListItem","position":3,"name":"{nazev}","item":"{url}"}}]}},\n'
          + '{"@type":"FAQPage","mainEntity":[\n' + faq + "]}]}\n")
    t = t[:a] + ld + t[b:]

    # --- drobečky a úvod
    t = nahrad(t, '<span class="c7">Tvorba webových stránek Břeclav</span>', f'<span class="c7">{escape(nazev)}</span>')
    t = nahrad(t, '<h1 class="c213">Tvorba webových stránek Břeclav</h1>', f'<h1 class="c213">{escape(nazev)}</h1>')
    t = re.sub(r'<p class="c133">.*?</p>', f'<p class="c133">{escape(m["lead"])}</p>', t, count=1, flags=re.S)
    t = re.sub(r'<p class="c231">.*?</p>', f'<p class="c231">{escape(m["hero_note"])}</p>', t, count=1, flags=re.S)

    # --- Kdy oslovit
    polozky = "".join(f'\n      <div class="c153">\n        <div class="c162">0{i}</div>\n        <p class="c163">{escape(x)}</p>\n      </div>'
                      for i, x in enumerate(m["kdy"], 1))
    nova = (f'<section class="c38">\n    <h2 class="c160">{escape(m["kdy_h2"])}</h2>\n    <div class="c161">{polozky}\n    </div>\n'
            f'    <p class="c164">{escape(m["kdy_note"])}</p>\n  </section>')
    t = nahrad(t, sekce(t, "Kdy má smysl mě oslovit"), nova)

    # --- reference (obsah doplní _reference/vygeneruj.py) + místní sekce za ní
    ref = sekce(t, "Hotové weby a co přinesly")
    karty = "".join(f'\n      <div class="c153">\n        <h3 class="c217">{escape(h)}</h3>\n        <p class="c33">{escape(p)}</p>\n      </div>'
                    for h, p in m["lokal"])
    lokal = (f'\n\n  <section class="c38">\n    <h2 class="c160">{escape(m["lokal_h2"])}</h2>\n'
             f'    <p class="c216">{escape(m["lokal_intro"])}</p>\n    <div class="om-biz">{karty}\n    </div>\n  </section>')
    nova_ref = re.sub(r"<!-- REFERENCE:START -->.*?<!-- REFERENCE:END -->", "<!-- REFERENCE:START -->\n    <!-- REFERENCE:END -->", ref, flags=re.S)
    nova_ref = nova_ref.replace("Hotové weby a co přinesly", escape(m["ref_h2"]))
    t = nahrad(t, ref, nova_ref + lokal)

    # --- ceník
    t = nahrad(t, '<h2 class="c160">Kolik webové stránky stojí</h2>', f'<h2 class="c160">{escape(m["cenik_h2"])}</h2>')
    t = re.sub(r'<p class="c256">.*?</p>', f'<p class="c256">{escape(m["cenik_note"])}</p>', t, count=1, flags=re.S)

    # --- postup
    proces = sekce(t, "Jak vznikne váš web")
    novy = proces.replace("Jak vznikne váš web", escape(m["proces_h2"]))
    popisy = re.findall(r'<p class="c177">.*?</p>', novy)
    assert len(popisy) == 5, popisy
    for stary, text in zip(popisy, m["proces"]):
        novy = novy.replace(stary, f'<p class="c177">{escape(text)}</p>', 1)
    t = nahrad(t, proces, novy)

    # --- proč já
    bloky = "".join(f'\n        <div>\n          <h3 class="c259">{escape(h)}</h3>\n          <p class="c260">{escape(p)}</p>\n        </div>'
                    for h, p in m["proc"])
    nova = (f'<section class="c221">\n    <div class="c222">\n      <h2 class="c257">{escape(m["proc_h2"])}</h2>\n'
            f'      <div class="c258">{bloky}\n      </div>\n      <p class="c261">{m["proc_link"]}</p>\n    </div>\n  </section>')
    t = nahrad(t, sekce(t, "Co u agentury nedostanete"), nova)

    # --- o mně
    o = sekce(t, "Kdo vám web postaví")
    p = m["o_mne"]
    novy = re.sub(r'<h2 class="c143">.*?</h2>\s*<p class="c193">.*?</p>\s*<p class="c193">.*?</p>\s*<p class="c194">.*?</p>',
                  f'<h2 class="c143">{escape(m["o_mne_h2"])}</h2>\n      <p class="c193">{escape(p[0])}</p>\n'
                  f'      <p class="c193">{p[1]}</p>\n      <p class="c194">{escape(p[2])}</p>', o, count=1, flags=re.S)
    assert novy != o
    t = nahrad(t, o, novy)

    # --- kam jezdím
    nova = (f'<section class="c38">\n    <h2 class="c143">{escape(m["kam_h2"])}</h2>\n'
            f'    <p class="c264">{escape(m["kam"])}</p>{mesta_blok(m["slug"])}\n  </section>')
    t = nahrad(t, sekce(t, "Kde weby dělám"), nova)

    # --- časté dotazy
    polozky = []
    for i, (q, a) in enumerate(m["faq"]):
        trida = "c203" if i == len(m["faq"]) - 1 else "c198"
        otevreno = " open" if i == 0 else ""
        polozky.append(f'    <details{otevreno} class="{trida}">\n      <summary class="c199"><h3 class="c200">{escape(q)}</h3>'
                       f'<span class="om-plus c201">+</span></summary>\n      <p class="c202">{a}</p>\n    </details>')
    nova = '<section class="c197">\n    <h2 class="c160">Časté dotazy</h2>\n' + "\n".join(polozky) + "\n  </section>"
    t = nahrad(t, sekce(t, '<h2 class="c160">Časté dotazy</h2>'), nova)

    # --- mohlo by vás zajímat
    karty = "".join(f'\n      <a href="{u}" class="c206">\n        <div class="c94">{escape(s)}</div>\n'
                    f'        <div class="c207">{escape(n)}</div>\n        <span class="c52">Číst dál →</span>\n      </a>'
                    for s, n, u in m["souvisejici"])
    souv = sekce(t, "Mohlo by vás zajímat")
    nova = re.sub(r'<div class="c205">.*</div>', f'<div class="c205">{karty}\n    </div>', souv, count=1, flags=re.S)
    t = nahrad(t, souv, nova)

    return t


def vloz_mesta_blok(slug, h2):
    soubor = KOREN / slug / "index.html"
    t = soubor.read_text(encoding="utf-8")
    t = re.sub(r"\n?\s*" + re.escape(MS) + r".*?" + re.escape(ME), "", t, flags=re.S)
    s = sekce(t, h2)
    t = t.replace(s, s.replace("\n  </section>", mesta_blok(slug) + "\n  </section>"), 1)
    soubor.write_text(t, encoding="utf-8")


for m in MESTA:
    cil = KOREN / m["slug"] / "index.html"
    cil.parent.mkdir(exist_ok=True)
    cil.write_text(stranka(m), encoding="utf-8")
    print("vytvořeno:", cil.relative_to(KOREN))

vloz_mesta_blok("tvorba-webovych-stranek-breclav", "Kde weby dělám")
vloz_mesta_blok("tvorba-webovych-stranek-hodonin", "Kam jezdím")

# reference: výběr tří hlavních karet pro nové stránky
rj = KOREN / "_reference" / "reference.json"
data = json.loads(rj.read_text(encoding="utf-8"))
for m in MESTA:
    data["vyber"][m["slug"]] = m["ref"]
rj.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# sitemap
sm = KOREN / "sitemap.xml"
s = sm.read_text(encoding="utf-8")
for m in MESTA:
    loc = f"{W}/{m['slug']}/"
    if loc not in s:
        radek = f"  <url><loc>{loc}</loc><lastmod>2026-11-30</lastmod><priority>0.6</priority></url>\n"
        s = s.replace("</urlset>", radek + "</urlset>")
sm.write_text(s, encoding="utf-8")
print("hotovo")
