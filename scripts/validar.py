"""Comprueba y ordena los datos de la web (docs/datos/*.json).

Uso: python scripts/validar.py
Sale con código 1 si encuentra errores; los avisos no bloquean.
Si todo está bien, reescribe los archivos con un formato estable
(una entrada por línea) para que los cambios se lean bien en git.
"""
import json
import re
import sys
from pathlib import Path

DATOS = Path(__file__).resolve().parent.parent / "docs" / "datos"
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SECCIONES = ["Gobierno de España", "Congreso y Senado", "Comunidades autónomas",
             "Presupuestos", "Lo que no hemos podido comprobar"]
ESTADOS = {"aprobado", "proyecto", "elaboracion", "prorroga", "rechazado", "sincomprobar"}
TERRITORIOS = ["estado", "andalucia", "aragon", "asturias", "baleares", "canarias",
               "cantabria", "castillalamancha", "castillayleon", "cataluna", "valenciana",
               "extremadura", "galicia", "madrid", "murcia", "navarra", "paisvasco", "larioja"]
GRUPOS = {"Instituciones", "Normas", "Dinero público", "Elecciones y gobierno"}
TEMAS = {"vivienda", "trabajo", "impuestos", "pensiones", "salud", "educacion", "cultura", "igualdad",
         "medioambiente", "energia", "transporte", "justicia", "dinero", "instituciones"}
CCAA = set(TERRITORIOS) - {"estado"}

errores, avisos = [], []


def err(m):
    errores.append(m)


def aviso(m):
    avisos.append(m)


def texto(v, donde):
    if not isinstance(v, str) or not v.strip():
        err(f"{donde}: falta el texto")
        return
    if "<" in v or ">" in v:
        err(f"{donde}: no uses < ni > en los textos")


def url_ok(u, donde, vacia=False):
    if vacia and u == "":
        return
    if not isinstance(u, str) or not u.startswith("https://"):
        err(f"{donde}: la url debe empezar por https://")


def cargar(nombre):
    p = DATOS / f"{nombre}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        err(f"{p.name}: no es JSON válido ({e})")
        return None


def validar_barridos(bs):
    vistas = set()
    for i, b in enumerate(bs):
        f = b.get("fecha", "")
        d = f"barridos[{f or i}]"
        if not FECHA.match(f):
            err(f"{d}: fecha con formato AAAA-MM-DD")
        if f in vistas:
            err(f"{d}: fecha repetida")
        vistas.add(f)
        texto(b.get("titular"), f"{d}.titular")
        res = b.get("resumen")
        if not res:
            aviso(f"{d}: falta el resumen «En pocas palabras»")
        else:
            for j, r in enumerate(res):
                texto(r, f"{d}.resumen[{j}]")
        for s in b.get("secciones", []):
            if s.get("t") not in SECCIONES:
                aviso(f"{d}: sección no prevista «{s.get('t')}»")
            for j, it in enumerate(s.get("items", [])):
                w = f"{d}.{s.get('t')}[{j}]"
                texto(it.get("txt"), w + ".txt")
                if "claro" in it:
                    texto(it.get("claro"), w + ".claro")
                else:
                    aviso(f"{w}: falta «Qué significa» (claro)")
                texto(it.get("src"), w + ".src")
                url_ok(it.get("url"), w)
                etiquetas(it, w)
        sem = b.get("semana")
        if sem is not None:
            if not isinstance(sem, dict) or not sem.get("puntos"):
                err(f"{d}.semana: necesita una lista de puntos")
            else:
                for j, pt in enumerate(sem["puntos"]):
                    texto(pt, f"{d}.semana.puntos[{j}]")
                if sem.get("titular") is not None:
                    texto(sem.get("titular"), f"{d}.semana.titular")
                for k in ("desde", "hasta"):
                    if k in sem and not FECHA.match(sem[k]):
                        err(f"{d}.semana.{k}: formato AAAA-MM-DD")
    bs.sort(key=lambda b: b.get("fecha", ""), reverse=True)


def etiquetas(it, w):
    temas = it.get("temas")
    if not temas:
        aviso(f"{w}: sin temas")
    elif not isinstance(temas, list) or any(t not in TEMAS for t in temas):
        err(f"{w}: temas deben ser de {sorted(TEMAS)}")
    cc = it.get("ccaa", [])
    if not isinstance(cc, list) or any(c not in CCAA for c in cc):
        err(f"{w}: ccaa deben ser ids de {sorted(CCAA)}")
    if "tipo" in it and it["tipo"] not in ("oficial", "prensa"):
        err(f"{w}: tipo debe ser oficial o prensa")


def validar_pendientes(ps):
    vistos = set()
    for i, x in enumerate(ps):
        d = f"pendientes[{x.get('id') or i}]"
        if not x.get("id") or x["id"] in vistos:
            err(f"{d}: id vacío o repetido")
        vistos.add(x.get("id"))
        texto(x.get("t"), d + ".t")
        if x.get("tipo") == "proceso":
            pasos = x.get("pasos")
            if not pasos:
                err(f"{d}: un proceso necesita pasos")
            for j, s in enumerate(pasos or []):
                texto(s.get("t"), f"{d}.pasos[{j}].t")
                if "d" in s and not FECHA.match(s["d"]):
                    err(f"{d}.pasos[{j}].d: formato AAAA-MM-DD")
                if "d" not in s and not s.get("aprox"):
                    err(f"{d}.pasos[{j}]: necesita d (fecha) o aprox (texto)")
        else:
            for k in ("desde", "limite", "prevista"):
                if k in x and not FECHA.match(x[k]):
                    err(f"{d}.{k}: formato AAAA-MM-DD")
        if "url" in x:
            url_ok(x["url"], d)
        cc = x.get("ccaa", [])
        if any(c not in CCAA for c in cc):
            err(f"{d}: ccaa no válida")


