import json
import os
from datetime import date, timedelta
from pathlib import Path

import flet as ft

QURAN = json.loads(Path(__file__).with_name("quran.json").read_text(encoding="utf-8"))
STATE_FILE = Path(os.getenv("FLET_APP_STORAGE_DATA", ".")) / "streak.json"
RESTORES = 5  # مرات الاسترجاع في الشهر

PAGES = {}
for i, surah in enumerate(QURAN):
    for n, text, p in surah["a"]:
        PAGES.setdefault(p, []).append((i, n, text))


def ar(n):
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


def days_since(day):
    return (date.today() - date.fromisoformat(day)).days


def save(s):
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s), encoding="utf-8")
    tmp.replace(STATE_FILE)


def load():
    s = {"count": 0, "best": 0, "last": None, "page": 1,
         "lost": None, "month": "", "used": 0}
    if STATE_FILE.exists():
        s.update(json.loads(STATE_FILE.read_text(encoding="utf-8")))
    # يوم سماح والشعلة باهتة، وبعدها 48 ساعة للاسترجاع
    if s["count"] and days_since(s["last"]) > 2:
        s["lost"] = {"count": s["count"], "last": s["last"]}
        s["count"] = 0
    if s["lost"] and days_since(s["lost"]["last"]) > 4:
        s["lost"] = None
    month = date.today().isoformat()[:7]
    if s["month"] != month:
        s["month"], s["used"] = month, 0
    return s


def main(page: ft.Page):
    page.title = "وِردي"
    page.rtl = True
    page.fonts = {"quran": "AmiriQuran.ttf"}
    page.theme = ft.Theme(color_scheme_seed="#0f6b4f")
    shown = [None]

    def goto(number):
        s = load()
        s["page"] = min(max(number, 1), 604)
        save(s)
        render()

    def type_page(e):
        if e.control.value.strip().isdecimal():
            goto(int(e.control.value))

    def read(e):
        s = load()
        if not s["count"] or days_since(s["last"]) > 0:
            s["count"] += 1  # يبدأ العد من أول يوم
            s["last"] = date.today().isoformat()
            s["best"] = max(s["best"], s["count"])
        s["page"] = s["page"] % 604 + 1
        save(s)
        render()

    def restore(e):
        s = load()
        if s["lost"] and s["used"] < RESTORES:
            if not s["count"]:
                s["last"] = (date.today() - timedelta(days=1)).isoformat()
            s["count"] += s["lost"]["count"]
            s["best"] = max(s["best"], s["count"])
            s["lost"] = None
            s["used"] += 1
            save(s)
        render()

    def render():
        s = load()
        save(s)
        shown[0] = date.today()
        gap = days_since(s["last"]) if s["count"] else None
        if gap is None:
            message = "اقرأ صفحة وابدأ الاستريك"
        elif gap <= 0:
            message = f"ورد النهارده تم. أطول استريك: {ar(s['best'])}"
        elif gap == 1:
            message = "اقرأ صفحة النهارده عشان الاستريك يزيد"
        else:
            message = "⏳ الشعلة بهتت! اقرأ قبل ما اليوم يخلص"
        lit = gap is not None and gap <= 1
        number = s["page"]

        head = [
            ft.Row([
                ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, size=36,
                        color=ft.Colors.ORANGE if lit else ft.Colors.GREY),
                ft.Text(ar(s["count"]), size=26, weight=ft.FontWeight.BOLD),
                ft.Text(message, expand=True),
            ]),
        ]
        if s["lost"] and s["used"] < RESTORES:
            head.append(ft.FilledButton(
                f"استرجاع {ar(s['lost']['count'])} يوم (باقي {ar(RESTORES - s['used'])})",
                on_click=restore))
        head.append(ft.Row([
            ft.Dropdown(
                expand=True,
                value=str(PAGES[number][0][0]),
                options=[ft.DropdownOption(key=str(i), text=x["n"])
                         for i, x in enumerate(QURAN)],
                on_select=lambda e: goto(QURAN[int(e.control.value)]["a"][0][2]),
            ),
            ft.TextField(label="صفحة", value=str(number), width=90,
                         keyboard_type=ft.KeyboardType.NUMBER, on_submit=type_page),
        ]))

        blocks, parts = [], []

        def flush():
            if parts:
                blocks.append(ft.Text(" ".join(parts), font_family="quran", size=26,
                                      text_align=ft.TextAlign.JUSTIFY))
                parts.clear()

        for i, n, text in PAGES[number]:
            if n == 1:
                flush()
                blocks.append(ft.Text(QURAN[i]["n"], font_family="quran", size=24,
                                      text_align=ft.TextAlign.CENTER))
            parts.append(f"{text} ﴿{ar(n)}﴾")
        flush()

        foot = ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
            ft.OutlinedButton("السابقة", on_click=lambda e: goto(number - 1)),
            ft.FilledButton("قرأت الصفحة", on_click=read),
            ft.OutlinedButton("التالية", on_click=lambda e: goto(number + 1)),
        ])

        page.controls.clear()
        page.add(ft.SafeArea(expand=True, content=ft.Column(
            expand=True,
            controls=head + [
                ft.ListView(key=f"page{number}", expand=True, controls=blocks),
                foot,
            ],
        )))

    def resume(e):
        if shown[0] != date.today():
            render()

    page.on_app_lifecycle_state_change = resume
    render()


ft.run(main)
