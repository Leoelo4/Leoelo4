"""Draws the pictures on the profile page (assets/*.svg) in the xleo.dev style.

GitHub removes styling and scripts from a README, so every section is an SVG. Text is drawn as shapes, which means it looks
the same everywhere without loading a font. Each picture has a wide version and a phone version.

    pip install fonttools brotli uharfbuzz pillow
    python tools/build.py FONTS GEIST_MONO SHOTS
      FONTS       folder with geist.woff2 and fraunces-italic.woff2      (all three fonts: SIL Open Font License)
      GEIST_MONO  folder with GeistMono-Medium.woff2
      SHOTS       folder with the client site pictures (the website's images/work)
"""
import base64, io, json, os, re, sys
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image

FONTS = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')

INK, BLACK, WHITE, PAPER = '#04121d', '#000', '#fff', '#f4f8fb'
SKY, B1, B2, B3, NAVY = '#7acaff', '#0a5296', '#0b6bbe', '#1976c9', '#0b2540'
DIM, INKDIM = '#a9bccb', '#4b5f6e'


def load(name, folder=FONTS):
    f = TTFont(os.path.join(folder, name)); f.flavor = None
    b = io.BytesIO(); f.save(b)
    return hb.Face(b.getvalue())


FACES = {'g': load('geist.woff2'), 'f': load('fraunces-italic.woff2'), 'm': load('GeistMono-Medium.woff2', sys.argv[2])}
CACHE = {}


def font(kind, wght):
    if (kind, wght) not in CACHE:
        fo = hb.Font(FACES[kind])
        if kind == 'g': fo.set_variations({'wght': wght})
        CACHE[kind, wght] = fo
    return CACHE[kind, wght]


def n(v): return f'{v:.1f}'.rstrip('0').rstrip('.') if '.' in f'{v:.1f}' else f'{v:.1f}'


def text(s, size, x, y, fill=WHITE, w=600, kind='g', track=None, anchor='l', attrs=''):
    """One line of text as a path. Returns (svg, width)."""
    fo = font(kind, w); upem = FACES[kind].upem; k = size / upem
    if track is None: track = -.05 if size > 40 else -.035 if size > 19 else -.015
    if kind == 'f' and size <= 200: track = -.03
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(fo, buf)
    glyphs = list(zip(buf.glyph_infos, buf.glyph_positions))
    if any(i.codepoint == 0 for i, _ in glyphs): raise SystemExit(f'the font has no shape for something in {s!r}')
    width = sum(p.x_advance for _, p in glyphs) * k + track * size * (len(glyphs) - 1)
    cx = x - (width if anchor == 'r' else width / 2 if anchor == 'm' else 0)
    d = []
    for info, pos in glyphs:
        ox, oy = cx + pos.x_offset * k, y - pos.y_offset * k
        P = lambda a, b: f'{n(ox + a * k)} {n(oy - b * k)}'
        fn = hb.DrawFuncs()
        fn.set_move_to_func(lambda a, b, _: d.append('M' + P(a, b)))
        fn.set_line_to_func(lambda a, b, _: d.append('L' + P(a, b)))
        fn.set_quadratic_to_func(lambda a, b, c, e, _: d.append('Q' + P(a, b) + ' ' + P(c, e)))
        fn.set_cubic_to_func(lambda a, b, c, e, f, g, _: d.append('C' + P(a, b) + ' ' + P(c, e) + ' ' + P(f, g)))
        fn.set_close_path_func(lambda _: d.append('Z'))
        fo.draw_glyph(info.codepoint, fn)
        cx += pos.x_advance * k + track * size
    return f'<path fill="{fill}"{" " + attrs if attrs else ""} d="{"".join(d)}"/>', width


def T(*a, **k): return text(*a, **k)[0]


def mixed(x, y, size, plain, accent, c1=WHITE, c2=SKY, gap=.24, grow=1.1):
    """The headline style of the website: heavy words, then slanted ones."""
    a, w = text(plain, size, x, y, c1)
    return a + T(accent, size * grow, x + w + size * gap, y, c2, kind='f')


def kf(name, dur, stops, ease='ease-in-out', delay=0):
    """An endless loop. stops = [(seconds, css)]; a css ending in |x uses x as the easing of the step that follows."""
    o = f'.{name}{{animation:{name} {dur}s {ease}{f" {delay}s" if delay else ""} infinite}}@keyframes {name}{{'
    for t, c in stops:
        c, _, e = c.partition('|'); o += f'{round(t / dur * 100, 2):g}%{{{c}{";animation-timing-function:" + e if e else ""}}}'
    return o + '}'


SPRING, SMOOTH = 'cubic-bezier(.3,1.6,.5,1)', 'cubic-bezier(.25,.8,.2,1)'
def move(x=0, y=0, more=''): return f'transform:translate({n(x)}px,{n(y)}px){" " + more if more else ""}'


def fly(q, delay=0): return kf('a', 6, [(0, 'transform:none|cubic-bezier(.6,0,.9,.4)'), (.35, move(q, -q) + '|step-end'), (.36, move(-q, q) + '|' + SMOOTH), (.95, 'transform:none'), (6, 'transform:none')], delay=delay)
def arrow(x, y, q, s, c, sw=2): return f'<svg x="{n(x)}" y="{n(y)}" width="{q}" height="{q}"><g class="a">' + icon('arrow', q / 2 - s / 2, q / 2 - s / 2, s, c, sw) + '</g></svg>'  # leaves by one corner and comes back in at the other


