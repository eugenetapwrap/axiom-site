"""Оформляет модель плана продаж по брендбуку NerdMark, раздел 6 и 10.

Запуск: python3 oformit.py <исходный.xlsx> <результат.xlsx>

Формулы, цифры и тексты не меняются: скрипт трогает только шрифты, заливки,
линии, выравнивание, форматы чисел, цвета вкладок и закрепление.
Стили и цвета берутся из templates/_build/build_xlsx.py.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "brandbook", "templates", "_build"))

import openpyxl
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, NamedStyle, PatternFill
from openpyxl.utils import column_index_from_string as ci, get_column_letter as cl

from build_xlsx import (ERR_FILL, ERR_TEXT, FONT, FONT_SB, GRAY, INK, INPUT_FILL,
                        INPUT_TEXT, LINE, LINK_TEXT, NUM, NUM1, OK_FILL, OK_TEXT,
                        ORANGE, PCT, TAB, TONE, WHITE, f, fill, side)

WARN_TEXT, WARN_FILL = "9A6512", "FBF2E1"
BLUE_SRC = "FF0000FF"                       # так автор отметил вводные
REF_RE = re.compile(r"^='?[^'!]+'?!\$?[A-Z]{1,3}\$?\d+$")   # формула только берёт ячейку с другого листа
CHK_NUM = '#,##0;"−"#,##0;0'                # в проверках ноль виден как 0
FMT = {"#,##0": NUM, "#,##0.0": NUM1, "0%": PCT}

RIGHT = Alignment(horizontal="right", vertical="center")
LEFT = Alignment(horizontal="left", vertical="center")
LEFT_IN = Alignment(horizontal="left", vertical="center", indent=1)   # текст сразу за цифрами
CENTER = Alignment(horizontal="center", vertical="center")


# ---------------------------------------------------------------- стили книги

def add_styles(wb):
    """Именованные стили как в NerdMark-model.xlsx, без сброса шрифтов книги."""
    wb._named_styles["Normal"].font = Font(name=FONT, size=10, color="FF" + INK)
    have = set(wb.named_styles)

    def add(name, font, fill_=None, border=None, align=None, numfmt=None):
        if name in have:
            return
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

    add("Вводные", f(INPUT_TEXT), fill(INPUT_FILL), align=RIGHT, numfmt=NUM)
    add("Расчёт", f(INK), align=RIGHT, numfmt=NUM)
    add("Ссылка", f(LINK_TEXT), align=RIGHT, numfmt=NUM)
    add("Проверка ОК", f(OK_TEXT, name=FONT_SB), fill(OK_FILL), align=CENTER)
    add("Проверка ошибка", f(ERR_TEXT, name=FONT_SB), fill(ERR_FILL), align=CENTER)
    add("Заголовок листа", f(WHITE, 12, FONT_SB), fill(INK), align=LEFT)
    add("Описание листа", f(GRAY), align=LEFT)
    add("Заголовок блока", f(INK, name=FONT_SB), border=Border(bottom=side("thin", INK)),
        align=Alignment(vertical="bottom"))
    add("Итог", f(INK, name=FONT_SB), border=Border(top=side("thin", INK)), align=RIGHT,
        numfmt=NUM)
    add("Ключевой результат", f(INK, 12, FONT_SB), fill(TONE),
        border=Border(left=side("thick", ORANGE)), align=RIGHT, numfmt=NUM)
    add("Шапка", f(GRAY, 9, FONT_SB), border=Border(bottom=side("thin", INK)),
        align=Alignment(horizontal="right", vertical="bottom", wrap_text=True))
    add("Единицы", f(GRAY), align=LEFT)


# ---------------------------------------------------------------- помощники

def is_num(c):
    v = c.value
    return isinstance(v, (int, float)) and not isinstance(v, bool) or (
        isinstance(v, str) and v.startswith("="))


def is_input(c):
    return c.font is not None and c.font.color is not None and c.font.color.rgb == BLUE_SRC


def numfmt(c, general=None):
    """Формат числа по брендбуку. Дробные коэффициенты и кратности оставляем как есть."""
    if c.number_format in FMT:
        return FMT[c.number_format]
    if c.number_format == "General" and general:
        return general
    return c.number_format


def set_style(c, name, fmt=None):
    keep = c.number_format
    c.style = name
    c.number_format = fmt if fmt is not None else keep


def base_cell(c, general=None):
    """Обычная ячейка: вводные, ссылка или расчёт; текст слева."""
    fmt = numfmt(c, general)
    if is_input(c):
        set_style(c, "Вводные", fmt)
        if isinstance(c.value, str) and not c.value.startswith("="):
            c.alignment = LEFT
    elif isinstance(c.value, str) and REF_RE.match(c.value):
        set_style(c, "Ссылка", fmt)
    elif is_num(c):
        set_style(c, "Расчёт", fmt)
    else:
        c.style = "Normal"
        c.alignment = LEFT


def sheet_head(ws, last, tab, desc_row=True):
    ws.sheet_properties.tabColor = "FF" + tab
    for col in range(1, last + 1):
        ws.cell(1, col).style = "Заголовок листа"
    ws.row_dimensions[1].height = 26
    if desc_row:
        for col in range(1, last + 1):
            c = ws.cell(2, col)
            if c.value is not None:
                c.style = "Описание листа"
        ws.row_dimensions[2].height = 18


def block(ws, row, c1, c2, line=True):
    for col in range(c1, c2 + 1):
        c = ws.cell(row, col)
        c.style = "Заголовок блока"
        if not line:
            c.border = Border()
    ws.row_dimensions[row].height = 24


def header(ws, row, c1, c2, left_cols=(), top=True, bottom=True, height=30):
    for col in range(c1, c2 + 1):
        c = ws.cell(row, col)
        keep = c.number_format
        c.style = "Шапка"
        c.number_format = "0" if keep == "General" else keep
        if col in left_cols:
            c.alignment = Alignment(horizontal="left", vertical="bottom", wrap_text=True,
                                    indent=1 if col > c1 and col != 2 else 0)
        c.border = Border(top=side("medium", INK) if top else None,
                          bottom=side("thin", INK) if bottom else None)
    ws.row_dimensions[row].height = height


def total(ws, row, c1, c2, general=None):
    for col in range(c1, c2 + 1):
        c = ws.cell(row, col)
        fmt = numfmt(c, general)
        if is_num(c) or c.value is None:
            set_style(c, "Итог", fmt)
        else:
            set_style(c, "Итог")
            c.alignment = LEFT


def rule_lines(ws, rows, c1, c2):
    """Тонкие линии #ddd8cc под строками таблицы."""
    for r in rows:
        for col in range(c1, c2 + 1):
            c = ws.cell(r, col)
            b = c.border
            c.border = Border(left=b.left, right=b.right, top=b.top, bottom=side("thin", LINE))


