"""Render every LaTeX PDF page for visual QA and export a layout inventory."""
from pathlib import Path
import json
import pymupdf
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'tmp'/'pdfs'
OUT.mkdir(parents=True,exist_ok=True)
doc=pymupdf.open(ROOT/'paper'/'main.pdf')
inventory=[]
thumbnails=[]
for i,page in enumerate(doc):
    pix=page.get_pixmap(matrix=pymupdf.Matrix(1.3,1.3),alpha=False)
    target=OUT/f'page_{i+1:02d}.png'
    pix.save(target)
    text=page.get_text()
    inventory.append({'page':i+1,'characters':len(text),'first_lines':text.splitlines()[:3],
                      'last_lines':text.splitlines()[-3:]})
    im=Image.open(target).convert('RGB')
    im.thumbnail((340,460))
    tile=Image.new('RGB',(370,495),'#e5e9eb')
    tile.paste(im,((370-im.width)//2,23))
    ImageDraw.Draw(tile).text((12,5),f'Page {i+1}',fill='#1f2d35')
    thumbnails.append(tile)
for offset in range(0,len(thumbnails),6):
    subset=thumbnails[offset:offset+6]
    sheet=Image.new('RGB',(370*3,495*2),'white')
    for j,im in enumerate(subset):
        sheet.paste(im,((j%3)*370,(j//3)*495))
    sheet.save(OUT/f'contact_{offset//6+1:02d}.png')
(OUT/'layout_inventory.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
print(json.dumps(inventory,indent=2))
