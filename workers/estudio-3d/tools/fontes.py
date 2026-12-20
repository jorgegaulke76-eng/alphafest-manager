"""python tools/fontes.py caminho/node_modules/@fontsource (pacotes 5.3.1, fontTools)"""
import base64
import json
import string
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

root = Path(sys.argv[1])
alphabet = string.ascii_letters + string.digits + " .-+'&" + "áàâãäéèêëíìîïóòôõöúùûüçñ"
alphabet += alphabet[alphabet.index("á"):].upper()
faces = {"Fredoka":700, "Baloo 2":800, "Nunito":800, "Montserrat":800,
         "Pacifico":400, "Lobster":400, "Lilita One":400, "Chewy":400,
         "Concert One":400, "Bebas Neue":400, "Roboto Slab":800,
         "Bangers":400, "Caveat":700, "Dancing Script":700, "Kalam":700,
         "Oswald":700, "Patua One":400, "Playfair Display":800, "Righteous":400,
         "Rubik":800, "Satisfy":400, "Shrikhand":400, "Titan One":400,
         "Yanone Kaffeesatz":700}

def write(buf, n):
    while n >= 128:
        buf.append((n & 127) | 128)
        n >>= 7
    buf.append(n)

def zigzag(n):
    return 2*n if n >= 0 else -2*n-1

def pack(name):
    # Glifos compostos são decompostos, mantendo pontos de controle quadráticos.
    glyph = font["glyf"][name]
    coords, ends, flags = glyph.getCoordinates(font["glyf"])
    data = bytearray()
    write(data, font["hmtx"][name][0])
    start = x = y = 0
    for end in ends:
        write(data, end-start+1)
        for i in range(start, end+1):
            u, v = map(round, coords[i])
            write(data, 2*zigzag(u-x)+(flags[i]&1))
            write(data, zigzag(v-y))
            x, y = u, v
        start = end+1
    return base64.b64encode(data).decode()

maps = {}
notices = ["Contornos vetoriais para etiquetas • AlphaFest\nExtraídos e convertidos de Fontsource 5.3.1.\n"]
licenses = {}
for display, weight in faces.items():
    slug = display.lower().replace(" ", "-")
    folder = root / slug
    font = TTFont(folder / "files" / f"{slug}-latin-{weight}-normal.woff")
    cmap = font.getBestCmap()
    maps[display] = {c:pack(cmap[ord(c)]) for c in alphabet}
    text = (folder / 'LICENSE').read_text()
    name = "Apache 2.0" if "Apache License" in text[:100] else "SIL OFL 1.1"
    licenses[name] = text if name.startswith("Apache") else text[text.index("SIL OPEN FONT LICENSE Version"):]
    notices.append(f"{display} {weight} • {name}\n"+font["name"].getDebugName(0))
target = Path(__file__).resolve().parents[1] / "fontes.mjs"
content = "// Gerado com tools/fontes.py. Avisos e licenças ao final.\nexport const glyphs={\n"
for display, data in maps.items():
    content += " "+json.dumps(display)+":"+json.dumps(data, ensure_ascii=False, separators=(",",":"))+",\n"
content += "};\nexport const notices="+json.dumps("\n\n".join(notices+list(licenses.values())), ensure_ascii=False)+";\n"
target.write_text(content)
