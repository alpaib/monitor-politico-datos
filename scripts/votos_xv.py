"""Convierte las votaciones descargadas de los datos abiertos del Congreso
(XV legislatura) en docs/datos/votaciones-xv.json para la web.

Uso: python votos_xv.py parte1.json.gz [parte2.json.gz ...] salida.json
"""
import collections, gzip, json, re, sys

PARTIDOS = [  # de izquierda a derecha, como el hemiciclo de la web
    ("bildu", "EH Bildu", "#a3c43c", "Euskal Herria Bildu"),
    ("erc", "ERC", "#f2ae00", "Esquerra Republicana"),
    ("bng", "BNG", "#7ab3dc", "Bloque Nacionalista Galego"),
    ("podemos", "Podemos", "#6c3a8e", ""),
    ("sumar", "Sumar", "#e0197d", "Grupo Plurinacional Sumar"),
    ("compromis", "Compromís", "#e0782c", "Àgueda Micó, en el Grupo Mixto"),
    ("psoe", "PSOE", "#e1251b", "Partido Socialista Obrero Español"),
    ("abalos", "Ábalos", "#9aa0a6", "José Luis Ábalos, en el Grupo Mixto desde 2024"),
    ("pnv", "PNV", "#2b7f46", "Partido Nacionalista Vasco"),
    ("junts", "Junts", "#1fb5ad", "Junts per Catalunya"),
    ("cc", "CC", "#e8c400", "Coalición Canaria"),
    ("upn", "UPN", "#2f4f9e", "Unión del Pueblo Navarro"),
    ("pp", "PP", "#1d7fd4", "Partido Popular"),
    ("vox", "Vox", "#5aae2e", ""),
    ("ortega", "Ortega Smith", "#5f6b7a", "Javier Ortega Smith, en el Grupo Mixto desde julio de 2026"),
]
PIDS = [p[0] for p in PARTIDOS]
GRUPO = {"GP": "pp", "GS": "psoe", "GVOX": "vox", "GSUMAR": "sumar", "GR": "erc",
         "GJxCAT": "junts", "GEH Bildu": "bildu", "GV (EAJ-PNV)": "pnv"}
MIXTO = {"Catalán Higueras, Alberto": "upn", "Rego Candamil, Néstor": "bng",
         "Valido García, Cristina": "cc", "Velarde Gómez, Martina": "podemos",
         "Sánchez Serna, Javier": "podemos", "Belarra Urteaga, Ione": "podemos",
         "Santana Perera, Noemí": "podemos", "Verstrynge Revuelta, Lilith": "podemos",
         "Ábalos Meco, José Luis": "abalos", "Micó Micó, Àgueda": "compromis",
         "Ortega Smith-Molina, Francisco Javier": "ortega"}
TIPOS = [("ley", "Leyes"), ("toma", "Admisión de leyes"), ("decreto", "Decretos"),
         ("peticion", "Mociones y PNL"), ("investidura", "Investiduras"), ("otras", "Otras")]
TIDX = {t[0]: i for i, t in enumerate(TIPOS)}
K = {"S": 0, "N": 1, "A": 2, "X": 3}


def tipo(ti, te):
    if not ti:  # votaciones por llamamiento: solo hay el texto de lo votado
        x = te.lower()
        if "candidato a la presidencia" in x:
            return "investidura"
        if "real decreto-ley" in x:
            return "decreto"
        if "ley" in x or "constitución" in x:
            return "ley"
        return "otras"
    t = ti.lower()
    if "toma en consideración" in t:
        return "toma"
    if "decretos-leyes" in t or "decreto-ley" in t:
        return "decreto"
    if "mociones" in t or "proposiciones no de ley" in t:
        return "peticion"
    if "investidura" in t or "candidato a la presidencia" in te.lower():
        return "investidura"
    if "reglamento del congreso" in t or "convenios internacionales" in t:
        return "otras"
    if any(k in t for k in ("iniciativas legislativas", "enmiendas del senado", "veto del senado", "votación de conjunto")):
        return "ley"
    return "otras"


def fecha(f):
    d, m, a = f.split("/")
    return f"{a}-{int(m):02d}-{int(d):02d}"


