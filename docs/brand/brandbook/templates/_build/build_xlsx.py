"""Собирает templates/excel/NerdMark-model.xlsx — оформление финансовой модели.

Запуск: python3 build_xlsx.py
Стили ячеек, цвета вкладок, форматы — по README брендбука, раздел 10.
Именованные стили видны в галерее «Стили ячеек» Excel и в панели стилей LibreOffice.
Цифры условные.
"""
import os
import sys
from copy import copy
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.marker import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.image import Image as XLImage
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.text import CharacterProperties, Font as DFont, Paragraph, ParagraphProperties
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, NamedStyle, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.indexed_list import IndexedList
from openpyxl.worksheet.hyperlink import Hyperlink

from nm_docx import LOGO_H, TEMPLATES, img_size

OUT = os.path.join(TEMPLATES, "excel", "NerdMark-model.xlsx")

# Цвета — README, разделы 3 и 10
INK = "15191E"
WHITE = "FFFFFF"
GRAPHITE = "434B54"
GRAY = "5C636B"
ORANGE = "E8501C"
ORANGE_TEXT = "B33A0E"
TONE = "FCEAE4"
SUBSTRATE = "EEEBE3"
LINE = "DDD8CC"
LINE_DENSE = "C6C0B2"
INPUT_TEXT, INPUT_FILL = "2F5D9E", "EEF3FA"
LINK_TEXT = "536A5B"
OK_TEXT, OK_FILL = "13784A", "E5F3EC"
ERR_TEXT, ERR_FILL = "B4322A", "FBECEB"
TAB = {"cover": INK, "inputs": "2F5D9E", "calc": "8A929B", "report": ORANGE, "checks": "B4322A"}

FONT = "Golos Text"
FONT_SB = "Golos Text SemiBold"   # Golos 600
FONT_HEAD = "Literata Medium"     # Literata 500

# Форматы: в файле — американские разделители, Excel и LibreOffice покажут по локали
# (в русской: «12 450», «−380», «–», «12,5%»). Минус «−» взят в кавычки, чтобы Excel
# не ругался на символ.
NUM = '#,##0;"−"#,##0;"–"'
NUM1 = '#,##0.0;"−"#,##0.0;"–"'
PCT = '0.0%'
DATE = 'DD.MM.YYYY'
INT = '0'


def f(color=INK, size=10, name=FONT, **kw):
    return Font(name=name, size=size, color="FF" + color, **kw)


def fill(color):
    return PatternFill("solid", fgColor="FF" + color, bgColor="FF" + color)


def side(style, color):
    return Side(style=style, color="FF" + color)


# ---------------------------------------------------------------- стили

def setup_styles(wb):
    # Обычный стиль книги: Golos Text 10 pt
    base = Font(name=FONT, size=10, color="FF" + INK)
    wb._fonts = IndexedList([base])
    wb._named_styles["Normal"].font = base

    def add(name, font, fill_=None, border=None, align=None, numfmt=None):
        st = NamedStyle(name=name)
        st.font = font
        if fill_:
            st.fill = fill_
        if border:
            st.border = border
        if align:
            st.alignment = align
        if numfmt:
            st.number_format = numfmt
        wb.add_named_style(st)

    right = Alignment(horizontal="right", vertical="center")
    add("Вводные", f(INPUT_TEXT), fill(INPUT_FILL), align=right, numfmt=NUM)
    add("Расчёт", f(INK), align=right, numfmt=NUM)
    add("Ссылка", f(LINK_TEXT), align=right, numfmt=NUM)
    add("Проверка ОК", f(OK_TEXT, name=FONT_SB), fill(OK_FILL),
        align=Alignment(horizontal="center", vertical="center"))
    add("Проверка ошибка", f(ERR_TEXT, name=FONT_SB), fill(ERR_FILL),
        align=Alignment(horizontal="center", vertical="center"))
    add("Заголовок листа", f(WHITE, 12, FONT_SB), fill(INK),
        align=Alignment(horizontal="left", vertical="center", indent=0))
    add("Описание листа", f(GRAY), align=Alignment(horizontal="left", vertical="center"))
    add("Заголовок блока", f(INK, name=FONT_SB), border=Border(bottom=side("thin", INK)),
        align=Alignment(vertical="bottom"))
    add("Итог", f(INK, name=FONT_SB), border=Border(top=side("thin", INK)), align=right,
        numfmt=NUM)
    add("Ключевой результат", f(INK, 12, FONT_SB), fill(TONE),
        border=Border(left=side("thick", ORANGE)), align=right, numfmt=NUM)
    add("Шапка", f(GRAY, 9, FONT_SB), border=Border(bottom=side("thin", INK)),
        align=Alignment(horizontal="right", vertical="bottom", wrap_text=True))
    add("Единицы", f(GRAY), align=Alignment(horizontal="left", vertical="center"))


