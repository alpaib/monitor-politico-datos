"""Gráficos de portada para redes: hemiciclo de una votación, mapa de una comunidad o una cifra grande.

grafico(g, variante) devuelve el HTML del gráfico. g es portada.grafico del spec:
  {"tipo": "hemiciclo", "si": 179, "no": 171, "abst": 0, "novota": 0, "mayoria": 176}
  {"tipo": "mapa", "ccaa": "galicia"}
  {"tipo": "cifra", "valor": "20", "unidad": "céntimos por litro", "texto": "Rebaja hasta el 31 de diciembre"}
  {"tipo": "retrato", "id": "abascal"}   (ilustración hecha con IA de scripts/redes/retratos.json, ampliada como fondo)
"""
import html, json, math, pathlib, re

AQUI = pathlib.Path(__file__).resolve().parent
MAPA = json.load(open(AQUI.parent.parent / "docs" / "mapa-ccaa.json"))
CCAA = set(MAPA["regiones"])
RETRATOS = json.load(open(AQUI / "retratos.json")) if (AQUI / "retratos.json").exists() else {}
e = html.escape

PALETA = {
    "claro": {"base": "#e6e8ee", "borde": "#ffffff", "hi": "#13a89e", "si": "#13a89e", "no": "#17191f", "abst": "#a9a8ff", "nv": "#a3a9b6", "txt": "#5a5f6b", "num": "#0a6f69"},
    "color": {"base": "#ffffff", "borde": "#e0f4f1", "hi": "#0a6f69", "si": "#0a6f69", "no": "#17191f", "abst": "#7f7ef5", "nv": "#5a5f6b", "txt": "#2b2f3a", "num": "#0a6f69"},
    "oscuro": {"base": "#2b2f3a", "borde": "#17191f", "hi": "#4fd6cb", "si": "#4fd6cb", "no": "#dfe1e7", "abst": "#a9a8ff", "nv": "#5a5f6b", "txt": "#a3a9b6", "num": "#4fd6cb"},
}

CSS = """
.graf{flex:1;min-height:300px;position:relative;margin-top:28px}
.graf svg{position:absolute;inset:0;width:100%;height:100%}
.graf .ley{position:absolute;left:0;bottom:0;display:flex;gap:28px;font-size:30px;font-weight:600}
.graf .ley i{display:inline-block;width:22px;height:22px;border-radius:50%;margin-right:10px;vertical-align:-2px}
.graf.cifra{display:flex;flex-direction:column;justify-content:flex-end}
.graf .valor{font-size:250px;line-height:.9;font-weight:800;letter-spacing:-.04em}
.graf .unidad{font-size:46px;font-weight:700;margin-top:14px}
.graf .ctexto{font-size:34px;margin-top:12px}
.fondo{position:absolute;left:0;top:0;width:100%;aspect-ratio:1;overflow:hidden}
.fondo img{display:block;width:100%;height:100%;object-fit:cover}
.fondo::after{content:"";position:absolute;inset:0;background:linear-gradient(to bottom,var(--bg,#fff) 0%,transparent 19%,transparent 48%,var(--bg,#fff) 86%)}
"""


def asientos(total):
    filas = 12 if total > 300 else 9 if total > 150 else 6
    r0 = .36
    radii = [r0 + (1 - r0) * i / (filas - 1) for i in range(filas)]
    s = sum(radii)
    cnt = [round(total * r / s) for r in radii]
    dif = total - sum(cnt)
    i = filas - 1
    while dif:
        cnt[i] += 1 if dif > 0 else -1
        dif -= 1 if dif > 0 else -1
        i = (i - 1) % filas
    pts = []
    for r, k in zip(radii, cnt):
        for j in range(k):
            a = math.pi / 2 if k == 1 else math.pi * (1 - j / (k - 1))
            pts.append((a, r, math.cos(a) * r * 200, -math.sin(a) * r * 200))
    pts.sort(key=lambda p: (-p[0], p[1]))
    return pts


