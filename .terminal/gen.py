#!/usr/bin/env python3
"""Генератор оформления «Терминал» для профиля GitHub lackyhy.

Делает набор SVG (окна терминала, кнопки контактов, карточки проектов) со встроенным
JetBrains Mono (урезанным до нужных символов) и README.md. Имена файлов содержат хэш
содержимого — браузеры не покажут старую картинку из кэша.
"""
import base64, datetime, hashlib, io, json, os, sys
from xml.sax.saxutils import escape
from fontTools import subset
from fontTools.ttLib import TTFont

import urllib.request

OUT = sys.argv[1]                                  # каталог репозитория профиля
LOGIN = os.environ.get("PROFILE_LOGIN", "lackyhy")
FONT_REGULAR = os.environ.get("FONT_REGULAR", os.path.expanduser("~/Library/Fonts/JetBrainsMonoNerdFont-Regular.ttf"))
FONT_BOLD = os.environ.get("FONT_BOLD", os.path.expanduser("~/Library/Fonts/JetBrainsMonoNerdFont-Bold.ttf"))
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")

# ── содержимое ─────────────────────────────────────────────────────────────
NAME = "Lcky"
ABOUT = "пишу инструменты для серверов, сетей и терминала"
PLACE = "Москва, Россия"
STACK = "C++ · Go · Rust · TypeScript · Python · C"
CONTACTS = [  # (сервис, подпись, ссылка)
    ("telegram", "@aboutLcky", "https://t.me/aboutLcky"),
    ("discord", "сервер", "https://discord.gg/A4VyFrNybX"),
    ("steam", "lackyhyyy_Xxx", "https://steamcommunity.com/id/lackyhyyy_Xxx"),
]
PROJECTS = [  # (имя, язык, звёзды, описание, ascii-миниатюра)
    ("7SCW", "C++", 9, "консольный комбайн для управления Windows",
     ["┌─────────┐", "│ C:\\> _  │", "│ [1] [2] │", "└─────────┘"]),
    ("servstat", "Go", 0, "мониторинг серверов: агент, хаб и трей",
     [" ▂▃▅▇▅▃▆█", " cpu  18%", " net ↓ ↑", " ●●●●●○○"]),
    ("asciikino", "Rust", 1, "процедурное ASCII-кино в терминале",
     ["  .:-=+*#%@", " *  . o  .", "  ~~~~~~~~", " #%@ ▶ 24fps"]),
    ("Protocol-list", "—", 2, "шпаргалка по кодам HTTP на русском",
     ["200 OK", "301 →", "404 ??", "503 ..."]),
]
REPOS_URL = "https://github.com/lackyhy?tab=repositories"

# ── палитра ────────────────────────────────────────────────────────────────
BG, BAR, EDGE = "#15120d", "#1e1a13", "#2e2719"
TX, AMBER, DIM, CY, RED = "#eadcbe", "#ffb22e", "#8d7d5d", "#7cc8b5", "#e46a4e"
CW = 0.6  # ширина символа JetBrains Mono в em

# ── данные с GitHub: коммиты по неделям, звёзды, число репозиториев ────────
def graphql(query):
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
                                 headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))["data"]


repo_q = " ".join(f'r{i}: repository(owner:"{LOGIN}", name:"{p[0]}") {{ stargazerCount }}' for i, p in enumerate(PROJECTS))
data = graphql(f"""{{ user(login:"{LOGIN}") {{ createdAt repositories(privacy:PUBLIC, ownerAffiliations:OWNER) {{ totalCount }}
  contributionsCollection {{ contributionCalendar {{ totalContributions weeks {{ contributionDays {{ contributionCount date }} }} }} }} }} {repo_q} }}""")
cal = data["user"]["contributionsCollection"]["contributionCalendar"]
WEEKS = [(wk["contributionDays"][0]["date"], sum(d["contributionCount"] for d in wk["contributionDays"])) for wk in cal["weeks"]]
TOTAL = cal["totalContributions"]
REPOS = data["user"]["repositories"]["totalCount"]
CREATED = data["user"]["createdAt"][:7]
PROJECTS = [(n, l, data[f"r{i}"]["stargazerCount"] if data.get(f"r{i}") else s, d, a) for i, (n, l, s, d, a) in enumerate(PROJECTS)]
MONTHS_GEN = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
MONTHS = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]