STILL = '@media (prefers-reduced-motion:reduce){*{animation:none!important}}'


def compact(svg):
    """The same shapes in fewer characters: each point is written as the step from the last one. Exact, nothing is rounded."""
    def one(m):
        d = m[1]
        if re.search(r'[^MLQHVZ\d\s.-]|\.\d\d', d): return m[0]
        out, x, y, sx, sy = '', 0, 0, 0, 0
        def nums(vs):
            o = ''
            for v in vs:
                t = re.sub(r'^(-?)0\.', r'\1.', re.sub(r'\.0$', '', f'{v / 10:.1f}'))
                o += ('' if not o or t[0] == '-' else ' ') + t
            return o
        for c, a in re.findall(r'([MLQHVZ])([^MLQHVZ]*)', d):
            v = [round(float(t) * 10) for t in re.findall(r'-?[\d.]+', a)]
            if c == 'Z': out += 'z'; x, y = sx, sy; continue
            if c == 'H': out += 'h' + nums([v[0] - x]); x = v[0]; continue
            if c == 'V': out += 'v' + nums([v[0] - y]); y = v[0]; continue
            out += c.lower() + nums([t - (y if i % 2 else x) for i, t in enumerate(v)]); x, y = v[-2:]
            if c == 'M': sx, sy = x, y
        return f' d="{out}"'
    return re.sub(r' d="([^"]+)"', one, svg)


FLOW = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flow.json')))
# The page opens as one quick wave: the banner, then each picture under it a moment behind the last. Every picture has its own clock
# that starts when it loads, so flow.json says how many seconds each one waits. Pictures further down than a first screen just stay put,
# because a browser can show an entrance's empty first frame when they are scrolled to.


def save(name, w, h, body, css='', title=''):
    start = FLOW.get(re.sub('-(phone|dark|light)$', '', name))
    if start is not None:  # the banner has its own opening. The buttons slide up from their bottom edge, the bigger pictures rise and fade in
        css += f'.enter{{animation:enter .75s cubic-bezier(.16,1,.3,1) {start}s backwards}}@keyframes enter{{from{{' + (move(0, h) if name.startswith('link-') else 'opacity:0;' + move(0, 56)) + '}}'
        body = f'<g class="enter">{body}</g>'
    body = compact(body)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title}">'
           f'<title>{title}</title><style>{css}{STILL}</style>{body}</svg>')
    with open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf-8', newline='\n') as f: f.write(svg)
    print(f'{name:22} {w}x{h}  {len(svg) / 1024:.0f} KB')


def poly(pts, fill, extra=''): return f'<path fill="{fill}" {extra} d="M' + 'L'.join(f'{n(a)} {n(b)}' for a, b in pts) + 'Z"/>'


def cut(x, y, w, h, tl=0, tr=0, br=0, bl=0):
    p = []
    p += [(x, y + tl), (x + tl, y)] if tl else [(x, y)]
    p += [(x + w - tr, y), (x + w, y + tr)] if tr else [(x + w, y)]
    p += [(x + w, y + h - br), (x + w - br, y + h)] if br else [(x + w, y + h)]
    p += [(x + bl, y + h), (x, y + h - bl)] if bl else [(x, y + h)]
    return p


def bars(x, y, w, h, c1=B1, c2=B3, cls=True):
    """The two crossing bars of the X."""
    f = lambda u, v: (x + u / 78 * w, y + v / 100 * h)
    a = [f(0, 0), f(27, 0), f(78, 100), f(51, 100)]; b = [f(51, 0), f(78, 0), f(27, 100), f(0, 100)]
    return poly(a, c1, 'class="x1"' if cls else '') + poly(b, c2, 'class="x2"' if cls else ''), b


ICON = {
    'cap': 'M2 9l10-5 10 5-10 5zM6 11.2V16c0 1.5 2.7 3 6 3s6-1.500 6-3v-4.800M22 9v6',
    'code': 'M8 6l-6 6 6 6M16 6l6 6-6 6M14 3l-4 18',
    'pin': 'M12 21s7-6.200 7-11.500A7 7 0 0 0 5 9.500C5 14.800 12 21 12 21zM12 12a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5z',
    'arrow': 'M7 17L17 7M8 7h9v9',
    'x': 'M6 4l12 16M18 4L6 20',
    'screen': 'M3 4.500h18v12H3zM12 16.500V20M8 20h8',
}


def icon(name, x, y, s, c, sw=2): return f'<path transform="translate({n(x)} {n(y)}) scale({s / 24:.3f})" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" d="{ICON[name]}"/>'