# ---------------------------------------------------------------- общие элементы листа

def sheet_head(ws, title, desc, last_col, tab):
    """Строка 1 — заголовок листа на чернилах, строка 2 — описание серым."""
    ws.sheet_properties.tabColor = "FF" + tab
    for c in range(1, last_col + 1):
        ws.cell(row=1, column=c).style = "Заголовок листа"
    ws.cell(row=1, column=1, value=title)
    ws.row_dimensions[1].height = 26
    ws.cell(row=2, column=1, value=desc).style = "Описание листа"
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 10
    ws.sheet_view.zoomScale = 100


def widths(ws, spec):
    for col, w in spec.items():
        ws.column_dimensions[col].width = w


def block(ws, row, text, first_col=1, last_col=4, height=22):
    for c in range(first_col, last_col + 1):
        ws.cell(row=row, column=c).style = "Заголовок блока"
    ws.cell(row=row, column=first_col, value=text)
    ws.row_dimensions[row].height = height


def label(ws, row, col, text, style=None, **font):
    c = ws.cell(row=row, column=col, value=text)
    if style:
        c.style = style
    if font:
        c.font = f(**font)
    return c


def units_in_total(c):
    """Единицы в строке итога: линия сверху как у итога, текст серый и слева."""
    c.style = "Итог"
    c.font = f(GRAY)
    c.alignment = Alignment(horizontal="left")


def note(ws, row, col_, text):
    c = label(ws, row, col_, text, "Описание листа")
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    return c


def header_row(ws, row, items, first_col=1):
    for i, t in enumerate(items):
        c = ws.cell(row=row, column=first_col + i, value=t)
        c.style = "Шапка"
        if i == 0:
            c.alignment = Alignment(horizontal="left", vertical="bottom")
        if i == 1 and t == "Ед.":
            c.alignment = Alignment(horizontal="left", vertical="bottom")
    ws.row_dimensions[row].height = 28


def print_setup(ws, landscape=False):
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_options.horizontalCentered = False
    ws.page_margins.left = ws.page_margins.right = 0.6
    ws.page_margins.top = ws.page_margins.bottom = 0.7


# ---------------------------------------------------------------- листы

INPUTS = [
    # (блок | None, название, единицы, значение, формат)
    ("Проект", None, None, None, None),
    (None, "Дата начала проекта", "дата", date(2026, 1, 1), DATE),
    (None, "Продаваемая площадь квартир", "м²", 42000, NUM),
    (None, "Средняя цена продажи", "тыс. ₽ за м²", 115, NUM1),
    (None, "Рост цены за квартал", "%", 0.01, PCT),
    ("Продажи", None, None, None, None),
    (None, "Начало продаж, номер квартала", "№", 2, INT),
    (None, "Срок продаж", "кварталов", 10, INT),
    ("Затраты", None, None, None, None),
    (None, "Земля и подготовка участка", "млн ₽", 380, NUM),
    (None, "Стоимость стройки", "тыс. ₽ за м²", 67, NUM1),
    (None, "Срок стройки", "кварталов", 11, INT),
    (None, "Проектирование и надзор", "% от стройки", 0.06, PCT),
    (None, "Продажи и маркетинг", "% от выручки", 0.04, PCT),
    ("Финансирование", None, None, None, None),
    (None, "Собственные деньги", "млн ₽", 400, NUM),
    (None, "Ставка по кредиту", "% годовых", 0.14, PCT),
    (None, "Налог на прибыль", "%", 0.25, PCT),
]


def sheet_inputs(wb):
    ws = wb.create_sheet("Вводные")
    sheet_head(ws, "Вводные", "Цифры, которые вводит человек: синие ячейки. Цифры условные.",
               4, TAB["inputs"])
    widths(ws, {"A": 38, "B": 16, "C": 14, "D": 52})
    header_row(ws, 4, ["Показатель", "Ед.", "Значение", "Комментарий"])
    ws.cell(row=4, column=4).alignment = Alignment(horizontal="left", vertical="bottom")
    refs = {}
    r = 5
    comments = {
        "Дата начала проекта": "первый день первого квартала",
        "Рост цены за квартал": "к цене предыдущего квартала",
        "Начало продаж, номер квартала": "1 — первый квартал проекта",
        "Срок продаж": "площадь продаётся равными долями",
        "Стоимость стройки": "на м² продаваемой площади, без НДС",
        "Собственные деньги": "вносятся в первом квартале",
        "Ставка по кредиту": "проценты платим каждый квартал",
    }
    for blk, name, unit, val, fmt in INPUTS:
        if blk:
            r += 1 if r > 5 else 0
            block(ws, r, blk, 1, 4)
            r += 1
            continue
        label(ws, r, 1, name)
        label(ws, r, 2, unit, "Единицы")
        c = ws.cell(row=r, column=3, value=val)
        c.style = "Вводные"
        c.number_format = fmt
        if name in comments:
            note(ws, r, 4, comments[name])
        refs[name] = f"'Вводные'!$C${r}"
        r += 1
    ws.freeze_panes = "B5"
    print_setup(ws)
    return ws, refs


