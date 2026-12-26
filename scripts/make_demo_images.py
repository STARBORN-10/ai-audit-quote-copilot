"""Draw the four oversized product pictures used by the fictional demo shop."""
from pathlib import Path
from PIL import Image, ImageDraw
OUT = Path(__file__).resolve().parent.parent / "samples" / "demo_shop"
for index, (cloth, border) in enumerate([("#a3213a", "#d9a441"), ("#2f7d5b", "#f0d98c"), ("#efe3c8", "#b98a4a"), ("#24478f", "#e0b04f")], 1):
    image = Image.new("RGB", (2400, 1800), "#f7f1ea"); draw = ImageDraw.Draw(image)
    draw.rectangle([500, 200, 1900, 1600], fill=cloth)
    for x in range(560, 1880, 90):
        for y in range(280, 1420, 90):
            draw.ellipse([x, y, x + 26, y + 26], fill=border)
    draw.rectangle([500, 1440, 1900, 1600], fill=border)
    for x in range(500, 1900, 80):
        draw.polygon([(x, 1440), (x + 40, 1380), (x + 80, 1440)], fill=border)
    image.save(OUT / f"p{index}.png")
