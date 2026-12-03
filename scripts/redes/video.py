"""Vídeo vertical (1080x1920, 30 fps) para TikTok / Reels con la estética del Monitor político.

Uso: python video.py entrada.json salida.mp4 [--muestras]
Usa el mismo JSON que el carrusel.
"""
import asyncio, html, json, os, pathlib, subprocess, sys
from playwright.async_api import async_playwright

AQUI = pathlib.Path(__file__).resolve().parent
FUENTE = (AQUI / "fuentes" / "AtkinsonHyperlegibleNext.ttf").as_uri()
CHROME = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None

IC = json.load(open(AQUI / "iconos.json"))
sys.path.insert(0, str(AQUI))
import grafico as GR
LOGO = ('<svg viewBox="0 0 34 22"><path d="M3 20a14 14 0 0 1 28 0" fill="none" stroke="#13a89e" stroke-width="4" '
        'stroke-linecap="round"/><path d="M9 20a8 8 0 0 1 16 0" fill="none" stroke="#4c4acf" stroke-width="4" '
        'stroke-linecap="round"/><circle cx="17" cy="19" r="2.6" fill="{c}"/></svg>')
e = html.escape
FPS = 30
W, H = 1080, 1920

CSS = """
@font-face{font-family:'Atkinson Hyperlegible Next';src:url('FUENTE') format('truetype');font-weight:200 800}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden}
body{font-family:'Atkinson Hyperlegible Next',sans-serif;color:#17191f;background:#fff}
.s{position:absolute;inset:0;padding:150px 90px 0 90px;display:flex;flex-direction:column}
.barras{display:flex;gap:10px;margin-bottom:44px}
.barras i{flex:1;height:8px;border-radius:4px;background:#e6e8ee;overflow:hidden;position:relative}
.barras i.hecha{background:#13a89e}
.barras i.ahora::after{content:"";position:absolute;inset:0;background:#13a89e;transform-origin:left;animation:llena var(--dur) linear both}
@keyframes llena{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.marca{display:flex;align-items:center;gap:16px;font-size:36px;font-weight:600}
.marca svg{width:66px;height:43px}
.cuerpo{margin-top:100px;max-width:820px}
.a{opacity:0;animation:sube .55s cubic-bezier(.2,.7,.2,1) both}
@keyframes sube{from{opacity:0;transform:translateY(36px)}to{opacity:1;transform:none}}
.ico{width:140px;height:140px;border-radius:36px;background:#ecebfc;display:grid;place-items:center;margin-bottom:46px}
.ico svg{width:84px;height:84px;fill:none;stroke:#3d3ab8;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.ico svg .b{fill:#13a89e;stroke:none}
.etq{font-size:38px;font-weight:700;color:#0a6f69;margin-bottom:20px}
h1{font-size:104px;line-height:1.04;font-weight:800;letter-spacing:-.02em;text-wrap:balance}
h2{font-size:92px;line-height:1.06;font-weight:800;letter-spacing:-.015em;text-wrap:balance}
.txt{font-size:52px;line-height:1.34;margin-top:36px;color:#2b2f3a}
.claro{margin-top:48px;background:#e0f4f1;border-radius:32px;padding:34px 40px;font-size:48px;line-height:1.32}
.claro b{color:#0a6f69;display:block;font-size:36px;margin-bottom:8px}
.lista{list-style:none;margin-top:40px;display:grid;gap:28px}
.lista li{position:relative;padding-left:60px;font-size:52px;line-height:1.28}
.lista li::before{content:"";position:absolute;left:4px;top:.4em;width:28px;height:28px;border-radius:50%;background:#13a89e;box-shadow:0 0 0 8px #e0f4f1}
.fuente{margin-top:36px;font-size:32px;color:#5a5f6b}
.fecha{display:inline-block;font-size:42px;font-weight:700;color:#3d3ab8;background:#ecebfc;border-radius:99px;padding:12px 30px;margin-bottom:44px}
.sub{font-size:54px;line-height:1.3;margin-top:44px;color:#2b2f3a}
.arcos{position:absolute;right:-170px;bottom:120px;width:860px;height:556px;opacity:0;animation:aparece 1.2s ease-out .6s both}
.vgraf{position:relative;flex:0 0 360px;margin-top:64px;opacity:0;animation:aparece 1s ease-out 1.4s both}
.vgraf .graf{position:absolute;inset:0;margin:0;min-height:0}
.s.con-fondo{--bg:#fff}
.s.con-fondo .barras,.s.con-fondo .marca,.s.con-fondo .cuerpo{position:relative;z-index:1}
.s.con-fondo .fondo{z-index:0;top:230px}
.s.con-fondo .cuerpo{margin-top:auto;margin-bottom:190px}
.s.con-fondo .fondo{animation:aparece 1.2s ease-out .2s both}
@keyframes aparece{from{opacity:0;transform:translateY(60px)}to{opacity:1;transform:none}}
.osc{background:#17191f;color:#fff}
.osc .marca{color:#fff}.osc .barras i{background:#2b2f3a}.osc .barras i.hecha,.osc .barras i.ahora::after{background:#4fd6cb}
.osc h2{color:#fff}.osc .txt{color:#dfe1e7}
.web{margin-top:56px;font-size:52px;font-weight:800;color:#4fd6cb}
.aviso{margin-top:70px;font-size:36px;line-height:1.4;color:#a3a9b6}
"""


def barras(i, total, dur):
    return '<div class="barras">' + "".join(
        f'<i class="{"hecha" if k < i else "ahora" if k == i else ""}" style="--dur:{dur}s"></i>' for k in range(total)) + "</div>"


