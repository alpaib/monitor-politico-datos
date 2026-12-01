"""Genera la narración de un vídeo con voces sintéticas libres (Piper y Kokoro).

Uso: python scripts/redes/voz.py scripts/redes/narracion/<id>.json
Salida: data/redes/audio/<id>/<voz>/escena-NN.mp3, muestra.mp3 y duraciones.json
"""
import json, pathlib, subprocess, sys, urllib.request, wave

HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"


def piper_voz(nombre, cache):
    from piper import PiperVoice
    lang = nombre.split("-")[0]
    base = f"{HF}{lang.split('_')[0]}/{lang}/{nombre.split('-')[1]}/{nombre.split('-')[2]}/{nombre}"
    for ext in (".onnx", ".onnx.json", "MODEL_CARD"):
        dst = cache / (nombre + ext if ext != "MODEL_CARD" else nombre + ".MODEL_CARD")
        if not dst.exists():
            url = base + ext if ext != "MODEL_CARD" else base.rsplit("/", 1)[0] + "/MODEL_CARD"
            try:
                urllib.request.urlretrieve(url, dst)
            except Exception as e:
                if ext != "MODEL_CARD":
                    raise
                print("sin MODEL_CARD", e)
    return PiperVoice.load(str(cache / (nombre + ".onnx")))


def sintetiza(voz, textos, carpeta, cache):
    carpeta.mkdir(parents=True, exist_ok=True)
    tipo, *resto = voz.split(":")
    wavs = []
    if tipo == "piper":
        from piper import SynthesisConfig
        v = piper_voz(resto[0], cache)
        cfg = json.load(open(cache / (resto[0] + ".onnx.json")))
        sid = cfg.get("speaker_id_map", {}).get(resto[1]) if len(resto) > 1 else None
        for i, t in enumerate(textos, 1):
            w = carpeta / f"escena-{i:02d}.wav"
            with wave.open(str(w), "wb") as f:
                v.synthesize_wav(t, f, SynthesisConfig(speaker_id=sid, length_scale=1.0))
            wavs.append(w)
    else:
        from kokoro import KPipeline
        import numpy as np, soundfile as sf
        pipe = KPipeline(lang_code="e")
        for i, t in enumerate(textos, 1):
            audio = np.concatenate([a for _, _, a in pipe(t, voice=resto[0], speed=1.0)])
            w = carpeta / f"escena-{i:02d}.wav"
            sf.write(w, audio, 24000)
            wavs.append(w)
    dur = {}
    for w in wavs:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(w)],
                             capture_output=True, text=True).stdout.strip()
        dur[w.stem] = round(float(out), 3)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(w), "-ac", "1", "-ar", "44100", "-b:a", "128k",
                        str(w.with_suffix(".mp3"))], check=True)
    lista = carpeta / "lista.txt"
    lista.write_text("".join(f"file '{w.resolve()}'\n" for w in wavs))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-ac", "1",
                    "-ar", "44100", "-b:a", "128k", str(carpeta / "muestra.mp3")], check=True)
    lista.unlink()
    for w in wavs:
        w.unlink()
    (carpeta / "duraciones.json").write_text(json.dumps(dur, indent=1))
    print(voz, dur)


def main(entrada):
    d = json.load(open(entrada))
    cache = pathlib.Path(".cache-voces")
    cache.mkdir(exist_ok=True)
    raiz = pathlib.Path("data/redes/audio") / d["id"]
    errores = []
    for voz in d["voces"]:
        try:
            sintetiza(voz, d["escenas"], raiz / voz.replace(":", "_"), cache)
        except Exception as e:
            errores.append(f"{voz}: {e!r}")
    for card in cache.glob("*.MODEL_CARD"):
        (raiz / card.name).write_text(card.read_text())
    (raiz / "errores.txt").write_text("\n".join(errores) + "\n")
    print("errores:", errores)


if __name__ == "__main__":
    main(sys.argv[1])