def validar_congreso(c):
    comp = c.get("composicion")
    if not comp:
        err("congreso: falta composicion")
        return
    total = comp.get("total", 350)
    gs = comp.get("grupos", [])
    ids = [g.get("id") for g in gs]
    if len(ids) != len(set(ids)):
        err("congreso: ids de grupo repetidos")
    if sum(int(g.get("escanos", 0)) for g in gs) != total:
        err(f"congreso: los escaños no suman {total}")
    for g in gs:
        if not re.match(r"^#[0-9a-fA-F]{6}$", g.get("color", "")):
            err(f"congreso[{g.get('id')}]: color #rrggbb")
    for i, v in enumerate(c.get("votaciones", [])):
        d = f"votaciones[{v.get('fecha', i)}]"
        if not FECHA.match(v.get("fecha", "")):
            err(f"{d}: fecha AAAA-MM-DD")
        texto(v.get("t"), d + ".t")
        if v.get("resultado") not in ("aprobado", "rechazado"):
            err(f"{d}: resultado aprobado o rechazado")
        url_ok(v.get("url"), d)
        suma = 0
        for g in v.get("grupos", []):
            for k in ("si", "no", "ab", "nv"):
                if not isinstance(g.get(k, 0), int) or g.get(k, 0) < 0:
                    err(f"{d}.{g.get('g')}.{k}: número entero")
            suma += sum(g.get(k, 0) for k in ("si", "no", "ab", "nv"))
            if g.get("g") not in ids:
                aviso(f"{d}: grupo {g.get('g')} no está en la composición")
        if suma > total:
            err(f"{d}: más votos ({suma}) que escaños ({total})")


def validar_presupuestos(ps):
    ids = [p.get("id") for p in ps]
    if sorted(ids) != sorted(TERRITORIOS):
        err(f"presupuestos: los ids deben ser exactamente {TERRITORIOS}")
    for p in ps:
        d = f"presupuestos[{p.get('id')}]"
        if p.get("estado") not in ESTADOS:
            err(f"{d}: estado no válido")
        texto(p.get("nombre"), d + ".nombre")
        texto(p.get("txt"), d + ".txt")
        url_ok(p.get("url", ""), d, vacia=True)
        if not FECHA.match(p.get("act", "")):
            err(f"{d}: act con formato AAAA-MM-DD")
    orden = {k: i for i, k in enumerate(TERRITORIOS)}
    ps.sort(key=lambda p: orden.get(p.get("id"), 99))


def validar_fechas(fs):
    for i, f in enumerate(fs):
        d = f"fechas[{f.get('d') or i}]"
        if not FECHA.match(f.get("d", "")):
            err(f"{d}: d con formato AAAA-MM-DD")
        if "h" in f and not FECHA.match(f["h"]):
            err(f"{d}: h con formato AAAA-MM-DD")
        texto(f.get("t"), d + ".t")
        texto(f.get("txt"), d + ".txt")
    fs.sort(key=lambda f: f.get("d", ""))


def validar_glosario(gs):
    vistos = set()
    for g in gs:
        d = f"glosario[{g.get('id')}]"
        if not g.get("id") or g["id"] in vistos:
            err(f"{d}: id vacío o repetido")
        vistos.add(g.get("id"))
        texto(g.get("t"), d + ".t")
        texto(g.get("def"), d + ".def")
        if not isinstance(g.get("alias", []), list):
            err(f"{d}: alias debe ser una lista")
        if g.get("g") not in GRUPOS:
            aviso(f"{d}: grupo no previsto «{g.get('g')}»")


def guardar(nombre, datos, por_linea=True):
    p = DATOS / f"{nombre}.json"
    if por_linea:
        cuerpo = ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in datos)
        p.write_text("[\n" + cuerpo + "\n]\n", encoding="utf-8")
    else:
        p.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    datos = {n: cargar(n) for n in ["barridos", "presupuestos", "fechas", "glosario", "pendientes", "congreso"]}
    if not errores:
        validar_barridos(datos["barridos"])
        validar_presupuestos(datos["presupuestos"])
        validar_fechas(datos["fechas"])
        validar_glosario(datos["glosario"])
        validar_pendientes(datos["pendientes"])
        validar_congreso(datos["congreso"])
    for a in avisos:
        print("AVISO:", a)
    for e in errores:
        print("ERROR:", e)
    if errores:
        sys.exit(1)
    guardar("barridos", datos["barridos"], por_linea=False)
    for n in ["presupuestos", "fechas", "glosario", "pendientes"]:
        guardar(n, datos[n])
    guardar("congreso", datos["congreso"], por_linea=False)
    print(f"OK: {len(datos['barridos'])} barridos, {len(datos['glosario'])} términos.")


if __name__ == "__main__":
    main()
