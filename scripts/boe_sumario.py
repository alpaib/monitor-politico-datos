"""Descarga el sumario del BOE de un día desde la API de datos abiertos y guarda
una versión completa y otra resumida (solo sección I, disposiciones generales).

Uso: python scripts/boe_sumario.py [AAAA-MM-DD]   (por defecto, hoy en Madrid)
"""
import json
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

API = "https://www.boe.es/datosabiertos/api/boe/sumario/{}"
OUT = Path(__file__).resolve().parent.parent / "data" / "boe"


def fetch(fecha_compacta, accept):
    req = urllib.request.Request(
        API.format(fecha_compacta),
        headers={"Accept": accept, "User-Agent": "monitor-politico/1.0 (GitHub Actions)"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]


def text(v):
    if isinstance(v, dict):
        return v.get("texto") or v.get("#text") or v.get("content") or ""
    return v or ""


def items_from_json(doc):
    """Recorre el JSON sin depender de su forma exacta: cualquier objeto con
    'identificador' y 'titulo' es una disposición; arrastra sección,
    departamento y epígrafe de sus antepasados."""
    found = []

    def walk(node, ctx, via=""):
        if isinstance(node, list):
            for n in node:
                walk(n, ctx, via)
            return
        if not isinstance(node, dict):
            return
        ctx = dict(ctx)
        if via in ("seccion", "departamento", "epigrafe") and "nombre" in node:
            ctx[via] = node["nombre"]
            if via == "seccion":
                ctx.pop("departamento", None)
                ctx.pop("epigrafe", None)
            elif via == "departamento":
                ctx.pop("epigrafe", None)
        if "identificador" in node and "titulo" in node:
            found.append({
                "id": node.get("identificador"),
                "titulo": node.get("titulo"),
                "seccion": ctx.get("seccion", ""),
                "departamento": ctx.get("departamento", ""),
                "epigrafe": ctx.get("epigrafe", ""),
                "url_pdf": text(node.get("url_pdf")),
                "url_html": text(node.get("url_html")),
            })
            return
        for k, v in node.items():
            walk(v, ctx, k)

    walk(doc, {})
    return found


def items_from_xml(raw):
    root = ET.fromstring(raw)
    found = []
    for sec in root.iter("seccion"):
        for dep in sec.iter("departamento"):
            for item in dep.iter("item"):
                epi = ""
                for e in dep.iter("epigrafe"):
                    if item in list(e):
                        epi = e.get("nombre", "")
                found.append({
                    "id": item.findtext("identificador", ""),
                    "titulo": item.findtext("titulo", ""),
                    "seccion": sec.get("nombre", ""),
                    "departamento": dep.get("nombre", ""),
                    "epigrafe": epi,
                    "url_pdf": item.findtext("url_pdf", ""),
                    "url_html": item.findtext("url_html", ""),
                })
    return found


def main():
    if len(sys.argv) > 1:
        dia = datetime.strptime(sys.argv[1], "%Y-%m-%d").date()
    else:
        dia = datetime.now(ZoneInfo("Europe/Madrid")).date()
    compacta = dia.strftime("%Y%m%d")
    OUT.mkdir(parents=True, exist_ok=True)

    items, fuente = None, ""
    try:
        raw = fetch(compacta, "application/json")
        doc = json.loads(raw)
        (OUT / f"{dia}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        items, fuente = items_from_json(doc), "json"
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print(f"Sin BOE el {dia} (404).")
            return
        print(f"JSON falló ({e}); pruebo XML.")
    except Exception as e:  # noqa: BLE001
        print(f"JSON falló ({e}); pruebo XML.")

    if items is None:
        raw = fetch(compacta, "application/xml")
        (OUT / f"{dia}.xml").write_bytes(raw)
        items, fuente = items_from_xml(raw), "xml"

    sec1 = [i for i in items if i["seccion"].strip().upper().startswith("I.") or i["seccion"].strip() in ("1", "I")]
    resumen = {
        "fecha": str(dia),
        "fuente": API.format(compacta),
        "formato": fuente,
        "total_items": len(items),
        "seccion_I": sec1,
        "secciones": sorted({i["seccion"] for i in items}),
        "generado": datetime.now(ZoneInfo("Europe/Madrid")).isoformat(timespec="minutes"),
    }
    (OUT / f"{dia}-resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "ultimo-resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{dia}: {len(items)} disposiciones, {len(sec1)} en la sección I ({fuente}).")


if __name__ == "__main__":
    main()