def key_result(ws, row, c_label, c_val):
    lab, val = ws.cell(row, c_label), ws.cell(row, c_val)
    keep = numfmt(val)
    set_style(val, "Ключевой результат", keep)
    val.border = Border()
    lab.font = f(INK, name=FONT_SB)
    lab.fill = fill(TONE)
    lab.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    lab.border = Border(left=side("thick", ORANGE))
    ws.row_dimensions[row].height = 20


def cf_fill(text, fill_):
    return dict(font=Font(color="FF" + text),
                fill=PatternFill("solid", bgColor="FF" + fill_, fgColor="FF" + fill_))


def cf_equal(ws, rng, ok_value, bad="err"):
    """Проверка: значение ok_value — «ОК», остальное — ошибка или внимание."""
    bad_t, bad_f = (ERR_TEXT, ERR_FILL) if bad == "err" else (WARN_TEXT, WARN_FILL)
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[ok_value],
                                                  **cf_fill(OK_TEXT, OK_FILL)))
    ws.conditional_formatting.add(rng, CellIsRule(operator="notEqual", formula=[ok_value],
                                                  **cf_fill(bad_t, bad_f)))


def label(c, gray=False, sb=False):
    c.style = "Normal"
    c.alignment = LEFT
    if gray:
        c.font = f(GRAY)
    if sb:
        c.font = f(INK, name=FONT_SB)


