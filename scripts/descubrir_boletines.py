"""Busca las fuentes RSS/Atom de los boletines oficiales autonómicos.

Herramienta de mantenimiento: visita la portada de cada boletín, recoge los
enlaces que parecen fuentes (rss, atom, xml, feed), los descarga y anota cuáles
se pueden leer y qué contienen. El informe se guarda en
data/ccaa/descubrimiento.json para elegir las fuentes de scripts/boletines.json.
"""
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

RAIZ = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36 monitor-politico"

PORTADAS = {
    "andalucia": ["https://www.juntadeandalucia.es/informacion/fuentesweb.html", "https://www.juntadeandalucia.es/eboja.html"],
    "aragon": ["https://www.boa.aragon.es/"],
    "asturias": ["https://sede.asturias.es/bopa", "https://miprincipado.asturias.es/bopa"],
    "baleares": ["https://www.caib.es/eboibfront/es", "https://www.caib.es/eboibfront/"],
    "canarias": ["https://www.gobiernodecanarias.org/boc/", "https://sede.gobiernodecanarias.org/boc/"],
    "cantabria": ["https://boc.cantabria.es/boces/"],
    "castillalamancha": ["https://docm.jccm.es/docm/"],
    "castillayleon": ["https://bocyl.jcyl.es/"],
    "cataluna": ["https://dogc.gencat.cat/es/", "https://portaldogc.gencat.cat/"],
    "valenciana": ["https://dogv.gva.es/es/", "https://dogv.gva.es/es/inicio"],
    "extremadura": ["https://doe.juntaex.es/"],
    "galicia": ["https://www.xunta.gal/diario-oficial-galicia", "https://www.xunta.gal/dog/"],
    "madrid": ["https://www.bocm.es/"],
    "murcia": ["https://www.borm.es/"],
    "navarra": ["https://bon.navarra.es/es/"],
    "paisvasco": ["https://www.euskadi.eus/web01-bopv/es/bopv2/datos/Ultimo.shtml", "https://www.euskadi.eus/bopv/"],
    "larioja": ["https://web.larioja.org/bor-portada", "https://ias1.larioja.org/boletin/Bor_Boletin_visor_Servlet"],
}
PISTA = re.compile(r"rss|atom|feed|\.xml|sindica|syndic", re.I)


class Enlaces(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("a", "link") and a.get("href"):
            texto = " ".join(str(v) for v in a.values() if v)
            if PISTA.search(texto):
                self.hrefs.append(a["href"])


def bajar(url, limite=3_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read(limite)


def leer_fuente(datos):
    """Devuelve (tipo, titulo, n_items, primeros titulos) o None si no es RSS/Atom."""
    try:
        raiz = ET.fromstring(datos)
    except ET.ParseError:
        return None
    tag = raiz.tag.lower()
    items = [e for e in raiz.iter() if e.tag.split("}")[-1] in ("item", "entry")]
    if "rss" not in tag and "feed" not in tag and "rdf" not in tag and not items:
        return None

    def t(e):
        for c in e:
            if c.tag.split("}")[-1] == "title":
                return (c.text or "").strip()
        return ""

    titulo = ""
    for e in raiz.iter():
        if e.tag.split("}")[-1] == "title":
            titulo = (e.text or "").strip()
            break
    return tag.split("}")[-1], titulo, len(items), [t(i)[:140] for i in items[:4]]


def main():
    informe = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ccaa": {}}
    solo = set(sys.argv[1:])
    for ccaa, portadas in PORTADAS.items():
        if solo and ccaa not in solo:
            continue
        res = {"portadas": [], "candidatas": []}
        vistos = set()
        for p in portadas:
            try:
                st, ct, datos = bajar(p)
                res["portadas"].append({"url": p, "estado": st})
                parser = Enlaces()
                parser.feed(datos.decode("utf-8", "replace"))
                for h in parser.hrefs:
                    u = urljoin(p, h.strip())
                    if u.startswith("http") and u not in vistos:
                        vistos.add(u)
            except Exception as e:  # noqa: BLE001
                res["portadas"].append({"url": p, "error": str(e)[:200]})
        for u in list(vistos)[:40]:
            c = {"url": u}
            try:
                st, ct, datos = bajar(u, 1_500_000)
                c["estado"], c["tipo_contenido"] = st, ct[:60]
                f = leer_fuente(datos)
                if f:
                    c["fuente"] = {"formato": f[0], "titulo": f[1][:140], "items": f[2], "muestra": f[3]}
            except Exception as e:  # noqa: BLE001
                c["error"] = str(e)[:200]
            res["candidatas"].append(c)
        res["candidatas"].sort(key=lambda c: -(c.get("fuente", {}).get("items", -1)))
        informe["ccaa"][ccaa] = res
        print(ccaa, sum(1 for c in res["candidatas"] if "fuente" in c), "fuentes legibles", file=sys.stderr)
    out = RAIZ / "data" / "ccaa"
    out.mkdir(parents=True, exist_ok=True)
    (out / "descubrimiento.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
