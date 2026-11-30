"""Busca las fuentes RSS/Atom de los boletines oficiales autonómicos.

Herramienta de mantenimiento: visita la portada de cada boletín, recoge los
enlaces que parecen fuentes (rss, atom, xml, feed), los descarga y anota cuáles
se pueden leer y qué contienen. El informe se guarda en
data/ccaa/descubrimiento.json para elegir las fuentes de scripts/boletines.json.
"""
import json
import re
import ssl
import sys
import urllib.error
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
# páginas intermedias que suelen listar las fuentes
PUENTE = re.compile(r"rss|feed|sindica|suscri|subscri|datos.?abiertos|dades.?obertes|open.?data|ultimo|último|sumario|sumari", re.I)
URL_EN_TEXTO = re.compile(r"""(https?://[^"'\s<>]+?(?:\.rss|\.xml|/rss[^"'\s<>]*|rss\.do[^"'\s<>]*|feed[^"'\s<>]*))["'\s<]""", re.I)
HOY = datetime.now(timezone.utc).strftime("%Y%m%d")
CONJETURAS = {
    "aragon": [f"https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VERLST&BASE=BOLE&DOCS=1-100&SEC=OPENDATABOAXML&OUTPUTMODE=XML&SEPARADOR=&PUBL-C={HOY}",
               f"https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VERLST&BASE=BOLE&DOCS=1-100&SEC=OPENDATABOAJSON&OUTPUTMODE=JSON&SEPARADOR=&PUBL-C={HOY}"],
    "valenciana": ["https://dogv.gva.es/es/rss", "https://dogv.gva.es/rss", "https://dogv.gva.es/es/web/dogv/rss"],
    "cataluna": ["https://dogc.gencat.cat/ca/rss/", "https://dogc.gencat.cat/es/rss/", "https://portaldogc.gencat.cat/utilsEADOP/PDF/rss.xml"],
    "galicia": ["https://www.xunta.gal/diario-oficial-galicia/rss/Sumario_es.rss", "https://www.xunta.gal/diario-oficial-galicia/rss/Sumario_gl.rss"],
    "navarra": ["https://bon.navarra.es/es/rss", "https://bon.navarra.es/rss"],
    "castillalamancha": ["https://docm.jccm.es/docm/rss.do", "https://docm.jccm.es/docm/rss"],
    "larioja": ["https://web.larioja.org/bor-rss", "https://web.larioja.org/rss/bor"],
    "murcia": ["https://www.borm.es/rss", "https://www.borm.es/services/rss"],
}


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


CTX_VIEJO = ssl.create_default_context()
CTX_VIEJO.set_ciphers("DEFAULT@SECLEVEL=1")


def bajar(url, limite=3_000_000, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Language": "es-ES,es;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(limite)
    except urllib.error.URLError as e:
        if "SSL" not in str(e):
            raise
        with urllib.request.urlopen(req, timeout=timeout, context=CTX_VIEJO) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(limite)


def enlaces_de(url, datos):
    html = datos.decode("utf-8", "replace")
    parser = Enlaces()
    parser.feed(html)
    out = {urljoin(url, h.strip()) for h in parser.hrefs}
    out |= {m.group(1) for m in URL_EN_TEXTO.finditer(html)}
    puentes = set()
    for m in re.finditer(r"""<a\b[^>]*href=["']([^"']+)["'][^>]*>(.*?)</a>""", html, re.I | re.S):
        if PUENTE.search(m.group(1) + " " + re.sub("<[^>]+>", " ", m.group(2))):
            puentes.add(urljoin(url, m.group(1).strip()))
    return {u for u in out if u.startswith("http")}, {u for u in puentes if u.startswith("http")}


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
        puentes = set()
        for p in portadas:
            try:
                st, ct, datos = bajar(p)
                res["portadas"].append({"url": p, "estado": st})
                fe, pu = enlaces_de(p, datos)
                vistos |= fe
                puentes |= pu
            except Exception as e:  # noqa: BLE001
                res["portadas"].append({"url": p, "error": str(e)[:200]})
        res["puentes"] = []
        for p in sorted(puentes - set(portadas))[:12]:
            try:
                st, ct, datos = bajar(p)
                fe, _ = enlaces_de(p, datos)
                res["puentes"].append({"url": p, "estado": st, "enlaces": len(fe)})
                vistos |= fe
            except Exception as e:  # noqa: BLE001
                res["puentes"].append({"url": p, "error": str(e)[:120]})
        vistos |= set(CONJETURAS.get(ccaa, []))
        for u in sorted(vistos)[:60]:
            c = {"url": u}
            try:
                st, ct, datos = bajar(u, 1_500_000)
                c["estado"], c["tipo_contenido"] = st, ct[:60]
                f = leer_fuente(datos)
                if f:
                    c["fuente"] = {"formato": f[0], "titulo": f[1][:140], "items": f[2], "muestra": f[3]}
                elif datos.lstrip()[:1] in (b"<", b"{", b"["):
                    c["inicio"] = datos[:300].decode("utf-8", "replace")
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
