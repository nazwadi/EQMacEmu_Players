"""
Draw the site's link-preview card (og:image): the emblem, SITE_NAME and SITE_TAGLINE on the dark, gold-framed
background the site uses, 1200 x 630.

    manage.py make_og_card                         # writes static/images/brand/og-card.png
    manage.py make_og_card --output static/images/brand/my-card.png --font /path/to/Serif-Bold.ttf

A site with its own name can write its own card and set SITE_OG_IMAGE to its static path.
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT = 1200, 630
EMBLEM = Path(settings.BASE_DIR) / 'static' / 'images' / 'brand' / 'emblem-512.png'
DEFAULT_OUTPUT = Path(settings.BASE_DIR) / 'static' / 'images' / 'brand' / 'og-card.png'

# Serif fonts commonly installed on Linux, macOS and Windows: (bold, regular)
FONT_CANDIDATES = (
    ('/usr/share/fonts/noto/NotoSerif-Bold.ttf', '/usr/share/fonts/noto/NotoSerif-Regular.ttf'),
    ('/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf', '/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf'),
    ('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'),
    ('/usr/share/fonts/dejavu/DejaVuSerif-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSerif.ttf'),
    ('/usr/share/fonts/liberation/LiberationSerif-Bold.ttf', '/usr/share/fonts/liberation/LiberationSerif-Regular.ttf'),
    ('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf',
     '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'),
    ('/System/Library/Fonts/Supplemental/Georgia Bold.ttf', '/System/Library/Fonts/Supplemental/Georgia.ttf'),
    ('C:/Windows/Fonts/georgiab.ttf', 'C:/Windows/Fonts/georgia.ttf'),
)

GOLD_TOP, GOLD_MID, GOLD_BOTTOM = (0xff, 0xe0, 0x66), (0xfc, 0xc7, 0x21), (0xb8, 0x94, 0x1f)
TAGLINE_COLOR = (0xd6, 0xc4, 0x8c)
FRAME_COLOR = (0x7b, 0x71, 0x4a)


def find_fonts(bold=None, regular=None):
    """(bold, regular) font paths: the ones given, or the first installed pair from FONT_CANDIDATES."""
    if bold:
        return bold, regular or bold
    for pair in FONT_CANDIDATES:
        if Path(pair[0]).exists():
            return pair[0], pair[1] if Path(pair[1]).exists() else pair[0]
    raise CommandError('No serif font found; pass --font (and --tagline-font) with the path of a .ttf file.')


def gold_gradient(size):
    """A vertical image of the site's gold gradient (#ffe066, #fcc721 at 45%, #b8941f)."""
    width, height = size
    column = Image.new('RGB', (1, height))
    for y in range(height):
        t = y / max(height - 1, 1)
        a, b, u = (GOLD_TOP, GOLD_MID, t / 0.45) if t < 0.45 else (GOLD_MID, GOLD_BOTTOM, (t - 0.45) / 0.55)
        column.putpixel((0, y), tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3)))
    return column.resize((width, height))