# ── the panel at the top ────────────────────────────────────────────
# It is the first thing on the page, so the words are there from the first frame. They settle, the X crosses, the cards follow.
HERO_CSS = ('.x1{animation:up .85s .04s cubic-bezier(.16,1,.3,1) backwards}.x2{animation:down .85s .14s cubic-bezier(.16,1,.3,1) backwards}'
            '@keyframes up{from{transform:translate(-280px,-560px)}}@keyframes down{from{transform:translate(280px,-560px)}}'
            '.w{animation:w .7s cubic-bezier(.16,1,.3,1) backwards}@keyframes w{from{transform:translateY(30px)}}.w2{animation-delay:.05s}.w3{animation-delay:.1s}.w4{animation-delay:.15s}'
            '.c{animation:c .75s .2s cubic-bezier(.16,1,.3,1) backwards}@keyframes c{from{transform:translateX(345px)}}'
            '.s{animation:s 9s 1.6s linear infinite;opacity:0}@keyframes s{0%{opacity:.6;transform:translateY(0)}18%,to{opacity:.6;transform:translateY(var(--t))}}.s2{animation-delay:3.4s}'
            # every so often Leo. is wiped and written again, long after the page has loaded
            '.pen{stroke-dasharray:1;animation:pen 16s linear infinite}@keyframes pen{0%,54%{stroke-dashoffset:1;opacity:0}55%{stroke-dashoffset:1;opacity:1}66%{stroke-dashoffset:0;opacity:1}70%,to{stroke-dashoffset:0;opacity:0}}'
            '.ink{animation:ink 16s linear infinite}@keyframes ink{0%,51%{opacity:1}54%,64%{opacity:0}69%,to{opacity:1}}'
            '.g{animation:g 10s 2.6s linear infinite;opacity:0}@keyframes g{0%{opacity:1;transform:none}11%,to{opacity:1;transform:translateX(560px)}}.g1{animation-delay:2.75s}.g2{animation-delay:2.9s}'
            '.q0,.q2{transform-box:fill-box;transform-origin:center}' + kf('q0', 10, [(0, 'transform:none|' + SPRING), (.9, 'transform:rotate(180deg)|step-end'), (.91, 'transform:none'), (10, 'transform:none')], delay=3)
            + '.q1{stroke-dasharray:1;' + 'animation:q1 10s 3.6s ease-in-out infinite}@keyframes q1{0%{stroke-dashoffset:1}14%,to{stroke-dashoffset:0}}'
            + kf('q2', 10, [(0, 'transform:none|cubic-bezier(.2,.7,.4,1)'), (.45, 'transform:translateY(-11px) rotate(-22deg)|cubic-bezier(.6,0,.8,.4)'), (.9, 'transform:none|ease-out'), (1.1, 'transform:translateY(-3px) rotate(5deg)|ease-in'), (1.3, 'transform:none'), (10, 'transform:none')], delay=4.4) +
            '.k2{animation-delay:.28s}.k3{animation-delay:.36s}')
FACTS = [('x', 'Founder of XLeo', 'My web design business', SKY), ('screen', 'IT Systems &', '+Operations Engineer', SKY), ('cap', 'First class graduate', 'Software Engineering', SKY)]


def facts(x, y, w, h, gap, t, s):
    o = ''
    for i, (ic, a, b, c) in enumerate(FACTS):
        yy = y + i * (h + gap); q = h - 22
        o += (f'<g class="c k{i + 1}">' + poly(cut(x, yy, w, h, br=20 if i == 2 else 0), PAPER) + f'<clipPath id="k{i}">{poly(cut(0, 0, w, h, br=20 if i == 2 else 0), INK)}</clipPath><svg x="{x}" y="{n(yy)}" width="{w}" height="{h}"><g clip-path="url(#k{i})"><path class="g g{i}" fill="#fff" d="M-120 0h60l-40 {h}h-60z" style="filter:drop-shadow(0 0 14px {SKY})"/></g></svg>' + poly(cut(x + 11, yy + 11, q, q, tl=10, br=10), c)
              + (f'<g class="q{i}">' if i != 1 else '') + icon(ic, x + 11 + q / 2 - 11, yy + 11 + q / 2 - 11, 22, INK) + ('</g>' if i != 1 else f'<path class="q1" pathLength="1" fill="none" stroke="{B2}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M{n(x + 11 + q / 2 - 6)} {n(yy + 11 + q / 2 - 1)}l3-3 3 3.500 6-6"/>') + T(a, t, x + q + 25, yy + h / 2 - 3, INK) + (T(b[1:], t, x + q + 25, yy + h / 2 + t + 1, INK) if b[0] == '+' else T(b, s, x + q + 25, yy + h / 2 + s + 2, INKDIM, w=400)) + '</g>')
    return o


def under(x, y, w, h):
    """The bar that passes behind, without the part the other one covers."""
    f = lambda u, v: f'{n(x + u / 78 * w)} {n(y + v / 100 * h)}'
    q = [(0, 0), (27, 0), (39, 100 * 12 / 51), (25.5, 50)], [(52.5, 50), (78, 100), (51, 100), (39, 100 * 39 / 51)]
    return ''.join('M' + 'L'.join(f(a, b) for a, b in p) + 'Z' for p in q)


def signed(size, x, y):
    p = T('Leo.', size, x, y, WHITE, kind='f', attrs='class="ink"'); d = p.split(' d="')[1]
    return p + f'<path class="pen" opacity="0" pathLength="1" fill="none" stroke="#fff" stroke-width="1.600" d="{d}'


def W(i, words): return f'<g class="w w{i}">{words}</g>'


