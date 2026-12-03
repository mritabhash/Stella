"""Build Stella's UI sprites from her approved 1280 × 720 sheet.

Usage: .ai-venv/Scripts/python scripts/extract_chibi.py <reference JPEG>
The sample rectangles exclude the printed captions. A seeded graph cut
separates the painted silhouettes and props from the continuous paper.
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps
from scipy.ndimage import distance_transform_edt

ROOT = Path(__file__).resolve().parents[1]
ROWS = [
    ("idle greeting listening thinking processing reading calculating retrieving_knowledge",
     [(28,87,168,188),(180,77,315,187),(332,80,465,188),(486,80,621,188),
      (637,77,784,187),(797,77,935,187),(950,72,1095,187),(1105,85,1249,187)]),
    ("explaining showing_chart panjika muhurta palm_analysis tarot_reading writing_notes generating_report",
     [(17,234,162,346),(175,237,336,346),(338,237,482,346),(490,235,626,346),
      (638,236,792,346),(794,237,940,346),(950,235,1110,346),(1114,235,1270,346)]),
    ("speaking laughing delighted surprised concerned reassuring empathising giving_advice",
     [(18,391,166,501),(182,392,322,501),(338,391,478,501),(492,388,623,501),
      (648,390,781,501),(802,391,934,501),(951,391,1090,501),(1108,390,1260,501)]),
    ("celebrating festival_ritual travel_direction weather_timing remembering typing voice_mode goodbye",
     [(20,543,172,651),(190,544,327,651),(344,544,481,651),(490,544,628,651),
      (645,539,780,651),(792,545,940,651),(950,545,1101,651),(1103,545,1268,651)])
]


def extract(rgb):
    h, w = rgb.shape[:2]
    background = np.median(np.concatenate([rgb[0],rgb[:,0],rgb[:,-1]]),axis=0)
    delta = np.linalg.norm(rgb.astype(float)-background,axis=2)
    mask = np.full((h,w), cv2.GC_PR_BGD, np.uint8)
    mask[delta>26] = cv2.GC_PR_FGD
    mask[delta>73] = cv2.GC_FGD
    mask[delta<9] = cv2.GC_BGD
    cv2.grabCut(rgb, mask, None, np.zeros((1,65)),np.zeros((1,65)), 4, cv2.GC_INIT_WITH_MASK)
    foreground = np.uint8((mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD))
    # Fill enclosed holes in the paper-toned face and flower, while keeping
    # paper gaps that connect to the exterior between the hands and props.
    contours,_ = cv2.findContours(foreground,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    fill = np.zeros_like(foreground)
    for contour in contours:
        if cv2.contourArea(contour)>4:
            cv2.drawContours(fill,[contour],-1,1,-1)
    matte = cv2.GaussianBlur(fill.astype(np.float32),(3,3),0.52)
    # Extend opaque edge colours into antialiasing pixels to avoid cream halos.
    yi,xi = distance_transform_edt(1-fill, return_distances=False, return_indices=True)
    rgba = np.dstack([rgb[yi,xi],np.uint8(np.round(255*matte))])
    result = Image.fromarray(rgba)
    return result.crop(result.getbbox())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    args=parser.parse_args()
    sheet=ImageOps.exif_transpose(Image.open(args.source)).convert("RGB")
    if sheet.size!=(1280,720):
        parser.error("The approved source sheet is 1280 × 720.")
    masters=ROOT/"assets/characters/stella/chibi-masters"
    output=ROOT/"public/art/chibi"
    for folder in [masters,output]:
        folder.mkdir(parents=True,exist_ok=True)
    sheet.save(masters/"approved-sheet.png")
    manifest={"character":"stella","version":1,"source":"User-supplied approved chibi expression sheet",
              "source_sha256":hashlib.sha256(args.source.read_bytes()).hexdigest(),"states":{}}
    for names,boxes in ROWS:
        for state,box in zip(names.split(),boxes,strict=True):
            pixels=np.asarray(sheet.crop(box)).copy()
            # Two corners of the sheet's filigree enter the first-row cells.
            if state=="idle":
                pixels[:39,:23]=pixels[0,65]
            elif state=="retrieving_knowledge":
                pixels[:53,-10:]=pixels[0,55]
            sprite=extract(pixels)
            canvas=Image.new("RGBA",(174,124))
            canvas.alpha_composite(sprite,((174-sprite.width)//2,121-sprite.height))
            canvas.save(masters/f"{state}.png",optimize=True)
            target=output/f"{state}.webp"
            canvas.save(target,quality=91,method=6)
            with Image.open(target) as stored:
                assert stored.mode=="RGBA" and stored.getchannel("A").getextrema()==(0,255)
            manifest["states"][state]={"url":f"/art/chibi/{state}.webp","width":174,"height":124,
                "anchor":[0.5,121/124],"animation":"pose-crossfade","frames":1,
                "transition_ms":180,"fallback":"idle","description":state.replace("_"," "),
                "bytes":target.stat().st_size}
    (ROOT/"docs/ai/CHARACTER_ASSET_MANIFEST.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(f"Exported {len(manifest['states'])} sprites, {sum(x['bytes'] for x in manifest['states'].values())} bytes.")


if __name__=="__main__":
    main()
