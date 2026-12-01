"""Genera las imágenes y el vídeo de redes de cada docs/redes/<carpeta>/spec.json que aún no los tenga.

Uso: python scripts/redes/render.py [carpeta ...]   (sin argumentos: todas las pendientes)
     python scripts/redes/render.py --validar carpeta   (solo comprueba el spec, sin generar nada)
Crea carrusel-01.png ... y video.mp4 junto a spec.json.
"""
import asyncio, json, pathlib, shutil, sys
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import grafico as GR

RAIZ = AQUI.parent.parent / "docs" / "redes"
IC = json.load(open(AQUI / "iconos.json"))
LIM = {"titular_portada": 80, "titular": 60, "txt": 170, "claro": 130, "lista": 60}


def valida(d, nombre):
    err = []
    for k in ("fecha", "portada", "claves", "cierre", "instagram", "tiktok"):
        if k not in d:
            err.append(f"falta «{k}»")
    if err:
        return err
    if d.get("variante", "claro") not in ("claro", "color", "oscuro"):
        err.append("variante: claro, color u oscuro")
    if len(d["portada"].get("titular", "")) > LIM["titular_portada"]:
        err.append("portada.titular demasiado largo")
    err += GR.valida(d["portada"].get("grafico"))
    if not 3 <= len(d["claves"]) <= 6:
        err.append("entre 3 y 6 claves")
    for i, c in enumerate(d["claves"], 1):
        if c.get("icono") not in IC:
            err.append(f"clave {i}: icono no existe ({c.get('icono')})")
        for k in ("etq", "titular"):
            if not c.get(k):
                err.append(f"clave {i}: falta «{k}»")
        if not (c.get("txt") or c.get("lista")):
            err.append(f"clave {i}: falta txt o lista")
        for k in ("titular", "txt", "claro"):
            if len(c.get(k, "")) > LIM[k]:
                err.append(f"clave {i}: «{k}» demasiado largo ({len(c[k])} > {LIM[k]})")
        for x in c.get("lista", []):
            if len(x) > LIM["lista"]:
                err.append(f"clave {i}: elemento de lista demasiado largo")
    n = len(d["claves"]) + 2
    alt = d["instagram"].get("alt", [])
    if len(alt) != n:
        err.append(f"instagram.alt debe tener {n} textos, uno por imagen")
    if not d["instagram"].get("texto") or len(d["instagram"]["texto"]) > 2200:
        err.append("instagram.texto vacío o de más de 2.200 caracteres")
    if not d["tiktok"].get("titulo") or not d["tiktok"].get("texto"):
        err.append("tiktok: falta titulo o texto")
    return [f"{nombre}: {e}" for e in err]


def pendientes(args):
    carpetas = [RAIZ / a for a in args] if args else sorted(p.parent for p in RAIZ.glob("*/spec.json"))
    return [c for c in carpetas if (c / "spec.json").exists() and (args or not (c / "video.mp4").exists())]


def main(args):
    if args and args[0] == "--validar":
        errores = []
        for a in args[1:]:
            errores += valida(json.load(open(RAIZ / a / "spec.json")), a)
        print("\n".join(errores) if errores else "OK")
        sys.exit(1 if errores else 0)
    import carrusel, video
    errores = []
    for c in pendientes(args):
        d = json.load(open(c / "spec.json"))
        e = valida(d, c.name)
        if e:
            errores += e
            continue
        try:
            asyncio.run(carrusel.render(str(c / "spec.json"), str(c), prefijo="carrusel"))
            (c / "carrusel.html").unlink(missing_ok=True)
            asyncio.run(video.render(str(c / "spec.json"), str(c / "video.mp4")))
            shutil.rmtree(c / "video", ignore_errors=True)
        except SystemExit as x:
            errores.append(f"{c.name}: {x}")
        print("listo:", c.name, flush=True)
    if errores:
        (RAIZ / "errores.txt").write_text("\n".join(errores) + "\n")
        print("ERRORES:\n" + "\n".join(errores))
        sys.exit(1)
    (RAIZ / "errores.txt").unlink(missing_ok=True)


if __name__ == "__main__":
    main(sys.argv[1:])
