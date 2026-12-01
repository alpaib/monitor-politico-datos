"""Exploración: guarda lo que devuelve la web de datos abiertos del Congreso."""
import pathlib, urllib.request, urllib.error, sys, zipfile, io, json
UA = {"User-Agent": "Mozilla/5.0 (monitor-politico-datos; datos abiertos)"}
out = pathlib.Path("explora"); out.mkdir(exist_ok=True)
base = "https://www.congreso.es/es/opendata/votaciones"
pv = "?p_p_id=votaciones&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view"
urls = {
  "landing.html": base,
  "fecha_2023-11-16.html": base + pv + "&targetLegislatura=XV&targetDate=16/11/2023",
  "fecha_2026-10-02.html": base + pv + "&targetLegislatura=XV&targetDate=02/10/2026",
  "sesion203.zip": "https://www.congreso.es/webpublica/opendata/votaciones/Leg15/Sesion203/20261002/VOT_20261002180000.zip",
}
log = []
for name, u in urls.items():
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)
        b = r.read()
        log.append(f"{name}\t{r.status}\t{len(b)}\t{r.headers.get('Content-Type')}")
        if name.endswith(".zip"):
            z = zipfile.ZipFile(io.BytesIO(b))
            log.append("  zip: " + json.dumps(z.namelist()[:20]))
            for n in z.namelist()[:2]:
                (out / ("zip_" + n.replace("/", "_"))).write_bytes(z.read(n))
        else:
            (out / name).write_bytes(b)
    except Exception as e:
        log.append(f"{name}\tERROR\t{e!r}")
(out / "log.txt").write_text("\n".join(log) + "\n")
print("\n".join(log))