TEXTS = []  # весь текст — для урезания шрифта


def t(s):
    TEXTS.append(s)
    return escape(s)


def plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def w(s, size):
    return len(s) * size * CW


# ── шрифты ─────────────────────────────────────────────────────────────────
def font_face(path, weight, chars):
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = []
    opts.name_IDs = []
    opts.hinting = False
    f = TTFont(path)
    s = subset.Subsetter(opts)
    s.populate(text=chars)
    s.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:J;font-weight:{weight};src:url(data:font/woff2;base64,{b64}) format('woff2')}}"


def style(fonts):
    return (f"<style>{fonts}text{{font-family:J,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;fill:{TX}}}"
            f".a{{fill:{AMBER}}}.d{{fill:{DIM}}}.c{{fill:{CY}}}.b{{font-weight:700}}"
            f"@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>")


# ── анимация (SMIL; без поддержки всё просто видно сразу) ─────────────────
def reveal(at):
    return f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{0.999 if at else 0};1" dur="{max(at, 0.01):.2f}s" fill="freeze"/>'


def typed(id_, x, y, text_w, at, n, h=22):
    vals = ";".join(f"{text_w * i / n:.1f}" for i in range(n + 1))
    times = ";".join(f"{i / n:.3f}" for i in range(n + 1))
    dur = max(n * 0.055, 0.1)
    return (f'<clipPath id="{id_}"><rect x="{x}" y="{y - h + 6}" height="{h}" width="{text_w:.1f}">'
            f'<animate attributeName="width" values="0;{vals}" keyTimes="0;{";".join(f"{at / (at + dur) + (1 - at / (at + dur)) * i / n:.3f}" for i in range(n + 1))}" '
            f'dur="{at + dur:.2f}s" calcMode="discrete" fill="freeze"/></rect></clipPath>')