def hemiciclo(g, p):
    si, no, ab, nv = int(g.get("si", 0)), int(g.get("no", 0)), int(g.get("abst", 0)), int(g.get("novota", 0))
    total = int(g.get("total", 350))
    mayoria = int(g.get("mayoria", total // 2 + 1))
    pts = asientos(total)
    orden = [("si", si), ("abst", ab), ("no", no), ("nv", total - si - ab - no if nv == 0 else nv)]
    out, k = [], 0
    for clave, n in orden:
        for _ in range(max(0, n)):
            if k >= len(pts):
                break
            x, y = pts[k][2], pts[k][3]
            if clave == "nv":
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="{p["nv"]}" stroke-width="1.4"/>')
            else:
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.6" fill="{p[clave]}"/>')
            k += 1
    svg = (f'<svg viewBox="-212 -240 424 244" preserveAspectRatio="xMinYMax meet" role="img" aria-label="Votación: {si} sí, {no} no, {ab} abstenciones">'
           f'{"".join(out)}<line x1="0" y1="-214" x2="0" y2="-74" stroke="{p["txt"]}" stroke-width="1.2" stroke-dasharray="3 3"/>'
           f'<text x="0" y="-218" text-anchor="middle" font-size="17" font-weight="700" fill="{p["txt"]}">Mayoría: {mayoria}</text></svg>')
    ley = (f'<div class="ley" style="color:{p["txt"]}"><span><i style="background:{p["si"]}"></i>Sí {si}</span>'
           f'<span><i style="background:{p["no"]}"></i>No {no}</span>'
           + (f'<span><i style="background:{p["abst"]}"></i>Abst. {ab}</span>' if ab else "") + "</div>")
    return f'<div class="graf hemi" style="padding-bottom:56px"><div style="position:absolute;inset:0 0 56px 0">{svg}</div>{ley}</div>'


def mapa(g, p):
    vx, vy, vw, vh = MAPA["vista"]
    rx, ry, rw, rh = MAPA["recuadro"]
    paths = []
    for k, d in MAPA["regiones"].items():
        fill = p["hi"] if k == g["ccaa"] else p["base"]
        paths.append(f'<path d="{d}" fill="{fill}" stroke="{p["borde"]}" stroke-width="2.5" stroke-linejoin="round"/>')
    caja = f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="none" stroke="{p["txt"]}" stroke-width="2" stroke-dasharray="6 6" opacity=".5"/>'
    if g["ccaa"] in ("ceuta", "melilla"):
        # son demasiado pequeñas para verse: se marcan con un punto grande
        n = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", MAPA["regiones"][g["ccaa"]])]
        cx = (min(n[0::2]) + max(n[0::2])) / 2
        cy = (min(n[1::2]) + max(n[1::2])) / 2
        paths.append(f'<circle cx="{cx}" cy="{cy}" r="26" fill="{p["hi"]}" stroke="{p["txt"]}" stroke-width="4"/>')
    return (f'<div class="graf mapa"><svg viewBox="{vx} {vy} {vw} {vh}" preserveAspectRatio="xMinYMax meet" role="img" '
            f'aria-label="Mapa de España con {e(g["ccaa"])} destacada">{"".join(paths)}{caja}</svg></div>')


def cifra(g, p):
    texto = f'<p class="ctexto" style="color:{p["txt"]}">{e(g["texto"])}</p>' if g.get("texto") else ""
    return (f'<div class="graf cifra"><p class="valor" style="color:{p["num"]}">{e(g["valor"])}</p>'
            f'<p class="unidad">{e(g["unidad"])}</p>{texto}</div>')


def fondo(g):
    """Retrato ampliado como fondo de la portada (lo usan carrusel.py y video.py)."""
    r = RETRATOS[g["id"]]
    src = (AQUI / "retratos" / r["archivo"]).resolve().as_uri()
    return f'<div class="fondo" aria-hidden="true"><img src="{src}" alt=""></div>'


def es_fondo(g):
    return bool(g) and g.get("tipo") == "retrato"


def grafico(g, variante="claro"):
    if not g:
        return ""
    p = PALETA.get(variante, PALETA["claro"])
    if es_fondo(g):
        return fondo(g)
    return {"hemiciclo": hemiciclo, "mapa": mapa, "cifra": cifra}[g["tipo"]](g, p)


def valida(g):
    if not g:
        return []
    t = g.get("tipo")
    if t == "hemiciclo":
        try:
            n = sum(int(g.get(k, 0)) for k in ("si", "no", "abst", "novota"))
        except ValueError:
            return ["grafico: sí, no, abst y novota deben ser números"]
        return [] if 0 < n <= int(g.get("total", 350)) else ["grafico: los votos no cuadran con el total de escaños"]
    if t == "mapa":
        return [] if g.get("ccaa") in CCAA else [f"grafico: ccaa debe ser una de {sorted(CCAA)}"]
    if t == "cifra":
        err = []
        if not g.get("valor") or len(g["valor"]) > 6:
            err.append("grafico: valor obligatorio y de 6 caracteres como mucho")
        if not g.get("unidad") or len(g["unidad"]) > 30:
            err.append("grafico: unidad obligatoria y de 30 caracteres como mucho")
        if len(g.get("texto", "")) > 70:
            err.append("grafico: texto de 70 caracteres como mucho")
        return err
    if t == "retrato":
        r = RETRATOS.get(g.get("id"))
        if not r:
            return [f"grafico: id de retrato debe ser uno de {sorted(RETRATOS)}"]
        return [] if (AQUI / "retratos" / r["archivo"]).exists() else [f"grafico: falta el archivo {r['archivo']}"]
    return ["grafico: tipo debe ser hemiciclo, mapa, cifra o retrato"]