def print_setup(ws, landscape=False, fit_width=True, title_cols=None, title_rows=None):
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.sheet_properties.pageSetUpPr.fitToPage = fit_width
    if fit_width:
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
    else:
        ws.page_setup.scale = 60
    if title_cols:
        ws.print_title_cols = title_cols
    if title_rows:
        ws.print_title_rows = title_rows
    ws.page_margins.left = ws.page_margins.right = 0.6
    ws.page_margins.top = ws.page_margins.bottom = 0.6


# ---------------------------------------------------------------- листы

def sheet_summary(ws):
    sheet_head(ws, 3, TAB["report"])
    blocks = [4, 13, 18, 28]
    for r in range(4, ws.max_row + 1):
        if r in blocks:
            block(ws, r, 2, 3)
            continue
        label(ws.cell(r, 2))
        base_cell(ws.cell(r, 3))
    for r in (15, 25):                       # текстовые ответы — по правому краю, как цифры
        ws.cell(r, 3).alignment = RIGHT
    rows = [r for r in range(5, ws.max_row + 1) if r not in blocks and r + 1 not in blocks]
    rule_lines(ws, rows, 2, 3)
    for r in (22, 23, 27):                   # главные цифры
        key_result(ws, r, 2, 3)
    for r in range(29, 35):                  # проверки: 0 — «ОК»
        c = ws.cell(r, 3)
        c.number_format = CHK_NUM
        c.alignment = CENTER
        c.font = f(INK, name=FONT_SB)
    cf_equal(ws, "C29:C34", "0")
    cf_equal(ws, "C25", '"да"', bad="warn")
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 50
    ws.column_dimensions["C"].width = 22
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A3"
    print_setup(ws)


