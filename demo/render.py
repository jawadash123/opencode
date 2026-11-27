import sys
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1], sys.argv[2]
text = open(src, encoding="utf-8", errors="ignore").read()
lines = text.splitlines()
W, H = 1280, 720
img = Image.new("RGB", (W, H), (10, 10, 14))
draw = ImageDraw.Draw(img)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 20)
font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 20)
y = 24
x = 24
for line in lines[:32]:
    if not line.strip():
        y += 26
        continue
    color = (120, 220, 130) if line.startswith("GAMECODE") or "GAMECODE" in line or line.startswith("  ") else (230, 230, 230)
    if line.startswith("Agents") or line.startswith("Current agent") or line.startswith("MCP"):
        color = (140, 200, 255)
    draw.text((x, y), line[:95], font=font, fill=color)
    y += 26
img.save(dst)
print(dst)
