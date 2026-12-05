"""Оформляет модель плана продаж: версия 2, плотная и контрастная для работы в Excel.

По предложениям к разделу 10 брендбука (ещё не внесены в брендбук):
Arial 10, текст чернилами, вводные ярко-синие, разделы — полоса чернилами с белым
текстом, шапки и итоги жирные на заливке, строки 15 pt, линии #c6c0b2.

Запуск: python3 oformit_v2.py <исходный.xlsx> <результат.xlsx>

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
                        ORANGE, PCT, TAB, TONE, WHITE, fill, side)

# ---- версия 2: отличия от шаблона
FONT = "Arial"
FONT_SB = "bold"                 # метка: жирное начертание того же шрифта
INPUT_TEXT = "1F4FD7"            # ярче, чем #2f5d9e
LINK_TEXT = INK                  # ссылки чёрные, как расчёт
LINE = "C6C0B2"                  # линии между строками заметнее
GRAPHITE = "434B54"
HEAD_FILL = "EEEBE3"             # плашка шапки — фирменная подложка
TOTAL_FILL = "F5F3EE"            # заливка итога
ROW_H = 15
PCT = '0.0%;"−"0.0%;"–"'          # минус «−» и ноль «–» и в процентах


def f(color=INK, size=10, name=None, **kw):
    bold = kw.pop("b", False) or name == FONT_SB
    return Font(name=FONT, size=size, bold=bold, color="FF" + color, **kw)

WARN_TEXT, WARN_FILL = "9A6512", "FBF2E1"
BLUE_SRC = "FF0000FF"                       # так автор отметил вводные
REF_RE = re.compile(r"^='?[^'!]+'?!\$?[A-Z]{1,3}\$?\d+$")   # формула только берёт ячейку с другого листа
CHK_NUM = '#,##0;"−"#,##0;0'                # в проверках ноль виден как 0
FMT = {"#,##0": NUM, "#,##0.0": NUM1, "0%": PCT, "0.0%": PCT}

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
    add("Описание листа", f(GRAPHITE, 9), align=LEFT)
    add("Заголовок блока", f(WHITE, name=FONT_SB), fill(INK),
        align=Alignment(horizontal="left", vertical="center"))
    add("Итог", f(INK, name=FONT_SB), fill(TOTAL_FILL), border=Border(top=side("thin", INK)),
        align=RIGHT, numfmt=NUM)
    add("Ключевой результат", f(INK, 11, FONT_SB), fill(TONE),
        border=Border(left=side("thick", ORANGE)), align=RIGHT, numfmt=NUM)
    add("Шапка", f(INK, 10, FONT_SB), fill(HEAD_FILL), border=Border(bottom=side("thin", INK)),
        align=Alignment(horizontal="right", vertical="center", wrap_text=True))
    add("Единицы", f(INK), align=LEFT)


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
    ws.row_dimensions[1].height = 22
    ws.sheet_view.showGridLines = False
    if desc_row:
        for col in range(1, last + 1):
            c = ws.cell(2, col)
            if c.value is not None:
                c.style = "Описание листа"
        ws.row_dimensions[2].height = 15


def block(ws, row, c1, c2, line=True):
    for col in range(c1, c2 + 1):
        c = ws.cell(row, col)
        c.style = "Заголовок блока"
    ws.row_dimensions[row].height = 18


def header(ws, row, c1, c2, left_cols=(), top=True, bottom=True, height=28):
    for col in range(c1, c2 + 1):
        c = ws.cell(row, col)
        keep = c.number_format
        c.style = "Шапка"
        c.number_format = "0" if keep == "General" else keep
        if col in left_cols:
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True,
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
    """Тонкие линии #c6c0b2 под строками таблицы."""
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
    ws.row_dimensions[row].height = 18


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
    """gray=True — пояснение: графит 9 pt."""
    c.style = "Normal"
    c.alignment = LEFT
    if gray:
        c.font = f(GRAPHITE, 9)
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
            continue
        if r in headers:
            header(ws, r, 2, headers[r], left_cols=(2, 3) if r in (26, 35) else (2,),
                   height={18: 54, 44: 42}.get(r, 30))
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
    widths = {"A": 2, "B": 50, "C": 24, "D": 11, "E": 12, "F": 11, "G": 13, "H": 20,
              "I": 13, "J": 11, "K": 11}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v
    ws.freeze_panes = "A3"
    print_setup(ws, landscape=True)


