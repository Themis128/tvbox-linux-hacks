# UART wiring composite v5 — corrected UCC33 pinout: P1=GND, P4(square)=3V3
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BOX = r"C:\Users\tbaltzakis\OneDrive\Nox\20261205_010447.jpg"
ESP = r"C:\Users\tbaltzakis\OneDrive\Nox\20261205_012417.jpg"
OUT = r"C:\Users\tbaltzakis\tmp\uart_wiring_pro5.jpg"

F_TITLE = ImageFont.truetype("segoeui.ttf", 44)
F_SUB   = ImageFont.truetype("segoeui.ttf", 26)
F_HDR   = ImageFont.truetype("segoeuib.ttf", 30)
F_TXT   = ImageFont.truetype("segoeui.ttf", 26)
F_SM    = ImageFont.truetype("segoeui.ttf", 22)
F_BADGE = ImageFont.truetype("segoeuib.ttf", 24)

C_TX, C_RX, C_GND, C_RSTJ = (110,220,90), (90,160,255), (235,235,235), (250,200,40)
C_DIM = (150,150,150)
BG = (17,21,28)

W, H = 2400, 1420
canvas = Image.new("RGBA", (W, H), BG + (255,))
d = ImageDraw.Draw(canvas)

def rounded_cut(im, rad=26):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.size[0]-1, im.size[1]-1], rad, fill=255)
    out = im.convert("RGBA"); out.putalpha(m)
    return out

def drop_shadow(canvas, img, pos, blur=18):
    sh = Image.new("RGBA", canvas.size, (0,0,0,0))
    a = img.split()[3]
    s = Image.new("RGBA", img.size, (0,0,0,160)); s.putalpha(a)
    sh.alpha_composite(s, (pos[0]+6, pos[1]+10))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))

# ---------- photos ----------
box = Image.open(BOX)                       # 4000x1848
BC = (700, 170, 3020, 1550)                 # tight crop around PCB
box = box.crop(BC)
BW = 1120; box = box.resize((BW, int(box.size[1]*BW/box.size[0])), Image.LANCZOS)
box = rounded_cut(box)
BPOS = (50, 190)
BSC = BW / (BC[2]-BC[0])
def bp(x, y): return (BPOS[0]+int((x-BC[0])*BSC), BPOS[1]+int((y-BC[1])*BSC))
PADS = [bp(2915, 408), bp(2915, 445), bp(2915, 488), bp(2915, 530)]  # P1..P4 top->bottom

esp_r = Image.open(ESP).transpose(Image.ROTATE_180)   # 4000x1848
EC = (75, 440, 3300, 1600)                            # board strip only
esp = esp_r.crop(EC)
EW = 1020; esp = esp.resize((EW, int(esp.size[1]*EW/esp.size[0])), Image.LANCZOS)
esp = rounded_cut(esp)
EPOS = (1300, 200)
ESC = EW / (EC[2]-EC[0])
def ep(x, y): return (EPOS[0]+int((x-EC[0])*ESC), EPOS[1]+int((y-EC[1])*ESC))
E_TX, E_RX, E_G = ep(1365,1455), ep(1440,1455), ep(1290,1455)
E_RST, E_G2     = ep(1490, 490), ep(3210, 500)

drop_shadow(canvas, box, BPOS); canvas.alpha_composite(box, BPOS)
drop_shadow(canvas, esp, EPOS); canvas.alpha_composite(esp, EPOS)
d = ImageDraw.Draw(canvas)

# ---------- wires ----------
def wire(p1, p2, color, off=-70):
    mx, my = (p1[0]+p2[0])/2, (p1[1]+p2[1])/2 + off
    pts = []
    for t in [i/40 for i in range(41)]:
        x = (1-t)**2*p1[0] + 2*(1-t)*t*mx + t**2*p2[0]
        y = (1-t)**2*p1[1] + 2*(1-t)*t*my + t**2*p2[1]
        pts.append((x, y))
    for w_, c in [(13, (0,0,0,140)), (8, color)]:
        d.line(pts, fill=c, width=w_, joint="curve")
    for p in (p1, p2):
        d.ellipse([p[0]-9, p[1]-9, p[0]+9, p[1]+9], fill=color, outline=(0,0,0), width=2)

wire(PADS[1], E_RX, C_TX)                 # green: box TX -> ESP32 RX (cross)
wire(PADS[2], E_TX, C_RX)                 # blue : box RX -> ESP32 TX (cross)
wire(PADS[0], E_G,  C_GND, off=-40)       # white: box GND (top pad)
wire(E_RST, E_G2, C_RSTJ, off=-45)        # yellow: RST -> far-end G (own pin)

# ---------- pin badges ----------
def badge(xy, txt, color, r=17):
    x, y = xy
    d.ellipse([x-r, y-r, x+r, y+r], fill=color, outline=(0,0,0), width=2)
    bb = d.textbbox((0,0), txt, font=F_BADGE)
    d.text((x-(bb[2]-bb[0])/2-bb[0], y-(bb[3]-bb[1])/2-bb[1]), txt, font=F_BADGE, fill=(10,10,10))

