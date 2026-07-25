"""Generate KeeperHome icons: SVG → PNG → ICO (all Windows sizes)."""
import os, struct, io

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("Installing Pillow...")
    os.system("pip install Pillow")
    from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "web", "static")
SIZES = [16, 32, 48, 64, 128, 256, 512]


def draw_icon(size):
    """Draw flat KeeperHome icon: purple gradient bg + white house."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = max(1, size // 16)
    r = max(2, size // 6)

    # Rounded rect background with gradient
    for y in range(size):
        ratio = y / size
        cr = int(26 + (124 - 26) * ratio)
        cg = int(21 + (92 - 21) * ratio)
        cb = int(58 + (252 - 58) * ratio)
        for x in range(size):
            # Check if inside rounded rect
            inside = True
            if x < pad + r and y < pad + r:
                inside = (x - pad - r)**2 + (y - pad - r)**2 <= r**2
            elif x > size - pad - r - 1 and y < pad + r:
                inside = (x - size + pad + r)**2 + (y - pad - r)**2 <= r**2
            elif x < pad + r and y > size - pad - r - 1:
                inside = (x - pad - r)**2 + (y - size + pad + r)**2 <= r**2
            elif x > size - pad - r - 1 and y > size - pad - r - 1:
                inside = (x - size + pad + r)**2 + (y - size + pad + r)**2 <= r**2
            else:
                inside = x >= pad and x < size - pad and y >= pad and y < size - pad
            if inside:
                img.putpixel((x, y), (cr, cg, cb, 255))

    # Draw house
    cx, cy = size // 2, size // 2
    s = size / 256.0  # scale factor

    # Roof (triangle)
    roof_pts = [
        (cx - int(90*s), cy + int(10*s)),
        (cx, cy - int(80*s)),
        (cx + int(90*s), cy + int(10*s)),
    ]
    draw.polygon(roof_pts, fill=(241, 240, 255, 240))

    # House body
    body = [
        (cx - int(70*s), cy + int(10*s)),
        (cx + int(70*s), cy + int(10*s)),
        (cx + int(70*s), cy + int(90*s)),
        (cx - int(70*s), cy + int(90*s)),
    ]
    draw.polygon(body, fill=(241, 240, 255, 30))
    draw.line(body + [body[0]], fill=(241, 240, 255, 200), width=max(1, int(8*s)))

    # Door
    door = [
        (cx - int(18*s), cy + int(45*s)),
        (cx + int(18*s), cy + int(45*s)),
        (cx + int(18*s), cy + int(90*s)),
        (cx - int(18*s), cy + int(90*s)),
    ]
    draw.polygon(door, fill=(248, 113, 113, 220))

    # Window left
    wl = (cx - int(50*s), cy + int(25*s), cx - int(22*s), cy + int(55*s))
    draw.rectangle(wl, fill=(241, 240, 255, 25))
    draw.rectangle(wl, outline=(241, 240, 255, 160), width=max(1, int(5*s)))

    # Window right
    wr = (cx + int(22*s), cy + int(25*s), cx + int(50*s), cy + int(55*s))
    draw.rectangle(wr, fill=(241, 240, 255, 25))
    draw.rectangle(wr, outline=(241, 240, 255, 160), width=max(1, int(5*s)))

    return img


def main():
    os.makedirs(STATIC, exist_ok=True)

    images = {}
    for sz in SIZES:
        img = draw_icon(sz)
        images[sz] = img
        png_path = os.path.join(STATIC, f"icon-{sz}.png")
        img.save(png_path, "PNG")
        print(f"  icon-{sz}.png")

    # Generate ICO with all sizes
    ico_path = os.path.join(STATIC, "icon.ico")
    sizes_for_ico = [s for s in SIZES if s <= 256]
    imgs_for_ico = [images[s] for s in sizes_for_ico]
    imgs_for_ico[0].save(
        ico_path, format="ICO",
        sizes=[(s, s) for s in sizes_for_ico],
        append_images=imgs_for_ico[1:]
    )
    print(f"  icon.ico ({len(sizes_for_ico)} sizes)")

    # Also save the main icon-192 for PWA (overwrite if exists)
    images[192].save(os.path.join(STATIC, "icon-192.png"), "PNG")
    images[512].save(os.path.join(STATIC, "icon-512.png"), "PNG")
    images[32].save(os.path.join(STATIC, "icon-32.png"), "PNG")

    print("Done!")


if __name__ == "__main__":
    main()
