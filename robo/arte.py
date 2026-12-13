# Robô das ilustrações: cria uma ilustração ÚNICA para cada notícia (SVG 1200x675),
# sem fotos de terceiros. A cena vem do assunto; céu, hora do dia, cores, enquadramento
# e detalhes variam pelo número da notícia e pelas palavras do título.
import math, random, re, zlib, unicodedata

W, H = 1200, 675
GROUND = 548


def sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join("%02x" % round(x + (y - x) * t) for x, y in zip(ca, cb))


# ---------------- paletas (hora do dia) ----------------
PALETAS = {
    "manha": dict(sky=("#6fb6f2", "#ffe7c7"), sun="#fff1b8", glow="#fff6d6", haze="#f6dcc0", far="#9bb7cf", mid="#7fa98a",
                  near="#5f8f5e", ground=("#d9c49a", "#c2a878"), light="#fff4d8", shade="#1d3557", tint=0.0, night=False),
    "dia": dict(sky=("#2f8fe6", "#bfe3fb"), sun="#ffe066", glow="#fff3b0", haze="#d6ecfa", far="#8fb3cf", mid="#6fa06a",
                near="#4f8a4f", ground=("#dcc79c", "#c4aa7a"), light="#ffffff", shade="#163a5f", tint=0.0, night=False),
    "dourado": dict(sky=("#f08a4b", "#ffd98a"), sun="#fff0a0", glow="#ffd27a", haze="#ffc58a", far="#c98f72", mid="#a8875a",
                    near="#7f7442", ground=("#e3b679", "#c9955a"), light="#ffe2a8", shade="#4a2c4f", tint=0.12, night=False),
    "entardecer": dict(sky=("#3b3d8f", "#f2937a"), sun="#ffd08a", glow="#ff9e7a", haze="#c98aa0", far="#6a5b8f", mid="#5d5a7a",
                       near="#48506a", ground=("#9a7a88", "#7a6272"), light="#ffcf9a", shade="#1f1d45", tint=0.28, night=False),
    "noite": dict(sky=("#0b1440", "#2c3a86"), sun="#f6f1d8", glow="#8fa0ff", haze="#34407e", far="#27306a", mid="#222a5c",
                  near="#1b2250", ground=("#2a2f5e", "#1d2148"), light="#ffd36b", shade="#070b26", tint=0.5, night=True),
}


class Arte:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.defs = []
        self.n = 0

    def uid(self, p="g"):
        self.n += 1
        return f"{p}{self.n}"

    def lin(self, stops, x1=0, y1=0, x2=0, y2=1):
        i = self.uid("l")
        st = "".join(f'<stop offset="{o}" stop-color="{c}"{f" stop-opacity={chr(34)}{a}{chr(34)}" if a is not None else ""}/>'
                     for o, c, a in [(s + (None,))[:3] for s in stops])
        self.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{st}</linearGradient>')
        return f"url(#{i})"

    def rad(self, stops, cx=0.5, cy=0.5, rr=0.5):
        i = self.uid("r")
        st = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        self.defs.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{rr}">{st}</radialGradient>')
        return f"url(#{i})"

    def u(self, a, b):
        return self.r.uniform(a, b)

    def ch(self, xs):
        return self.r.choice(xs)


# ---------------- elementos ----------------
def nuvem(A, x, y, s, cor, op=1.0):
    e = [(0, 0, 70, 26), (-44, 8, 44, 20), (40, -12, 48, 30), (64, 8, 40, 18), (-10, -18, 36, 24)]
    g = "".join(f'<ellipse cx="{x + dx * s:.0f}" cy="{y + dy * s:.0f}" rx="{rx * s:.0f}" ry="{ry * s:.0f}"/>' for dx, dy, rx, ry in e)
    base = f'<ellipse cx="{x:.0f}" cy="{y + 14 * s:.0f}" rx="{100 * s:.0f}" ry="{10 * s:.0f}" opacity=".35"/>'
    return f'<g fill="{cor}" opacity="{op}">{g}{base}</g>'


def carnauba(x, base, s, cor, cor2):
    tronco = f'<path d="M{x} {base} C{x + 6 * s} {base - 70 * s} {x - 8 * s} {base - 150 * s} {x + 6 * s} {base - 210 * s}" stroke="{cor}" stroke-width="{9 * s:.1f}" fill="none" stroke-linecap="round"/>'
    tx, ty = x + 6 * s, base - 210 * s
    folhas = ""
    for k, a in enumerate(range(-175, 0, 13)):
        r = math.radians(a)
        L = (70 + (k % 3) * 12) * s
        ex, ey = tx + math.cos(r) * L, ty + math.sin(r) * L * 0.8 + 18 * s
        mx, my = tx + math.cos(r) * L * 0.5, ty + math.sin(r) * L * 0.55 - 6 * s
        folhas += f'<path d="M{tx:.0f} {ty:.0f} Q{mx:.0f} {my:.0f} {ex:.0f} {ey:.0f}" stroke="{cor2 if k % 2 else cor}" stroke-width="{4.2 * s:.1f}" fill="none" stroke-linecap="round"/>'
    return tronco + folhas


def arvore(A, x, base, s, cor, luz):
    g = A.rad([(0, luz, 1), (1, cor, 1)], 0.35, 0.3, 0.75)
    return (f'<rect x="{x - 5 * s:.0f}" y="{base - 60 * s:.0f}" width="{10 * s:.0f}" height="{60 * s:.0f}" fill="#6b4a33"/>'
            f'<circle cx="{x:.0f}" cy="{base - 80 * s:.0f}" r="{42 * s:.0f}" fill="{g}"/>'
            f'<circle cx="{x - 30 * s:.0f}" cy="{base - 62 * s:.0f}" r="{28 * s:.0f}" fill="{g}"/>'
            f'<circle cx="{x + 30 * s:.0f}" cy="{base - 64 * s:.0f}" r="{30 * s:.0f}" fill="{g}"/>')


