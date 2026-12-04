"""Paynora amblemi: turkuaz yansımalı lacivert yuvarlak kare + beyaz "P" + P'nin göbeğinde yükselen üç çubuk.

Renkler panelin üst barıyla aynıdır (lacivert geçiş #0d2744 → #12355b → #1b4d7e, sağ üstte turkuaz ışık).
- amblem_svg(boyut): sayfaya gömülen SVG (giriş ekranı, yan menü, sohbet başlığı)
- python -m ui.amblem: ui/paynora_amblem.svg (README) ve ui/paynora_amblem.png (tarayıcı sekmesi simgesi) üretir.
  PNG, SVG ile aynı geometriden Pillow ile çizilir (bu makinede SVG -> PNG dönüştürücü yok).
"""
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
PNG_YOLU = KLASOR / "paynora_amblem.png"
SVG_YOLU = KLASOR / "paynora_amblem.svg"

# 64x64 tasarım ızgarası
P_YOLU = "M18 22a8 8 0 0 1 8-8h12a12 12 0 0 1 0 24H27v12a4.5 4.5 0 0 1-9 0z"
CUBUKLAR = [(28, 26, 6), (33.2, 23, 9), (38.4, 20, 12)]  # (x, y, yükseklik); genişlik 3.6


def amblem_svg(boyut=40, kimlik="pyn"):
    cubuk = "".join(f'<rect x="{x}" y="{y}" width="3.6" height="{h}" rx="1.2" fill="url(#{kimlik}-c)"/>'
                    for x, y, h in CUBUKLAR)
    return (f'<svg width="{boyut}" height="{boyut}" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" '
            f'role="img" aria-label="Paynora">'
            f'<defs><linearGradient id="{kimlik}-z" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0d2744"/>'
            f'<stop offset=".55" stop-color="#12355b"/><stop offset="1" stop-color="#1b4d7e"/></linearGradient>'
            f'<radialGradient id="{kimlik}-i" cx=".86" cy=".08" r=".78"><stop offset="0" stop-color="#14b8a6" '
            f'stop-opacity=".8"/><stop offset="1" stop-color="#14b8a6" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="{kimlik}-c" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#14b8a6"/>'
            f'<stop offset="1" stop-color="#38bdf8"/></linearGradient></defs>'
            f'<rect width="64" height="64" rx="16" fill="url(#{kimlik}-z)"/>'
            f'<rect width="64" height="64" rx="16" fill="url(#{kimlik}-i)"/>'
            f'<path d="{P_YOLU}" fill="#fff"/>{cubuk}</svg>')


def _png(boyut=256):
    """SVG ile aynı geometri: 8 kat büyük çizip küçültür (yumuşak kenar)."""
    import numpy as np
    from PIL import Image, ImageDraw

    s = 8 * boyut // 64
    n = 64 * s
    y, x = np.mgrid[0:n, 0:n] / n
    t = (x + y) / 2  # sol üst -> sağ alt
    duraklar = [(0, (13, 39, 68)), (.55, (18, 53, 91)), (1, (27, 77, 126))]
    renk = np.zeros((n, n, 3))
    for (t0, c0), (t1, c1) in zip(duraklar, duraklar[1:]):
        m = (t >= t0) & (t <= t1)
        k = ((t - t0) / (t1 - t0))[..., None]
        renk[m] = (np.array(c0) * (1 - k) + np.array(c1) * k)[m]
    uzaklik = np.sqrt((x - .86) ** 2 + (y - .08) ** 2) / .78
    isik = (np.clip(1 - uzaklik, 0, 1) * .8)[..., None]
    renk = renk * (1 - isik) + np.array((20, 184, 166)) * isik
    zemin = Image.fromarray(renk.astype("uint8"), "RGB").convert("RGBA")

    maske = Image.new("L", (n, n), 0)
    ImageDraw.Draw(maske).rounded_rectangle((0, 0, n - 1, n - 1), radius=16 * s, fill=255)
    zemin.putalpha(maske)

    d = ImageDraw.Draw(zemin)
    d.rounded_rectangle((18 * s, 14 * s, 50 * s, 38 * s), radius=11 * s, fill="white")   # P'nin göbeği
    d.rounded_rectangle((18 * s, 20 * s, 27 * s, 54.5 * s), radius=4.5 * s, fill="white")  # P'nin gövdesi
    for cx, cy, h in CUBUKLAR:
        for i in range(int(h * s)):  # dikey turkuaz -> mavi geçiş
            k = i / (h * s)
            c = tuple(int(a * (1 - k) + b * k) for a, b in zip((20, 184, 166), (56, 189, 248)))
            yy = (cy + h) * s - i
            d.line((cx * s, yy, (cx + 3.6) * s, yy), fill=c)
    return zemin.resize((boyut, boyut), Image.LANCZOS)


if __name__ == "__main__":
    SVG_YOLU.write_text(amblem_svg(256), encoding="utf-8")
    _png(256).save(PNG_YOLU)
    print("yazıldı:", SVG_YOLU.name, PNG_YOLU.name)
