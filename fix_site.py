#!/usr/bin/env python3
"""
fix_site.py: точечные SEO-правки сайта planeta-ladariya.online

Запуск из корня репозитория (там, где index.html, blog/, news/):

    python fix_site.py            # пробный прогон: ничего не меняет, только показывает отчёт
    python fix_site.py --apply    # применить правки

Что делает:
  1. Сокращает слишком длинные <title> (> 60 знаков): убирает « | Planeta Ladariya».
     То же в og:title.
  2. Заменяет короткие description на подготовленные (см. DESC_OVERRIDES).
  3. В статьях блога и новостей перенаправляет ссылки «цены» с главной
     (index.html#cena) на страницу b2g-government.html или b2b-studio.html.
  4. Убирает битую ссылку на obuchenie-neyrosetey-komputernoe-zrenie-dlya-robotov.html
     (подставляет рабочую статью, где это возможно).
  5. Обновляет title у index.html, b2g-government.html, b2b-studio.html.
  6. Убирает обещание «снижаем затраты до 30%» из description страницы для бизнеса.
  7. Прописывает реальные URL в ai-catalog.json и смягчает формулировку про «40% обращений».

Откат: git checkout -- .   (если перед запуском всё было закоммичено)
"""
import json
import re
import sys
from pathlib import Path

APPLY = "--apply" in sys.argv
ROOT = Path(".")
BRAND = " | Planeta Ladariya"
TITLE_MAX = 60
DESC_MIN, DESC_MAX = 110, 160

# ---------- настройки ----------

# Статьи про бизнес и роботов: ссылки «цены» ведут на страницу для бизнеса
B2B_ARTICLES = {
    "kak-malomu-biznesu-zapustit-ii-agenta-za-vyhodnye.html",
    "zachem-biznesu-sobstvennye-navyki-robotov.html",
    "kak-chasto-obsluzhivat-robota.html",
    "robosobaki-dlya-okhrany-territorii.html",
    "robot-administrator-na-resepshene.html",
}

BROKEN_SLUG = "obuchenie-neyrosetey-komputernoe-zrenie-dlya-robotov.html"

# Чем заменить битую ссылку в блоке «Читайте также» (None = просто удалить пункт)
BROKEN_REPLACEMENT = {
    "lokalnyy-ii-chto-eto-i-pochemu-nuzhen.html": (
        "lokalnyy-ii-bezopasnost-dannyh.html",
        "«Мои документы улетят в облако?»: миф о безопасности локального ИИ",
    ),
    "lokalnyy-ii-vs-chatgpt.html": (
        "lokalnyy-ii-bezopasnost-dannyh.html",
        "«Мои документы улетят в облако?»: миф о безопасности локального ИИ",
    ),
    "robosobaki-dlya-okhrany-territorii.html": (
        "robot-administrator-na-resepshene.html",
        "Робот-администратор на ресепшене: миф или реальность",
    ),
    "zachem-biznesu-sobstvennye-navyki-robotov.html": (
        "robot-administrator-na-resepshene.html",
        "Робот-администратор на ресепшене: миф или реальность",
    ),
}

# Новые description (старый текст ищется по имени файла и меняется во всём файле:
# meta description, og:description и JSON-LD)
DESC_OVERRIDES = {
    "blog/kogda-ii-chestno-govorit-dannyh-net.html": (
        "Почему ИИ-справочник должен честно отвечать «данных нет»: как это защищает "
        "доверие жителей, снижает риски и показывает пробелы в документах."
    ),
    "news/index.html": (
        "Короткие разборы новых сервисов и изменений вокруг ИИ для бизнеса и "
        "организаций: что появилось, как это настроить и кому подходит."
    ),
}

# Новые title для основных страниц (без бренда, чтобы влезть в 60 знаков)
PAGE_TITLES = {
    "index.html": "Локальный ИИ для администраций и бизнеса в Башкортостане",
    "b2g-government.html": "Локальный ИИ-справочник для администраций | ФЗ-243",
    "b2b-studio.html": "ИИ-ассистент для бизнеса: локальный ИИ без облака",
}

# Замена обещания в description страницы для бизнеса
B2B_OLD_DESC = (
    "Автономные ИИ-агенты и программные фабрики для коммерческого сектора: "
    "снижаем операционные затраты до 30%, локальные модели без облака."
)
B2B_NEW_DESC = (
    "Локальные ИИ-агенты и ассистенты для малого и среднего бизнеса: база знаний "
    "для сотрудников, ответы клиентам, модели без облака. Эффект считаем на пилоте."
)