def background():
    """The site's neutral greys (--bg-secondary at the edges, --bg-tertiary in the middle), with a double hairline frame."""
    card = Image.new('RGB', (WIDTH, HEIGHT), (0x1a, 0x1a, 0x1a))
    glow = Image.new('L', (WIDTH, HEIGHT), 0)
    ImageDraw.Draw(glow).ellipse((-150, -200, WIDTH + 150, HEIGHT + 200), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    card = Image.composite(Image.new('RGB', (WIDTH, HEIGHT), (0x2d, 0x2d, 0x2d)), card, glow)
    draw = ImageDraw.Draw(card)
    draw.rectangle((24, 24, WIDTH - 25, HEIGHT - 25), outline=FRAME_COLOR, width=2)
    draw.rectangle((32, 32, WIDTH - 33, HEIGHT - 33), outline=(0x3e, 0x3a, 0x2a), width=1)
    return card


def fit_font(path, text, max_width, largest, smallest):
    """The largest size from largest down to smallest at which text fits max_width."""
    for size in range(largest, smallest - 1, -2):
        font = ImageFont.truetype(path, size)
        if font.getlength(text) <= max_width:
            return font
    return ImageFont.truetype(path, smallest)


def spaced_width(font, text, tracking):
    return sum(font.getlength(c) for c in text) + tracking * (len(text) - 1)


def draw_spaced(draw, xy, text, font, fill, tracking):
    x, y = xy
    for c in text:
        draw.text((x, y), c, font=font, fill=fill)
        x += font.getlength(c) + tracking


def make_card(name, tagline, bold_font, regular_font):
    card = background()
    emblem = Image.open(EMBLEM).convert('RGBA')
    emblem_height = 330
    emblem = emblem.resize((round(emblem.width * emblem_height / emblem.height), emblem_height), Image.LANCZOS)
    left = 130
    card.paste(emblem, (left, (HEIGHT - emblem_height) // 2), emblem)

    text_x = left + emblem.width + 70
    text_width = WIDTH - 90 - text_x
    name_font = fit_font(bold_font, name, text_width, 112, 48)
    name_box = name_font.getbbox(name)
    name_height = name_box[3] - name_box[1]

    tagline = tagline.upper()
    tagline_font, tracking = None, 0
    if tagline:
        for size in range(32, 15, -1):
            tagline_font, tracking = ImageFont.truetype(regular_font, size), size * 0.14
            if spaced_width(tagline_font, tagline, tracking) <= text_width:
                break
    gap = 34 if tagline else 0
    tagline_height = (tagline_font.getbbox('H')[3] - tagline_font.getbbox('H')[1]) if tagline else 0
    top = (HEIGHT - (name_height + gap + tagline_height)) // 2

    # Name: the gold gradient through the text's shape, over a soft gold glow
    mask = Image.new('L', (WIDTH, HEIGHT), 0)
    ImageDraw.Draw(mask).text((text_x - name_box[0], top - name_box[1]), name, font=name_font, fill=255)
    glow = mask.filter(ImageFilter.GaussianBlur(7)).point(lambda v: round(v * 0.45))
    card = Image.composite(Image.new('RGB', (WIDTH, HEIGHT), GOLD_MID), card, glow)
    shadow = ImageChops.offset(mask, 0, 3).filter(ImageFilter.GaussianBlur(3)).point(lambda v: round(v * 0.6))
    card = Image.composite(Image.new('RGB', (WIDTH, HEIGHT), (0, 0, 0)), card, shadow)
    gradient = Image.new('RGB', (WIDTH, HEIGHT))
    gradient.paste(gold_gradient((WIDTH, name_height)), (0, top))
    card = Image.composite(gradient, card, mask)

    if tagline:
        draw = ImageDraw.Draw(card)
        tag_top = top + name_height + gap - tagline_font.getbbox('H')[1]
        draw_spaced(draw, (text_x + 3, tag_top), tagline, tagline_font, TAGLINE_COLOR, tracking)
    return card


class Command(BaseCommand):
    help = "Draw the link-preview card (og:image) from SITE_NAME and SITE_TAGLINE."

    def add_arguments(self, parser):
        parser.add_argument('--output', default=str(DEFAULT_OUTPUT), help='PNG to write. Default: %(default)s')
        parser.add_argument('--name', default=None, help='Text of the name. Default: SITE_NAME')
        parser.add_argument('--tagline', default=None, help='Text under the name. Default: SITE_TAGLINE')
        parser.add_argument('--font', default=None, help="Bold serif .ttf for the name. Default: an installed one")
        parser.add_argument('--tagline-font', default=None, help='Regular .ttf for the tagline. Default: --font')

    def handle(self, *args, **options):
        name = options['name'] if options['name'] is not None else settings.SITE_NAME
        tagline = options['tagline'] if options['tagline'] is not None else settings.SITE_TAGLINE
        bold, regular = find_fonts(options['font'], options['tagline_font'])
        output = Path(options['output'])
        output.parent.mkdir(parents=True, exist_ok=True)
        make_card(name, tagline, bold, regular).save(output, optimize=True)
        self.stdout.write(f'Wrote {output} ({WIDTH}x{HEIGHT}) with {Path(bold).name}')