N = 12  # кварталов
FIRST = 4  # колонка D


def col(i):
    return get_column_letter(FIRST + i)


def sheet_calc(wb, refs):
    ws = wb.create_sheet("Расчёт")
    last = FIRST + N - 1
    sheet_head(ws, "Расчёт", "Поквартальный расчёт: одна формула на строку по всей оси. "
               "Зелёные цифры — ссылки на лист «Вводные».", last, TAB["calc"])
    widths(ws, {"A": 34, "B": 13, "C": 11})
    for i in range(N):
        ws.column_dimensions[col(i)].width = 10.5

    # ось времени: строка 4 — номер квартала, 5 — дата начала, 6 — шапка с подписями кварталов
    label(ws, 4, 1, "Квартал, №", "Единицы")
    label(ws, 5, 1, "Начало квартала", "Единицы")
    for i in range(N):
        L = col(i)
        c4 = ws[f"{L}4"]
        c4.value = 1 if i == 0 else f"={col(i - 1)}4+1"
        c4.font = f(GRAY)
        c4.alignment = Alignment(horizontal="right")
        c4.number_format = INT
        c5 = ws[f"{L}5"]
        c5.value = f"=EDATE({refs['Дата начала проекта']},3*({L}4-1))"
        c5.font = f(GRAY)
        c5.alignment = Alignment(horizontal="right")
        c5.number_format = DATE
    header_row(ws, 6, ["Показатель", "Ед.", "Итого"] + [
        f'=ROUNDUP(MONTH({col(i)}5)/3,0)&" кв. "&YEAR({col(i)}5)' for i in range(N)])
    ws.row_dimensions[6].height = 22

    rows = {}
    r = 8
    block(ws, r, "Вводные с листа «Вводные»", 1, last)
    r += 1
    links = [("Площадь", "м²", "Продаваемая площадь квартир", NUM),
             ("Цена в первом квартале", "тыс. ₽ за м²", "Средняя цена продажи", NUM1),
             ("Рост цены за квартал", "%", "Рост цены за квартал", PCT),
             ("Начало продаж", "№", "Начало продаж, номер квартала", INT),
             ("Срок продаж", "кварталов", "Срок продаж", INT),
             ("Земля", "млн ₽", "Земля и подготовка участка", NUM),
             ("Стоимость стройки", "тыс. ₽ за м²", "Стоимость стройки", NUM1),
             ("Срок стройки", "кварталов", "Срок стройки", INT),
             ("Проектирование и надзор", "% от стройки", "Проектирование и надзор", PCT),
             ("Продажи и маркетинг", "% от выручки", "Продажи и маркетинг", PCT),
             ("Собственные деньги", "млн ₽", "Собственные деньги", NUM),
             ("Ставка по кредиту", "% годовых", "Ставка по кредиту", PCT),
             ("Налог на прибыль", "%", "Налог на прибыль", PCT)]
    for name, unit, key, fmt in links:
        label(ws, r, 1, name)
        label(ws, r, 2, unit, "Единицы")
        c = ws.cell(row=r, column=3, value=f"={refs[key]}")
        c.style = "Ссылка"
        c.number_format = fmt
        rows[key] = r
        r += 1

    def k(key):
        return f"$C${rows[key]}"

    def line(name, unit, formula, total="sum", style="Расчёт", fmt=NUM, total_fmt=None):
        nonlocal r
        label(ws, r, 1, name)
        label(ws, r, 2, unit, "Единицы")
        for i in range(N):
            L = col(i)
            prev = get_column_letter(FIRST + i - 1)
            c = ws[f"{L}{r}"]
            c.value = "=" + formula.format(c=L, p=prev, r=r)
            c.style = style
            c.number_format = fmt
        t = ws.cell(row=r, column=3)
        if total == "sum":
            t.value = f"=SUM({col(0)}{r}:{col(N - 1)}{r})"
        elif total == "last":
            t.value = f"={col(N - 1)}{r}"
        elif total:
            t.value = "=" + total
        t.style = style
        t.number_format = total_fmt or fmt
        if style == "Итог":
            ws.cell(row=r, column=1).style = "Итог"
            ws.cell(row=r, column=1).alignment = Alignment(horizontal="left")
            units_in_total(ws.cell(row=r, column=2))
        rows[name] = r
        r += 1
        return r - 1

    r += 1
    block(ws, r, "Продажи", 1, last)
    r += 1
    s = k("Начало продаж, номер квартала")
    d = k("Срок продаж")
    share = line("Доля проданной площади", "%",
                 f"IF(AND({{c}}$4>={s},{{c}}$4<{s}+{d}),1/{d},0)", fmt=PCT)
    sold = line("Продано", "м²", f"{k('Продаваемая площадь квартир')}*{{c}}{share}")
    price = line("Цена квартала", "тыс. ₽ за м²",
                 f"{k('Средняя цена продажи')}*(1+{k('Рост цены за квартал')})^({{c}}$4-1)",
                 total=None, fmt=NUM1)
    ws.cell(row=price, column=3).value = None
    rev = line("Поступления от продаж", "млн ₽", f"{{c}}{sold}*{{c}}{price}/1000")

    r += 1
    block(ws, r, "Затраты", 1, last)
    r += 1
    land = line("Земля и подготовка участка", "млн ₽",
                f"IF({{c}}$4=1,-{k('Земля и подготовка участка')},0)")
    bd = k("Срок стройки")
    build = line("Строительство", "млн ₽",
                 f"IF({{c}}$4<={bd},-{k('Продаваемая площадь квартир')}*"
                 f"{k('Стоимость стройки')}/1000/{bd},0)")
    design = line("Проектирование и надзор", "млн ₽",
                  f"{{c}}{build}*{k('Проектирование и надзор')}")
    mkt = line("Продажи и маркетинг", "млн ₽", f"-{{c}}{rev}*{k('Продажи и маркетинг')}")
    costs = line("Затраты, всего", "млн ₽", f"SUM({{c}}{land}:{{c}}{mkt})", style="Итог")

    r += 1
    block(ws, r, "Деньги и кредит", 1, last)
    r += 1
    flow = line("Поток до финансирования", "млн ₽", f"{{c}}{rev}+{{c}}{costs}")
    eq = line("Собственные деньги", "млн ₽", f"IF({{c}}$4=1,{k('Собственные деньги')},0)")
    debt_row = r + 5   # строка «Долг на конец квартала»
    cash_row = r + 4   # строка «Остаток денег на конец квартала»
    interest = line("Проценты по кредиту", "млн ₽",
                    f"-IF({{c}}$4=1,0,{{p}}{debt_row})*{k('Ставка по кредиту')}/4")
    before = line("Деньги до кредита", "млн ₽",
                  f"IF({{c}}$4=1,0,{{p}}{cash_row})+{{c}}{flow}+{{c}}{eq}+{{c}}{interest}",
                  total=None)
    ws.cell(row=before, column=3).value = None
    draw = line("Кредит: получение", "млн ₽", f"MAX(0,-{{c}}{before})")
    repay = line("Кредит: возврат", "млн ₽",
                 f"-MIN(IF({{c}}$4=1,0,{{p}}{debt_row}),MAX(0,{{c}}{before}))")
    cash = line("Остаток денег на конец квартала", "млн ₽",
                f"{{c}}{before}+{{c}}{draw}+{{c}}{repay}", total="last", style="Итог")
    debt = line("Долг по кредиту на конец квартала", "млн ₽",
                f"IF({{c}}$4=1,0,{{p}}{debt_row})+{{c}}{draw}+{{c}}{repay}", total="last")
    assert cash == cash_row and debt == debt_row

    r += 1
    block(ws, r, "Прибыль", 1, last)
    r += 1
    profit = line("Прибыль до налога", "млн ₽", f"{{c}}{rev}+{{c}}{costs}+{{c}}{interest}",
                  style="Итог")
    label(ws, r, 1, "Налог на прибыль")
    label(ws, r, 2, "млн ₽", "Единицы")
    c = ws.cell(row=r, column=3, value=f"=-MAX(0,C{profit})*{k('Налог на прибыль')}")
    c.style = "Расчёт"
    tax = r
    r += 1
    label(ws, r, 1, "Чистая прибыль")
    label(ws, r, 2, "млн ₽", "Единицы")
    for cc in (1, 2, 3):
        ws.cell(row=r, column=cc).style = "Итог"
    ws.cell(row=r, column=1).value = "Чистая прибыль"
    ws.cell(row=r, column=1).alignment = Alignment(horizontal="left")
    ws.cell(row=r, column=2).value = "млн ₽"
    units_in_total(ws.cell(row=r, column=2))
    ws.cell(row=r, column=3).value = f"=C{profit}+C{tax}"
    net = r
    r += 2
    label(ws, r, 1, "Цифры условные. Формулы одинаковые по всей строке: меняйте вводные, "
                    "а не расчёт.", "Описание листа")

    ws.freeze_panes = "D7"
    print_setup(ws, landscape=True)
    rows.update(dict(share=share, sold=sold, rev=rev, costs=costs, interest=interest, cash=cash,
                     debt=debt, profit=profit, tax=tax, net=net, build=build))
    return ws, rows