# ai-catalog.json: реальные адреса вместо главной
CATALOG_URLS = {
    "knowledge:llms-txt": "https://planeta-ladariya.online/llms.txt",
    "knowledge:sitemap": "https://planeta-ladariya.online/sitemap.xml",
    "knowledge:b2g-government": "https://planeta-ladariya.online/b2g-government.html",
    "knowledge:b2b-studio": "https://planeta-ladariya.online/b2b-studio.html",
    "knowledge:calculator": "https://planeta-ladariya.online/calculator.html",
    "knowledge:blog": "https://planeta-ladariya.online/blog/index.html",
    "knowledge:contact": "https://planeta-ladariya.online/contact.html",
}
CATALOG_OLD_CLAIM = "Автоматизация 40% обращений граждан вне облачных платформ согласно ФЗ-243."
CATALOG_NEW_CLAIM = (
    "Ответы жителям на типовые вопросы по документам администрации без облачных "
    "платформ. Какая доля обращений закрывается, определяется на пилоте."
)

# Подписи ссылок после перенаправления на b2g-government.html
B2G_ANCHOR_TEXT = {
    "цен": "пилота",
    "на главной странице": "на странице для администраций",
    "«Цены» на главной странице": "«Пилот: состав и стоимость» на странице для администраций",
}

# ---------- служебное ----------

report = []   # (файл, что сделано)
warnings = []


def log(path, msg):
    report.append((str(path), msg))


def warn(path, msg):
    warnings.append((str(path), msg))


EOL = {}  # путь -> исходный перевод строки (CRLF/LF), чтобы git не видел «изменённой» каждую строку


def read(p):
    raw = p.read_bytes().decode("utf-8")
    EOL[str(p)] = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n")


def write(p, text):
    if APPLY:
        eol = EOL.get(str(p), "\n")
        p.write_bytes(text.replace("\n", eol).encode("utf-8"))


def get_title(s):
    m = re.search(r"<title>(.*?)</title>", s, re.S)
    return m.group(1) if m else None


def get_desc(s):
    m = re.search(r'<meta name="description" content="(.*?)"', s)
    return m.group(1) if m else None


def set_title(s, old, new):
    s = s.replace(f"<title>{old}</title>", f"<title>{new}</title>")
    s = s.replace(f'<meta property="og:title" content="{old}"', f'<meta property="og:title" content="{new}"')
    return s


# ---------- 1-2. title и description ----------

def fix_title_desc(path, s):
    rel = path.as_posix()
    title = get_title(s)
    if title and len(title) > TITLE_MAX and title.endswith(BRAND):
        short = title[: -len(BRAND)]
        if len(short) <= TITLE_MAX:
            s = set_title(s, title, short)
            log(rel, f"title {len(title)} → {len(short)}: «{short}»")
        else:
            warn(rel, f"title слишком длинный даже без бренда ({len(short)}): «{short}», сократите вручную")
    if rel in DESC_OVERRIDES:
        old = get_desc(s)
        new = DESC_OVERRIDES[rel]
        if old and old != new:
            s = s.replace(old, new)
            log(rel, f"description {len(old)} → {len(new)}")
    d = get_desc(s)
    if d and not (DESC_MIN <= len(d) <= DESC_MAX) and rel not in DESC_OVERRIDES:
        warn(rel, f"description {len(d)} знаков (норма {DESC_MIN}–{DESC_MAX}): проверьте вручную")
    return s


# ---------- 3. ссылки «цены» ----------

CENA_RE = re.compile(r'<a href="\.\./index\.html#cena">([^<]*)</a>')
UBIZ_RE = re.compile(r'<a href="\.\./index\.html#uslugi">(ИИ-справочник для малого бизнеса)</a>')