def limpia(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def resultado(si, no, textos):
    t = " ".join(textos)
    if si == no:
        return "e"
    organica = re.search(r"conjunto", t, re.I) and re.search(r"Org[aá]nica|Estatuto de Autonom", t)
    if organica:
        return "a" if si >= 176 else "r"
    return "a" if si > no else "r"


def main(entradas, salida):
    crudos = {}
    sin_json, urls, generado = [], [], ""
    for e in entradas:
        d = json.load(gzip.open(e))
        dip, grp = d["dip"], d["grp"]
        generado = max(generado, d["generado"])
        sin_json = d.get("sinJson") or sin_json
        urls = d.get("urls") or urls
        # grupo habitual de cada diputado, para los votos con grupo vacío
        hab = collections.defaultdict(collections.Counter)
        for v in d["votos"]:
            for di, gi, c in v["v"]:
                if grp[gi]:
                    hab[dip[di]][grp[gi]] += 1
        for v in d["votos"]:
            clave = (v["s"], v["n"])
            partes = collections.defaultdict(lambda: [0, 0, 0, 0])
            for di, gi, c in v["v"]:
                nom, g = dip[di], grp[gi] or hab[dip[di]].most_common(1)[0][0]
                p = MIXTO.get(nom) if g == "GMx" else GRUPO.get(g)
                if p is None:
                    p = MIXTO.get(nom)
                if p is None:
                    raise SystemExit(f"Sin partido: {nom} ({g})")
                partes[p][K[c]] += 1
            crudos[clave] = (v, partes)
    print("votaciones con detalle:", len(crudos), "de", len(urls))
    textos, tidx = [], {}

    def tx(s):
        s = limpia(s)
        if s not in tidx:
            tidx[s] = len(textos)
            textos.append(s)
        return tidx[s]

    votos = []
    for (s, n), (v, partes) in sorted(crudos.items(), key=lambda x: (fecha(x[1][0]["f"]), x[0][0], x[0][1])):
        t = v["tot"]
        si, no, ab, nv = t["afavor"], t["enContra"], t["abstenciones"], t["noVotan"]
        sumas = [sum(p[i] for p in partes.values()) for i in range(4)]
        secreta = not any(sumas)  # suplicatorios: solo se publica el total
        if sumas[:3] != [si, no, ab] and not secreta:
            print("aviso: los votos por diputado no cuadran con los totales", s, n, sumas, [si, no, ab])
        ti, te, tsg, ts = limpia(v["ti"]), limpia(v["te"]), limpia(v["tsg"]), limpia(v["ts"])
        if not te:
            te, ti = ti, ""
        det = " ".join(x for x in (tsg, ts) if x and x != te)
        res = "a" if t.get("asentimiento") == "Sí" else resultado(si, no, [ti, te, tsg, ts])
        votos.append({
            "id": f"{s}-{n}", "f": fecha(v["f"]), "tp": TIDX[tipo(ti, te)],
            "t": tx(te), "d": tx(det) if det else -1, "r": res,
            "tot": [si, no, ab, nv],
            "p": None if secreta else [partes[p] if p in partes else 0 for p in PIDS],
            **({"ll": 2} if secreta else {}),
        })
    # votaciones sin datos por diputado (públicas por llamamiento): solo totales
    especiales = []
    for x in sin_json:
        m = re.search(r"Si: (\d+) No: (\d+) Abstenciones: (\d+)", x["res"])
        if not m:
            continue  # elecciones por papeletas: secretas, sin resultado por grupos
        cab = re.sub(r"\s*Si: \d+.*$", "", x["cab"]).strip()
        cab = re.sub(r"\s*\((Núm\. expte\.|Pública por llamamiento)[^)]*\)\.?", "", cab).strip()
        si, no, ab = map(int, m.groups())
        dia = x["dia"]
        f = f"{dia[:4]}-{dia[4:6]}-{dia[6:]}"
        especiales.append({"id": "ll-" + dia + "-" + str(len(especiales)), "f": f,
                           "tp": TIDX[tipo("", cab)], "t": tx(cab), "d": -1,
                           "r": resultado(si, no, [cab]) if "candidato" not in cab else ("a" if si >= 176 else "r"),
                           "tot": [si, no, ab, 350 - si - no - ab], "p": None, "ll": 1})
    votos += especiales
    votos.sort(key=lambda x: (x["f"], x["id"]))
    out = {
        "legislatura": "XV", "desde": "2023-08-17", "hasta": "2026-10-05",
        "descargado": generado[:10],
        "fuente": {"t": "Congreso de los Diputados, datos abiertos de votaciones",
                   "url": "https://www.congreso.es/es/opendata/votaciones"},
        "partidos": [{"id": p[0], "n": p[1], "c": p[2], **({"completo": p[3]} if p[3] else {})} for p in PARTIDOS],
        "tipos": [t[1] for t in TIPOS],
        "textos": textos,
        "votos": [[x["id"], x["f"], x["tp"], x["t"], x["d"], x["r"], x["tot"], x["p"]] + ([x["ll"]] if x.get("ll") else []) for x in votos],
    }
    s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    open(salida, "w").write(s)
    print("votos:", len(votos), "llamamiento:", len(especiales), "bytes:", len(s))


if __name__ == "__main__":
    main(sys.argv[1:-1], sys.argv[-1])