def chart_text(size=800, color=GRAY):
    return RichText(p=[Paragraph(
        pPr=ParagraphProperties(defRPr=CharacterProperties(
            sz=size, solidFill=color, latin=DFont(typeface=FONT), cs=DFont(typeface=FONT))),
        endParaRPr=CharacterProperties(sz=size))])


def sheet_report(wb, rows):
    ws = wb.create_sheet("Отчёт")
    sheet_head(ws, "Отчёт", "Главные цифры модели. Всё считается на листе «Расчёт».",
               7, TAB["report"])
    ws.sheet_view.showGridLines = False
    widths(ws, {"A": 34, "B": 13, "C": 13, "D": 13, "E": 13, "F": 13, "G": 13})
    R = "'Расчёт'!"
    rng = lambda row: f"{R}${col(0)}${row}:${col(N - 1)}${row}"

    block(ws, 4, "Ключевые результаты", 1, 7)
    keys = [
        ("Выручка от продажи квартир", "млн ₽", f"={R}C{rows['rev']}", NUM),
        ("Прибыль до налога", "млн ₽", f"={R}C{rows['profit']}", NUM),
        ("Пик долга по кредиту", "млн ₽", f"=MAX({rng(rows['debt'])})", NUM),
        ("Прибыль к выручке", "%", "=IFERROR(C6/C5,0)", PCT),
    ]
    for i, (name, unit, fml, fmt) in enumerate(keys):
        rr = 5 + i
        label(ws, rr, 1, name)
        label(ws, rr, 2, unit, "Единицы")
        c = ws.cell(row=rr, column=3, value=fml)
        c.style = "Ключевой результат"
        c.number_format = fmt
        ws.row_dimensions[rr].height = 22

    block(ws, 10, "Сводка по годам", 1, 7)
    header_row(ws, 11, ["Показатель", "Ед.", 2026, 2027, 2028, "Итого"])
    for cc in range(3, 6):
        ws.cell(row=11, column=cc).number_format = INT
    lines = [("Поступления от продаж", rows["rev"]), ("Затраты", rows["costs"]),
             ("Проценты по кредиту", rows["interest"])]
    rr = 12
    for name, src in lines:
        label(ws, rr, 1, name)
        label(ws, rr, 2, "млн ₽", "Единицы")
        for j, cc in enumerate(range(3, 6)):
            L = get_column_letter(cc)
            c = ws.cell(row=rr, column=cc,
                        value=f"=SUMPRODUCT((YEAR({rng(5)})={L}$11)*{rng(src)})")
            c.style = "Расчёт"
        c = ws.cell(row=rr, column=6, value=f"=SUM(C{rr}:E{rr})")
        c.style = "Расчёт"
        rr += 1
    for cc in range(1, 7):
        ws.cell(row=rr, column=cc).style = "Итог"
    ws.cell(row=rr, column=1, value="Прибыль до налога").alignment = Alignment(horizontal="left")
    ws.cell(row=rr, column=2, value="млн ₽")
    units_in_total(ws.cell(row=rr, column=2))
    for cc in range(3, 7):
        L = get_column_letter(cc)
        ws.cell(row=rr, column=cc, value=f"=SUM({L}12:{L}{rr - 1})")
    profit_row = rr
    rr += 1
    label(ws, rr, 1, "Остаток денег на конец года")
    label(ws, rr, 2, "млн ₽", "Единицы")
    for cc in range(3, 6):
        L = get_column_letter(cc)
        c = ws.cell(row=rr, column=cc,
                    value=f"=INDEX({rng(rows['cash'])},MATCH(DATE({L}$11,10,1),{rng(5)},0))")
        c.style = "Расчёт"
    rr += 1
    label(ws, rr + 0, 1, "Цифры условные.", "Описание листа")

    # график: заголовок-вывод и подзаголовок — в ячейках над графиком
    gr = rr + 2
    block(ws, gr, "Денег хватает на весь срок проекта", 1, 7)
    label(ws, gr + 1, 1, "Остаток денег на конец квартала, млн ₽", "Описание листа")

    ch = BarChart()
    ch.type = "col"
    ch.legend = None
    ch.height = 7.2
    ch.width = 21.5
    ch.gapWidth = 60
    ch.style = None
    data = Reference(wb["Расчёт"], min_col=FIRST, max_col=FIRST + N - 1,
                     min_row=rows["cash"], max_row=rows["cash"])
    cats = Reference(wb["Расчёт"], min_col=FIRST, max_col=FIRST + N - 1, min_row=6, max_row=6)
    ch.add_data(data, from_rows=True, titles_from_data=False)
    ch.set_categories(cats)
    ser = ch.series[0]
    ser.graphicalProperties = GraphicalProperties(solidFill=INK, ln=LineProperties(noFill=True))
    # одна выделенная колонка — конец проекта
    pt = DataPoint(idx=N - 1)
    pt.graphicalProperties = GraphicalProperties(solidFill=ORANGE, ln=LineProperties(noFill=True))
    ser.dPt.append(pt)
    ser.dLbls = DataLabelList()
    ser.dLbls.showVal = True
    ser.dLbls.showSerName = False
    ser.dLbls.showCatName = False
    ser.dLbls.showLegendKey = False
    ser.dLbls.numFmt = '#,##0;"−"#,##0;"0"'
    ser.dLbls.position = "outEnd"
    ser.dLbls.txPr = chart_text(800, GRAPHITE)
    # оси и сетка: сетка только горизонтальная #eeebe3, ось 0,5 pt #c6c0b2, подписи 8 pt серым
    ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill=SUBSTRATE, w=6350))
    ch.y_axis.spPr = GraphicalProperties(ln=LineProperties(noFill=True))
    ch.x_axis.spPr = GraphicalProperties(ln=LineProperties(solidFill=LINE_DENSE, w=6350))
    ch.y_axis.txPr = chart_text()
    ch.x_axis.txPr = chart_text()
    ch.y_axis.numFmt = '#,##0;"−"#,##0;"0"'
    ch.y_axis.majorTickMark = "none"
    ch.x_axis.majorTickMark = "none"
    ch.x_axis.tickLblPos = "low"
    ch.y_axis.delete = False
    ch.x_axis.delete = False
    ch.y_axis.title = None
    ch.x_axis.title = None
    ch.graphical_properties = GraphicalProperties(ln=LineProperties(noFill=True))
    ws.add_chart(ch, f"A{gr + 2}")

    ws.freeze_panes = "A4"
    print_setup(ws)
    return ws, profit_row


