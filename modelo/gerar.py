"""Gera as prévias a partir de negocios.json + templates por segmento.

Uso: python3 gerar.py [saida] [slug ...]
  saida: pasta do site (padrão ../site-v2). Fontes vão para <saida>/fonts, fotos de img/ são copiadas.
"""
import json, os, re, sys, shutil, hashlib, html, urllib.request, urllib.parse
from jinja2 import Environment, FileSystemLoader, select_autoescape

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(AQUI, "..", "site-v2")
SO = set(sys.argv[2:])
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"

G = "https://fonts.googleapis.com/css2?"
FONTES = {
    # um par tipográfico diferente por estilo (ver MATRIZ.md)
    "barbearia": G + "family=Archivo:wdth,wght@62..125,100..900&family=IBM+Plex+Mono:wght@400;500&display=swap",
    "salao": G + "family=Instrument+Serif:ital@0;1&family=Hanken+Grotesk:wght@300..700&display=swap",
    "clube": G + "family=Bodoni+Moda:ital,opsz,wght@0,6..96,400..900;1,6..96,400..900&family=Karla:wght@300..700&display=swap",
    "cartaz": G + "family=Zilla+Slab:ital,wght@0,400;0,600;0,700;1,500&family=Work+Sans:wght@400..700&display=swap",
    "urbano": G + "family=Unbounded:wght@300..800&family=Manrope:wght@400..700&display=swap",
    "geometria": G + "family=Schibsted+Grotesk:ital,wght@0,400..900;1,400..900&display=swap",
    "noturno": G + "family=Marcellus&family=Jost:wght@300..600&display=swap",
    "bairro": G + "family=Big+Shoulders+Display:wght@500..900&family=Barlow:wght@400;500;600;700&display=swap",
    "organico": G + "family=Young+Serif&family=Outfit:wght@300..700&display=swap",
    "revista": G + "family=Libre+Caslon+Display&family=Albert+Sans:ital,wght@0,300..700;1,300..700&display=swap",
    "spa": G + "family=Newsreader:ital,opsz,wght@0,6..72,300..700;1,6..72,300..700&family=Figtree:wght@400..700&display=swap",
}

PALETAS = {
    # barbearia: fundo escuro, um acento só. Todos os acentos passam 4.5:1 sobre o fundo.
    "bronze": dict(bg="#0f0f0e", bg2="#171716", bg3="#201f1d", fg="#ece8e1", muted="#a29d94", acc="#c8955f", on_acc="#140f0a"),
    "oliva": dict(bg="#0e100d", bg2="#161914", bg3="#1f231c", fg="#e9eadf", muted="#a0a394", acc="#b3bd85", on_acc="#12140c"),
    "bordo": dict(bg="#110e0e", bg2="#1a1515", bg3="#241d1d", fg="#efe7e4", muted="#a89c98", acc="#d08a80", on_acc="#1a0d0b"),
    "areia": dict(bg="#121211", bg2="#1a1a18", bg3="#242321", fg="#f1ede4", muted="#a6a196", acc="#d9c7a3", on_acc="#16130c"),
    # salão: fundo claro, tinta escura, acento para detalhes e botões.
    "terracota": dict(bg="#f6f0e7", bg2="#ede4d7", bg3="#e3d6c5", fg="#2a201b", muted="#66584e", acc="#9c4f32", on_acc="#fff8f2", soft="#e8d3c3"),
    "salvia": dict(bg="#f3f1ea", bg2="#e7e6dc", bg3="#d9dacb", fg="#1f241e", muted="#5b6157", acc="#4f6249", on_acc="#f7f8f2", soft="#d4dcc9"),
    "vinho": dict(bg="#f7f1ec", bg2="#eee3dc", bg3="#e2d2c8", fg="#2a1d1f", muted="#68575a", acc="#7a2d3b", on_acc="#fff5f6", soft="#ead2d3"),
    "rosa": dict(bg="#f8f1ee", bg2="#f0e4df", bg3="#e6d3cc", fg="#2b1f1f", muted="#6a5755", acc="#9a4b55", on_acc="#fff6f6", soft="#efd5d3"),
}


def baixar(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA})).read()