def sheet_inputs(ws):
    sheet_head(ws, 11, TAB["inputs"])
    blocks = [4, 9, 17, 25, 34, 43, 51, 66, 70]
    sub = [57]
    headers = {18: 10, 26: 9, 35: 7, 44: 11}          # строка: последняя колонка
    totals = {22: 10, 32: 9, 41: 7, 48: 11, 63: 5}
    general_num = {(r, c) for r in range(19, 23) for c in (4,)} | \
                  {(r, c) for r in range(36, 42) for c in range(4, 8)} | \
                  {(r, 10) for r in range(45, 48)}
    lined = []
    for r in range(4, ws.max_row + 1):
        b = ws.cell(r, 2)
        if r in blocks:
            block(ws, r, 2, 11, line=(r + 1) not in headers)
            continue
        if r in sub:
            label(b, sb=True)
            ws.row_dimensions[r].height = 20
            continue
        if r in headers:
            header(ws, r, 2, headers[r], left_cols=(2, 3) if r in (26, 35) else (2,),
                   height=56 if r == 18 else 30)
            continue
        if r in totals:
            total(ws, r, 2, totals[r], general=NUM)
            continue
        if b.value is None and all(ws.cell(r, c).value is None for c in range(3, 12)):
            continue
        others = [ws.cell(r, c) for c in range(3, 12) if ws.cell(r, c).value is not None]
        if isinstance(b.value, str) and b.value.startswith("   ") and not others:
            label(b, gray=True)                       # пояснение под таблицей
            continue
        in_table = any(h < r < t for h, t in ((18, 22), (26, 32), (35, 41), (44, 48)))
        base_cell(b) if isinstance(b.value, str) and b.value.startswith("=") else label(b)
        if in_table and is_input(b):
            base_cell(b)
        for c in range(3, 12):
            cell = ws.cell(r, c)
            if cell.value is None:
                continue
            simple_row = not in_table
            if simple_row and c == 4 and isinstance(cell.value, str):
                cell.style = "Единицы"
                cell.alignment = LEFT_IN
            elif simple_row and c == 5 and isinstance(cell.value, str):
                cell.style = "Описание листа"
            else:
                base_cell(cell, NUM if (r, c) in general_num else None)
            if in_table and c == 3 and isinstance(cell.value, str) and not is_input(cell) \
                    and not cell.value.startswith("="):
                cell.alignment = LEFT
        if r + 1 not in totals and r + 1 not in blocks:
            lined.append(r)
    # линии: простые строки — по колонкам B:D, таблицы — по своей ширине
    for r in lined:
        last = 4
        for h, t in ((18, 22), (26, 32), (35, 41), (44, 48)):
            if h < r < t:
                last = headers[h]
        if ws.cell(r + 1, 2).value is None and not any(h < r < t for h, t in
                                                       ((18, 22), (26, 32), (35, 41), (44, 48))):
            continue                                   # последняя строка блока
        rule_lines(ws, [r], 2, last)
    for r in range(36, 41):                           # номер и название этапа — ссылки внутри листа
        ws.cell(r, 2).alignment = LEFT
        ws.cell(r, 3).alignment = LEFT
    for r in range(27, 32):
        ws.cell(r, 2).alignment = LEFT
    cf_equal(ws, "K45:K47", "1")
    for r in range(45, 48):
        ws.cell(r, 11).alignment = CENTER
    widths = {"A": 2, "B": 52, "C": 26, "D": 12, "E": 13, "F": 12, "G": 13, "H": 15,
              "I": 13, "J": 12, "K": 12}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v
    ws.freeze_panes = "A3"
    print_setup(ws, landscape=True)


def sheet_registry(ws):
    last = 25
    sheet_head(ws, last, TAB["calc"])
    header(ws, 4, 1, last, left_cols=(4, 5, 25), height=58)
    for r in range(5, 66):
        for col in range(1, last + 1):
            c = ws.cell(r, col)
            if c.value is None:
                continue
            base_cell(c)
            if col in (4, 5, 25):
                c.alignment = LEFT_IN
            if col == 18:
                c.alignment = CENTER
    rule_lines(ws, range(5, 65), 1, last)
    total(ws, 66, 1, last)
    for col in range(1, last + 1):                    # средняя цена — вторая строка итога
        c = ws.cell(67, col)
        if c.value is not None:
            base_cell(c)
            c.font = f(INK, name=FONT_SB) if col > 2 else f(GRAY)
    ws.cell(66, 2).alignment = LEFT
    ws.cell(67, 2).alignment = LEFT
    ws.conditional_formatting.add("R5:R65", CellIsRule(operator="equal", formula=['"ок"'],
                                                       **cf_fill(OK_TEXT, OK_FILL)))
    ws.conditional_formatting.add("R5:R65", CellIsRule(operator="equal",
                                                       formula=['"выше потолка"'],
                                                       **cf_fill(ERR_TEXT, ERR_FILL)))
    w = {"A": 5, "B": 7, "C": 6, "D": 15, "E": 10, "F": 9, "G": 7, "H": 7, "N": 9, "O": 10,
         "P": 10, "Q": 9, "R": 12, "S": 8, "T": 8, "U": 7, "V": 11, "W": 11, "X": 9, "Y": 24}
    for col in range(1, last + 1):
        ws.column_dimensions[cl(col)].width = w.get(cl(col), 10)
    print_setup(ws, landscape=True)