def sheet_checks(wb, refs, rows, report_profit_row):
    ws = wb.create_sheet("Проверки")
    sheet_head(ws, "Проверки", "Если где-то «Ошибка» — модели верить нельзя, пока не исправите.",
               3, TAB["checks"])
    widths(ws, {"A": 46, "B": 14, "C": 58})
    header_row(ws, 4, ["Проверка", "Результат", "Как проверяем"])
    ws.cell(row=4, column=2).alignment = Alignment(horizontal="center", vertical="bottom")
    ws.cell(row=4, column=3).alignment = Alignment(horizontal="left", vertical="bottom")
    R = "'Расчёт'!"
    last = col(N - 1)
    checks = [
        ("Доли продаж в сумме дают 100%",
         f'=IF(ABS({R}C{rows["share"]}-1)<0.0001,"ОК","Ошибка")',
         "сумма долей проданной площади по всем кварталам"),
        ("Продана вся площадь",
         f'=IF(ABS({R}C{rows["sold"]}-{refs["Продаваемая площадь квартир"]})<0.5,"ОК","Ошибка")',
         "продано за все кварталы = площадь на листе «Вводные»"),
        ("Остаток денег не уходит в минус",
         f'=IF(MIN({R}{col(0)}{rows["cash"]}:{last}{rows["cash"]})>=-0.001,"ОК","Ошибка")',
         "минимальный остаток на конец квартала ≥ 0"),
        ("Кредит погашен к концу расчёта",
         f'=IF(ABS({R}{last}{rows["debt"]})<0.5,"ОК","Ошибка")',
         "долг на конец последнего квартала = 0"),
        ("Стройка укладывается в ось расчёта",
         f'=IF({refs["Срок стройки"]}<={N},"ОК","Ошибка")',
         f"срок стройки ≤ {N} кварталов"),
        ("Продажи укладываются в ось расчёта",
         f'=IF({refs["Начало продаж, номер квартала"]}+{refs["Срок продаж"]}-1<={N},"ОК","Ошибка")',
         f"начало продаж + срок продаж − 1 ≤ {N}"),
        ("Отчёт сходится с расчётом",
         f'=IF(ABS(\'Отчёт\'!F{report_profit_row}-{R}C{rows["profit"]})<0.5,"ОК","Ошибка")',
         "прибыль в сводке по годам = прибыль на листе «Расчёт»"),
    ]
    r = 5
    for name, fml, how in checks:
        label(ws, r, 1, name)
        c = ws.cell(row=r, column=2, value=fml)
        c.style = "Проверка ОК"
        note(ws, r, 3, how)
        ws.row_dimensions[r].height = 18
        r += 1
    first, lastr = 5, r - 1
    r += 1
    for cc in range(1, 4):
        ws.cell(row=r, column=cc).style = "Итог"
    ws.cell(row=r, column=1, value="Итоговая проверка").alignment = Alignment(horizontal="left")
    c = ws.cell(row=r, column=2, value=f'=IF(COUNTIF(B{first}:B{lastr},"Ошибка")=0,"ОК","Ошибка")')
    c.style = "Проверка ОК"
    c.border = Border(top=side("thin", INK))
    c3 = ws.cell(row=r, column=3, value="все проверки выше — «ОК»")
    c3.font = f(GRAY)
    c3.alignment = Alignment(horizontal="left", indent=1)
    total = r
    add_check_cf(ws, f"B{first}:B{total}")
    ws.freeze_panes = "A5"
    print_setup(ws)
    return ws, total


