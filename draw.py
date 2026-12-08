"""Original offline newspaper renderer for 7 December 2026. Python 3 + Pillow."""
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
PAPER = '#f5f1e7'
INK = '#182e38'
ACCENT = '#b8432e'
MUTED = '#526269'
RULE = '#b5bab4'
WHITE = '#fffdf7'
PAGE = Image.new('RGB', (1024, 1024), PAPER)
PEN = ImageDraw.Draw(PAGE)
WARNINGS = []

@lru_cache(None)
def font(size, weight='regular'):
    family = {'regular': 'DejaVuSans', 'bold': 'DejaVuSansCondensed-Bold',
              'serif': 'DejaVuSerif-Bold'}[weight]
    directory = Path('/usr/share/fonts/truetype/dejavu')
    choices = [family, 'DejaVuSans-Bold' if weight != 'regular' else 'DejaVuSans']
    for name in choices:
        candidate = directory / (name + '.ttf')
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    raise RuntimeError('Required DejaVu fonts not found in ' + str(directory))

def warn(message):
    WARNINGS.append(message)
    print('WARNING:', message)

@lru_cache(None)
def missing_glyph(character, size, weight):
    face = font(size, weight)
    actual, absent = face.getmask(character), face.getmask('\uffff')
    return actual.size == absent.size and bytes(actual) == bytes(absent)

def paragraph(text, rect, size=12, weight='regular', color=INK, leading=None):
    """Measure, word-wrap, validate, then draw to a local clipping surface."""
    x, y, width, height = map(int, rect)
    face = font(size, weight)
    for character in set(text):
        if not character.isspace() and missing_glyph(character, size, weight):
            warn(f'Missing glyph U+{ord(character):04X} in {text!r}')
    if x < 0 or y < 0 or x + width > 1024 or y + height > 1024:
        warn(f'Text box outside canvas: {rect}')
    step = leading or size + 3
    lines, current = [], ''
    for word in text.split():
        candidate = (current + ' ' + word).strip()
        if PEN.textlength(candidate, font=face) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
            if PEN.textlength(word, font=face) > width:
                warn('Unbreakable word exceeds box: ' + word)
    if current:
        lines.append(current)
    if len(lines) * step > height:
        warn(f'Overflow {rect}: {text!r} needs {len(lines) * step}px')
    tile = Image.new('RGBA', (width, height))
    local = ImageDraw.Draw(tile)
    for row, line in enumerate(lines):
        if row * step + size > height:
            break
        bounds = local.textbbox((0, row * step), line, font=face, anchor='lt')
        bearing_pad = max(0, -bounds[0])
        if bounds[2] + bearing_pad > width or bounds[3] > height:
            warn(f'Glyph bounds {bounds} exceed {rect}: {line!r}')
        local.text((bearing_pad, row * step), line, font=face, fill=color, anchor='lt')
    PAGE.paste(tile, (x, y), tile)
    return len(lines) * step

def rule(y, x=20, end=1004, width=1, color=RULE):
    PEN.line((x, y, end, y), fill=color, width=width)

def chip(label, x, y, size=8):
    face = font(size, 'bold')
    width = int(PEN.textlength(label, font=face)) + 10
    fill = ACCENT if label == 'CONFIRMED' else '#d9ddd8' if label == 'REPORTED' else PAPER
    outline = ACCENT if label == 'OFFICIAL' else fill
    height, inset = (9, 1) if size == 7 else (14, 3)
    PEN.rounded_rectangle((x, y, x + width, y + height), radius=2, fill=fill, outline=outline)
    paragraph(label, (x + 5, y + inset, width - 8, height - inset), size, 'bold', WHITE if label == 'CONFIRMED' else INK, leading=size + 1)
    return width

