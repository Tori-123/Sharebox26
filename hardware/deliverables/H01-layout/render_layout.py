"""Rasterize this directory's simple engineering SVG using Pillow.

SVG is the vector source. This renderer supports its rect/line/text elements;
it does not alter geometry or edit a photograph.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).resolve().parent
root = ET.parse(folder / "H01-layout.svg").getroot()
width, height = int(root.attrib["width"]), int(root.attrib["height"])
image = Image.new("RGB", (width, height), "white")
draw = ImageDraw.Draw(image)
font_path = "/System/Library/Fonts/STHeiti Medium.ttc"

for element in root:
    tag = element.tag.rsplit("}", 1)[-1]
    a = element.attrib
    def num(key, default=0):
        value = a.get(key, str(default))
        return (width if key == "width" else height) if value == "100%" else float(value)
    if tag == "rect":
        x, y = num("x"), num("y")
        draw.rounded_rectangle((x,y,x+num("width"),y+num("height")), radius=num("rx"),
                               fill=a.get("fill", "black"), outline=a.get("stroke"), width=max(1,round(num("stroke-width",1))))
    elif tag == "line":
        draw.line((num("x1"),num("y1"),num("x2"),num("y2")),fill=a.get("stroke","black"),width=max(1,round(num("stroke-width",1))))
    elif tag == "text":
        font = ImageFont.truetype(font_path, round(num("font-size",20)))
        value = "".join(element.itertext())
        anchor = {"middle":"ms","end":"rs"}.get(a.get("text-anchor"),"ls")
        draw.text((num("x"),num("y")),value,font=font,fill=a.get("fill","black"),anchor=anchor)
    else:
        raise ValueError("Unhandled SVG element: " + tag)
image.save(folder / "H01-layout.png")
print(f"Rendered {width}x{height} H01 PNG")
