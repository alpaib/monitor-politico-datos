"""Exploración: guarda lo que devuelve la web de datos abiertos del Congreso."""
import pathlib, subprocess
out = pathlib.Path("explora"); out.mkdir(exist_ok=True)
base = "https://www.congreso.es/es/opendata/votaciones"
zipu = "https://www.congreso.es/webpublica/opendata/votaciones/Leg15/Sesion203/20261002/VOT_20261002180000.zip"
ua = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
hdr = ["-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "-H", "Accept-Language: es-ES,es;q=0.9"]
pruebas = {
  "a_curl_default": ["curl", "-sS", "-o", "explora/a.html", "-D", "explora/a.hdr", "-w", "%{http_code}", base],
  "b_navegador": ["curl", "-sS", "-A", ua, *hdr, "--compressed", "-o", "explora/b.html", "-D", "explora/b.hdr", "-w", "%{http_code}", base],
  "c_zip_navegador": ["curl", "-sS", "-A", ua, "-o", "explora/c.zip", "-D", "explora/c.hdr", "-w", "%{http_code}", zipu],
  "d_http1": ["curl", "-sS", "--http1.1", "-A", ua, *hdr, "-o", "explora/d.html", "-D", "explora/d.hdr", "-w", "%{http_code}", base],
  "e_ip": ["curl", "-sS", "https://api.ipify.org"],
}
log = []
for k, cmd in pruebas.items():
    r = subprocess.run(cmd, capture_output=True, text=True)
    log.append(f"{k}\t{r.stdout.strip()[:200]}\t{r.stderr.strip()[:200]}")
for f in ["a.html", "b.html", "c.zip", "d.html"]:
    p = out / f
    if p.exists():
        log.append(f"{f}: {p.stat().st_size} bytes; inicio: {p.read_bytes()[:300]!r}")
(out / "log.txt").write_text("\n".join(log) + "\n")
print("\n".join(log))