# Eight featured datelines. Summaries distinguish announcements from outcomes.
FEATURES = [
    ('02', 'ISRAEL · POLITICS', 'Eisenkot seeks a wider coalition',
     'Confidence vote still ahead; Netanyahu not yet replaced.', 'BBC', 'REPORTED'),
    ('03', 'US / ASIA · MARKETS', 'Wall Street opens for 23 hours',
     'Five US exchanges extend trading, five days a week.', 'BBC', 'REPORTED'),
    ('04', 'NIGERIA · HEALTH', 'WHO declares Ebola outbreak over',
     '42 days pass without a new infection being detected.', 'BBC / WHO', 'OFFICIAL'),
    ('05', 'MEXICO · ECONOMY', 'Minimum wage to rise 10.5%',
     '2027 monthly floor: 10,588.65 pesos; work week cut.', 'AJ / Reuters', 'OFFICIAL'),
    ('06', 'ROMANIA · DIPLOMACY', 'No NATO retreat, Bucharest says',
     'Monday statement rejects Russian troop-withdrawal demand.', 'Al Jazeera', 'OFFICIAL'),
    ('07', 'SPACE · SCIENCE', 'Roman telescope: first light',
     'NASA releases first images from its $4.3bn observatory.', 'Hindu / AP', 'OFFICIAL'),
    ('08', 'GENEVA · WORLD CHESS', 'Gukesh strikes back in Game 11',
     'Sindarov still leads 6–5, with three games remaining.', 'The Hindu', 'REPORTED'),
    ('09', 'SOMALIA · CONFLICT', 'Baidoa toll remains disputed',
     '20 to nearly 80 deaths reported; not independently verified.', 'AJ / AFP / AP', 'REPORTED'),
]
# 26 distinct briefs: publication dates checked in publisher feeds/articles.
BRIEFS = [
    ('10', 'Hormuz tanker hit; 500+ Houthi sites struck.', 'AJ · Iran-war daily report', 'REPORTED'),
    ('11', 'US: Hormuz F-16 downed by friendly fire.', 'BBC · Pilot rescued', 'OFFICIAL'),
    ('12', 'Tesla–SpaceX merger talks end over terms.', 'BBC + NBC', 'CONFIRMED'),
    ('13', 'Nvidia shares fall nearly 6% on Monday.', 'BBC · Filing-delay fallout', 'REPORTED'),
    ('14', 'US defends $300m+ diverted to DC projects.', 'BBC + AJ · Settlement funds', 'CONFIRMED'),
    ('15', 'Trump threatens Ukraine aid in budget row.', 'AJ · Iran-war funding dispute', 'REPORTED'),
    ('16', 'Lebanon: Hezbollah supporters block roads.', 'AJ · Protests continue', 'REPORTED'),
    ('17', 'Thousands protest Mexico’s election rules.', 'AJ · Nationwide demonstrations', 'REPORTED'),
    ('18', 'UK police probe packages sent to barracks.', 'AJ · Irish links suspected', 'REPORTED'),
    ('19', 'Manhunt follows Cuba leaflet-flight crashes.', 'AJ · Canadian pilot sought', 'REPORTED'),
    ('20', 'Germany: “White Tiger” gets 9½ years.', 'BBC · Online child-abuse case', 'REPORTED'),
    ('21', 'Police: footballer Mngomeni found murdered.', 'BBC · Johannesburg, age 43', 'OFFICIAL'),
    ('22', 'Six new stained-glass windows at Notre-Dame.', 'BBC · Paris unveiling', 'REPORTED'),
    ('23', 'Reddit tightens teen chat/content access.', 'TechCrunch / Reddit', 'OFFICIAL'),
    ('24', 'Kindle adds “Author Notes” commentary.', 'TechCrunch + Verge', 'CONFIRMED'),
    ('25', 'Xbox adds Google and Apple sign-in.', 'Verge / Xbox Wire', 'OFFICIAL'),
    ('26', '“The Odyssey” leads Globe film nominations.', 'AP + PBS · Awards announced', 'CONFIRMED'),
    ('27', 'California seeks on-site AI safety auditors.', 'WSJ · Lawmakers’ proposal', 'REPORTED'),
    ('28', 'Arkansas suspends altered-bar-score licenses.', 'NYT + AP · Court action', 'CONFIRMED'),
    ('29', 'Oscillator squeezed near quantum regime.', 'Nature / Phys.org · Study', 'REPORTED'),
    ('30', 'Study: Venus habitability ended earlier.', 'Gizmodo / New Scientist', 'REPORTED'),
    ('31', '“White Lotus” eyes returning-cast finale.', 'Hollywood Reporter · Not final', 'REPORTED'),
    ('32', 'Nvidia investor sues board over Huang return.', 'AJ · Lawsuit allegations', 'REPORTED'),
    ('33', 'Australian teens assess social-media ban.', 'BBC · New Sydney/Brisbane interviews', 'REPORTED'),
    ('34', 'Brazil proposes levy on big tech companies.', 'Hindu / AFP · Monday announcement', 'OFFICIAL'),
    ('35', 'Schumer sets health, tariff, trading agenda.', 'PBS + AP · Incoming Senate majority', 'CONFIRMED'),
]