def hero(name, w, h, x, big, phone):
    clip = 'M' + 'L'.join(f'{a} {b}' for a, b in cut(0, 0, w, h, tl=30 if phone else 46)) + 'Z'
    bx = (150, -10, 270, 268) if phone else (366, 0, 343, h)
    xs, b2 = bars(*bx)
    body = f'<defs><clipPath id="p"><path d="{clip}"/></clipPath><clipPath id="b"><path d="M' + 'L'.join(f'{n(a)} {n(b)}' for a, b in b2) + 'Z"/></clipPath><clipPath id="b2"><path d="' + under(*bx) + '"/></clipPath><linearGradient id="l" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>'
    body += f'<g clip-path="url(#p)"><path fill="{INK}" d="M0 0h{w}v{h}H0z"/>' + xs
    body += ''.join(f'<g clip-path="url(#{c})"><rect class="s {k}" x="{bx[0]}" y="{bx[1] - 180}" width="{bx[2]}" height="180" fill="url(#l)" style="--t:{bx[3] + 200}px"/></g>' for c, k in (('b', ''), ('b2', 's2')))
    if phone:
        body += W(1, T('Full-stack developer', 16.5, x, 52))
        body += W(2, T('Hi, I’m', 68, x, 138)) + W(3, signed(88, x - 2, 214))
        body += W(4, T('I design, build and look after', 19, x, 290, w=500) + T('websites for local businesses.', 19, x, 316, w=500))
        body += facts(x, 344, w - 2 * x, 66, 6, 18.5, 15.5)
    else:
        a, aw = text('Full-stack developer', 17, x, 74)
        body += W(1, a + T('North Devon', 17, x + aw + 16, 74, DIM, w=400))
        body += W(2, T('Hi, I’m', big, x - 4, 190)) + W(3, signed(big * 1.28, x - 6, 292))
        body += W(4, T('I design, build and look after', 20, x, 352, w=500) + T('websites for local businesses.', 20, x, 380, w=500))
        body += facts(530, 101, 280, 70, 6, 18.5, 15.5)
    save(name, w, h, body + '</g>', HERO_CSS, 'Hi, I’m Leo. I design, build and look after websites for local businesses.')


hero('hero', 846, 430, 42, 98, False)
hero('hero-phone', 360, 580, 20, 68, True)

# ── three links under it ────────────────────────────────────────────
LINKS = ['link-site', 'link-email', 'link-check']
for name, label, value, c, corner in [('link-site', 'My website', 'xleo.dev', B1, dict(tl=18)), ('link-email', 'Email me', 'xleo.dev@gmail.com', B2, {}), ('link-check', 'Free website check', 'How fast is yours?', B3, dict(br=18))]:
    for suffix, w in (('', 278), ('-phone', 360)):
        save(name + suffix, w, 84, poly(cut(0, 0, w, 84, **corner), c) + T(label, 15, 22, 33, '#fff', w=500) + T(value, 20, 22, 60) + arrow(w - 50, 25, 34, 22, '#fff') + f'<defs><linearGradient id="h"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".3"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="p">{poly(cut(0, 0, w, 84, **corner), c)}</clipPath></defs><g clip-path="url(#p)"><path class="h" fill="url(#h)" d="M-150 0h110l-40 84h-110z"/></g>', fly(34, 1.2 + LINKS.index(name) * .5) + kf('h', 6, [(0, 'transform:none|linear'), (.75, move(w + 190)), (6, move(w + 190))], delay=.8 + LINKS.index(name) * .5), f'{label}: {value}')

# ── headings that sit on the page itself, for light and for dark ────
for theme, c1, c2 in [('dark', WHITE, SKY), ('light', INK, B2)]:
    for name, a, b in [('work', 'Sites that', 'earn attention.')]:
        _, wa = text(a, 46, 0, 0); _, wb = text(b, 51, 0, 0, kind='f')
        x1 = 1 + wa + 46 * .24
        save(f'title-{name}-{theme}', round(wa + wb + 24), 76, mixed(1, 50, 46, a, b, c1, c2) + f'<path class="u" pathLength="1" fill="none" stroke="{B3}" stroke-width="4" stroke-linecap="round" d="M{n(x1 + 3)} 70L{n(x1 + wb - 6)} 66"/>',
             '.u{stroke-dasharray:1;animation:u 9s ease-in-out infinite}@keyframes u{0%,80%{stroke-dashoffset:0}80.1%{stroke-dashoffset:1}92%,to{stroke-dashoffset:0}}', f'{a} {b}')

# ── the work: sites that scroll through their own pages (pictures from the website's images/work) ──
SHOTS = sys.argv[3]


def picture(im, w, quality=82):
    im = im.convert('RGB').resize((w, round(im.height * w / im.width)), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'WEBP', quality=quality, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), im.height / w


def corner_arrow(x, y, q, bg, fg): return poly(cut(x, y, q, q, tl=10, br=10), bg) + arrow(x, y, q, 24, fg, 2.2)


NUDGE = fly(46, 1.5)


REST = (346, 340)


