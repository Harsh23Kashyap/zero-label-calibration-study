"""Draw the 1200x630 share card from public/data.json: the headline and the held-out interval rail."""
import json
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, "..", "public", "data.json")))
FONTS = "/System/Library/Fonts/Supplemental/"
head = ImageFont.truetype(FONTS + "DIN Condensed Bold.ttf", 64)
small = ImageFont.truetype(FONTS + "Georgia.ttf", 22)
tiny = ImageFont.truetype(FONTS + "Georgia.ttf", 16)
PAPER, INK, MUTED, STRAT, MISS = "#fcfaf8", "#17130f", "#605a53", "#1f6ea3", "#914841"

img = Image.new("RGB", (1200, 630), PAPER)
d = ImageDraw.Draw(img)
d.text((64, 56), "Error bars for a new QA system,", font=head, fill=INK)
d.text((64, 124), "with no human labels from it", font=head, fill=INK)
c1 = next(c for c in data["claims"] if c["id"] == "C1")["display_values"]
# C1 display values: 15 (covered), 1, 18 (sources), 0.149 (mean width), 14, 0.046.
d.text((64, 214), f"Covered {c1[0]} of {c1[0]} systems the judge did not rerank, mean width {c1[3]}. StratPPI study.", font=small, fill=MUTED)

rows = sorted(data["targets"], key=lambda t: t["truth"])
left, right, top, step = 300, 1136, 276, 18
x = lambda v: left + (v - 0.15) / 0.7 * (right - left)
for i, t in enumerate(rows):
    r = t["rules"]["primary_all_sources_K5"]["strat"]
    y = top + i * step
    d.text((left - 16, y - 9), t["name"], font=tiny, fill=INK, anchor="ra")
    d.rounded_rectangle((x(r["lo"]), y - 3, x(r["hi"]), y + 4), radius=3, fill=STRAT if r["covers"] else MISS)
    d.line((x(t["truth"]), y - 7, x(t["truth"]), y + 8), fill=INK, width=2)
img.save(os.path.join(HERE, "..", "public", "share.png"), optimize=True)
print("wrote public/share.png")
