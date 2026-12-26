"""Cover image from the finale frame -> out/thumbnail.jpg (text kept inside the 4:5 grid crop)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
FD = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
W, H, AMBER = 1080, 1920, (255, 190, 55)
im = Image.open('renders/frames/01090.png').convert('RGB').resize((W, H), Image.LANCZOS)
im = ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(1.25)).enhance(1.15).filter(ImageFilter.UnsharpMask(1.6, 55, 2))
def line(text, y, fill, width=960):
    global im
    f = ImageFont.truetype(FD, 200)
    f = f.font_variant(size=int(200 * width / ImageDraw.Draw(im).textlength(text, font=f)))
    sh = Image.new('RGBA', (W, H))
    ImageDraw.Draw(sh).text((W/2, y + 10), text, font=f, fill=(0, 0, 0, 230), anchor='mm', stroke_width=14, stroke_fill=(0, 0, 0, 230))
    im = Image.alpha_composite(im.convert('RGBA'), sh.filter(ImageFilter.GaussianBlur(12))).convert('RGB')
    ImageDraw.Draw(im).text((W/2, y), text, font=f, fill=fill, anchor='mm', stroke_width=7, stroke_fill=(12, 10, 8))
line('BOTTLE SE', 1360, (255, 255, 255), 780)
line('PROJECTOR!', 1535, AMBER)
im.save('out/thumbnail.jpg', quality=93)