def site(name, corner, bg, ink, dim, title, lines, abg, afg, pages, clicks, tap, wait):
    """A tile you can watch being used: the pointer clicks a real button and the page moves to where it leads.
    clicks = where each button is, measured on a page 364 wide."""
    clip = 'M' + 'L'.join(f'{a} {b}' for a, b in cut(0, 0, 420, 400, **{corner: 40})) + 'Z'
    o = f'<defs><clipPath id="t"><path d="{clip}"/></clipPath><clipPath id="v"><path d="M28 412V178a12 12 0 0 1 12-12h340a12 12 0 0 1 12 12v234z"/></clipPath></defs><g clip-path="url(#t)"><path fill="{bg}" d="M0 0h420v400H0z"/>'
    o += T(title, 33, 28, 71, ink) + ''.join(T(l, 17.5, 28, 107 + i * 24, dim, w=400) for i, l in enumerate(lines)) + corner_arrow(346, 88, 46, abg, afg)
    y = 166; imgs = ''
    for p in pages:
        src, _ = picture(Image.open(os.path.join(SHOTS, p + '-720.webp')), 720); imgs += f'<image x="28" y="{y}" width="364" height="273.500" href="{src}" preserveAspectRatio="none"/>'; y += 273
    dur = 5 + 4.4 * len(clicks); page = [(0, move() )]; hand = [(0, move(*REST))]; push = [(0, 'transform:none')]; wave = [(0, 'opacity:0;transform:scale(.2)|step-end')]; t = 1.4
    for i, (cx, cy) in enumerate(clicks):
        at = move(28 + cx, 166 + cy); hand += [(t, hand[-1][1].split('|')[0] + '|cubic-bezier(.5,0,.2,1)'), (t + 1.1, at), (t + 2.2, at)]; hit = t + 1.45
        push += [(hit - .12, 'transform:none'), (hit, 'transform:scale(.78)|' + SPRING), (hit + .3, 'transform:none')]
        wave += [(hit, 'opacity:.75;transform:scale(.2)|ease-out'), (hit + .6, 'opacity:0;transform:scale(1)|step-end')]
        page += [(hit + .25, move(0, -273 * i) + '|cubic-bezier(.65,0,.15,1)'), (hit + 1.15, move(0, -273 * (i + 1)))]; t += 4.4
    hand += [(t, hand[-1][1] + '|cubic-bezier(.5,0,.2,1)'), (t + 1.2, move(*REST)), (dur, move(*REST))]; page += [(dur - 1.9, move(0, -273 * len(clicks)) + '|cubic-bezier(.65,0,.15,1)'), (dur - .7, move()), (dur, move())]
    css = NUDGE + kf('p', dur, page, delay=wait) + kf('hd', dur, hand, delay=wait) + kf('pu', dur, push + [(dur, 'transform:none')], delay=wait) + kf('wv', dur, wave + [(dur, 'opacity:0;transform:scale(.2)')], delay=wait)
    o += f'<g clip-path="url(#v)"><path fill="{BLACK}" d="M28 166h364v240H28z"/><g class="p">{imgs}</g><g class="hd" style="{move(*REST)}"><circle class="wv" opacity="0" r="26" fill="none" stroke="{tap}" stroke-width="4"/><g class="pu"><path fill="#fff" stroke="{INK}" stroke-width="1.700" stroke-linejoin="round" d="M0 0v22l5.500-5 3.800 8.600 4.200-1.800-3.800-8.500h7.400z"/></g></g></g><path fill="none" stroke="#fff" stroke-opacity=".16" d="M28 412V178a12 12 0 0 1 12-12h340a12 12 0 0 1 12 12v234"/></g>'
    save(name, 420, 400, o, css, f'{title}. {" ".join(lines)}')


site('sandwich', 'tl', '#f4650c', '#1a0d04', '#3a1a05', 'The Sandwich Shop', ['Takeaway in Ilfracombe. A menu, live', 'opening hours and online ordering.'], '#1a0d04', '#fff', ['sandwich-home', 'sandwich-order', 'sandwich-menu'], [(158, 182), (259, 119)], '#1a0d04', .8)
site('studio20', 'tr', '#17181b', '#fff', '#c4c8cc', 'Studio 20', ['Gym in Ilfracombe. Classes,', 'memberships and an area for staff.'], '#e0182d', '#fff', ['studio20-home', 'studio20-classes', 'studio20-timetable'], [(172, 10), (98, 57)], '#fff', 3)

SHINE = ('<linearGradient id="l" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".4"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')


def toast(x, y, k):
    o = f'<g transform="translate({x} {y}) scale({k})"><g class="to"><path fill="#fff" d="M0 0h246v62l-16 16H0z"/><path fill="{SKY}" d="M12 22l10-10h44v44l-10 10H12z"/><path class="tk" pathLength="1" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" d="M28 40l8 8 15-17"/>'
    return o + T('Your change is live', 17, 80, 35, INK) + T('Opening hours updated', 14.5, 80, 57, INKDIM, w=400) + '</g></g>'


TOAST = (kf('to', 9, [(0, 'opacity:0;transform:translateX(270px)'), (2, 'opacity:0;transform:translateX(270px)|cubic-bezier(.3,1.350,.5,1)'), (2.7, 'opacity:1;transform:none'), (7.2, 'opacity:1;transform:none|cubic-bezier(.6,0,.9,.4)'), (7.6, 'opacity:0;transform:translateX(270px)'), (9, 'opacity:0;transform:translateX(270px)')])
         + '.tk{stroke-dasharray:1}' + kf('tk', 9, [(0, 'stroke-dashoffset:1'), (2.7, 'stroke-dashoffset:1|ease-out'), (3.15, 'stroke-dashoffset:0'), (8, 'stroke-dashoffset:0|step-end'), (9, 'stroke-dashoffset:1')]))