def add_check_cf(ws, rng):
    ok = CellIsRule(operator="equal", formula=['"ОК"'], font=Font(color="FF" + OK_TEXT),
                    fill=PatternFill("solid", bgColor="FF" + OK_FILL, fgColor="FF" + OK_FILL))
    err = CellIsRule(operator="equal", formula=['"Ошибка"'], font=Font(color="FF" + ERR_TEXT),
                     fill=PatternFill("solid", bgColor="FF" + ERR_FILL, fgColor="FF" + ERR_FILL))
    ws.conditional_formatting.add(rng, ok)
    ws.conditional_formatting.add(rng, err)


def sheet_cover(wb):
    ws = wb.active
    ws.title = "Обложка"
    sheet_head(ws, "Обложка", "Финансовая модель NerdMark. Шаблон оформления: замените цифры, "
               "стили — в галерее стилей ячеек.", 4, TAB["cover"])
    ws.sheet_view.showGridLines = False
    widths(ws, {"A": 3, "B": 24, "C": 46, "D": 20})
    # логотип с сохранением пропорций
    iw, ih = img_size(LOGO_H)
    img = XLImage(LOGO_H)
    img.width = 300
    img.height = round(300 * ih / iw)
    ws.add_image(img, "B5")
    ws.row_dimensions[5].height = 30

    c = ws["B9"]
    c.value = "Финансовая модель ЖК «Пример»"
    c.font = Font(name=FONT_HEAD, size=22, color="FF" + INK)
    ws.row_dimensions[9].height = 34
    ws["B10"].value = "Продажи квартир, затраты на стройку и кредит по кварталам"
    ws["B10"].font = f(GRAPHITE, 11)

    meta = [("Клиент", "ООО «Пример»"), ("Версия", "1.0"), ("Дата", date(2026, 12, 5)),
            ("Статус", "Черновик")]
    r = 12
    for k_, v in meta:
        label(ws, r, 2, k_, "Единицы")
        c = ws.cell(row=r, column=3, value=v)
        c.alignment = Alignment(horizontal="left")
        if isinstance(v, date):
            c.number_format = DATE
        if k_ == "Статус":
            c.font = f(ORANGE_TEXT, name=FONT_SB)
        r += 1

    r += 1
    block(ws, r, "Содержание", 2, 4)
    r += 1
    toc = [("Обозначения", "что значат цвета и стили ячеек"),
           ("Вводные", "цифры, которые вводит человек"),
           ("Расчёт", "поквартальный расчёт продаж, затрат и кредита"),
           ("Отчёт", "главные цифры и график"),
           ("Проверки", "проверки модели и итоговый статус")]
    for name, desc in toc:
        c = ws.cell(row=r, column=2, value=name)
        c.hyperlink = Hyperlink(ref=c.coordinate, location=f"'{name}'!A1", display=name)
        c.font = f(INK, underline="single")
        note(ws, r, 3, desc)
        ws.row_dimensions[r].height = 18
        r += 1
    r += 1
    label(ws, r, 2, "Проверки")
    return ws, r


