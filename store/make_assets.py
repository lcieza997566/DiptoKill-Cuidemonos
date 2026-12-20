"""Genera los recursos gráficos de la ficha de Google Play (icono 512, gráfico destacado 1024x500).

Uso:  python store/make_assets.py
Requiere Pillow. Las fuentes son las de Windows (Segoe UI); en otro sistema se usa la fuente por defecto.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
ICON_OUT = ROOT / "icon-512.png"
FEATURE_OUT = ROOT / "feature-graphic-1024x500.png"
SCREENSHOTS = ROOT / "screenshots"

VERDE = (4, 120, 87)
VERDE_CLARO = (52, 211, 153)
VERDE_OSCURO = (6, 78, 59)
AZUL = (15, 37, 87)
AZUL_CLARO = (20, 58, 134)
BLANCO = (255, 255, 255)
MENTA = (209, 250, 229)
AMARILLO = (250, 204, 21)

FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SEMI = r"C:\Windows\Fonts\segoeuisb.ttf"


def font(size: int, path: str = FONT_REG) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default(size)


def droplet_points(cx: float, cy: float, r: float) -> list[tuple[float, float]]:
    """Contorno de una gota con punta arriba y base circular (estilo del icono adaptativo)."""
    pts: list[tuple[float, float]] = []
    # base circular: de 0° (derecha) a 180° (izquierda) pasando por abajo
    import math

    tip_y = cy - r * 2.35
    for i in range(0, 181, 3):
        a = math.radians(i)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # lados curvos desde la izquierda de la base hasta la punta y de vuelta a la derecha
    left = (cx - r, cy)
    right = (cx + r, cy)
    tip = (cx, tip_y)
    # curva cuadrática aproximada con Bezier cúbica
    def bezier(p0, p1, p2, p3, n=40):
        out = []
        for k in range(n + 1):
            t = k / n
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1]
            out.append((x, y))
        return out

    c1 = (cx - r * 0.95, cy - r * 1.05)
    c2 = (cx - r * 0.28, tip_y + r * 0.55)
    pts += bezier(left, c1, c2, tip)
    c3 = (cx + r * 0.28, tip_y + r * 0.55)
    c4 = (cx + r * 0.95, cy - r * 1.05)
    pts += bezier(tip, c3, c4, right)
    return pts


def make_icon(size: int = 2048) -> Image.Image:
    """Icono de la ficha: mismo diseño que el icono adaptativo (fondo verde + gota con tilde)."""
    img = Image.new("RGBA", (size, size), VERDE + (255,))
    d = ImageDraw.Draw(img)
    # suave degradado radial para dar profundidad
    grad = Image.new("L", (size, size), 0)
    gd = ImageDraw.Draw(grad)
    gd.ellipse((size * 0.08, size * 0.02, size * 0.92, size * 0.9), fill=70)
    grad = grad.filter(ImageFilter.GaussianBlur(size * 0.12))
    lighter = Image.new("RGBA", (size, size), (16, 185, 129, 255))
    img = Image.composite(lighter, img, grad.point(lambda v: int(v * 0.55)))
    d = ImageDraw.Draw(img)

    cx, cy, r = size * 0.5, size * 0.635, size * 0.265
    d.polygon(droplet_points(cx, cy, r), fill=VERDE_CLARO)
    # círculo oscuro interior
    rr = r * 0.42
    d.ellipse((cx - rr, cy + r * 0.02 - rr, cx + rr, cy + r * 0.02 + rr), fill=VERDE_OSCURO)
    # tilde blanca
    w = size * 0.026
    pts = [(cx - r * 0.2, cy + r * 0.04), (cx - r * 0.04, cy + r * 0.2), (cx + r * 0.24, cy - r * 0.14)]
    d.line(pts, fill=BLANCO, width=int(w), joint="curve")
    for p in pts:
        d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=BLANCO)
    return img


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def text_w(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont) -> int:
    return int(draw.textlength(text, font=f))


def make_feature(icon: Image.Image, screenshot: Path | None, out: Path = FEATURE_OUT, w: int = 1024, h: int = 500) -> Image.Image:
    S = 2  # se dibuja al doble y se reduce para bordes suaves
    W, H = w * S, h * S
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / (H - 1)
        # degradado diagonal aproximado azul marino -> azul más claro
        r = int(15 + (20 - 15) * t)
        g = int(37 + (58 - 37) * t)
        b = int(87 + (134 - 87) * t)
        d.line((0, y, W, y), fill=(r, g, b))

    # círculos decorativos
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse((W * 0.68, -H * 0.45, W * 1.15, H * 0.75), fill=(52, 211, 153, 38))
    od.ellipse((W * 0.82, H * 0.35, W * 1.18, H * 1.35), fill=(4, 120, 87, 70))
    od.ellipse((-W * 0.12, H * 0.72, W * 0.22, H * 1.5), fill=(52, 211, 153, 26))
    overlay = overlay.filter(ImageFilter.GaussianBlur(2 * S))
    bg = Image.alpha_composite(bg.convert("RGBA"), overlay)
    d = ImageDraw.Draw(bg)

    # marca + icono
    ix, iy, isz = 54 * S, 52 * S, 92 * S
    ic = icon.resize((isz, isz), Image.LANCZOS)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((ix, iy + 4 * S, ix + isz, iy + isz + 4 * S), radius=22 * S, fill=(0, 0, 0, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8 * S))
    bg = Image.alpha_composite(bg, shadow)
    bg.paste(ic, (ix, iy), rounded_mask((isz, isz), 22 * S))
    d = ImageDraw.Draw(bg)

    # eyebrow
    f_eye = font(19 * S, FONT_BOLD)
    ex = ix + isz + 22 * S
    d.text((ex, iy + 10 * S), "DIPTOKILL-BT®", font=f_eye, fill=VERDE_CLARO)
    f_sub = font(20 * S, FONT_REG)
    d.text((ex, iy + 40 * S), "Control de larvas de mosquito", font=f_sub, fill=MENTA)

    # título
    f_title = font(66 * S, FONT_BOLD)
    tx, ty = 54 * S, 172 * S
    d.text((tx, ty), "Cuidémonos", font=f_title, fill=BLANCO)
    d.text((tx, ty + 72 * S), "del Dengue", font=f_title, fill=BLANCO)

    # subtítulo
    f_sub2 = font(25 * S, FONT_SEMI)
    d.text((tx, 338 * S), "Tienda · Calculadora de dosis · Tablero del BEN", font=f_sub2, fill=MENTA)

    # chips
    f_chip = font(17 * S, FONT_SEMI)
    chips = ["Gotero 30 cc y packs", "Calculadora", "Tablero del BEN"]
    cx = tx
    cy = 398 * S
    for text in chips:
        tw = text_w(d, text, f_chip)
        cw = tw + 26 * S
        d.rounded_rectangle((cx, cy, cx + cw, cy + 36 * S), radius=18 * S, fill=(30, 64, 120), outline=VERDE_CLARO, width=max(1, 1 * S))
        d.text((cx + 13 * S, cy + 6 * S), text, font=f_chip, fill=BLANCO)
        cx += cw + 9 * S

    # mockup del teléfono con captura real (si existe) o ilustración
    if screenshot and screenshot.is_file():
        shot = Image.open(screenshot).convert("RGB")
        ph_h = 430 * S
        ph_w = int(ph_h * shot.width / shot.height)
        px, py = W - ph_w - 62 * S, 44 * S
        # marco
        frame_pad = 9 * S
        fsh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(fsh).rounded_rectangle((px - frame_pad, py - frame_pad, px + ph_w + frame_pad, py + ph_h + 30 * S), radius=38 * S, fill=(0, 0, 0, 120))
        fsh = fsh.filter(ImageFilter.GaussianBlur(14 * S))
        bg = Image.alpha_composite(bg, fsh)
        d = ImageDraw.Draw(bg)
        d.rounded_rectangle((px - frame_pad, py - frame_pad, px + ph_w + frame_pad, py + ph_h + frame_pad), radius=34 * S, fill=(8, 15, 35))
        d.rounded_rectangle((px - frame_pad + 2 * S, py - frame_pad + 2 * S, px + ph_w + frame_pad - 2 * S, py + ph_h + frame_pad - 2 * S), radius=32 * S, outline=(71, 85, 105), width=2 * S)
        shot_r = shot.resize((ph_w, ph_h), Image.LANCZOS)
        bg.paste(shot_r, (px, py), rounded_mask((ph_w, ph_h), 26 * S))
        d = ImageDraw.Draw(bg)
    else:
        # ilustración simple de teléfono
        px, py, ph_w, ph_h = 742 * S, 52 * S, 224 * S, 400 * S
        d.rounded_rectangle((px, py, px + ph_w, py + ph_h), radius=34 * S, fill=(8, 15, 35), outline=(71, 85, 105), width=3 * S)
        d.rounded_rectangle((px + 10 * S, py + 10 * S, px + ph_w - 10 * S, py + ph_h - 10 * S), radius=26 * S, fill=(244, 247, 251))
        d.rounded_rectangle((px + 10 * S, py + 10 * S, px + ph_w - 10 * S, py + 82 * S), radius=26 * S, fill=VERDE)
        d.rectangle((px + 10 * S, py + 60 * S, px + ph_w - 10 * S, py + 82 * S), fill=VERDE)
        d.text((px + 28 * S, py + 34 * S), "DiptoKill", font=font(24 * S, FONT_BOLD), fill=BLANCO)
        d.rounded_rectangle((px + 26 * S, py + 104 * S, px + ph_w - 26 * S, py + 250 * S), radius=18 * S, fill=BLANCO, outline=(209, 250, 229), width=2 * S)
        mini = ic.resize((72 * S, 72 * S), Image.LANCZOS)
        bg.paste(mini, (px + ph_w // 2 - 36 * S, py + 122 * S), rounded_mask((72 * S, 72 * S), 16 * S))
        d = ImageDraw.Draw(bg)
        d.text((px + 46 * S, py + 204 * S), "Gotero 30 cc", font=font(19 * S, FONT_BOLD), fill=(15, 23, 42))
        d.text((px + 66 * S, py + 228 * S), "$10.430", font=font(21 * S, FONT_BOLD), fill=VERDE)
        d.rounded_rectangle((px + 26 * S, py + 272 * S, px + ph_w - 26 * S, py + 316 * S), radius=12 * S, fill=VERDE)
        d.text((px + 62 * S, py + 282 * S), "Comprar", font=font(20 * S, FONT_BOLD), fill=BLANCO)
        d.rounded_rectangle((px + 26 * S, py + 332 * S, px + ph_w - 26 * S, py + 376 * S), radius=12 * S, fill=(209, 250, 229))
        d.text((px + 40 * S, py + 343 * S), "Calculadora de dosis", font=font(16 * S, FONT_SEMI), fill=VERDE_OSCURO)

    out_img = bg.convert("RGB").resize((w, h), Image.LANCZOS)
    out_img.save(out, "PNG", optimize=True)
    return out_img


def main() -> None:
    icon = make_icon(2048)
    icon.resize((512, 512), Image.LANCZOS).save(ICON_OUT, "PNG", optimize=True)
    shots = sorted(SCREENSHOTS.glob("*.png")) if SCREENSHOTS.is_dir() else []
    make_feature(icon, shots[0] if shots else None)
    print("OK:", ICON_OUT, FEATURE_OUT, "capturas usadas:", len(shots))


if __name__ == "__main__":
    main()