def heading(text, x, y, width):
    paragraph(text, (x, y, width, 18), 12, 'bold', ACCENT)

# Masthead: the date is the primary visual object, not a small caption.
paragraph('THE WORLD IN ONE PICTURE', (20, 10, 984, 23), 20, 'bold')
paragraph('MONDAY 7', (16, 35, 990, 60), 56, 'bold', leading=60)
paragraph('DECEMBER 2026', (16, 94, 990, 60), 56, 'bold', leading=60)
paragraph('35 STORIES · 8 REGIONS · EVERY STORY SOURCED AND BADGED', (21, 156, 980, 15), 12, 'bold')
rule(177, width=3, color=INK)

# Lead: a reported action with a concrete number and restrained attribution.
PEN.rectangle((20, 185, 1003, 273), fill=INK)
paragraph('01 / LEAD · JORDAN · RULES OF WAR', (32, 193, 955, 14), 11, 'bold', '#e8b89e')
paragraph('133 states pledge to uphold the laws of war', (31, 213, 950, 34), 29, 'serif', WHITE, leading=34)
paragraph('Dead Sea summit adopts declaration; Israel and Myanmar are not signatories.', (32, 250, 710, 17), 12, color=WHITE)
paragraph('AJ / AFP / Reuters —', (765, 251, 145, 15), 10, color=WHITE)
chip('OFFICIAL', 922, 249)

heading('THE DAY IN NUMBERS', 20, 282, 984)
numbers = [('133', 'states pledge · 01'), ('23h', 'US trading day · 03'), ('42', 'Ebola-free days · 04'),
           ('10.5%', 'Mexico pay rise · 05'), ('$4.3bn', 'Roman telescope · 07'),
           ('6–5', 'chess match · 08'), ('500+', 'sites struck · 10'), ('6', 'Paris windows · 22')]
for col, (number, label) in enumerate(numbers):
    xx = 20 + col * 123
    paragraph(number, (xx, 302, 117, 29), 23, 'bold', INK, 28)
    paragraph(label, (xx, 331, 120, 13), 9, color=MUTED, leading=12)
rule(351)

for index, (num, region, title, summary, source, badge) in enumerate(FEATURES):
    col, row = index % 4, index // 4
    xx, yy = 20 + col * 248, 359 + row * 119
    PEN.rectangle((xx, yy, xx + 239, yy + 110), fill=WHITE, outline=RULE)
    PEN.rectangle((xx, yy, xx + 3, yy + 110), fill=ACCENT)
    paragraph(num + '  ' + region, (xx + 10, yy + 8, 220, 14), 10, 'bold', ACCENT)
    paragraph(title, (xx + 10, yy + 28, 220, 38), 16, 'bold', leading=18)
    paragraph(summary, (xx + 10, yy + 67, 220, 28), 10, leading=12)
    paragraph(source + ' —', (xx + 10, yy + 96, 120, 12), 9, color=MUTED, leading=11)
    chip(badge, xx + 155, yy + 94)

# Map drawn from original coarse continent silhouettes, not an external asset.
rule(600, width=2, color=INK)
heading('WHERE IT HAPPENED', 20, 610, 315)
map_x, map_y, map_w, map_h = 23, 636, 306, 90
continents = [
    [(-165,65),(-130,72),(-105,70),(-60,50),(-82,25),(-100,15),(-117,32),(-150,55)],
    [(-80,10),(-48,-4),(-36,-17),(-60,-55),(-73,-32)],
    [(-17,35),(14,37),(37,14),(50,0),(29,-35),(11,-33),(-4,-5)],
    [(-12,36),(-7,60),(30,72),(95,73),(160,60),(170,45),(130,30),(106,2),(75,9),(49,30),(30,40)],
    [(111,-12),(145,-10),(155,-28),(136,-41),(114,-34)],
    [(-52,60),(-22,70),(-43,82),(-62,76)],
]
def project(lon, lat):
    return (map_x + (lon + 180) / 360 * map_w, map_y + (85 - lat) / 145 * map_h)