def sheet_legend(wb):
    ws = wb.create_sheet("Обозначения")
    sheet_head(ws, "Обозначения", "Стили ячеек NerdMark. Применяйте их из галереи «Стили ячеек».",
               4, TAB["cover"])
    widths(ws, {"A": 26, "B": 16, "C": 64, "D": 4})
    header_row(ws, 4, ["Стиль", "Пример", "Для чего"])
    ws.cell(row=4, column=2).alignment = Alignment(horizontal="right", vertical="bottom")
    ws.cell(row=4, column=3).alignment = Alignment(horizontal="left", vertical="bottom")
    items = [
        ("Вводные", 42000, "цифры, которые вводит человек: синий текст на голубом"),
        ("Расчёт", 4830, "формулы: чернила, без заливки"),
        ("Ссылка", 115, "формулы, которые только берут значение с другого листа"),
        ("Проверка ОК", "ОК", "строка проверки прошла"),
        ("Проверка ошибка", "Ошибка", "строка проверки не прошла"),
        ("Заголовок листа", "Расчёт", "строка 1 каждого листа: белый текст на чернилах"),
        ("Описание листа", "Что на листе", "строка 2 каждого листа, пояснения серым"),
        ("Заголовок блока", "Продажи", "начало блока расчёта, линия снизу 1 pt"),
        ("Итог", 1060, "суммы: жирный, линия сверху 1 pt"),
        ("Ключевой результат", 1060, "две-три главные цифры модели"),
        ("Шапка", "1 кв. 2026", "подписи колонок и периодов"),
        ("Единицы", "млн ₽", "колонка единиц слева от цифр"),
    ]
    r = 5
    for name, ex, desc in items:
        label(ws, r, 1, name)
        c = ws.cell(row=r, column=2, value=ex)
        c.style = name
        note(ws, r, 3, desc)
        ws.row_dimensions[r].height = 22 if name in ("Заголовок листа", "Ключевой результат") else 18
        r += 1
    r += 1
    block(ws, r, "Форматы", 1, 3)
    r += 1
    fmts = [("Числа", -12450.5, NUM, "разряды пробелом, минус «−», ноль «–»"),
            ("Ноль", 0, NUM, "ноль показываем коротким тире"),
            ("Проценты", 0.125, PCT, "12,5%"),
            ("Даты", date(2026, 12, 5), DATE, "ДД.ММ.ГГГГ")]
    for name, v, fmt, desc in fmts:
        label(ws, r, 1, name)
        c = ws.cell(row=r, column=2, value=v)
        c.style = "Расчёт"
        c.number_format = fmt
        note(ws, r, 3, desc)
        r += 1
    r += 1
    block(ws, r, "Цвета вкладок", 1, 3)
    r += 1
    tabs = [("Обложка и содержание", INK), ("Вводные", TAB["inputs"]), ("Расчёты", TAB["calc"]),
            ("Отчёты и результаты", TAB["report"]), ("Проверки", TAB["checks"])]
    for name, colr in tabs:
        label(ws, r, 1, name)
        c = ws.cell(row=r, column=2)
        c.fill = fill(colr)
        note(ws, r, 3, "#" + colr.lower())
        r += 1
    ws.freeze_panes = "A5"
    print_setup(ws)
    return ws


def build():
    wb = Workbook()
    setup_styles(wb)
    cover, check_row = sheet_cover(wb)
    sheet_legend(wb)
    _, refs = sheet_inputs(wb)
    _, rows = sheet_calc(wb, refs)
    _, profit_row = sheet_report(wb, rows)
    _, total = sheet_checks(wb, refs, rows, profit_row)

    c = cover.cell(row=check_row, column=3, value=f"='Проверки'!B{total}")
    c.style = "Проверка ОК"
    c.alignment = Alignment(horizontal="left", indent=1)
    add_check_cf(cover, f"C{check_row}")
    cover.freeze_panes = "A3"
    print_setup(cover)

    wb.calculation.fullCalcOnLoad = True
    wb.properties.title = "Финансовая модель ЖК «Пример»"
    wb.properties.creator = "NerdMark"
    wb.properties.lastModifiedBy = "NerdMark"
    wb.properties.language = "ru-RU"
    wb.active = 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print("Готово:", OUT)


if __name__ == "__main__":
    build()