def portal(name, w, h, bx, img, title, lines, tech, note):
    clip = 'M' + 'L'.join(f'{a} {b}' for a, b in cut(0, 0, w, h, br=30 if w < 500 else 40)) + 'Z'; xs, b2 = bars(*bx, cls=False); ix, iy, iw = img; size, lead, tx, ty = title
    k = iw / 1280; src, _ = picture(Image.open(os.path.join(OUT, '..', 'tools', 'portal.webp')).crop((0, 0, round((w - ix) / k * 2), round((h - iy) / k * 2))), round((w - ix) * 2), 88)
    o = f'<defs>{SHINE}<clipPath id="t"><path d="{clip}"/></clipPath><clipPath id="b"><path d="M' + 'L'.join(f'{n(a)} {n(b)}' for a, b in b2) + f'Z"/></clipPath><clipPath id="v"><path d="M{ix} {h}V{iy + 14}a14 14 0 0 1 14-14H{w}V{h}z"/></clipPath></defs><g clip-path="url(#t)"><path fill="{NAVY}" d="M0 0h{w}v{h}H0z"/>{xs}'
    o += f'<g clip-path="url(#b)"><rect class="s" x="{bx[0]}" y="{bx[1] - 160}" width="{bx[2]}" height="160" fill="url(#l)" style="--t:{bx[3] + 170}px"/></g>'
    o += T('Client portal', size, tx, ty) + ''.join(T(l, 18, tx, ty + 38 + i * lead, '#e3edf4', w=400) for i, l in enumerate(lines)) + T(tech, 18, tx, ty + 38 + len(lines) * lead + 16, WHITE if w < 500 else SKY)
    if note: o += T(note, 15, tx, h - 47, DIM, w=400)
    q = 42 if w < 500 else 46
    o += corner_arrow(w - q - (20 if w < 500 else 42), 30, q, '#fff', INK) + f'<g clip-path="url(#v)"><image x="{ix}" y="{iy}" width="{w - ix}" height="{h - iy}" href="{src}" preserveAspectRatio="xMinYMin slice"/></g><path fill="none" stroke="#fff" stroke-opacity=".2" d="M{ix} {h}V{iy + 14}a14 14 0 0 1 14-14H{w}"/>' + (toast(98, 376, .96) if w < 500 else toast(566, 300, 1)) + '</g>'
    save(name, w, h, o, NUDGE + TOAST + '.s{opacity:0;animation:s 8s linear infinite}@keyframes s{0%{opacity:.6;transform:none}26%,to{opacity:.6;transform:translateY(var(--t))}}', 'Client portal. ' + ' '.join(lines) + ' ' + tech + '. Example client shown.')


portal('portal', 846, 420, (330, 0, 328, 420), (366, 92, 640), (44, 25.5, 41, 90), ['Every client gets a login to ask for', 'changes, check their website is', 'online and read a monthly report.'], 'Node, Express, SQLite, Stripe', 'Example client shown')
portal('portal-phone', 360, 470, (150, -10, 260, 520), (20, 262, 470), (38, 25, 19, 70), ['Every client gets a login to ask for', 'changes, check their website is online', 'and read a monthly report.'], 'Node, Express, SQLite, Stripe', '')

# ── the badges: what I use ──────────────────────────────────────────
def bend(tag, values): return f'<animate attributeName="{tag}" dur="7s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.3;.5;.8;1" keySplines=".5 0 .3 1;.5 0 .3 1;.5 0 .3 1;.5 0 .3 1" values="{values}"/>'