_css = {}
def fontes_locais(url):
    """Baixa o CSS do Google Fonts e as fontes (latin/latin-ext) para <OUT>/fonts. Retorna o nome do CSS."""
    if url in _css:
        return _css[url]
    os.makedirs(f"{OUT}/fonts", exist_ok=True)
    nome_css = "fonts-" + hashlib.md5(url.encode()).hexdigest()[:8] + ".css"
    if not os.path.exists(f"{OUT}/fonts/{nome_css}"):
        css = baixar(url).decode()
        keep = []
        for sub, b in re.findall(r"/\* ([\w-]+) \*/\s*(@font-face\s*{[^}]*})", css):
            if sub not in ("latin", "latin-ext"):
                continue
            fu = re.search(r"url\((https://[^)]+\.woff2)\)", b).group(1)
            fam = re.search(r"font-family: '([^']+)'", b).group(1).lower().replace(" ", "-")
            n = f"{fam}-{hashlib.md5(fu.encode()).hexdigest()[:8]}.woff2"
            if not os.path.exists(f"{OUT}/fonts/{n}"):
                open(f"{OUT}/fonts/{n}", "wb").write(baixar(fu))
            keep.append(b.replace(fu, n))
        open(f"{OUT}/fonts/{nome_css}", "w").write("\n".join(keep) + "\n")
    _css[url] = nome_css
    return nome_css


def q(s):
    return urllib.parse.quote_plus(s)


def preparar(n, comum):
    n = {**comum, **n}
    num = re.sub(r"\D", "", n["whatsapp"])
    n["wa_num"] = "55" + num
    n["tel"] = "+55" + num
    n["whatsapp_fmt"] = f"({num[:2]}) {num[2:7]}-{num[7:]}"
    def wa(msg=None):
        return f"https://wa.me/{n['wa_num']}?text=" + urllib.parse.quote(msg or n["mensagem_padrao"], safe="")
    n["wa"] = wa
    linha = f"{n['endereco']} · {n['bairro']}, {n['cidade']}, {n['uf']}"
    n["endereco_linha"] = linha
    linha_q = linha.replace(" · ", ", ")
    alvo = f"{n['nome']}, {linha_q}"
    n["maps_busca"] = "https://www.google.com/maps/search/?api=1&query=" + q(alvo)
    n["maps_rota"] = "https://www.google.com/maps/dir/?api=1&destination=" + q(alvo)
    n["maps_embed"] = "https://www.google.com/maps?q=" + q(alvo) + "&output=embed"
    n["pal"] = PALETAS.get(n.get("paleta"), {})
    # fotos: usa só as que existem em img/
    fotos = []
    for f in n.get("fotos", []):
        if os.path.exists(os.path.join(AQUI, "img", f["arquivo"])):
            fotos.append(f)
    n["fotos_ok"] = fotos
    # Schema.org
    ld = {
        "@context": "https://schema.org",
        "@type": "BarberShop" if n["segmento"] == "barbearia" else n.get("schema_tipo", "HairSalon"),
        "name": n["nome"],
        "telephone": n["tel"],
        "address": {"@type": "PostalAddress", "streetAddress": n["endereco"], "addressLocality": n["cidade"],
                    "addressRegion": n["uf"], "addressCountry": "BR"},
        "areaServed": n["cidade"],
        "hasMap": n["maps_busca"],
    }
    if n.get("cep"): ld["address"]["postalCode"] = n["cep"]
    if n.get("instagram"): ld["sameAs"] = [n["instagram"]]
    if n.get("horarios"):
        ld["openingHoursSpecification"] = [h["schema"] for h in n["horarios"] if h.get("schema")]
    n["jsonld"] = json.dumps(ld, ensure_ascii=False)
    return n


def main():
    dados = json.load(open(os.path.join(AQUI, "negocios.json"), encoding="utf-8"))
    env = Environment(loader=FileSystemLoader(os.path.join(AQUI, "templates")),
                      autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    os.makedirs(OUT, exist_ok=True)
    # fotos
    if os.path.isdir(os.path.join(AQUI, "img")):
        shutil.copytree(os.path.join(AQUI, "img"), os.path.join(OUT, "img"), dirs_exist_ok=True)
    for n in dados["negocios"]:
        if SO and n["slug"] not in SO:
            continue
        n = preparar(n, dados["comum"])
        estilo = n.get("estilo", n["segmento"])
        n["fontes_css"] = fontes_locais(FONTES[estilo])
        h = env.get_template(f"{estilo}.html").render(n=n)
        # regras das prévias
        assert '<meta name="robots" content="noindex, nofollow">' in h
        assert "fonts.googleapis" not in h and "fonts.gstatic" not in h
        assert "<iframe" not in h, "mapa só pode carregar ao clicar"
        assert "../privacidade/" in h
        os.makedirs(f"{OUT}/{n['slug']}", exist_ok=True)
        open(f"{OUT}/{n['slug']}/index.html", "w", encoding="utf-8").write(h)
        print(n["slug"], len(h) // 1024, "KB")


if __name__ == "__main__":
    main()