def tag(xy, txt, color):
    x, y = xy
    bb = d.textbbox((0,0), txt, font=F_BADGE)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]
    d.rounded_rectangle([x-8, y-6, x+tw+10, y+th+10], 7, fill=(0,0,0,190), outline=color, width=2)
    d.text((x, y), txt, font=F_BADGE, fill=color)

for i, p in enumerate(PADS):
    badge((p[0]-30, p[1]), f"P{i+1}", (255,80,80) if i==3 else (240,240,240))
badge((E_TX[0], E_TX[1]+32), "T", C_TX)
badge((E_RX[0], E_RX[1]+32), "R", C_RX)
badge((E_G[0],  E_G[1]+32),  "G", C_GND)
tag((E_RST[0]-108, E_RST[1]-14), "RST", C_RSTJ)
badge((E_RST[0], E_RST[1]), "", C_RSTJ, r=10)
tag((E_G2[0]+20, E_G2[1]-14), "GND", C_RSTJ)
badge((E_G2[0], E_G2[1]), "", C_RSTJ, r=10)

# ---------- magnifier callouts ----------
def magnify(src_img, src_box, center, r, ring=(200,200,200)):
    z = src_img.crop(src_box).resize((r*2, r*2), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (r*2, r*2), 0)
    ImageDraw.Draw(m).ellipse([0, 0, r*2-1, r*2-1], fill=255)
    z.putalpha(m)
    canvas.alpha_composite(z, (center[0]-r, center[1]-r))
    d.ellipse([center[0]-r, center[1]-r, center[0]+r, center[1]+r], outline=ring, width=4)

magnify(Image.open(BOX), (2820, 340, 3080, 600), (390, 760), 140)
d.line([bp(2925, 470), (390-140+40, 760-70)], fill=(200,200,200), width=2)
d.text((250, 920), "UCC33:  GND/TX/RX/3V3 (top->bottom), square=3V3", font=F_SM, fill=(220,220,220))

magnify(esp_r, (1180, 1330, 1520, 1560), (1900, 720), 110)
d.line([ep(1365, 1440), (1900-110+30, 720-50)], fill=(200,200,200), width=2)
d.text((1720, 850), "TX / RX / G corner", font=F_SM, fill=(220,220,220))

magnify(esp_r, (3080, 390, 3380, 650), (2220, 760), 80, ring=C_RSTJ)
d.line([ep(3210, 500), (2220-60, 760-60)], fill=C_RSTJ, width=2)
d.text((2090, 860), "far-end G (GND)", font=F_SM, fill=C_RSTJ)

# ---------- title ----------
d.rectangle([0, 0, W, 96], fill=(28,34,44))
d.text((40, 14), "UART CONSOLE WIRING — TV03M (WonderMedia)  <->  ESP32-S3-DevKitC-1", font=F_TITLE, fill=(240,240,240))
d.text((40, 62), "115200 8N1  |  3.3V logic  |  USB-C -> \"UART\" port on the ESP32", font=F_SUB, fill=C_DIM)

# ---------- connection key ----------
KY = 1020
d.rounded_rectangle([50, KY, 2350, 1300], 16, fill=(24,29,38), outline=(60,66,78), width=2)
d.text((80, KY+18), "CONNECTION KEY", font=F_HDR, fill=(240,240,240))
rows = [
    (C_GND, "white ", "box P1 (GND)", "ESP32 G (corner)  ", "common ground - top pad"),
    (C_TX,  "green ", "box P2 (TX) ", "ESP32 RX (GPIO44) ", "box TX -> bridge RX (cross)"),
    (C_RX,  "blue  ", "box P3 (RX) ", "ESP32 TX (GPIO43) ", "bridge TX -> box RX (cross)"),
    (C_RSTJ,"yellow", "ESP32 RST    ", "ESP32 G (far-end) ", "holds S3 in reset = passthrough (any G pin)"),
    ((255,80,80), "skip ", "box P4 (3V3)", "  — not connected —", "square pad = 3.3V rail, never to GND!"),
]
y = KY + 66
for col, wname, a, b, note in rows:
    d.rounded_rectangle([80, y, 116, y+30], 6, fill=col)
    d.text((140, y), f"{wname}   {a}  ->  {b}", font=F_TXT, fill=(235,235,235))
    d.text((1400, y), note, font=F_TXT, fill=C_DIM)
    y += 40

d.text((50, 1360), "tvbox-linux-hacks / wmbox  -  u-boot: setenv boot-method boot-nand-ota-normal; saveenv; reset",
       font=F_SM, fill=C_DIM)
d.text((1780, 1360), "silkscreen-verified GND/TX/RX/3V3 — swap TX/RX if console garbage",
       font=F_SM, fill=C_DIM)

canvas.convert("RGB").save(OUT, quality=92)
print("saved", OUT)