CURVE = ['M34 84C34 30 142 30 142 84', 'M34 84C34 16 142 70 142 84', 'M34 84C34 16 142 70 142 84', 'M34 84C34 62 142 12 142 84', 'M34 84C34 30 142 30 142 84']
ART = {
    'Design': (NAVY, f'<path class="cv" d="{CURVE[0]}" fill="none" stroke="{SKY}" stroke-width="7">{bend("d", ";".join(CURVE))}</path><g stroke="#fff" stroke-width="2.500"><path class="mo" d="M34 84V30M142 84V30" opacity=".55">{bend("d", "M34 84V30M142 84V30;M34 84V18M142 84V52;M34 84V18M142 84V52;M34 84V50M142 84V16;M34 84V30M142 84V30")}</path></g>'
               + f'<path fill="#fff" d="M26 76h16v16H26zM134 76h16v16h-16z"/><circle cx="34" cy="30" r="7" fill="#fff">{bend("cy", "30;18;18;50;30")}</circle><circle cx="142" cy="30" r="7" fill="#fff">{bend("cy", "30;52;52;16;30")}</circle>'),
    'Build': (B3, f'<path class="bl" d="M58 28L30 56l28 28" fill="none" stroke="#fff" stroke-width="12"/><path class="br" d="M118 28l28 28-28 28" fill="none" stroke="#fff" stroke-width="12"/><path class="sl" d="M98 20L78 92" stroke="{INK}" stroke-width="12"/>'),
    'Store': (B1, f'<g class="s1"><path fill="{SKY}" d="M40 20h84l12 12v14H40z"/><path class="ld" fill="{INK}" d="M50 29h10v8H50z"/></g><g class="s2"><path fill="#fff" d="M40 51h96v18H40z"/><path class="ld l2" fill="{INK}" d="M50 56h10v8H50z"/></g><g class="s3"><path fill="{B3}" d="M40 74h96v18H52l-12-12z"/><path class="ld l3" fill="{INK}" d="M56 79h10v8H56z"/></g>'),
    'Ship': (NAVY, f'<path class="wa" fill="{B3}" d="M-60 84c30-14 60 6 90-2s60-10 90 2 60-10 90-2 30 4 30 4v40H-60z"/><g class="rk"><path class="fl" fill="#fff" d="M76 88h24l-12 22z"/><path fill="{SKY}" d="M88 14l24 26v44H64V40z"/><path fill="{INK}" d="M80 46h16v16H80z"/><path fill="#fff" d="M64 62L48 86h16zM112 62l16 24h-16z"/></g>'),
}
ART_CSS = ('.sl,.fl{transform-box:fill-box;transform-origin:center}.fl{transform-origin:50% 0;animation:fl .35s ease-in-out infinite alternate}@keyframes fl{from{transform:scaleY(.65)}}'
           + kf('bl', 5, [(0, 'transform:none|' + SMOOTH), (.5, move(-13)), (1.3, move(-13) + '|' + SPRING), (1.8, 'transform:none'), (5, 'transform:none')], delay=1) + kf('br', 5, [(0, 'transform:none|' + SMOOTH), (.5, move(13)), (1.3, move(13) + '|' + SPRING), (1.8, 'transform:none'), (5, 'transform:none')], delay=1)
           + kf('sl', 5, [(0, 'transform:none|cubic-bezier(.5,0,.2,1)'), (1.4, 'transform:rotate(180deg)'), (5, 'transform:rotate(180deg)')], delay=1.1)
           + ''.join(kf(f's{i + 1}', 6, [(0, 'transform:none|' + SMOOTH), (.45, move(18 if i != 1 else -18)), (1, move(18 if i != 1 else -18) + '|' + SPRING), (1.5, 'transform:none'), (6, 'transform:none')], delay=2 + i * .35) for i in range(3))
           + '.ld{animation:ld 1.4s steps(1) infinite}.l2{animation-delay:.5s}.l3{animation-delay:.9s}@keyframes ld{50%{fill:#7acaff}}.s1 .ld{animation-name:ld1}@keyframes ld1{50%{fill:#fff}}'
           + kf('rk', 8, [(0, 'transform:none|ease-in-out'), (1.2, 'transform:none'), (1.5, move(0, 5)), (1.9, move(0, 5) + '|cubic-bezier(.6,0,.9,.5)'), (2.7, move(0, -135) + '|step-end'), (3.3, move(0, 125) + '|' + SMOOTH), (4.9, 'transform:none|ease-in-out'), (6.4, move(0, -6)), (8, 'transform:none')], delay=1.5)
           + '.wa{animation:wa 6s linear infinite alternate}@keyframes wa{to{transform:translateX(50px)}}')
LOGOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logos.json')))  # shapes from Simple Icons (CC0)
LOGOS['MySQL'] = 'M12 2c5 0 9 1.500 9 3.500S17 9 12 9 3 7.500 3 5.500 7 2 12 2zM3 8.500c1.800 1.600 5.200 2.500 9 2.500s7.200-.900 9-2.500V12c0 2-4 3.500-9 3.500S3 14 3 12zM3 15c1.800 1.600 5.200 2.500 9 2.500s7.200-.900 9-2.500v3.500c0 2-4 3.500-9 3.500s-9-1.500-9-3.500z'  # its own logo is too fine to read this small
STACK = [('Design', ['Figma', 'HTML', 'CSS', 'GSAP', 'Three.js']), ('Build', ['JavaScript', 'TypeScript', 'React, Next.js', 'Node.js', 'Python, PHP']),
         ('Store', ['PostgreSQL', 'MySQL', 'SQLite', 'Prisma', 'Stripe']), ('Ship', ['Docker', 'nginx', 'Cloudflare', 'Git', 'GitHub'])]


NEXT = ['C#', 'C++', 'Unreal Engine', 'After Effects', 'Java', 'Lua']


def learning(x, y, rows):
    """"Learning next", with each name lighting up in turn."""
    o = ''; i = 0
    for r, names in enumerate(rows):
        cx = x
        if r == 0: t, w = text('Learning next:', 18, cx, y, DIM, w=400); o += t; cx += w + 8
        for name in names:
            t, w = text(name + ('' if name == NEXT[-1] else ','), 18, cx, y + r * 26, WHITE, w=500, attrs=f'class="n n{i}"'); o += t; cx += w + 8; i += 1
    return o


def badge(i, x, y, top, k=1):
    name, lines = STACK[i]; c, art = ART[name]
    o = f'<g class="b b{i}" style="transform-origin:{x + 88}px {y - top}px"><path fill="{B2}" d="M{x + 74} {y - top}h28v{top - 14}h-28z"/><path fill="{B1}" d="M{x + 88} {y - top}h14v{top - 14}h-14z"/><rect x="{x + 80}" y="{y - 20}" width="16" height="24" rx="4" fill="none" stroke="#cfe3f3" stroke-width="3.500"/>'
    o += f'<g transform="translate({n(x + 88 - 88 * k)} {y}) scale({k})">' + poly(cut(0, 0, 176, 296, br=24), PAPER) + f'<path fill="{c}" d="M0 0h176v112H0z"/><svg width="176" height="112">{art}</svg>' + T(name, 26, 16, 146, INK)
    for j, l in enumerate(lines): o += f'<path fill="{B2}" transform="translate(16 {161 + j * 25}) scale(.75)" d="{LOGOS[l.split(",")[0]]}"/>' + T(l, 16.5, 43, 175.5 + j * 25, INK, w=500)
    return o + '</g></g>'