def sheet_registry(ws):
    last = 25
    sheet_head(ws, last, TAB["calc"])
    header(ws, 4, 1, last, left_cols=(4, 5, 25), height=40)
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
            c.font = f(INK, name=FONT_SB)
    ws.cell(66, 2).alignment = LEFT
    ws.cell(67, 2).alignment = LEFT
    ws.conditional_formatting.add("R5:R65", CellIsRule(operator="equal", formula=['"ок"'],
                                                       **cf_fill(OK_TEXT, OK_FILL)))
    ws.conditional_formatting.add("R5:R65", CellIsRule(operator="equal",
                                                       formula=['"выше потолка"'],
                                                       **cf_fill(ERR_TEXT, ERR_FILL)))
    w = {"A": 5, "B": 7, "C": 7, "D": 15, "E": 10, "F": 10, "G": 7, "H": 7, "N": 9, "O": 10,
         "P": 10, "Q": 10, "R": 11, "S": 10, "T": 9, "U": 9, "V": 11, "W": 12, "X": 11, "Y": 26}
    for col in range(1, last + 1):
        ws.column_dimensions[cl(col)].width = w.get(cl(col), 10)
    print_setup(ws, landscape=True)


def sheet_timeline(ws):
    last = ci("BN")
    sheet_head(ws, last, TAB["calc"])
    header(ws, 3, 2, last, left_cols=(2, 3))
    for r in range(4, 8):                              # ось времени
        label(ws.cell(r, 2))
        for col in range(6, last + 1):
            c = ws.cell(r, col)
            c.style = "Normal"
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
            ws.cell(r, 3).font = f(INK, name=FONT_SB)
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
                c.font = Font(name=FONT, size=10, bold=True, color=c.font.color)
        ws.cell(r, 5).style = "Описание листа" if ws.cell(r, 5).value else "Normal"
    rows = [r for r in range(10, ws.max_row + 1)
            if ws.cell(r, 2).value is not None and r not in blocks and r not in totals
            and (r + 1) not in totals and ws.cell(r + 1, 2).value is not None]
    rule_lines(ws, rows, 2, last)
    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 47
    ws.column_dimensions["C"].width = 6
    ws.column_dimensions["D"].width = 11
    ws.column_dimensions["E"].width = 3
    for col in range(6, last + 1):
        ws.column_dimensions[cl(col)].width = 9.5
    print_setup(ws, landscape=True, fit_width=False, title_cols="A:E", title_rows="3:3")


def sheet_receipts(ws):
    last = ci("BP")
    sheet_head(ws, last, TAB["calc"], desc_row=False)
    header(ws, 3, 1, last, left_cols=(), bottom=False, height=16)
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
    w = {"A": 6, "B": 10, "C": 9, "D": 12, "E": 14}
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


def split_cols(ws):
    """Колонки в исходнике заданы диапазонами (F:K и т. п.) — разбиваем, чтобы ширины ставились по одной."""
    from openpyxl.worksheet.dimensions import ColumnDimension
    for key, d in list(ws.column_dimensions.items()):
        if d.min and d.max and d.max > d.min:
            lo, hi, w = d.min, d.max, d.width
            del ws.column_dimensions[key]
            for i in range(lo, hi + 1):
                ws.column_dimensions[cl(i)] = ColumnDimension(ws, index=cl(i), width=w)


def main(src, dst):
    wb = openpyxl.load_workbook(src)
    for ws in wb:
        split_cols(ws)
    add_styles(wb)
    sheet_summary(wb["Сводка"])
    sheet_inputs(wb["Вводные"])
    sheet_registry(wb["Реестр"])
    sheet_timeline(wb["График продаж"])
    sheet_receipts(wb["Поступления по лотам"])
    sheet_costs(wb["Затраты (CF)"])
    for ws in wb:                                   # плотные строки: 15 pt везде, где высота не задана
        for r in range(2, ws.max_row + 1):
            if ws.row_dimensions[r].height is None:
                ws.row_dimensions[r].height = ROW_H
    wb.calculation.fullCalcOnLoad = True
    wb.save(dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