def casario(A, P, y0, x0, x1, escala=1.0, op=1.0):
    """Fileira de casas coloniais (fachadas coloridas, telhado de barro, portas e janelas altas)."""
    r = A.r
    cores = ["#f6e3c3", "#fdfaf2", "#cfe3ef", "#f4cbbd", "#fff0a6", "#d4e8cf", "#f0d6e6", "#e8dcc7", "#bfd8f0"]
    s, x, i = "", x0, 0
    while x < x1:
        w = r.randint(90, 150) * escala
        h = r.randint(70, 110) * escala
        wall = mix(r.choice(cores), P["shade"], P["tint"])
        roof = mix("#b9542b", P["shade"], P["tint"] * 0.8)
        y = y0 - h
        s += f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{wall}"/>'
        s += f'<path d="M{x - 5:.0f} {y:.0f} L{x + 8:.0f} {y - 18 * escala:.0f} H{x + w - 8:.0f} L{x + w + 5:.0f} {y:.0f}Z" fill="{roof}"/>'
        s += f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{5 * escala:.0f}" fill="{mix(wall, "#000000", .12)}"/>'
        s += f'<rect x="{x:.0f}" y="{y0 - 8 * escala:.0f}" width="{w:.0f}" height="{8 * escala:.0f}" fill="{mix(wall, "#000000", .18)}"/>'
        nj = max(2, int(w // (40 * escala)))
        for j in range(nj):
            wx = x + (j + 0.5) * w / nj - 9 * escala
            porta = j == nj // 2
            hh = (h * 0.62) if porta else (h * 0.36)
            wy = y0 - 8 * escala - hh if porta else y + h * 0.22
            lit = P["night"] and r.random() < 0.6
            cor = "#ffd36b" if lit else (mix("#3d5a73", P["shade"], P["tint"]) if not porta else mix("#6b4a33", P["shade"], P["tint"]))
            s += f'<rect x="{wx:.0f}" y="{wy:.0f}" width="{18 * escala:.0f}" height="{hh:.0f}" rx="{2 * escala:.0f}" fill="{cor}"/>'
            if lit:
                s += f'<rect x="{wx - 8:.0f}" y="{wy - 8:.0f}" width="{34 * escala:.0f}" height="{hh + 16:.0f}" rx="8" fill="#ffd36b" opacity=".18"/>'
            if not porta:
                sh = mix("#2f6f8f", P["shade"], P["tint"])
                s += f'<rect x="{wx - 5 * escala:.0f}" y="{wy:.0f}" width="{5 * escala:.0f}" height="{hh:.0f}" fill="{sh}"/><rect x="{wx + 18 * escala:.0f}" y="{wy:.0f}" width="{5 * escala:.0f}" height="{hh:.0f}" fill="{sh}"/>'
        x += w + r.randint(0, 4)
        i += 1
    return f'<g opacity="{op}">{s}</g>'


def igreja(A, P, cx, base, s):
    """Igreja colonial genérica (ilustração), duas torres e frontão."""
    F = mix("#fbf7ee", P["shade"], P["tint"])
    Sh = mix("#e7dcc9", P["shade"], P["tint"])
    Tr = mix("#d9c39a", P["shade"], P["tint"])
    Dk = mix("#5e4535", P["shade"], P["tint"] * 0.6)
    Gl = "#ffd36b" if P["night"] else mix("#7d98ad", P["shade"], P["tint"])

    def torre(x):
        return (f'<rect x="{x}" y="{base - 300 * s}" width="{70 * s}" height="{300 * s}" fill="{F}"/>'
                f'<rect x="{x + 52 * s}" y="{base - 300 * s}" width="{18 * s}" height="{300 * s}" fill="{Sh}"/>'
                f'<path d="M{x - 4 * s} {base - 300 * s} Q{x + 35 * s} {base - 372 * s} {x + 74 * s} {base - 300 * s}Z" fill="{F}" stroke="{Tr}" stroke-width="{3 * s}"/>'
                f'<rect x="{x - 6 * s}" y="{base - 306 * s}" width="{82 * s}" height="{12 * s}" fill="{Tr}"/>'
                f'<path d="M{x + 18 * s} {base - 220 * s} V{base - 252 * s} a{17 * s} {17 * s} 0 0 1 {34 * s} 0 V{base - 220 * s}Z" fill="{Dk}"/>'
                f'<rect x="{x - 4 * s}" y="{base - 200 * s}" width="{78 * s}" height="{8 * s}" fill="{Tr}"/>'
                f'<rect x="{x + 26 * s}" y="{base - 160 * s}" width="{18 * s}" height="{30 * s}" rx="{3 * s}" fill="{Gl}"/>')
    x0 = cx - 150 * s
    g = torre(x0) + torre(cx + 80 * s)
    g += (f'<rect x="{cx - 80 * s}" y="{base - 240 * s}" width="{160 * s}" height="{240 * s}" fill="{F}"/>'
          f'<path d="M{cx - 92 * s} {base - 236 * s} L{cx} {base - 318 * s} L{cx + 92 * s} {base - 236 * s}Z" fill="{F}" stroke="{Tr}" stroke-width="{5 * s}" stroke-linejoin="round"/>'
          f'<path d="M{cx} {base - 352 * s} V{base - 318 * s} M{cx - 13 * s} {base - 340 * s} H{cx + 13 * s}" stroke="{Dk}" stroke-width="{5 * s}" stroke-linecap="round"/>'
          f'<circle cx="{cx}" cy="{base - 262 * s}" r="{17 * s}" fill="{Gl}" stroke="{Tr}" stroke-width="{4 * s}"/>'
          f'<rect x="{cx - 84 * s}" y="{base - 200 * s}" width="{168 * s}" height="{8 * s}" fill="{Tr}"/>'
          f'<path d="M{cx - 28 * s} {base} V{base - 96 * s} a{28 * s} {28 * s} 0 0 1 {56 * s} 0 V{base}Z" fill="{Dk}"/>'
          + "".join(f'<rect x="{cx + dx * s - 11 * s}" y="{base - 170 * s}" width="{22 * s}" height="{40 * s}" rx="{4 * s}" fill="{Gl}"/>' for dx in (-52, 52)))
    if P["night"]:
        g = f'<ellipse cx="{cx}" cy="{base}" rx="{260 * s}" ry="{60 * s}" fill="#ffd36b" opacity=".16"/>' + g
    return g


def pessoa(x, base, s, cor, cab=None):
    cab = cab or cor
    return (f'<circle cx="{x}" cy="{base - 62 * s}" r="{9 * s}" fill="{cab}"/>'
            f'<path d="M{x - 13 * s} {base} L{x - 11 * s} {base - 30 * s} Q{x - 14 * s} {base - 50 * s} {x} {base - 51 * s} Q{x + 14 * s} {base - 50 * s} {x + 11 * s} {base - 30 * s} L{x + 13 * s} {base}Z" fill="{cor}"/>')


def poste(x, base, s, P):
    luz = ""
    if P["night"]:
        luz = f'<circle cx="{x}" cy="{base - 120 * s}" r="{50 * s}" fill="#ffd36b" opacity=".18"/>'
    return luz + (f'<rect x="{x - 3 * s}" y="{base - 120 * s}" width="{6 * s}" height="{120 * s}" fill="#2f3542"/>'
                  f'<path d="M{x - 14 * s} {base - 118 * s} h{28 * s} l{-6 * s} {-16 * s} h{-16 * s}Z" fill="{"#ffe39a" if P["night"] else "#2f3542"}"/>')


def sombra(cx, base, rx, P, op=0.25):
    return f'<ellipse cx="{cx}" cy="{base + 4}" rx="{rx}" ry="{rx * 0.12:.0f}" fill="{P["shade"]}" opacity="{op}"/>'


# ---------------- cenas (primeiro plano) ----------------
def c_escola(A, P, x, b, kw):
    s = ""
    wall = mix("#fff6e5", P["shade"], P["tint"])
    s += sombra(x, b, 300, P)
    s += f'<rect x="{x - 270}" y="{b - 210}" width="540" height="210" fill="{wall}"/>'
    s += f'<rect x="{x - 280}" y="{b - 226}" width="560" height="22" fill="{mix("#1d4f8a", P["shade"], P["tint"])}"/>'
    s += f'<rect x="{x - 280}" y="{b - 232}" width="560" height="8" fill="#f5c542"/>'
    for j in range(6):
        wx = x - 240 + j * 84
        if j in (2, 3):
            continue
        s += f'<rect x="{wx}" y="{b - 170}" width="56" height="64" rx="4" fill="{"#ffd36b" if P["night"] else mix("#8fc3ea", P["shade"], P["tint"])}"/><rect x="{wx + 26}" y="{b - 170}" width="4" height="64" fill="{wall}"/>'
    s += f'<rect x="{x - 46}" y="{b - 120}" width="92" height="120" rx="4" fill="{mix("#2f5d8a", P["shade"], P["tint"])}"/><rect x="{x - 2}" y="{b - 120}" width="4" height="120" fill="{wall}"/>'
    s += f'<rect x="{x + 300}" y="{b - 300}" width="6" height="300" fill="#9aa3ad"/>'
    s += f'<path d="M{x + 306} {b - 296} q40 -14 80 0 q-40 14 -80 34Z" fill="#0a8a3a"/><path d="M{x + 330} {b - 286} l18 -8 l18 8 l-18 8z" fill="#f5c542"/>'
    # livros + capelo
    bx, by = x - 330, b
    cores = ["#d7261e", "#f5c542", "#1d4f8a", "#0a8a3a", "#6a3fb5"]
    for k in range(4):
        s += f'<rect x="{bx - 80 + k * 6}" y="{by - 26 * (k + 1)}" width="170" height="24" rx="3" fill="{cores[(k + A.r.randint(0, 4)) % 5]}"/><rect x="{bx + 70 + k * 6}" y="{by - 26 * (k + 1) + 3}" width="14" height="18" fill="#fff" opacity=".85"/>'
    if "universit" in kw or "bolsa" in kw or "formatura" in kw or "faculdade" in kw:
        cy = by - 120
        s += f'<path d="M{bx - 90} {cy} L{bx + 5} {cy - 38} L{bx + 100} {cy} L{bx + 5} {cy + 34}Z" fill="#182235"/><path d="M{bx - 40} {cy + 16} V{cy + 48} Q{bx + 5} {cy + 70} {bx + 50} {cy + 48} V{cy + 16}" fill="#22304a"/><path d="M{bx + 5} {cy} L{bx + 82} {cy + 14} V{cy + 52}" stroke="#f5c542" stroke-width="4" fill="none"/><circle cx="{bx + 82}" cy="{cy + 56}" r="7" fill="#f5c542"/>'
    else:
        s += f'<g transform="translate({bx + 10} {by - 150}) rotate(-12)"><rect width="90" height="16" rx="3" fill="#f5c542"/><path d="M90 0 l26 8 l-26 8z" fill="#f2d5a0"/><path d="M110 6 l6 2 l-6 2z" fill="#333"/><rect width="14" height="16" fill="#e98aa0"/></g>'
    for k in range(5):
        s += pessoa(x - 160 + k * 70 + A.u(-10, 10), b + 30, 1.0 + A.u(-0.1, 0.1), mix(A.ch(["#1d4f8a", "#d7261e", "#0a8a3a", "#f5a623", "#6a3fb5"]), P["shade"], P["tint"]), "#3a2a20")
    return s


def c_camara(A, P, x, b, kw):
    s = sombra(x, b, 320, P)
    F = mix("#f7f3ea", P["shade"], P["tint"])
    Sh = mix("#dccfb8", P["shade"], P["tint"])
    s += f'<rect x="{x - 300}" y="{b - 40}" width="600" height="40" fill="{Sh}"/>'
    s += f'<rect x="{x - 280}" y="{b - 250}" width="560" height="210" fill="{F}"/>'
    s += f'<path d="M{x - 310} {b - 250} L{x} {b - 340} L{x + 310} {b - 250}Z" fill="{F}" stroke="{Sh}" stroke-width="6"/>'
    s += f'<circle cx="{x}" cy="{b - 285}" r="22" fill="#f5c542" stroke="{Sh}" stroke-width="5"/>'
    for j in range(7):
        cx = x - 240 + j * 80
        s += f'<rect x="{cx - 14}" y="{b - 240}" width="28" height="200" fill="{mix(F, "#ffffff", .5)}"/><rect x="{cx + 6}" y="{b - 240}" width="8" height="200" fill="{Sh}"/>'
    s += f'<rect x="{x - 36}" y="{b - 130}" width="72" height="90" rx="4" fill="{mix("#5e4535", P["shade"], P["tint"] * .6)}"/>'
    for dx, cor in ((-380, "#0a8a3a"), (-340, "#1d4f8a"), (340, "#f5c542")):
        s += f'<rect x="{x + dx}" y="{b - 330}" width="5" height="330" fill="#9aa3ad"/><path d="M{x + dx + 5} {b - 326} q34 -10 68 0 v40 q-34 -10 -68 0z" fill="{cor}"/>'
    # púlpito com microfone
    px = x + 200
    s += f'<path d="M{px - 60} {b + 40} L{px - 48} {b - 60} H{px + 48} L{px + 60} {b + 40}Z" fill="{mix("#1d4f8a", P["shade"], P["tint"])}"/><rect x="{px - 66}" y="{b - 72}" width="132" height="16" rx="4" fill="#f5c542"/>'
    s += f'<path d="M{px} {b - 72} Q{px - 6} {b - 110} {px - 24} {b - 124}" stroke="#333" stroke-width="5" fill="none"/><ellipse cx="{px - 28}" cy="{b - 130}" rx="10" ry="14" fill="#222"/>'
    return s


def c_justica(A, P, x, b, kw):
    s = c_camara(A, P, x - 60, b, kw).split("<path d=\"M" + str(x + 140))[0]
    # balança grande
    bx, by = x + 300, b - 40
    g = "#f5c542"
    s += f'<rect x="{bx - 6}" y="{by - 250}" width="12" height="250" fill="{g}"/><rect x="{bx - 60}" y="{by - 8}" width="120" height="16" rx="6" fill="{g}"/>'
    s += f'<rect x="{bx - 130}" y="{by - 240}" width="260" height="10" rx="5" fill="{g}" transform="rotate(-6 {bx} {by - 235})"/><circle cx="{bx}" cy="{by - 252}" r="14" fill="{g}"/>'
    for dx, dy in ((-122, -220), (118, -248)):
        s += f'<path d="M{bx + dx} {by + dy} l-34 80 M{bx + dx} {by + dy} l34 80" stroke="{g}" stroke-width="3"/><path d="M{bx + dx - 46} {by + dy + 80} h92 q-46 40 -92 0z" fill="{g}"/>'
    # martelo
    s += f'<g transform="translate({x - 420} {b - 40}) rotate(-25)"><rect x="-70" y="-22" width="90" height="44" rx="10" fill="#7a4a2a"/><rect x="-40" y="-26" width="12" height="52" fill="#f5c542"/><rect x="10" y="-7" width="130" height="14" rx="7" fill="#8a5a36"/></g><rect x="{x - 480}" y="{b - 4}" width="120" height="18" rx="6" fill="#6b4024"/>'
    return s


def c_policia(A, P, x, b, kw):
    s = sombra(x, b, 260, P, 0.35)
    cx, cy = x - 230, b - 150
    branco = mix("#ffffff", P["shade"], P["tint"] * 0.7)
    s += f'<g transform="translate({cx} {cy}) scale(2.2)">'
    s += f'<path d="M10 62 Q12 40 40 38 L70 22 H130 L160 38 Q186 40 188 62 Z" fill="{branco}" stroke="#c9ced6" stroke-width="2"/><rect x="10" y="50" width="178" height="10" fill="#1d4ed8"/><rect x="10" y="44" width="178" height="5" fill="#f5c542"/>'
    s += f'<path d="M78 26 H124 L146 38 H64 Z" fill="#9cc7ea"/><rect x="86" y="12" width="15" height="9" rx="2" fill="#d7261e"/><rect x="101" y="12" width="15" height="9" rx="2" fill="#2563eb"/>'
    s += '<circle cx="50" cy="64" r="14" fill="#1f2937"/><circle cx="50" cy="64" r="6" fill="#9ca3af"/><circle cx="150" cy="64" r="14" fill="#1f2937"/><circle cx="150" cy="64" r="6" fill="#9ca3af"/></g>'
    lx, ly = cx + 2.2 * 100, cy + 2.2 * 16
    s += f'<circle cx="{lx - 16}" cy="{ly}" r="90" fill="#d7261e" opacity=".22"/><circle cx="{lx + 16}" cy="{ly}" r="90" fill="#2563eb" opacity=".22"/>'
    for k in range(3):
        kx = x + 160 + k * 90
        s += f'<path d="M{kx - 22} {b} L{kx} {b - 70} L{kx + 22} {b}Z" fill="#ff7a1a"/><rect x="{kx - 14}" y="{b - 44}" width="28" height="9" fill="#fff"/><rect x="{kx - 30}" y="{b - 4}" width="60" height="8" rx="3" fill="#333"/>'
    s += f'<rect x="{x + 120}" y="{b - 120}" width="320" height="14" fill="#f5c542" transform="rotate(-4 {x + 280} {b - 113})"/>' + "".join(
        f'<rect x="{x + 130 + k * 40}" y="{b - 122 - k * 2.6:.0f}" width="20" height="14" fill="#111" transform="rotate(-4 {x + 280} {b - 113})"/>' for k in range(8))
    return s


def c_praca(A, P, x, b, kw):
    s = ""
    for k in range(-2, 3):
        s += arvore(A, x + k * 230 + A.u(-20, 20), b - 10, 1.4 + A.u(-0.2, 0.2), mix("#3f7f3a", P["shade"], P["tint"]), mix("#8cc56a", P["shade"], P["tint"]))
    # coreto
    F = mix("#fbf7ee", P["shade"], P["tint"])
    s += sombra(x, b, 170, P)
    s += f'<rect x="{x - 140}" y="{b - 40}" width="280" height="40" fill="{mix("#d9c39a", P["shade"], P["tint"])}"/>'
    for dx in (-120, -60, 0, 60, 120):
        s += f'<rect x="{x + dx - 5}" y="{b - 170}" width="10" height="130" fill="{F}"/>'
    s += f'<path d="M{x - 160} {b - 168} Q{x} {b - 270} {x + 160} {b - 168}Z" fill="{mix("#c4572e", P["shade"], P["tint"])}"/><rect x="{x - 160}" y="{b - 174}" width="320" height="12" fill="{F}"/><circle cx="{x}" cy="{b - 238}" r="9" fill="#f5c542"/>'
    s += f'<rect x="{x - 140}" y="{b - 70}" width="280" height="6" fill="{F}"/>' + "".join(f'<rect x="{x - 135 + k * 18}" y="{b - 66}" width="4" height="26" fill="{F}"/>' for k in range(16))
    for dx in (-330, 330):
        s += f'<rect x="{x + dx - 70}" y="{b - 34}" width="140" height="10" rx="3" fill="#7a4a2a"/><rect x="{x + dx - 70}" y="{b - 56}" width="140" height="8" rx="3" fill="#7a4a2a"/><rect x="{x + dx - 60}" y="{b - 24}" width="8" height="24" fill="#333"/><rect x="{x + dx + 52}" y="{b - 24}" width="8" height="24" fill="#333"/>'
    s += poste(x - 230, b, 1.3, P) + poste(x + 230, b, 1.3, P)
    for k in range(4):
        s += pessoa(x - 460 + k * 300 + A.u(-30, 30), b + 40, 1.1, mix(A.ch(["#1d4f8a", "#d7261e", "#0a8a3a", "#f5a623"]), P["shade"], P["tint"]), "#3a2a20")
    return s


def c_obra(A, P, x, b, kw):
    s = ""
    # prédio em estrutura
    bx = x + 60
    s += sombra(bx, b, 230, P)
    cinza = mix("#b8c0c8", P["shade"], P["tint"])
    for k in range(5):
        y = b - 60 * (k + 1)
        s += f'<rect x="{bx - 200}" y="{y}" width="400" height="10" fill="{cinza}"/>'
    for dx in (-200, -100, 0, 100, 190):
        s += f'<rect x="{bx + dx}" y="{b - 300}" width="10" height="300" fill="{cinza}"/>'
    s += f'<rect x="{bx - 200}" y="{b - 120}" width="400" height="120" fill="{mix("#c9784a", P["shade"], P["tint"])}"/>' + "".join(
        f'<rect x="{bx - 200 + (k % 10) * 40 + (20 if (k // 10) % 2 else 0)}" y="{b - 120 + (k // 10) * 20}" width="38" height="18" fill="none" stroke="{mix("#a8603a", P["shade"], P["tint"])}" stroke-width="2"/>' for k in range(60))
    # andaime
    s += "".join(f'<path d="M{bx + 210} {b - k * 50} l60 -50" stroke="#f5a623" stroke-width="5"/>' for k in range(6)) + f'<rect x="{bx + 206}" y="{b - 300}" width="8" height="300" fill="#f5a623"/><rect x="{bx + 266}" y="{b - 300}" width="8" height="300" fill="#f5a623"/>'
    # guindaste
    gx = x - 330
    am = "#f5c542"
    s += f'<rect x="{gx - 10}" y="{b - 420}" width="20" height="420" fill="{am}"/>' + "".join(f'<path d="M{gx - 10} {b - k * 30} l20 -30 M{gx + 10} {b - k * 30} l-20 -30" stroke="#c9a12a" stroke-width="3"/>' for k in range(14))
    s += f'<rect x="{gx - 90}" y="{b - 430}" width="560" height="16" fill="{am}"/><rect x="{gx - 120}" y="{b - 440}" width="60" height="34" fill="#666"/><path d="M{gx} {b - 430} L{gx} {b - 480} L{gx + 300} {b - 430}" stroke="{am}" stroke-width="4" fill="none"/>'
    hx = gx + A.r.randint(280, 420)
    s += f'<path d="M{hx} {b - 414} V{b - 300}" stroke="#333" stroke-width="3"/><rect x="{hx - 50}" y="{b - 300}" width="100" height="26" fill="{mix("#c9784a", P["shade"], P["tint"])}"/>'
    for k in range(4):
        kx = x - 160 + k * 120
        s += f'<path d="M{kx - 18} {b + 40} L{kx} {b - 20} L{kx + 18} {b + 40}Z" fill="#ff7a1a"/><rect x="{kx - 11}" y="{b + 6}" width="22" height="8" fill="#fff"/>'
    s += f'<g transform="translate({x + 330} {b + 10})"><rect x="0" y="-60" width="150" height="60" rx="8" fill="#f5a623"/><rect x="20" y="-100" width="70" height="44" rx="6" fill="#f5a623"/><rect x="30" y="-94" width="50" height="30" fill="#9cc7ea"/><circle cx="34" cy="2" r="22" fill="#333"/><circle cx="118" cy="2" r="22" fill="#333"/><path d="M150 -40 l70 -50 l30 10" stroke="#e08f10" stroke-width="12" fill="none"/><path d="M240 -86 l30 10 l-10 40 l-40 -10z" fill="#e08f10"/></g>'
    return s


def c_moradia(A, P, x, b, kw):
    s = ""
    cores = ["#f6e3c3", "#cfe3ef", "#f4cbbd", "#d4e8cf", "#fff0a6", "#e8dcc7"]
    for k in range(5):
        hx = x - 520 + k * 230 + A.u(-10, 10)
        sc = 1.0 + (0.15 if k == 2 else 0)
        w, h = 180 * sc, 120 * sc
        wall = mix(cores[(k + A.r.randint(0, 5)) % 6], P["shade"], P["tint"])
        s += sombra(hx + w / 2, b, w * 0.6, P, 0.2)
        s += f'<rect x="{hx:.0f}" y="{b - h:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{wall}"/><path d="M{hx - 14:.0f} {b - h:.0f} L{hx + w / 2:.0f} {b - h - 70 * sc:.0f} L{hx + w + 14:.0f} {b - h:.0f}Z" fill="{mix("#b9542b", P["shade"], P["tint"])}"/>'
        s += f'<rect x="{hx + w * 0.4:.0f}" y="{b - h * 0.62:.0f}" width="{w * 0.2:.0f}" height="{h * 0.62:.0f}" fill="{mix("#6b4a33", P["shade"], P["tint"])}"/>'
        for wx in (hx + w * 0.1, hx + w * 0.7):
            s += f'<rect x="{wx:.0f}" y="{b - h * 0.7:.0f}" width="{w * 0.2:.0f}" height="{h * 0.3:.0f}" fill="{"#ffd36b" if P["night"] else mix("#8fc3ea", P["shade"], P["tint"])}"/>'
    # chave dourada
    s += f'<g transform="translate({x + 250} {b - 300}) rotate(-20)"><circle r="46" fill="none" stroke="#f5c542" stroke-width="18"/><rect x="40" y="-9" width="170" height="18" rx="6" fill="#f5c542"/><rect x="170" y="9" width="16" height="30" fill="#f5c542"/><rect x="140" y="9" width="16" height="22" fill="#f5c542"/></g>'
    return s


def c_estrada(A, P, x, b, kw):
    hz = b - 190
    asf = mix("#4a505c", P["shade"], P["tint"] * 0.5)
    s = f'<path d="M{x - 40} {hz} L{x + 40} {hz} L{x + 520} {H} L{x - 520} {H}Z" fill="{asf}"/>'
    s += f'<path d="M{x - 40} {hz} L{x - 520} {H} M{x + 40} {hz} L{x + 520} {H}" stroke="#f2f2f2" stroke-width="8"/>'
    for k in range(7):
        t0, t1 = (k / 7) ** 1.7, ((k + 0.5) / 7) ** 1.7
        y0, y1 = hz + (H - hz) * t0, hz + (H - hz) * t1
        w0, w1 = 3 + 14 * t0, 3 + 14 * t1
        s += f'<path d="M{x - w0} {y0:.0f} L{x + w0} {y0:.0f} L{x + w1} {y1:.0f} L{x - w1} {y1:.0f}Z" fill="#f5c542"/>'
    # placa verde
    px = x + 380
    s += f'<rect x="{px - 6}" y="{b - 240}" width="12" height="240" fill="#9aa3ad"/><rect x="{px - 110}" y="{b - 300}" width="220" height="90" rx="10" fill="#0f7a3a" stroke="#fff" stroke-width="5"/><path d="M{px + 60} {b - 255} l30 0 m-12 -14 l12 14 l-12 14" stroke="#fff" stroke-width="6" fill="none"/><rect x="{px - 86}" y="{b - 270}" width="120" height="10" rx="4" fill="#fff"/><rect x="{px - 86}" y="{b - 250}" width="90" height="10" rx="4" fill="#fff"/>'
    if any(k in kw for k in ("onibus", "transporte", "viagem", "rodoviaria")):
        s += f'<g transform="translate({x - 300} {b - 40})"><rect x="0" y="-110" width="280" height="110" rx="16" fill="#1d4f8a"/><rect x="0" y="-40" width="280" height="12" fill="#f5c542"/>' + "".join(f'<rect x="{16 + k * 52}" y="-96" width="42" height="40" rx="4" fill="#9cc7ea"/>' for k in range(5)) + '<circle cx="56" cy="2" r="22" fill="#222"/><circle cx="224" cy="2" r="22" fill="#222"/></g>'
    else:
        s += carnauba(x - 420, b + 60, 1.25, mix("#4f6f3a", P["shade"], P["tint"]), mix("#6f8f4a", P["shade"], P["tint"]))
    return s


def c_agua(A, P, x, b, kw):
    s = ""
    agua = A.lin([(0, mix("#4fb2e8", P["shade"], P["tint"])), (1, mix("#1a6fae", P["shade"], P["tint"]))])
    s += f'<path d="M{x - 700} {b - 70} Q{x} {b - 110} {x + 700} {b - 70} V{H} H{x - 700}Z" fill="{agua}"/>'
    for k in range(9):
        wy = b - 40 + k * 16
        ox = A.u(-300, 300)
        s += f'<path d="M{x + ox - 120} {wy} q30 -8 60 0 t60 0" stroke="#ffffff" stroke-width="3" fill="none" opacity=".45"/>'
    s += f'<ellipse cx="{x + 260}" cy="{b - 30}" rx="140" ry="8" fill="{P["glow"]}" opacity=".5"/>'
    # caixa d'água / torre
    tx = x - 360
    s += f'<rect x="{tx - 8}" y="{b - 330}" width="16" height="260" fill="#9aa3ad"/><rect x="{tx - 70}" y="{b - 330}" width="16" height="260" fill="#9aa3ad" transform="rotate(8 {tx - 62} {b - 200})"/><rect x="{tx + 54}" y="{b - 330}" width="16" height="260" fill="#9aa3ad" transform="rotate(-8 {tx + 62} {b - 200})"/>'
    s += f'<rect x="{tx - 90}" y="{b - 430}" width="180" height="110" rx="14" fill="{mix("#e8eef3", P["shade"], P["tint"])}"/><path d="M{tx - 100} {b - 430} L{tx} {b - 480} L{tx + 100} {b - 430}Z" fill="{mix("#1d4f8a", P["shade"], P["tint"])}"/><path d="M{tx - 30} {b - 375} q30 -40 60 0 q-30 34 -60 0" fill="#4fb2e8"/>'
    s += f'<g transform="translate({x + 330} {b - 210})"><path d="M0 0 C-60 80 -60 150 0 150 C60 150 60 80 0 0Z" fill="#4fb2e8" stroke="#fff" stroke-width="6"/><ellipse cx="-18" cy="100" rx="12" ry="22" fill="#fff" opacity=".6"/></g>'
    return s


def c_saude(A, P, x, b, kw):
    s = sombra(x, b, 300, P)
    wall = mix("#ffffff", P["shade"], P["tint"])
    s += f'<rect x="{x - 260}" y="{b - 260}" width="520" height="260" fill="{wall}"/><rect x="{x - 270}" y="{b - 276}" width="540" height="20" fill="{mix("#0f8a5f", P["shade"], P["tint"])}"/>'
    for r_ in range(2):
        for j in range(6):
            s += f'<rect x="{x - 236 + j * 80}" y="{b - 236 + r_ * 80}" width="52" height="50" rx="4" fill="{"#ffd36b" if P["night"] and (j + r_) % 2 else mix("#9fd6f0", P["shade"], P["tint"])}"/>'
    s += f'<rect x="{x - 60}" y="{b - 90}" width="120" height="90" fill="{mix("#9fd6f0", P["shade"], P["tint"])}"/><rect x="{x - 2}" y="{b - 90}" width="4" height="90" fill="{wall}"/>'
    s += f'<g transform="translate({x} {b - 330})"><circle r="56" fill="#fff" stroke="#0f8a5f" stroke-width="8"/><rect x="-14" y="-40" width="28" height="80" fill="#d7261e"/><rect x="-40" y="-14" width="80" height="28" fill="#d7261e"/></g>'
    s += f'<path d="M{x - 600} {b + 70} H{x - 380} l30 -60 l40 110 l36 -150 l34 100 H{x - 120}" stroke="#d7261e" stroke-width="8" fill="none" stroke-linejoin="round" opacity=".9"/>'
    s += f'<g transform="translate({x + 300} {b - 10})"><rect x="0" y="-120" width="250" height="120" rx="12" fill="#fff" stroke="#d0d6de" stroke-width="3"/><rect x="170" y="-150" width="80" height="40" rx="8" fill="#fff"/><rect x="0" y="-60" width="250" height="14" fill="#d7261e"/><rect x="60" y="-108" width="14" height="40" fill="#d7261e"/><rect x="47" y="-95" width="40" height="14" fill="#d7261e"/><rect x="188" y="-142" width="44" height="22" fill="#9cc7ea"/><circle cx="56" cy="2" r="22" fill="#222"/><circle cx="200" cy="2" r="22" fill="#222"/><rect x="110" y="-166" width="30" height="14" rx="4" fill="#d7261e"/></g>'
    return s


def c_palco(A, P, x, b, kw):
    s = ""
    s += f'<rect x="{x - 360}" y="{b - 70}" width="720" height="70" fill="#1b1b2b"/><rect x="{x - 380}" y="{b - 380}" width="18" height="380" fill="#444"/><rect x="{x + 362}" y="{b - 380}" width="18" height="380" fill="#444"/><rect x="{x - 380}" y="{b - 390}" width="760" height="22" fill="#555"/>'
    cores = ["#ff3d7f", "#3ddcff", "#f5c542", "#9b5cff", "#30e07a"]
    for k in range(6):
        lx = x - 320 + k * 128
        c = cores[(k + A.r.randint(0, 4)) % 5]
        ang = A.u(-25, 25)
        s += f'<path d="M{lx} {b - 368} L{lx - 140 + ang * 4} {b - 70} H{lx + 140 + ang * 4}Z" fill="{c}" opacity=".22"/><rect x="{lx - 14}" y="{b - 372}" width="28" height="22" rx="4" fill="#222"/>'
    s += f'<circle cx="{x}" cy="{b - 160}" r="60" fill="#f5c542" opacity=".25"/>'
    s += pessoa(x, b - 70, 1.9, "#111", "#111") + f'<rect x="{x + 18}" y="{b - 170}" width="6" height="40" fill="#333" transform="rotate(30 {x + 20} {b - 150})"/>'
    for k in range(26):
        s += pessoa(x - 600 + k * 48 + A.u(-8, 8), H + 20, 1.6 + A.u(-0.2, 0.2), "#0d1026", "#0d1026")
    for k in range(10):
        hx = x - 560 + k * 120 + A.u(-20, 20)
        s += f'<path d="M{hx} {H - 80} l{A.u(-10, 10):.0f} -50" stroke="#0d1026" stroke-width="9" stroke-linecap="round"/>'
    return s


def c_patrimonio(A, P, x, b, kw):
    return igreja(A, P, x, b, 1.15) + casario(A, P, b, x - 700, x - 220, 1.3) + casario(A, P, b, x + 230, x + 700, 1.3) + poste(x - 260, b + 40, 1.4, P) + poste(x + 260, b + 40, 1.4, P)


def c_esporte(A, P, x, b, kw):
    s = ""
    gram = A.lin([(0, mix("#3fae4f", P["shade"], P["tint"])), (1, mix("#1f7a33", P["shade"], P["tint"]))])
    s += f'<path d="M{x - 700} {b - 120} H{x + 700} V{H} H{x - 700}Z" fill="{gram}"/>'
    for k in range(6):
        s += f'<path d="M{x - 700 + k * 260} {b - 120} l-120 {H - b + 120}" stroke="#ffffff" stroke-width="40" opacity=".05"/>'
    s += f'<path d="M{x - 700} {b - 40} H{x + 700}" stroke="#fff" stroke-width="5" opacity=".8"/><ellipse cx="{x}" cy="{b + 20}" rx="240" ry="50" stroke="#fff" stroke-width="5" fill="none" opacity=".8"/>'
    gx = x + 320
    s += f'<path d="M{gx - 160} {b - 30} V{b - 230} H{gx + 160} V{b - 30}" stroke="#fff" stroke-width="12" fill="none"/>' + "".join(
        f'<path d="M{gx - 160 + k * 20} {b - 230} l-10 200" stroke="#fff" stroke-width="2" opacity=".5"/>' for k in range(17))
    bx, by = x - 200, b + 40
    s += f'<circle cx="{bx}" cy="{by}" r="58" fill="#fff" stroke="#222" stroke-width="3"/><path d="M{bx} {by - 22} l21 15 l-8 25 h-26 l-8 -25z" fill="#222"/><path d="M{bx} {by - 22} V{by - 58} M{bx + 21} {by - 7} L{bx + 55} {by - 18} M{bx + 13} {by + 18} L{bx + 32} {by + 48} M{bx - 13} {by + 18} L{bx - 32} {by + 48} M{bx - 21} {by - 7} L{bx - 55} {by - 18}" stroke="#222" stroke-width="3"/>'
    s += f'<path d="M{bx - 160} {by + 10} q-60 -4 -120 10 M{bx - 150} {by + 30} q-70 0 -130 18" stroke="#fff" stroke-width="6" opacity=".5" fill="none"/>'
    return s


def c_xadrez(A, P, x, b, kw):
    s = ""
    hz = b - 230
    n = 8
    for i in range(n):
        for j in range(n):
            def pt(u, v):
                yy = hz + (H + 60 - hz) * ((v / n) ** 1.25)
                half = 140 + 520 * ((v / n) ** 1.25)
                return x + (u / n - 0.5) * 2 * half, yy
            p = [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]
            c = "#f4e6c8" if (i + j) % 2 == 0 else "#7a4a2a"
            s += f'<path d="M{p[0][0]:.0f} {p[0][1]:.0f} L{p[1][0]:.0f} {p[1][1]:.0f} L{p[2][0]:.0f} {p[2][1]:.0f} L{p[3][0]:.0f} {p[3][1]:.0f}Z" fill="{mix(c, P["shade"], P["tint"] * .6)}"/>'

    def rei(px, py, sc, cor, bord):
        return (f'<g transform="translate({px} {py}) scale({sc})"><path d="M-46 0 h92 l-10 -22 h-72z" fill="{cor}" stroke="{bord}" stroke-width="3"/>'
                f'<path d="M-34 -22 C-30 -80 -20 -110 -26 -130 H26 C20 -110 30 -80 34 -22Z" fill="{cor}" stroke="{bord}" stroke-width="3"/>'
                f'<rect x="-36" y="-142" width="72" height="14" rx="5" fill="{cor}" stroke="{bord}" stroke-width="3"/><path d="M-22 -142 L-16 -176 H16 L22 -142Z" fill="{cor}" stroke="{bord}" stroke-width="3"/>'
                f'<path d="M0 -176 V-210 M-14 -196 H14" stroke="{bord}" stroke-width="7" stroke-linecap="round"/></g>')

    def cavalo(px, py, sc, cor, bord):
        return (f'<g transform="translate({px} {py}) scale({sc})"><path d="M-46 0 h92 l-10 -22 h-72z" fill="{cor}" stroke="{bord}" stroke-width="3"/>'
                f'<path d="M-30 -22 C-34 -70 -10 -90 -28 -120 C-40 -140 -10 -168 20 -160 C40 -150 54 -126 56 -100 L30 -96 C20 -94 14 -84 24 -70 C34 -54 36 -40 32 -22Z" fill="{cor}" stroke="{bord}" stroke-width="3"/>'
                f'<circle cx="8" cy="-136" r="5" fill="{bord}"/></g>')
    s += rei(x - 120, b + 60, 1.5, "#fbf7ee", "#8a7a5a") + cavalo(x + 170, b + 40, 1.35, "#1b1b2b", "#000") + rei(x + 420, b - 60, 0.9, "#1b1b2b", "#000")
    s += f'<g transform="translate({x - 420} {b - 20}) rotate(-70)">{rei(0, 0, 0.9, "#1b1b2b", "#000")}</g>'
    return s


def c_comercio(A, P, x, b, kw):
    s = ""
    cores = [("#d7261e", "#fff"), ("#1d4f8a", "#fff"), ("#0a8a3a", "#fff"), ("#f5a623", "#fff")]
    for k in range(4):
        sx = x - 560 + k * 290
        ca, cb = cores[(k + A.r.randint(0, 3)) % 4]
        wall = mix(A.ch(["#f6e3c3", "#fdfaf2", "#cfe3ef", "#f4cbbd"]), P["shade"], P["tint"])
        s += f'<rect x="{sx}" y="{b - 230}" width="270" height="230" fill="{wall}"/><rect x="{sx + 20}" y="{b - 150}" width="230" height="150" fill="{"#ffd36b" if P["night"] else mix("#bfe0f2", P["shade"], P["tint"])}"/>'
        s += "".join(f'<path d="M{sx + j * 30} {b - 190} h30 v30 q-15 12 -30 0z" fill="{ca if j % 2 == 0 else cb}"/>' for j in range(9))
        s += f'<rect x="{sx}" y="{b - 200}" width="270" height="12" fill="{ca}"/>'
    s += f'<g transform="translate({x + 330} {b + 20})"><path d="M-170 -150 h40 l30 120 h160 l30 -90 h-200" stroke="#333" stroke-width="10" fill="none" stroke-linejoin="round"/><rect x="-100" y="-120" width="190" height="80" rx="6" fill="#f5c542"/><circle cx="-80" cy="0" r="18" fill="#333"/><circle cx="60" cy="0" r="18" fill="#333"/></g>'
    s += f'<g transform="translate({x - 420} {b + 20})"><rect x="-70" y="-110" width="140" height="110" rx="10" fill="#f5c542"/><path d="M-40 -110 q40 -70 80 0" stroke="#c9a12a" stroke-width="10" fill="none"/><text x="0" y="-38" font-family="DejaVu Sans, Arial" font-weight="bold" font-size="60" text-anchor="middle" fill="#0a2463">%</text></g>'
    return s


def c_dinheiro(A, P, x, b, kw):
    s = ""
    for k in range(5):
        cx = x - 380 + k * 90
        hgt = 3 + (k * 2 + A.r.randint(0, 3))
        for j in range(hgt):
            s += f'<ellipse cx="{cx}" cy="{b + 40 - j * 16}" rx="40" ry="12" fill="#e0a821" stroke="#b8860b" stroke-width="2"/><ellipse cx="{cx}" cy="{b + 36 - j * 16}" rx="40" ry="12" fill="#f5c542"/>'
    s += f'<g transform="translate({x + 160} {b - 160}) rotate(-12)"><rect x="-150" y="-70" width="300" height="140" rx="12" fill="#5fb37a" stroke="#2f7a4a" stroke-width="6"/><circle r="40" fill="#8fd1a2" stroke="#2f7a4a" stroke-width="4"/><text y="16" font-family="DejaVu Sans, Arial" font-weight="bold" font-size="46" text-anchor="middle" fill="#1e5a35">R$</text></g>'
    s += f'<path d="M{x - 520} {b - 120} L{x - 380} {b - 210} L{x - 260} {b - 170} L{x - 80} {b - 340}" stroke="#f5c542" stroke-width="16" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M{x - 120} {b - 350} l60 -10 l-14 60z" fill="#f5c542"/>'
    return s


def c_campo(A, P, x, b, kw):
    s = ""
    for k in range(10):
        y = b - 120 + k * 22
        s += f'<path d="M{x - 700} {y} Q{x} {y - 30 + k * 3} {x + 700} {y}" stroke="{mix("#6a9a3a" if k % 2 else "#8ab84a", P["shade"], P["tint"])}" stroke-width="16" fill="none"/>'
    s += f'<g transform="translate({x - 160} {b - 30})"><rect x="0" y="-90" width="170" height="70" rx="10" fill="#d7261e"/><rect x="100" y="-170" width="80" height="90" rx="8" fill="#d7261e"/><rect x="112" y="-160" width="56" height="50" fill="#9cc7ea"/><rect x="40" y="-130" width="12" height="44" fill="#444"/><circle cx="150" cy="-10" r="44" fill="#222"/><circle cx="150" cy="-10" r="18" fill="#f5c542"/><circle cx="30" cy="0" r="26" fill="#222"/><circle cx="30" cy="0" r="10" fill="#f5c542"/></g>'
    s += carnauba(x + 420, b + 20, 1.3, mix("#4f6f3a", P["shade"], P["tint"]), mix("#6f8f4a", P["shade"], P["tint"]))
    s += carnauba(x + 560, b - 20, 1.0, mix("#4f6f3a", P["shade"], P["tint"]), mix("#6f8f4a", P["shade"], P["tint"]))
    for k in range(3):
        bx = x + 120 + k * 110
        s += f'<g transform="translate({bx} {b + 10})"><ellipse cx="0" cy="-40" rx="46" ry="26" fill="#f4efe6"/><circle cx="-44" cy="-56" r="16" fill="#f4efe6"/><rect x="-30" y="-20" width="8" height="26" fill="#d9d2c4"/><rect x="22" y="-20" width="8" height="26" fill="#d9d2c4"/><circle cx="6" cy="-44" r="10" fill="#555" opacity=".4"/></g>'
    return s


def c_energia(A, P, x, b, kw):
    s = ""
    for k, tx in enumerate((x - 420, x + 60, x + 520)):
        sc = 1.0 - k * 0.15
        s += f'<g transform="translate({tx} {b}) scale({sc})"><path d="M-50 0 L-10 -380 H10 L50 0 M-30 -180 H30 M-40 -90 H40 M-22 -270 H22" stroke="#8a95a5" stroke-width="7" fill="none"/><rect x="-90" y="-340" width="180" height="10" fill="#8a95a5"/><rect x="-70" y="-300" width="140" height="10" fill="#8a95a5"/></g>'
    s += f'<path d="M{x - 510} {b - 336} Q{x - 180} {b - 260} {x - 30} {b - 330} Q{x + 300} {b - 240} {x + 440} {b - 290}" stroke="#333" stroke-width="3" fill="none"/>'
    for k in range(4):
        px = x - 560 + k * 170
        s += f'<g transform="translate({px} {b + 80})"><path d="M0 0 L40 -90 H180 L140 0Z" fill="#1d3f7a" stroke="#c9d3e2" stroke-width="4"/><path d="M47 -30 H160 M20 -60 H175 M86 0 L113 -90 M126 0 L150 -90 M50 0 L77 -90" stroke="#8fb3e6" stroke-width="2"/><rect x="80" y="0" width="8" height="40" fill="#666"/></g>'
    s += f'<path d="M{x + 330} {b - 160} l-50 90 h46 l-34 80 l90 -110 h-48 l30 -60z" fill="#f5c542" stroke="#c9a12a" stroke-width="4"/>'
    return s


def c_chuva(A, P, x, b, kw):
    s = ""
    for k in range(5):
        s += nuvem(A, x - 560 + k * 280 + A.u(-30, 30), 120 + A.u(-20, 30), 2.0 + A.u(0, .6), "#5b6680", 0.95)
    s += f'<path d="M{x + 60} 170 l-60 140 h54 l-44 140 l130 -190 h-62 l44 -90z" fill="#ffe06b" stroke="#fff4b8" stroke-width="4"/>'
    for k in range(70):
        rx, ry = A.u(-650, 650), A.u(180, 640)
        s += f'<path d="M{x + rx:.0f} {ry:.0f} l-10 26" stroke="#a9c4e8" stroke-width="3" stroke-linecap="round" opacity=".8"/>'
    s += f'<path d="M{x - 700} {b + 30} Q{x} {b + 10} {x + 700} {b + 30} V{H} H{x - 700}Z" fill="#6f8fb6" opacity=".5"/>'
    return s


def c_natal(A, P, x, b, kw):
    s = ""
    tx = x + 60
    for k in range(4):
        w = 260 - k * 55
        y = b - 80 - k * 95
        s += f'<path d="M{tx - w} {y} L{tx} {y - 160} L{tx + w} {y}Z" fill="{mix("#1f7a3a", "#0b3d1c", k * 0.15)}"/>'
    s += f'<rect x="{tx - 26}" y="{b - 80}" width="52" height="80" fill="#6b4024"/><path d="M{tx} {b - 520} l14 30 h32 l-26 20 l10 32 l-30 -20 l-30 20 l10 -32 l-26 -20 h32z" fill="#f5c542"/>'
    cores = ["#ff4d4d", "#f5c542", "#4dd0ff", "#ffffff", "#ff8ad8"]
    for k in range(40):
        yy = A.u(b - 440, b - 90)
        half = 260 * (1 - (b - 80 - yy) / 440) - 20
        xx = tx + A.u(-half, half)
        c = cores[k % 5]
        s += f'<circle cx="{xx:.0f}" cy="{yy:.0f}" r="9" fill="{c}"/><circle cx="{xx:.0f}" cy="{yy:.0f}" r="20" fill="{c}" opacity=".25"/>'
    for k in range(4):
        gx = x - 430 + k * 90
        c = A.ch(["#d7261e", "#1d4f8a", "#f5c542", "#0a8a3a"])
        s += f'<rect x="{gx}" y="{b - 70}" width="76" height="70" rx="4" fill="{c}"/><rect x="{gx + 32}" y="{b - 70}" width="12" height="70" fill="#fff"/><path d="M{gx + 38} {b - 70} q-26 -30 -30 0 M{gx + 38} {b - 70} q26 -30 30 0" stroke="#fff" stroke-width="6" fill="none"/>'
    return s


def c_livro(A, P, x, b, kw):
    s = f'<g transform="translate({x} {b - 40})"><path d="M0 -20 C-120 -70 -260 -60 -360 -10 V170 C-260 120 -120 110 0 160Z" fill="#fffdf6" stroke="#d9cdb0" stroke-width="4"/><path d="M0 -20 C120 -70 260 -60 360 -10 V170 C260 120 120 110 0 160Z" fill="#fffdf6" stroke="#d9cdb0" stroke-width="4"/>'
    for k in range(8):
        s += f'<path d="M-320 {20 + k * 18} C-220 {-6 + k * 16} -120 {-2 + k * 16} -40 {26 + k * 17}" stroke="#b9ad92" stroke-width="3" fill="none"/><path d="M40 {26 + k * 17} C120 {-2 + k * 16} 220 {-6 + k * 16} 320 {20 + k * 18}" stroke="#b9ad92" stroke-width="3" fill="none"/>'
    s += '<path d="M0 -20 V160" stroke="#c9b98f" stroke-width="5"/></g>'
    s += f'<g transform="translate({x + 300} {b - 260}) rotate(30)"><path d="M0 0 C40 -60 80 -160 60 -260 C20 -180 -20 -100 0 0Z" fill="#fff" stroke="#c9d3e2" stroke-width="3"/><path d="M0 0 L50 -230" stroke="#c9d3e2" stroke-width="3"/><path d="M-4 0 l8 40" stroke="#222" stroke-width="6"/></g>'
    for k in range(14):
        sx, sy = x + A.u(-500, 500), A.u(80, b - 260)
        s += f'<path d="M{sx:.0f} {sy - 12:.0f} l4 8 l9 1 l-7 6 l2 9 l-8 -5 l-8 5 l2 -9 l-7 -6 l9 -1z" fill="#f5c542" opacity=".85"/>'
    return s


def c_doacao(A, P, x, b, kw):
    s = sombra(x, b, 320, P)
    cores = ["#c98a4a", "#d99a5a", "#b8783a"]
    for r_ in range(3):
        for j in range(5 - r_):
            bx = x - 260 + j * 110 + r_ * 55
            by = b - r_ * 84
            c = cores[(j + r_) % 3]
            s += f'<rect x="{bx}" y="{by - 84}" width="104" height="84" fill="{c}" stroke="#8a5a2a" stroke-width="3"/><rect x="{bx + 44}" y="{by - 84}" width="16" height="84" fill="#e8c28a"/>'
    s += f'<g transform="translate({x - 150} {b - 330})"><path d="M0 -20 C-30 -70 -100 -50 -90 0 C-80 40 -30 60 0 100 C30 60 80 40 90 0 C100 -50 30 -70 0 -20Z" fill="#d7261e" stroke="#fff" stroke-width="6"/></g>'
    for k, (dx, cor) in enumerate(((-420, "#1d4f8a"), (360, "#0a8a3a"), (440, "#f5a623"))):
        s += pessoa(x + dx, b + 10, 1.9, mix(cor, P["shade"], P["tint"]), "#3a2a20")
    s += f'<g transform="translate({x + 230} {b - 60})"><path d="M-40 0 h80 l-10 60 h-60z" fill="#f5c542"/><path d="M-30 0 q30 -50 60 0" stroke="#c9a12a" stroke-width="6" fill="none"/><circle cx="-14" cy="-6" r="12" fill="#d7261e"/><circle cx="8" cy="-10" r="12" fill="#f5a623"/><rect x="18" y="-34" width="10" height="34" fill="#f4efe6"/></g>'
    return s


CENAS = {"school": c_escola, "camara": c_camara, "court": c_justica, "police": c_policia, "praca": c_praca, "build": c_obra,
         "moradia": c_moradia, "road": c_estrada, "water": c_agua, "health": c_saude, "stage": c_palco, "heritage": c_patrimonio,
         "sport": c_esporte, "xadrez": c_xadrez, "procon": c_comercio, "money": c_dinheiro, "agro": c_campo, "energy": c_energia,
         "storm": c_chuva, "christmas": c_natal, "poem": c_livro, "doacao": c_doacao}

PALAVRAS = [("xadrez", "xadrez"), ("cestas", "doacao"), ("doacao", "doacao"), ("doa ", "doacao"), ("arrecada", "doacao"), ("solidari", "doacao"), ("natal", "christmas"), ("natalin", "christmas"), ("moradia", "moradia"), ("habitaciona", "moradia"),
            ("casas", "moradia"), ("universit", "school"), ("bolsa de estudo", "school"), ("escola", "school"), ("camara", "camara"), ("vereador", "camara"), ("projeto de lei", "camara"), ("sessao", "camara"),
            ("escola", "school"), ("universit", "school"), ("estudante", "school"), ("aluno", "school"), ("hospital", "health"),
            ("saude", "health"), ("vacina", "health"), ("chuva", "storm"), ("temporal", "storm"), ("acude", "water"), ("barragem", "water"),
            ("agua", "water"), ("estrada", "road"), ("rodovia", "road"), ("br-", "road"), ("pi-", "road"), ("onibus", "road"),
            ("show", "stage"), ("festival", "stage"), ("festa", "stage"), ("pavimenta", "build"), ("obra", "build"), ("reforma", "build"),
            ("futebol", "sport"), ("campeonato", "sport"), ("jogo", "sport"), ("energia", "energy"), ("comercio", "procon"),
            ("loja", "procon"), ("igreja", "heritage"), ("historic", "heritage"), ("patrimonio", "heritage"), ("policia", "police"),
            ("justica", "court"), ("tribunal", "court"), ("ministerio publico", "court"), ("salario", "money"), ("pagamento", "money"),
            ("milhoes", "money"), ("milhao", "money"), ("agricult", "agro"), ("rebanho", "agro"), ("livro", "poem"), ("literat", "poem")]


def assunto(n):
    kw = sa(n.get("t", "") + " " + n.get("s", ""))
    for p, k in PALAVRAS:
        if p in kw:
            return k, kw
    k = n.get("k") or ""
    if k in CENAS:
        return k, kw
    cat = {"Polícia": "police", "Política": "camara", "Saúde": "health", "Educação": "school", "Esporte": "sport",
           "Cultura": "stage", "Economia": "money", "Cidade": "praca", "Região": "road"}
    return cat.get(n.get("c"), "praca"), kw


def valor(t):
    m = re.search(r"R\$\s?[\d.,]+\s?(mil|milhões|milhão|bilhões|bilhão)?", t, re.I)
    if m:
        return m.group(0).strip()
    m = re.search(r"\b\d{1,3}(?:[.,]\d+)?\s?%", t)
    return m.group(0) if m else ""


def svg(n):
    seed = zlib.crc32(f"{n.get('id')}|{n.get('t', '')}".encode("utf-8"))
    A = Arte(seed)
    k, kw = assunto(n)
    pals = ["manha", "dia", "dia", "dourado", "entardecer", "noite"]
    if k in ("stage",):
        pals = ["entardecer", "noite", "noite"]
    if k in ("christmas",):
        pals = ["entardecer", "noite", "noite", "dourado"]
    if k == "storm":
        pals = ["entardecer"]
    if "noite" in kw or "noturn" in kw:
        pals = ["noite"]
    P = dict(PALETAS[A.ch(pals)])
    if k == "storm":
        P.update(sky=("#3a4560", "#7a8aa8"), glow="#c9d6ff", tint=0.2)

    out = []
    sky = A.lin([(0, P["sky"][0]), (1, P["sky"][1])])
    out.append(f'<rect width="{W}" height="{H}" fill="{sky}"/>')
    # sol / lua
    sx, sy = A.u(150, 1050), A.u(90, 210)
    if k not in ("storm",):
        out.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="210" fill="{A.rad([(0, P["glow"], 0.75), (1, P["glow"], 0)])}"/>')
        if P["night"]:
            out.append(f'<path d="M{sx + 10:.0f} {sy - 40:.0f} A40 40 0 1 0 {sx + 34:.0f} {sy + 22:.0f} A32 32 0 1 1 {sx + 10:.0f} {sy - 40:.0f}Z" fill="{P["sun"]}"/>')
            for _ in range(90):
                out.append(f'<circle cx="{A.u(0, W):.0f}" cy="{A.u(0, 380):.0f}" r="{A.u(0.6, 2.2):.1f}" fill="#ffffff" opacity="{A.u(0.4, 1):.2f}"/>')
        else:
            out.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{A.u(44, 60):.0f}" fill="{P["sun"]}"/>')
        for _ in range(A.r.randint(2, 5)):
            out.append(nuvem(A, A.u(-50, 1250), A.u(60, 260), A.u(0.7, 1.5), mix("#ffffff", P["sky"][0], 0.25 if not P["night"] else 0.6), A.u(0.6, 0.95)))
    # morros distantes
    def morro(base, amp, cor, op=1):
        pts = f"M0 {base}"
        xx = 0
        while xx < W:
            nx = xx + A.u(160, 320)
            pts += f" Q{(xx + nx) / 2:.0f} {base - A.u(amp * 0.4, amp):.0f} {nx:.0f} {base - A.u(0, amp * 0.3):.0f}"
            xx = nx
        return f'<path d="{pts} V{H} H0Z" fill="{cor}" opacity="{op}"/>'
    out.append(morro(380, 90, mix(P["far"], P["haze"], 0.35)))
    out.append(morro(430, 70, P["far"]))
    if k not in ("water", "sport", "xadrez", "road", "agro"):
        out.append(casario(A, P, 470, -20, W + 20, 0.75, 0.75))
        if A.r.random() < 0.5 and k != "heritage":
            out.append(f'<g opacity=".75">{igreja(A, P, A.u(150, 1050), 470, 0.55)}</g>')
    for _ in range(A.r.randint(2, 4)):
        out.append(carnauba(A.u(0, W), 480, A.u(0.6, 0.9), mix("#4f6f3a", P["haze"], 0.35), mix("#6f8f4a", P["haze"], 0.35)))
    out.append(morro(470, 30, P["mid"], 0.9))
    chao = A.lin([(0, P["ground"][0]), (1, P["ground"][1])])
    out.append(f'<rect x="0" y="{GROUND - 60}" width="{W}" height="{H - GROUND + 60}" fill="{chao}"/>')
    # névoa da distância
    out.append(f'<rect x="0" y="{GROUND - 160}" width="{W}" height="120" fill="{A.lin([(0, P["haze"], 0), (1, P["haze"], 0.5)])}"/>')
    # cena principal
    cx = A.u(560, 640)
    esc_ = {"stage": 1.0, "heritage": 1.05, "xadrez": 1.0, "road": 1.0, "water": 1.0, "storm": 1.0, "sport": 1.0, "agro": 1.0}.get(k, 1.28)
    out.append(f'<g transform="translate({cx:.0f} {GROUND}) scale({esc_}) translate({-cx:.0f} {-GROUND})">{CENAS.get(k, c_praca)(A, P, cx, GROUND, kw)}</g>')
    if k not in ("storm",) and ("chuva" in kw or "inverno" in kw):
        for _ in range(50):
            rx, ry = A.u(0, W), A.u(0, H)
            out.append(f'<path d="M{rx:.0f} {ry:.0f} l-8 22" stroke="#cfe0f5" stroke-width="2.5" opacity=".7"/>')
    if "natal" in kw and k != "christmas":
        cores = ["#ff4d4d", "#f5c542", "#4dd0ff", "#ffffff"]
        for j in range(26):
            t = j / 25
            gx, gy = t * W, 40 + 60 * math.sin(t * math.pi) ** 1 * 0.5 + 18 * math.sin(t * 9)
            out.append(f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="7" fill="{cores[j % 4]}"/><circle cx="{gx:.0f}" cy="{gy:.0f}" r="16" fill="{cores[j % 4]}" opacity=".25"/>')
    # luz e vinheta
    out.append(f'<rect width="{W}" height="{H}" fill="{A.rad([(0, P["light"], 0.0), (0.7, P["shade"], 0.0), (1, P["shade"], 0.45)], 0.5, 0.45, 0.75)}"/>')
    out.append(f'<rect width="{W}" height="{H}" fill="{A.lin([(0, P["light"], 0.10), (0.4, P["light"], 0), (1, P["shade"], 0.25)], 0, 0, 1, 1)}"/>')
    # valor em destaque
    v = valor(n.get("t", ""))
    if v:
        tam = 74 if len(v) <= 10 else 58
        lw = int(len(v) * tam * 0.62) + 70
        ox, oy = 48, 44
        ouro = A.lin([(0, "#ffe38a"), (0.5, "#f5c542"), (1, "#c9971a")])
        out.append(f'<g transform="translate({ox} {oy})"><rect x="6" y="8" width="{lw}" height="{tam + 40}" rx="16" fill="#000" opacity=".25"/>'
                   f'<rect width="{lw}" height="{tam + 40}" rx="16" fill="{ouro}" stroke="#fff6d0" stroke-width="4"/>'
                   f'<text x="{lw / 2:.0f}" y="{tam + 6}" font-family="DejaVu Sans, Arial, sans-serif" font-weight="bold" font-size="{tam}" text-anchor="middle" fill="#0a2463">{esc(v)}</text></g>')
    corpo = "".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
            f'<title>Ilustração: {esc(n.get("c", "Notícia"))}</title><defs>{"".join(A.defs)}</defs>{corpo}</svg>')


def para_png(svg_txt, caminho, largura=None):
    """Converte o SVG em imagem. Usa cairosvg (GitHub) ou rsvg-convert (local)."""
    try:
        import cairosvg
        cairosvg.svg2png(bytestring=svg_txt.encode("utf-8"), write_to=caminho, output_width=largura or W)
        return True
    except Exception:
        pass
    import subprocess, tempfile, os
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as f:
        f.write(svg_txt)
        tmp = f.name
    try:
        subprocess.run(["rsvg-convert", "-w", str(largura or W), "-o", caminho, tmp], check=True, capture_output=True)
        return True
    except Exception:
        return False
    finally:
        os.unlink(tmp)