SWAY = ART_CSS + ''.join(f'.n{i}{{animation-delay:{i * 1.2:.1f}s}}' for i in range(6)) + '.n{opacity:.62;animation:n 7.2s ease-in-out infinite}@keyframes n{0%,18%,to{opacity:.62}8%{opacity:1}}' + ''.join(f'.b{i}{{animation:b{i % 2} {7 + i * .8}s ease-in-out -{i * 1.7}s infinite}}' for i in range(4)) + '@keyframes b0{0%,to{transform:rotate(-1.1deg)}50%{transform:rotate(1deg)}}@keyframes b1{0%,to{transform:rotate(.9deg)}50%{transform:rotate(-1.1deg)}}'
STACK_ALT = 'One person, start to finish. ' + '. '.join(f'{a}: {", ".join(b)}' for a, b in STACK)

body = poly(cut(0, 0, 846, 584, tr=46), BLACK) + mixed(42, 88, 52, 'One person,', 'start to finish.') + f'<path fill="{B2}" d="M0 132h846v9H0z"/>'
for i, (x, y) in enumerate([(32, 202), (234, 186), (436, 210), (638, 194)]): body += badge(i, x, y, y - 136)
save('stack', 846, 584, body + learning(42, 553, [NEXT]), SWAY, STACK_ALT)
body = poly(cut(0, 0, 360, 1002, tr=30), BLACK) + T('One person,', 44, 18, 62) + T('start to finish.', 49, 18, 110, SKY, kind='f') + f'<path fill="{B2}" d="M0 140h360v7H0zM0 528h360v7H0z"/>'
for i, (x, y) in enumerate([(2, 196), (182, 206), (2, 592), (182, 584)]): body += badge(i, x, y, y - (142 if i < 2 else 530), .94)
save('stack-phone', 360, 1002, body + learning(18, 926, [NEXT[:2], NEXT[2:4], NEXT[4:]]), SWAY, STACK_ALT)

# ── the way out: the big name from the bottom of the website ─────────
MARK = '<defs><linearGradient id="x" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#1976c9"/><stop offset="1" stop-color="#084f92"/></linearGradient><linearGradient id="w" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#b5d3ea"/></linearGradient></defs>'
END_CSS = fly(52, 2) + '.m{animation:m 9s 2.500s infinite}.m1{animation-delay:2.600s}.m2{animation-delay:2.700s}.m3{animation-delay:2.800s}@keyframes m{0%{transform:none;animation-timing-function:cubic-bezier(.6,0,.9,.4)}5%{transform:translateY(var(--d));animation-timing-function:step-end}8%{transform:translateY(var(--d));animation-timing-function:cubic-bezier(.2,.8,.3,1)}14%{transform:translateY(-22px);animation-timing-function:ease-in-out}18%{transform:translateY(7px);animation-timing-function:ease-in-out}22%,to{transform:none}}'


def end(name, w, h, size, y, phone):
    body = MARK + poly(cut(0, 0, w, h, tl=30 if phone else 46), BLACK)
    if phone: body += T('Got an idea?', 40, 20, 78) + T('Say hello.', 46, 20, 124, SKY, kind='f')
    else: body += mixed(42, 92, 52, 'Got an idea?', 'Say hello.')
    q = 44 if phone else 52
    body += poly(cut(w - q - (20 if phone else 42), 48, q, q, tl=12, br=12), B2) + arrow(w - q - (20 if phone else 42), 48, q, 26, '#fff')
    floor = 'M' + 'L'.join(f'{a} {b}' for a, b in cut(0, 0, w, h, tl=30 if phone else 46)) + 'Z'; body += f'<defs><clipPath id="f"><path d="{floor}"/></clipPath></defs><g clip-path="url(#f)">'  # they drop out of the panel, not over the page
    ws = [text(c, size, 0, 0, track=0)[1] for c in 'XLeo']; tr = -.075 * size; x = (w - sum(ws) - 3 * tr) / 2
    for i, c in enumerate('XLeo'):
        body += f'<g class="m m{i}" style="--d:{size}px">' + T(c, size, x, y, 'url(#x)' if i == 0 else 'url(#w)', track=0) + '</g>'; x += ws[i] + tr
    body += '</g>'
    save(name, w, h, body, END_CSS, 'Got an idea? Say hello at xleo.dev.')


end('end', 846, 420, 340, 382, False)
end('end-phone', 360, 316, 156, 286, True)

# ── letter shapes for tools/activity.mjs and tools/code.mjs, which redraw their panels every night without needing the fonts ──
shapes = {}
for key, kind, wg, chars in [('bold', 'g', 600, ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-%'), ('body', 'g', 500, ' 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,-%'), ('slant', 'f', 300, ' abcdefghijklmnopqrstuvwxyz.'), ('mono', 'm', 500, ''.join(map(chr, range(32, 127))))]:
    shapes[key] = {}
    for ch in chars:
        p, wd = text(ch, 100, 0, 0, w=wg, kind=kind, track=0)
        shapes[key][ch] = [round(wd, 1), p.split(' d="')[1][:-3]]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'letters.json'), 'w', newline='\n') as f: json.dump(shapes, f, separators=(',', ':'))