def sheet_timeline(ws):
    last = ci("BN")
    sheet_head(ws, last, TAB["calc"])
    header(ws, 3, 2, last, left_cols=(2, 3))
    for r in range(4, 8):                              # ось времени — серым
        label(ws.cell(r, 2), gray=True)
        for col in range(6, last + 1):
            c = ws.cell(r, col)
            c.style = "Normal"
            c.font = f(GRAY)
            c.alignment = RIGHT
    rule_lines(ws, [7], 2, last)
    blocks = [9, 24, 32, 45, 56]
    totals = [19, 28, 36, 54, 62]
    strong = [10, 13, 16, 41]                          # автор выделил эти строки
    for r in range(9, ws.max_row + 1):
        if r in blocks:
            block(ws, r, 2, last)
            continue
        if r in totals:
            total(ws, r, 2, last, general=NUM)
            ws.cell(r, 3).font = f(GRAY, name=FONT_SB)
            ws.cell(r, 3).alignment = LEFT
            continue
        if ws.cell(r, 2).value is None:
            continue
        label(ws.cell(r, 2), sb=r in strong)
        ws.cell(r, 3).style = "Единицы"
        for col in range(4, last + 1):
            c = ws.cell(r, col)
            if c.value is None:
                continue
            base_cell(c, NUM if 10 <= r <= 21 else None)
            if r in strong:
                c.font = Font(name=FONT_SB, size=10, color=c.font.color)
        ws.cell(r, 5).style = "Описание листа" if ws.cell(r, 5).value else "Normal"
    rows = [r for r in range(10, ws.max_row + 1)
            if ws.cell(r, 2).value is not None and r not in blocks and r not in totals
            and (r + 1) not in totals and ws.cell(r + 1, 2).value is not None]
    rule_lines(ws, rows, 2, last)
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 46
    ws.column_dimensions["C"].width = 6
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 10
    for col in range(6, last + 1):
        ws.column_dimensions[cl(col)].width = 9
    print_setup(ws, landscape=True, fit_width=False, title_cols="A:E", title_rows="3:3")


def sheet_receipts(ws):
    last = ci("BP")
    sheet_head(ws, last, TAB["calc"], desc_row=False)
    header(ws, 3, 1, last, left_cols=(), bottom=False, height=18)
    header(ws, 4, 1, last, left_cols=(2,), top=False, height=30)
    ws.cell(3, 5).alignment = Alignment(horizontal="right", vertical="bottom")
    for r in range(5, 66):
        for col in range(1, last + 1):
            c = ws.cell(r, col)
            if c.value is None:
                continue
            base_cell(c, "0" if col == 3 else None)
            if col == 2:
                c.alignment = LEFT_IN
    rule_lines(ws, range(5, 65), 1, last)
    total(ws, 66, 1, last)
    ws.cell(66, 1).alignment = LEFT
    w = {"A": 6, "B": 10, "C": 9, "D": 12, "E": 12}
    for col in range(1, last + 1):
        ws.column_dimensions[cl(col)].width = w.get(cl(col), 9)
    print_setup(ws, landscape=True, fit_width=False, title_cols="A:E", title_rows="3:4")


def sheet_costs(ws):
    last = ci("BN")
    sheet_head(ws, last, TAB["inputs"], desc_row=False)
    header(ws, 3, 2, last, left_cols=(2,))
    label(ws.cell(4, 2))
    for col in range(4, last + 1):
        c = ws.cell(4, col)
        if c.value is not None:
            base_cell(c)
    ws.cell(4, 4).font = f(INK, name=FONT_SB)
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 4
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 4
    for col in range(6, last + 1):
        ws.column_dimensions[cl(col)].width = 10
    ws.freeze_panes = "F4"
    print_setup(ws, landscape=True)


def main(src, dst):
    wb = openpyxl.load_workbook(src)
    add_styles(wb)
    sheet_summary(wb["Сводка"])
    sheet_inputs(wb["Вводные"])
    sheet_registry(wb["Реестр"])
    sheet_timeline(wb["График продаж"])
    sheet_receipts(wb["Поступления по лотам"])
    sheet_costs(wb["Затраты (CF)"])
    wb.calculation.fullCalcOnLoad = True
    wb.save(dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
