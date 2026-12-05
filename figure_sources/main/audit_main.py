"""Rebuild and check the four local quantitative plate exports."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree

from PIL import Image, ImageOps

from redraw_main import BUILDERS, SIZES


GUARDS = {
    "catalog-cost": ("4,096","512","236.18","8.47","1.15","390","153","162","15 ms"),
    "native-binding": ("960 matched", "2,880 matched", "31.1%", "10.9%",
                       "61","42","80","413","368","240","95%"),
    "p2-workflows": ("40/40","0/39","0/37","0/40","Connected / matched","Fresh TCP connections at three scheduled slots","Unmatched"),
    "anytime": ("239","177","267","215","318","261","Exact on time","48 / 33","24 / 9","3 / 0"),
}


def command(*args):
    return subprocess.check_output(args, text=True)


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=Path("output"))
    p.add_argument("--previous",type=Path)
    p.add_argument("--preview",type=Path,default=Path("print-width"))
    opts=p.parse_args()
    preview=opts.preview
    preview.mkdir(parents=True,exist_ok=True)
    results={}
    for stem in BUILDERS:
        pdf=opts.output/(stem+".pdf")
        svg=opts.output/(stem+".svg")
        info=command("pdfinfo",pdf)
        width,height=map(float,re.search(r"Page size:\s+(\d+(?:\.\d+)?) x (\d+(?:\.\d+)?)",info).groups())
        assert abs(width-507.6)<.01 and abs(height-72*SIZES[stem])<.01,(stem,width,height)
        if opts.previous:
            reference=command("pdfinfo",opts.previous/pdf.name)
            assert re.search(r"Page size:[^\n]*",reference)[0]==re.search(r"Page size:[^\n]*",info)[0]
        text=" ".join(command("pdftotext","-layout",pdf,"-").split())
        text = re.sub(r"\s*/\s*", "/", text)
        missing = [s for s in GUARDS[stem] if re.sub(r"\s*/\s*", "/", s) not in text]
        assert not missing, (stem, missing)
        assert any(x.tag.endswith("}text") for x in ElementTree.parse(svg).getroot().iter()),svg
        assert not any(x.tag.endswith("}image") for x in ElementTree.parse(svg).getroot().iter()),svg
        fonts=[row.split() for row in command("pdffonts",pdf).splitlines()[2:]]
        assert fonts and all(font[-5:-2]==["yes","yes","yes"] for font in fonts),fonts
        command("qpdf","--check",pdf)
        prefix=preview/stem
        command("pdftoppm","-r","115","-png","-singlefile",pdf,prefix)
        with Image.open(prefix.with_suffix(".png")) as image:
            ImageOps.grayscale(image).save(preview/(stem+"-gray.png"))
        results[stem]={"media_box_pt":[width,height],"embedded_fonts":len(fonts),
                       "editable_svg_text":True,"values_checked":list(GUARDS[stem])}
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
