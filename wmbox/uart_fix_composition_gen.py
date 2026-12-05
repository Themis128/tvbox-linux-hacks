from PIL import Image, ImageDraw, ImageFont, ImageEnhance

BOARD = r'C:\Users\tbaltzakis\OneDrive\Nox\20261205_010447.jpg'   # clean board, pads visible
WIRED = r'C:\Users\tbaltzakis\OneDrive\Nox\20261205_030137.jpg'  # current wiring
OUT   = r'C:\Users\tbaltzakis\tmp\uart_fix_composition.jpg'

FONT_B = r'C:\Windows\Fonts\arialbd.ttf'
FONT_R = r'C:\Windows\Fonts\arial.ttf'
def f(sz, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, sz)

imB = Image.open(BOARD)
imW = Image.open(WIRED)

W, H = 1680, 960
cv = Image.new('RGB', (W, H), (18, 20, 24))
d = ImageDraw.Draw(cv)

# ---------- LEFT: clean board corner crop with pads ----------
# pads at (2915, 408/445/488/530); crop generously around the column + labels
bx0, by0, bx1, by1 = 2560, 300, 3050, 640
board = imB.crop((bx0, by0, bx1, by1))
scale = 1.35
board = board.resize((int(board.size[0]*scale), int(board.size[1]*scale)), Image.LANCZOS)
board = ImageEnhance.Contrast(board).enhance(1.15)
PX, PY = 40, 150
cv.paste(board, (PX, PY))
bd = ImageDraw.Draw(cv)

pads = [('GND', 408, (60, 200, 90),  'ESP32  G'),
        ('TX',  445, (80, 160, 255), 'ESP32  RX'),
        ('RX',  488, (235, 235, 235), 'ESP32  TX'),
        ('3V3', 530, (255, 80, 80),  'DO NOT CONNECT')]

wire_cols = {'GND': (60,200,90), 'TX': (80,160,255), 'RX': (235,235,235), '3V3': (255,80,80)}
esp_pins  = {'GND': 'ESP32  G  (corner)', 'TX': 'ESP32  RX  (GPIO44)', 'RX': 'ESP32  TX  (GPIO43)', '3V3': 'DO NOT CONNECT'}

for name, fy, col, dest in pads:
    cx = (2915 - bx0) * scale + PX
    cy = (fy - by0) * scale + PY
    if name == '3V3':
        bd.ellipse([cx-24, cy-24, cx+24, cy+24], outline=col, width=5)
        bd.line([cx-17, cy-17, cx+17, cy+17], fill=col, width=5)
        bd.line([cx-17, cy+17, cx+17, cy-17], fill=col, width=5)
    else:
        bd.ellipse([cx-24, cy-24, cx+24, cy+24], outline=col, width=5)
    lx = cx + 60
    # draw a real "cable" arc from the pad to the destination tag
    ex = lx + 160
    ey = cy
    wc = wire_cols[name]
    if name != '3V3':
        pts = []
        mx, my = cx + 30, cy - 40
        for t in [i/30 for i in range(31)]:
            x = (1-t)**2*cx + 2*(1-t)*t*(cx+30) + t**2*ex
            y = (1-t)**2*cy + 2*(1-t)*t*(cy-40) + t**2*ey
            pts.append((x, y))
        for w_, c in [(11, (0,0,0)), (7, wc)]:
            bd.line(pts, fill=c, width=w_, joint='curve')
    tag = f'{name}  ->  {esp_pins[name]}'
    tw = d.textlength(tag, font=f(22))
    bd.rounded_rectangle([ex+6, cy-22, ex+6+tw+20, cy+22], 8, fill=(28,30,36), outline=col, width=3)
    bd.text((ex+16, cy-13), tag, font=f(22), fill=col, anchor='lm')

# ---------- RIGHT: wired photo crop (current state) ----------
# dupont block + top empty hole, full-res approx x1830-2120, y520-880
wx0, wy0, wx1, wy1 = 1800, 480, 2260, 900
wir = imW.crop((wx0, wy0, wx1, wy1))
wscale = 0.64
wir = wir.resize((int(wir.size[0]*wscale), int(wir.size[1]*wscale)), Image.LANCZOS)
wir = ImageEnhance.Contrast(wir).enhance(1.15)
WPX, WPY = 1150, 190
cv.paste(wir, (WPX, WPY))
wd = ImageDraw.Draw(cv)
wd.rectangle([WPX, WPY, WPX+wir.size[0], WPY+wir.size[1]], outline=(255,80,80), width=4)
wd.text((WPX+8, WPY-34), 'CURRENT WIRING - WRONG', font=f(24), fill=(255,80,80))

# mark the empty top hole (pad1 GND)  ~full (1915,625)
hx = (1915-wx0)*wscale + WPX; hy = (625-wy0)*wscale + WPY
wd.ellipse([hx-18, hy-18, hx+18, hy+18], outline=(255,255,255), width=4)
wd.text((hx-50, hy-52), 'GND EMPTY', font=f(17), fill=(255,255,255))
# mark the lowest dupont on 3V3 ~full (1930, 835)
vx = (1930-wx0)*wscale + WPX; vy = (835-wy0)*wscale + WPY
wd.ellipse([vx-20, vy-20, vx+20, vy+20], outline=(255,80,80), width=4)
wd.line([vx-14, vy-14, vx+14, vy+14], fill=(255,80,80), width=4)
wd.line([vx-14, vy+14, vx+14, vy-14], fill=(255,80,80), width=4)
wd.text((vx+8, vy+24), '3V3!', font=f(17), fill=(255,80,80))
# shift arrow (pointing UP beside the block)
ax = WPX + wir.size[0] - 34; ay0 = WPY + wir.size[1] - 30; ay1 = WPY + 70
wd.line([ax, ay0, ax, ay1], fill=(60,220,90), width=8)
wd.polygon([(ax-14, ay1+16), (ax+14, ay1+16), (ax, ay1-8)], fill=(60,220,90))
wd.text((ax-96, (ay0+ay1)//2 - 12), 'SHIFT UP', font=f(19), fill=(60,220,90))

# ---------- TITLES ----------
d.text((40, 40), 'UCC33 UART - CORRECTED PINOUT (TV03M V2)', font=f(38), fill=(240,240,240))
d.text((40, 95), 'Silkscreen-verified: GND / TX / RX / 3V3  top->bottom.  Square pad = 3V3 = leave EMPTY.',
       font=f(22, False), fill=(170,175,185))

# ---------- BOTTOM: wiring table ----------
TY = 760
d.rounded_rectangle([40, TY, W-40, H-30], 10, fill=(24,26,32), outline=(60,65,75), width=2)
rows = [
    ('BOX PAD 1  GND', (60,200,90),  'ESP32  G   (after shift: green lands here)'),
    ('BOX PAD 2  TX',  (80,160,255), 'ESP32  RX  (after shift: blue lands here)'),
    ('BOX PAD 3  RX',  (255,200,60), 'ESP32  TX  (after shift: white lands here)'),
    ('BOX PAD 4  3V3', (255,80,80),  'LEAVE EMPTY - shorts regulator if grounded'),
]
x = 70; y = TY + 24
for a_txt, col, b_txt in rows:
    d.text((x, y), a_txt, font=f(24), fill=col)
    d.text((x+330, y), '->', font=f(24), fill=(120,125,135))
    d.text((x+390, y), b_txt, font=f(22, False), fill=(210,213,218))
    y += 40

cv.save(OUT, quality=92)
print('saved', OUT)
