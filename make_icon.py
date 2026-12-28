"""Build the native Windows icon with the handset's drawing primitives."""
from pathlib import Path
from PIL import Image, ImageDraw

SIZES = (16,20,24,32,40,48,64,96,128,256)


def icon(size):
    scale = 4
    im = Image.new('RGBA',(256*scale,256*scale))
    draw = ImageDraw.Draw(im)
    def box(*args):
        return tuple(v*scale for v in args)
    def rect(points,r,color):
        draw.rounded_rectangle(box(*points),r*scale,color)
    def circle(x,y,r,color):
        draw.ellipse(box(x-r,y-r,x+r,y+r),color)

    rect((65,11,191,246),36,'#0b0c11')
    rect((68,13,188,241),34,'#90969f')
    rect((72,16,184,239),31,'#1c1e26')
    rect((76,19,180,233),29,'#30333b')
    rect((80,22,176,230),27,'#262930')
    circle(128,74,47,'#101117')
    circle(128,72,43,'#ff7461')
    circle(128,74,41,'#ed231d')
    draw.arc(box(101,48,155,102),304,596,'white',10*scale)
    draw.line(box(128,40,128,78),'white',10*scale)
    for x in (104,152):
        rect((x-19,128,x+19,190),13,'#0a0b0f')
        rect((x-17,128,x+17,186),12,'#666b76')
        rect((x-17,131,x+17,186),12,'#454954')
        draw.line(box(x-10,157,x+10,157),'white',6*scale)
    draw.line(box(104,147,104,167),'white',6*scale)
    for x,color in zip((95,117,139,161),('#ff534d','#29d5a5','#ffcf38','#498eff')):
        circle(x,209,8,color)
    im = im.rotate(-30,resample=Image.Resampling.BICUBIC)
    return im.resize((size,size),Image.Resampling.LANCZOS)


if __name__ == '__main__':
    folder = Path(__file__).resolve().parent
    images = [icon(n) for n in SIZES]
    images[-1].save(folder/'SamsungRemote.ico',sizes=[(n,n) for n in SIZES],
                    append_images=images[:-1])
    images[-1].save(folder/'icon.png')
