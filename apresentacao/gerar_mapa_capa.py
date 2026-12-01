"""Gera apresentacao/mapa_pirituba_real.png: mapa de ruas do OpenStreetMap com o contorno do distrito de Pirituba.

Baixa umas 30 peças de mapa (tiles) do OpenStreetMap, junta numa imagem e desenha o limite do distrito por cima.
Rode uma vez; o resultado já fica salvo na pasta. Precisa de internet.
    python apresentacao/gerar_mapa_capa.py
"""
import io, math
from pathlib import Path

import numpy as np
import requests
import geopandas as gpd
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
ZOOM = 15
TILE = 256
HEADERS = {"User-Agent": "trabalho-academico-desertos-de-transporte/1.0 (projeto universitario)"}

dist = gpd.read_file(RAIZ / "geoportal_distrito_municipal_v2.gpkg")
dist = dist[dist["nm_distrito_municipal"] == "PIRITUBA"].to_crs(4326)
poly = dist.geometry.union_all() if hasattr(dist.geometry, "union_all") else dist.geometry.unary_union
lon0, lat0, lon1, lat1 = poly.bounds


def mundo(lon, lat, z=ZOOM):
    """lon/lat -> pixel global do mapa web (projeção Web Mercator)."""
    n = TILE * 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


# Área a mostrar: o distrito com uma folga, num quadro quase quadrado
x0, y1 = mundo(lon0, lat0)
x1, y0 = mundo(lon1, lat1)
folga = 0.08 * max(x1 - x0, y1 - y0)
x0, x1, y0, y1 = x0 - folga, x1 + folga, y0 - folga, y1 + folga
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
larg, alt = x1 - x0, y1 - y0
alvo = 520 / 540                                  # proporção do cartão da capa
if larg / alt < alvo:
    larg = alt * alvo
else:
    alt = larg / alvo
x0, x1, y0, y1 = cx - larg / 2, cx + larg / 2, cy - alt / 2, cy + alt / 2

tx0, tx1 = int(x0 // TILE), int(x1 // TILE)
ty0, ty1 = int(y0 // TILE), int(y1 // TILE)
tela = Image.new("RGB", ((tx1 - tx0 + 1) * TILE, (ty1 - ty0 + 1) * TILE), "white")
sessao = requests.Session()
sessao.headers.update(HEADERS)
n = 0
for tx in range(tx0, tx1 + 1):
    for ty in range(ty0, ty1 + 1):
        r = sessao.get(f"https://tile.openstreetmap.org/{ZOOM}/{tx}/{ty}.png", timeout=30)
        r.raise_for_status()
        tela.paste(Image.open(io.BytesIO(r.content)).convert("RGB"), ((tx - tx0) * TILE, (ty - ty0) * TILE))
        n += 1
print(f"{n} peças baixadas")

# Recorta a janela desejada
ox, oy = tx0 * TILE, ty0 * TILE
mapa = tela.crop((int(x0 - ox), int(y0 - oy), int(x1 - ox), int(y1 - oy)))


def para_img(coords):
    return [(mundo(lon, lat)[0] - x0, mundo(lon, lat)[1] - y0) for lon, lat in coords]


partes = list(poly.geoms) if poly.geom_type == "MultiPolygon" else [poly]
mascara = Image.new("L", mapa.size, 0)
dm = ImageDraw.Draw(mascara)
for p in partes:
    dm.polygon(para_img(p.exterior.coords), fill=255)
    for buraco in p.interiors:
        dm.polygon(para_img(buraco.coords), fill=0)

# Fora do distrito fica esmaecido, dentro fica com a cor original
branco = Image.new("RGB", mapa.size, "white")
fora = Image.blend(mapa, branco, 0.62)
mapa = Image.composite(mapa, fora, mascara)

# Contorno: faixa azul-marinho com fio amarelo por dentro
d = ImageDraw.Draw(mapa)
for p in partes:
    pts = para_img(p.exterior.coords)
    d.line(pts + [pts[0]], fill=(22, 59, 99), width=15, joint="curve")
    d.line(pts + [pts[0]], fill=(228, 192, 35), width=6, joint="curve")

# Rótulo e crédito
try:
    fonte = ImageFont.truetype("georgiab.ttf", 34)
    fonte_c = ImageFont.truetype("arial.ttf", 13)
except OSError:
    fonte = fonte_c = ImageFont.load_default()
cx_, cy_ = para_img([(poly.centroid.x, poly.centroid.y)])[0]
txt = "PIRITUBA"
bb = d.textbbox((0, 0), txt, font=fonte)
w, h = bb[2] - bb[0], bb[3] - bb[1]
d.rounded_rectangle((cx_ - w / 2 - 14, cy_ - h / 2 - 12, cx_ + w / 2 + 14, cy_ + h / 2 + 12), radius=10, fill=(22, 59, 99))
d.text((cx_ - w / 2 - bb[0], cy_ - h / 2 - bb[1]), txt, font=fonte, fill=(255, 255, 255))
cred = "© colaboradores do OpenStreetMap"
bc = d.textbbox((0, 0), cred, font=fonte_c)
d.rectangle((mapa.width - bc[2] - 14, mapa.height - bc[3] - 10, mapa.width, mapa.height), fill=(255, 255, 255))
d.text((mapa.width - bc[2] - 8, mapa.height - bc[3] - 6), cred, font=fonte_c, fill=(60, 60, 60))

saida = RAIZ / "apresentacao" / "mapa_pirituba_real.png"
mapa.save(saida, optimize=True)
print("salvo:", saida, mapa.size)