def fix_links(path, s):
    name = path.name
    m = re.search(r'(<div class="prose">)(.*)', s, re.S)
    if not m:
        return s
    head, body = s[: m.start(2)], m.group(2)
    to_b2b = name in B2B_ARTICLES
    target = "../b2b-studio.html" if to_b2b else "../b2g-government.html"

    def repl_cena(mm):
        text = mm.group(1)
        if not to_b2b:
            text = B2G_ANCHOR_TEXT.get(text, text)
        return f'<a href="{target}">{text}</a>'

    body, n1 = CENA_RE.subn(repl_cena, body)
    body, n2 = UBIZ_RE.subn(r'<a href="../b2b-studio.html">\1</a>', body)
    if n1 or n2:
        log(path.as_posix(), f"ссылки: «цены» → {target.split('/')[-1]} ×{n1}, «справочник для малого бизнеса» → b2b-studio ×{n2}")
    return head + body


# ---------- 4. битая ссылка ----------

LI_RE = re.compile(r'\n?[ \t]*<li><a href="' + re.escape(BROKEN_SLUG) + r'">[^<]*</a></li>')
INLINE_RE = re.compile(r';\s*о том,[^<;]*<a href="' + re.escape(BROKEN_SLUG) + r'">[^<]*</a>')


def fix_broken(path, s):
    if BROKEN_SLUG not in s:
        return s
    name = path.name
    repl = BROKEN_REPLACEMENT.get(name)
    if repl and repl[0] in s:
        # такая ссылка уже есть в «Читайте также»: просто удалим пункт
        repl = None
    if repl:
        li = f'\n            <li><a href="{repl[0]}">{repl[1]}</a></li>'
        s, n = LI_RE.subn(li, s, count=1)
        s = LI_RE.sub("", s)
        log(path.as_posix(), f"битая ссылка заменена на {repl[0]}")
    else:
        s, n = LI_RE.subn("", s)
        if n:
            log(path.as_posix(), "битая ссылка удалена из «Читайте также»")
    s, n2 = INLINE_RE.subn("", s)
    if n2:
        log(path.as_posix(), "битая ссылка удалена из текста")
    if BROKEN_SLUG in s:
        warn(path.as_posix(), "осталась ссылка на несуществующую статью про компьютерное зрение: уберите вручную")
    return s


# ---------- 5-6. основные страницы ----------

def fix_main_pages():
    for name, new in PAGE_TITLES.items():
        p = ROOT / name
        if not p.exists():
            warn(name, "файл не найден")
            continue
        s = read(p)
        old = get_title(s)
        if old and old != new:
            s = set_title(s, old, new)
            log(name, f"title «{old}» → «{new}» ({len(new)})")
        if name == "b2b-studio.html" and B2B_OLD_DESC in s:
            s = s.replace(B2B_OLD_DESC, B2B_NEW_DESC)
            log(name, "description: убрано обещание «до 30%»")
        write(p, s)


# ---------- 7. ai-catalog.json ----------

def fix_catalog():
    p = ROOT / "ai-catalog.json"
    if not p.exists():
        return
    data = json.loads(read(p))
    changed = 0
    for e in data.get("entries", []):
        for key, url in CATALOG_URLS.items():
            if e.get("identifier", "").endswith(key) and e.get("url") != url:
                e["url"] = url
                changed += 1
        if CATALOG_OLD_CLAIM in e.get("description", ""):
            e["description"] = e["description"].replace(CATALOG_OLD_CLAIM, CATALOG_NEW_CLAIM)
            changed += 1
    if changed:
        log("ai-catalog.json", f"обновлено полей: {changed}")
        write(p, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


# ---------- запуск ----------

def main():
    if not (ROOT / "index.html").exists():
        sys.exit("Запустите скрипт из корня репозитория (рядом с index.html).")

    targets = []
    for folder in ("blog", "news"):
        d = ROOT / folder
        if d.exists():
            targets += sorted(x for x in d.glob("*.html") if x.name != "_article-template.html")

    for p in targets:
        s0 = read(p)
        s = fix_title_desc(p, s0)
        s = fix_links(p, s)
        s = fix_broken(p, s)
        if s != s0:
            write(p, s)

    fix_main_pages()
    fix_catalog()

    mode = "ПРИМЕНЕНО" if APPLY else "ПРОБНЫЙ ПРОГОН (файлы не менялись, добавьте --apply)"
    print(f"=== {mode} ===\n")
    files = sorted({f for f, _ in report})
    for f in files:
        print(f)
        for ff, msg in report:
            if ff == f:
                print("   +", msg)
    print(f"\nИзменено файлов: {len(files)}")
    if warnings:
        print("\nНужна ручная проверка:")
        for f, msg in warnings:
            print(f"   ! {f}: {msg}")


if __name__ == "__main__":
    main()