def escena(d, i):
    """Devuelve (html, duración) de la escena i."""
    claves = d["claves"]
    total = len(claves) + 2
    if i == 0:
        p = d["portada"]
        dur = 4.5
        cuerpo = (f'<div class="cuerpo"><span class="fecha a" style="animation-delay:.5s">{e(d["fecha"])}</span>'
                  f'<h1 class="a" style="animation-delay:0s">{e(p["titular"])}</h1>'
                  f'<p class="sub a" style="animation-delay:.9s">{e(p["sub"])}</p></div>'
                  + ("" if GR.es_fondo(p.get("grafico")) else f'<div class="vgraf">{GR.grafico(p["grafico"], "claro")}</div>' if p.get("grafico") else
                  '<svg class="arcos" viewBox="0 0 34 22"><path d="M3 20a14 14 0 0 1 28 0" fill="none" stroke="#c8ebe6" stroke-width="3.6" stroke-linecap="round"/>'
                  '<path d="M9 20a8 8 0 0 1 16 0" fill="none" stroke="#dddcf9" stroke-width="3.6" stroke-linecap="round"/></svg>'))
        clase = ""
        if GR.es_fondo(p.get("grafico")):
            cuerpo = GR.fondo(p["grafico"]) + cuerpo
            clase = "con-fondo"
    elif i <= len(claves):
        c = claves[i - 1]
        dur = 6.0 if c.get("claro") else 4.2
        claro = (f'<p class="claro a" style="animation-delay:1.7s"><b>{e(c.get("claro_t","Qué significa"))}</b>{e(c["claro"])}</p>' if c.get("claro") else "")
        lista = ('<ul class="lista">' + "".join(f'<li class="a" style="animation-delay:{0.9+0.45*k:.2f}s">{e(x)}</li>' for k, x in enumerate(c["lista"])) + "</ul>") if c.get("lista") else ""
        txt = f'<p class="txt a" style="animation-delay:.9s">{e(c["txt"])}</p>' if c.get("txt") else ""
        fuente = f'<p class="fuente a" style="animation-delay:{2.1 if claro else 1.3}s">Fuente: {e(c["fuente"])}</p>' if c.get("fuente") else ""
        if c.get("lista"):
            dur = 1.6 + 0.45 * len(c["lista"]) + 2.4
        cuerpo = (f'<div class="cuerpo"><div class="ico a" style="animation-delay:.05s"><svg viewBox="0 0 24 24">{IC.get(c["icono"], IC["documento"])}</svg></div>'
                  f'<p class="etq a" style="animation-delay:.2s">{e(c["etq"])}</p>'
                  f'<h2 class="a" style="animation-delay:.35s">{e(c["titular"])}</h2>'
                  f'{txt}{lista}{claro}{fuente}</div>')
        clase = ""
    else:
        ci = d["cierre"]
        dur = 4.5
        cuerpo = (f'<div class="cuerpo"><h2 class="a" style="animation-delay:.1s">{e(ci["titular"])}</h2>'
                  f'<p class="txt a" style="animation-delay:.6s">{e(ci["txt"])}</p>'
                  f'<p class="web a" style="animation-delay:1.1s">{e(ci["web"])}</p>'
                  f'<p class="aviso a" style="animation-delay:1.5s">{e(ci["aviso"])}</p></div>')
        clase = "osc"
    if d.get("duraciones"):
        dur = d["duraciones"][i]
    color = "#ffffff" if clase == "osc" else "#17191f"
    page = (f'<!doctype html><html lang="es"><meta charset="utf-8"><style>{CSS.replace("FUENTE", FUENTE)}{GR.CSS}</style><body class="{clase}">'
            f'<section class="s {clase}">{barras(i, total, dur)}<div class="marca">{LOGO.format(c=color)}Monitor político</div>{cuerpo}</section></body></html>')
    return page, dur


async def render(entrada, salida, muestras=False):
    d = json.load(open(entrada))
    n = len(d["claves"]) + 2
    tmp = pathlib.Path(salida).with_suffix("")
    tmp.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME)
        pg = await b.new_page(viewport={"width": W, "height": H})
        partes = []
        for i in range(n):
            page, dur = escena(d, i)
            html_f = tmp / f"escena-{i+1:02d}.html"
            html_f.write_text(page)
            await pg.goto(html_f.resolve().as_uri())
            await pg.evaluate("document.fonts.ready")
            await pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
            frames = int(round(dur * FPS))
            if muestras:
                await pg.evaluate(f"document.getAnimations().forEach(a=>a.currentTime={dur*1000-1})")
                await pg.screenshot(path=str(tmp / f"muestra-{i+1:02d}.jpg"), type="jpeg", quality=92)
                continue
            parte = tmp / f"escena-{i+1:02d}.mp4"
            temp = tmp / f"escena-{i+1:02d}.tmp.mp4"
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg",
                                   "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                                   "-r", str(FPS), str(temp)], stdin=subprocess.PIPE)
            for f in range(frames):
                t = f / FPS * 1000
                await pg.evaluate(f"document.getAnimations().forEach(a=>a.currentTime={t})")
                ff.stdin.write(await pg.screenshot(type="jpeg", quality=92))
            ff.stdin.close()
            if ff.wait() != 0:
                raise SystemExit(f"ffmpeg falló en la escena {i+1}")
            os.replace(temp, parte)
            partes.append(parte)
            print("escena", i + 1, "lista", flush=True)
        await b.close()
    if muestras:
        print("muestras en", tmp)
        return
    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{x.resolve()}'\n" for x in partes))
    temp = pathlib.Path(salida).with_name(pathlib.Path(salida).stem + ".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy",
                    "-movflags", "+faststart", str(temp)], check=True)
    os.replace(temp, salida)
    print("vídeo:", salida)


if __name__ == "__main__":
    asyncio.run(render(sys.argv[1], sys.argv[2], "--muestras" in sys.argv))
