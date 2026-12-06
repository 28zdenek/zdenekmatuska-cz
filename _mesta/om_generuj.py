# Skládá stránky „Online marketing <město>“ z šablony online-marketing-hodonin/index.html
# a textů v _mesta/om_mesta.py. Spuštění: python3 _mesta/om_generuj.py
import json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from om_mesta import OM_MESTA, W

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = open(os.path.join(ROOT, "online-marketing-hodonin/index.html"), encoding="utf-8").read()


def rep(s, a, b, n=1):
    c = s.count(a)
    assert c == n, (c, a[:80])
    return s.replace(a, b)


def sub1(s, pat, repl):
    s2, n = re.subn(pat, repl, s, count=1, flags=re.S)
    assert n == 1, pat[:80]
    return s2


def build(m):
    s = TPL
    url = f"{W}/{m['slug']}/"
    titul = f"Online marketing {m['mesto']}: reklama na Facebooku a SEO | Zdeněk Matuška"
    # --- hlavička
    s = sub1(s, r"<title>.*?</title>", f"<title>{titul}</title>")
    s = sub1(s, r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{titul}">')
    s = re.sub(r'(<meta (?:name|property)="(?:og:)?description" content=")[^"]*(">)', lambda x: x.group(1) + m["desc"] + x.group(2), s)
    s = rep(s, f"{W}/online-marketing-hodonin/\">\n<meta property=\"og:type\"", f"{url}\">\n<meta property=\"og:type\"")
    s = rep(s, f'<meta property="og:url" content="{W}/online-marketing-hodonin/">', f'<meta property="og:url" content="{url}">')
    # --- strukturovaná data
    ld_m = re.search(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, re.S)
    g = json.loads(ld_m.group(2))
    svc, bc = g["@graph"][0], g["@graph"][1]
    svc["@id"] = url + "#sluzba"
    svc["name"] = f"Zdeněk Matuška — online marketing {m['mesto']}"
    svc["description"] = m["schema_desc"]
    svc["url"] = url
    svc["areaServed"] = [{"@type": "City", "name": a} for a in m["area"]] + [{"@type": "AdministrativeArea", "name": m["okres"]}]
    bc["itemListElement"][1]["name"] = f"Online marketing {m['mesto']}"
    bc["itemListElement"][1]["item"] = url
    faq = {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in m["faq"]]}
    g["@graph"] = [svc, bc, faq]
    s = s[:ld_m.start(2)] + json.dumps(g, ensure_ascii=False) + s[ld_m.end(2):]
    # --- drobečky, H1, úvod
    s = rep(s, '<span class="c7">Online marketing Hodonín</span>', f'<span class="c7">Online marketing {m["mesto"]}</span>')
    s = rep(s, '<h1 class="c213">Online marketing Hodonín od', f'<h1 class="c213">Online marketing {m["mesto"]} od')
    s = sub1(s, r'(<p class="c133">).*?( <a href="#sluzby")', lambda x: x.group(1) + m["hero"] + x.group(2))
    s = rep(s, 'alt="Zdeněk Matuška, online marketing pro firmy z Hodonína"', f'alt="Zdeněk Matuška, online marketing pro firmy {m.get("z", "z " + m["mesto_gen"])}"')
    # --- reference, služby
    s = sub1(s, r'(<h2 id="reference" class="c215">Reference z online marketingu</h2>\n    <p class="c216">).*?(</p>)', lambda x: x.group(1) + m["ref_p"] + x.group(2))
    s = sub1(s, r'<h2 class="c215">Online marketing pro firmy z Hodonína: co dělám</h2>\n    <p class="c216">.*?</p>',
             f'<h2 class="c215">Online marketing pro firmy {m.get("z", "z " + m["mesto_gen"])}: co dělám</h2>\n    <p class="c216">{m["sluzby_p"]}</p>')
    s = sub1(s, r'(<h3 class="c217">Místní vyhledávání</h3>\n        <p class="c33">).*?(</p>)', lambda x: x.group(1) + m["mistni"] + x.group(2))
    # --- místní sekce
    lok = f'      <h2 class="c223">{m["lokal_h2"]}</h2>\n'
    lok += "".join(f'      <p class="{"c225" if i == len(m["lokal"]) - 1 else "c224"}">{p}</p>\n' for i, p in enumerate(m["lokal"]))
    s = sub1(s, r'(<section class="c221">\n    <div class="c222">\n).*?(    </div>\n  </section>)', lambda x: x.group(1) + lok + x.group(2))
    # --- typy firem
    biz = "".join(f'      <div class="c153">\n        <h3 class="c217">{h}</h3>\n        <p class="c33">{t}</p>\n      </div>\n' for h, t in m["biz"])
    s = sub1(s, r'<h2 class="c215">Jaký marketing se hodí pro firmy na Hodonínsku</h2>\n    <p class="c216">.*?</p>\n    <div class="om-biz">\n.*?\n    </div>\n  </section>',
             f'<h2 class="c215">{m["biz_h2"]}</h2>\n    <p class="c216">{m["biz_p"]}</p>\n    <div class="om-biz">\n{biz}    </div>\n  </section>')
    # --- FAQ
    det = "".join(
        f'\n    <details{" open" if i == 0 else ""} class="c198">\n      <summary class="c199"><h3 class="c200">{q}</h3><span class="om-plus c201">+</span></summary>\n      <p class="c202">{a}</p>\n    </details>\n'
        for i, (q, a) in enumerate(m["faq"]))
    s = sub1(s, r'(<h2 class="c160">Časté dotazy</h2>\n).*?(\n  </section>)', lambda x: x.group(1) + det + x.group(2))
    # --- související
    karty = "".join(f'      <a href="{u}" class="c206">\n        <div class="c94">Služba</div>\n        <div class="c207">{n}</div>\n        <span class="c52">Číst dál →</span>\n      </a>\n' for n, u in m["souvisejici"])
    s = sub1(s, r'(<h2 class="c204">Mohlo by vás zajímat</h2>\n    <div class="c205">\n).*?(    </div>)', lambda x: x.group(1) + karty + x.group(2))
    # --- kontakt, patička
    s = rep(s, '<h2 class="c98">Přijedu za vámi do Hodonína</h2>', f'<h2 class="c98">Přijedu za vámi do {m["mesto_gen"]}</h2>')
    s = rep(s, f'<a href="{W}/tvorba-webovych-stranek-hodonin/" class="c102">Tvorba webů</a>', f'<a href="{W}/{m["tvorba"]}/" class="c102">Tvorba webů</a>')
    # kontrola: Hodonín smí zůstat jen v odkazech patičky a v souvisejících kartách
    main = s[s.index("<main"):s.index('<section class="c70" style="padding-top:0">\n    <h2 class="c204">')]
    zbytky = [l.strip()[:90] for l in main.split("\n") if re.search(m.get("zakazane", r"Hodon|Mutěnic|Baťov"), l)]
    assert not zbytky, zbytky
    out = os.path.join(ROOT, m["slug"], "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(s)
    print("ok", m["slug"])


for m in OM_MESTA:
    build(m)