def cursor(x, y, at):
    return (f'<rect x="{x:.1f}" y="{y - 14}" width="9" height="18" fill="{AMBER}">'
            f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.05s" begin="{at:.2f}s" repeatCount="indefinite"/></rect>')


PROMPT = "lcky@moscow ~ $ "


def prompt_line(id_, x, y, cmd, at, size=15):
    pw = w(PROMPT, size)
    cw = w(cmd, size)
    return (typed(id_, x + pw, y, cw, at, len(cmd)) +
            f'<text x="{x}" y="{y}" font-size="{size}"><tspan class="d">{t(PROMPT)}</tspan></text>'
            f'<text x="{x + pw:.1f}" y="{y}" font-size="{size}" class="a" clip-path="url(#{id_})">{t(cmd)}</text>'), at + len(cmd) * 0.055 + 0.15


def window(width, height, title, body, dots=True):
    bar = 34
    head = (f'<rect width="{width}" height="{height}" rx="10" fill="{BG}" stroke="{EDGE}"/>'
            f'<path d="M1 {bar}H{width - 1}" stroke="{EDGE}"/>'
            f'<path d="M1 11a10 10 0 0 1 10-10H{width - 11}a10 10 0 0 1 10 10V{bar}H1z" fill="{BAR}"/>')
    if dots:
        head += "".join(f'<circle cx="{18 + i * 18}" cy="17" r="5.5" fill="{c}"/>' for i, c in enumerate([RED, AMBER, CY]))
    head += f'<text x="{width / 2}" y="22" font-size="12" class="d" text-anchor="middle">{t(title)}</text>'
    scan = (f'<pattern id="sl" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="{AMBER}" fill-opacity=".03"/></pattern>'
            f'<rect x="1" y="{bar + 1}" width="{width - 2}" height="{height - bar - 2}" rx="9" fill="url(#sl)"/>')
    return head + body + scan


# ── сборка SVG ─────────────────────────────────────────────────────────────
def svg(width, height, inner, label, fonts):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
            f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>{style(fonts)}{inner}</svg>')


def build(fonts):
    out = {}
    W = 840

    # 1. whoami
    x, y = 26, 74
    body, at = "", 0.3
    s, at = prompt_line("p1", x, y, "whoami", at); body += s
    body += f'<g>{reveal(at)}<text x="{x}" y="{y + 50}" font-size="44" class="a b" style="filter:drop-shadow(0 0 10px rgba(255,178,46,.35))">{t(NAME)}</text>'
    body += f'<text x="{x}" y="{y + 80}" font-size="15">{t(ABOUT)}<tspan class="d">{t("  ·  " + PLACE)}</tspan></text></g>'
    at += 0.4
    s, at = prompt_line("p2", x, y + 122, "cat ~/.stack", at); body += s
    body += f'<g>{reveal(at)}<text x="{x}" y="{y + 148}" font-size="15" class="c">{t(STACK)}</text></g>'
    at += 0.35
    s, at = prompt_line("p3", x, y + 190, "open ~/.contacts", at); body += s
    body += cursor(x + w(PROMPT + "open ~/.contacts", 15) + 4, y + 190, at)
    h = y + 214
    out["whoami"] = svg(W, h, window(W, h, "lcky@moscow — zsh — 1:whoami", body), f"{NAME}: {ABOUT}. {PLACE}. Стек: {STACK}", fonts)

    # 2. кнопки контактов + «все репозитории»
    for name, handle, _ in CONTACTS + [("все репозитории →", "", REPOS_URL)]:
        label = f"[ {name} {handle} ]" if handle else f"[ {name} ]"
        bw = int(w(label, 15) + 36)
        hs = f'<tspan class="d"> {t(handle)}</tspan>' if handle else ""
        inner = (f'<rect x=".5" y=".5" width="{bw - 1}" height="43" rx="8" fill="{BG}" stroke="{EDGE}"/>'
                 f'<text x="{bw / 2}" y="27" font-size="15" text-anchor="middle"><tspan class="d">[ </tspan><tspan class="a b">{t(name)}</tspan>{hs}<tspan class="d"> ]</tspan></text>')
        TEXTS.append(label)
        key = "btn-repos" if name.startswith("все") else "btn-" + name
        out[key] = svg(bw, 44, inner, name, fonts)

    # 3. заголовок проектов
    hh = 72
    s, _ = prompt_line("p4", 26, 60, "ls -l ~/projects --sort=stars", 0.2)
    out["projects"] = svg(W, hh, window(W, hh, "2:projects", s, dots=False), "ls -l ~/projects", fonts)

    # 4. карточки проектов
    CWID, CH = 412, 132
    for i, (name, lang, stars, desc, art) in enumerate(PROJECTS):
        inner = (f'<rect x=".5" y=".5" width="{CWID - 1}" height="{CH - 1}" rx="10" fill="{BG}" stroke="{EDGE}"/>'
                 f'<text x="18" y="30" font-size="12" class="d">{t("drwxr-xr-x")}</text>'
                 f'<text x="{CWID - 18}" y="30" font-size="12" text-anchor="end"><tspan class="d">{t(lang)}  </tspan><tspan class="a">{t("★" + str(stars))}</tspan></text>'
                 f'<text x="18" y="62" font-size="22" class="c b">{t(name + "/")}</text>')
        # описание переносим по ширине левой колонки
        words, lines, cur = desc.split(), [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 > 26:
                lines.append(cur); cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        for j, ln in enumerate(lines[:2]):
            inner += f'<text x="18" y="{88 + j * 19}" font-size="13">{t(ln)}</text>'
        ax = CWID - 18
        for j, ln in enumerate(art):
            inner += f'<text x="{ax}" y="{64 + j * 15}" font-size="11.5" class="a" text-anchor="end" opacity=".85" xml:space="preserve">{t(ln)}</text>'
        out[f"proj-{name.lower()}"] = svg(CWID, CH, inner, f"{name} — {desc} ({lang}, ★{stars})", fonts)

    # 5. активность
    x, y = 26, 74
    body = ""
    s, at = prompt_line("p5", x, y, "git log --since=1.year --oneline | wc -l", 0.3); body += s
    gx, gy, gw, gh = x, y + 26, W - 2 * x, 70
    mx = max(c for _, c in WEEKS) or 1
    bw = gw / len(WEEKS)
    bars = ""
    last_m, last_lbl = None, -9
    for i, (d, c) in enumerate(WEEKS):
        hgt = 3 if c == 0 else max(5, (c / mx) ** 0.5 * gh)
        op = .22 if c == 0 else .45 + .55 * (c / mx) ** 0.5
        bx = gx + i * bw
        bars += f'<rect x="{bx + 1:.1f}" y="{gy + gh - hgt:.1f}" width="{bw - 2:.1f}" height="{hgt:.1f}" rx="1.5" fill="{AMBER}" fill-opacity="{op:.2f}"/>'
        m = int(d[5:7])
        if m != last_m and i < len(WEEKS) - 2 and i - last_lbl >= 3:
            bars += f'<text x="{bx + 1:.1f}" y="{gy + gh + 18}" font-size="11" class="d">{t(MONTHS[m - 1])}</text>'
            last_lbl = i
        if m != last_m:
            last_m = m
    body += f'<g>{reveal(at)}{bars}</g>'
    since = f"{MONTHS_GEN[int(CREATED[5:7]) - 1]} {CREATED[:4]}"
    body += f'<g>{reveal(at + .3)}<text x="{x}" y="{gy + gh + 50}" font-size="15"><tspan class="a b">{t(str(TOTAL))}</tspan>{t(" коммитов за год  ·  ")}<tspan class="a b">{REPOS}</tspan>{t(" " + plural(REPOS, "репозиторий", "репозитория", "репозиториев") + "  ·  на GitHub с " + since)}</text></g>'
    py = gy + gh + 92
    body += f'<text x="{x}" y="{py}" font-size="15" class="d">{t(PROMPT)}</text>' + cursor(x + w(PROMPT, 15) + 2, py, at + .5)
    h = py + 26
    upd = datetime.date.today().strftime("%d.%m.%Y")
    body += f'<text x="{W - x}" y="{py}" font-size="11" class="d" text-anchor="end">{t("обновлено " + upd)}</text>'
    out["activity"] = svg(W, h, window(W, h, "3:activity", body, dots=False), f"{TOTAL} коммитов за год, {REPOS} репозиториев", fonts)
    return out


# первый проход — собрать весь текст, второй — с урезанными шрифтами
build("")
chars = "".join(TEXTS) + PROMPT + "0123456789"
fonts = font_face(FONT_REGULAR, 400, chars) + font_face(FONT_BOLD, 700, chars)
files = build(fonts)

tdir = os.path.join(OUT, "assets", "term")
os.makedirs(tdir, exist_ok=True)
# GitHub несколько минут показывает закэшированный README — оставляем картинки, на которые
# ссылается предыдущая версия, и удаляем всё, что старше неё
import re
prev = set()
try:
    prev = set(re.findall(r"assets/term/([\w.-]+\.svg)", open(os.path.join(OUT, "README.md")).read()))
except OSError:
    pass
for old in os.listdir(tdir):
    if old.endswith(".svg") and old not in prev:
        os.remove(os.path.join(tdir, old))
names = {}
for k, v in files.items():
    hsh = hashlib.sha1(v.encode()).hexdigest()[:8]
    fn = f"assets/term/{k}-{hsh}.svg"
    open(os.path.join(OUT, fn), "w").write(v)
    names[k] = fn


def img(k, attrs):
    return f'<img src="{names[k]}" {attrs}>'


btns = "&nbsp;".join(f'<a href="{url}">{img("btn-" + n, f'height="44" alt="{n} {h}"')}</a>' for n, h, url in CONTACTS)
projs = PROJECTS
cards = [f'<a href="https://github.com/lackyhy/{p[0]}">{img("proj-" + p[0].lower(), f'width="49%" alt="{p[0]}: {p[3]}"')}</a>' for p in projs]
readme = f"""<div align="center">

{img("whoami", f'width="100%" alt="{NAME} — {ABOUT}"')}

{btns}

{img("projects", 'width="100%" alt="ls -l ~/projects"')}

{cards[0]}&nbsp;{cards[1]}
{cards[2]}&nbsp;{cards[3]}

{img("activity", f'width="100%" alt="{TOTAL} коммитов за год"')}

<a href="{REPOS_URL}">{img("btn-repos", 'height="44" alt="все репозитории"')}</a>

</div>
"""
open(os.path.join(OUT, "README.md"), "w").write(readme)
for k, fn in names.items():
    print(f"{os.path.getsize(os.path.join(OUT, fn)) // 1024:4d} КБ  {fn}")