for lon in range(-120, 181, 60):
    x1, y1 = project(lon, 85)
    PEN.line((x1, y1, x1, map_y + map_h), fill='#e0e0d6')
for land in continents:
    PEN.polygon([project(*p) for p in land], fill='#c0cdc7')
# Pins use offset labels and connecting lines in crowded Europe/Middle East.
pins = [('02',35,32,12,13), ('03',-74,41,-8,-6), ('04',8,9,-8,9),
        ('05',-102,23,-17,8), ('06',25,46,22,-15), ('07',-120,38,-19,-19),
        ('08',6,46,-22,-20), ('09',44,3,20,12)]
for num, lon, lat, dx, dy in pins:
    px, py = project(lon, lat)
    lx, ly = px + dx, py + dy
    PEN.line((px, py, lx, ly), fill=ACCENT)
    PEN.ellipse((lx - 8, ly - 7, lx + 8, ly + 7), fill=ACCENT)
    paragraph(num, (lx - 6, ly - 4, 14, 10), 8, 'bold', WHITE, leading=10)
paragraph('Pins = featured datelines; 07 = US/NASA, 08 = Geneva.', (20, 731, 316, 12), 8, color=MUTED, leading=10)

heading('THE DAY IN UTC', 350, 610, 304)
paragraph('Publication times · not event times', (350, 630, 305, 13), 9, color=MUTED)
for row, text in enumerate([
    '10:49  BBC: US confirms F-16 friendly fire',
    '11:52  BBC: Nigeria’s Ebola clearance',
    '20:08  Hindu: Gukesh wins Game 11',
    '21:55  Hindu/AFP: Brazil tech-tax plan',
    '23:28  AJ: 133-state laws-of-war pledge',
]):
    paragraph(text, (350, 650 + row * 17, 306, 15), 10, leading=13)

PEN.rectangle((676, 608, 1003, 744), outline=ACCENT)
heading('DATE CHECK / DELIBERATELY LEFT OUT', 686, 617, 305)
paragraph('6 DEC: Barrow’s third-term result; Schumer’s retirement; US tornado footage. All pre-date Monday.\nMH370 search restarted Sunday, not Monday.\nPerijove: key spread data were from November.\nHindu’s 8 Dec IST reports here = 7 Dec UTC.',
          (686, 639, 305, 97), 10, leading=13)

rule(754, width=2, color=INK)
heading('MORE OF THE DAY', 20, 765, 984)
for index, (num, text, source, badge) in enumerate(BRIEFS):
    col, row = index // 9, index % 9
    xx, yy = 20 + col * 332, 782 + row * 21
    paragraph(num, (xx, yy, 19, 12), 10, 'bold', ACCENT, leading=12)
    paragraph(text, (xx + 23, yy, 300, 12), 10, 'bold', leading=12)
    paragraph(source + ' —', (xx + 23, yy + 11, 225, 10), 8, color=MUTED, leading=10)
    chip(badge, xx + 258, yy + 11, 7)

rule(977, width=2, color=INK)
paragraph('SOURCES: BBC · Al Jazeera (AJ) · Reuters · AFP · AP · The Hindu · PBS · Nature · WSJ · NYT · tech & culture desks named above.',
          (20, 984, 984, 13), 9, leading=12)
paragraph('CONFIRMED = corroborated outlets   OFFICIAL = attributed authority/company action   REPORTED = attributed report, study or proposal; not independent verification.',
          (20, 999, 984, 13), 8, leading=11)
assert not WARNINGS, 'Resolve every layout/glyph warning before saving'
assert len(FEATURES) == 8 and len(BRIEFS) == 26
assert len({s[0] for s in FEATURES + BRIEFS}) == 34
PAGE.save(ROOT / 'entry.png', optimize=True)
size = (ROOT / 'entry.png').stat().st_size
assert size <= 1048576, 'PNG exceeds 1 MiB'
print(f'entry.png: 1024x1024; {size} bytes; {len(WARNINGS)} warnings')
