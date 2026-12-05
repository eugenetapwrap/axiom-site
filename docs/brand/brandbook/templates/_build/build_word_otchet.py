"""Собирает templates/word/NerdMark-otchet.docx — шаблон отчёта A4.

Запуск: python3 build_word_otchet.py
Нужны: python-docx, Pillow, matplotlib; шрифты Literata и Golos Text.
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

import nm_data as D
from nm_docx import (F_TEXT, F_TEXT_SB, GRAY, INK, LINE, LINE_DENSE, LOGO_H, ORANGE,
                     ORANGE_TEXT, PAPER, SUBSTRATE, TEMPLATES, add_tabs, anchor_picture,
                     cell_borders, cell_margins, cell_valign, empty_hf, fin_table,
                     fmt_num, footer_page, header_wordmark, heading_with_number,
                     height_for_width, new_document, para, row_height, run,
                     setup_table, set_page, solid_png, title_with_dot, tmpdir, tw)

OUT = os.path.join(TEMPLATES, "word", "NerdMark-otchet.docx")
DOC_NAME = "Финансовая модель ЖК «Пример»"
CONF = "NerdMark · Конфиденциально"


# ---------------------------------------------------------------- график

def _golos_for_matplotlib(fm):
    names = {f.name for f in fm.fontManager.ttflist}
    if "Golos Text" in names:
        return "Golos Text"
    dirs = [os.path.expanduser("~/.local/share/fonts"), os.path.expanduser("~/.fonts"),
            "/usr/share/fonts", "/usr/local/share/fonts", "/Library/Fonts",
            os.path.expanduser("~/Library/Fonts"), "C:/Windows/Fonts"]
    found = False
    for d in dirs:
        for f in glob.glob(os.path.join(d, "**", "GolosText*.ttf"), recursive=True):
            fm.fontManager.addfont(f)
            found = True
    if found:
        return "Golos Text"
    print("! Golos Text не найден, график будет шрифтом DejaVu Sans")
    return "DejaVu Sans"


def make_chart(path):
    """Линейный график по разделу 7: план #c6c0b2, факт чернилами, одна точка #E8501C."""
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import font_manager as fm
    from matplotlib import pyplot as plt
    from matplotlib.ticker import FuncFormatter, MultipleLocator

    family = _golos_for_matplotlib(fm)
    plt.rcParams.update({
        "font.family": family, "font.size": 8, "axes.unicode_minus": True,
        "text.color": "#" + GRAY, "axes.labelcolor": "#" + GRAY,
        "xtick.color": "#" + GRAY, "ytick.color": "#" + GRAY,
    })
    ink, plan_c, hi = "#" + INK, "#" + LINE_DENSE, "#" + ORANGE

    w_in, h_in = 160 / 25.4, 80 / 25.4
    fig, ax = plt.subplots(figsize=(w_in, h_in), dpi=300)
    fig.patch.set_facecolor("white")
    x = list(range(len(D.QUARTERS)))
    plan = D.CUMULATIVE
    fact = D.FACT_CUMULATIVE
    fx = x[:len(fact)]

    ax.plot(x, plan, color=plan_c, lw=2.0, solid_capstyle="round", zorder=2)
    ax.plot(fx, fact, color=ink, lw=2.0, solid_capstyle="round", zorder=3)
    # выделенная точка — одна на график
    ax.scatter([fx[-1]], [fact[-1]], s=42, color=hi, zorder=5, linewidths=0)

    # подписи прямо на графике, без легенды
    ax.annotate(fmt_num(fact[-1]), (fx[-1], fact[-1]), xytext=(0, -13),
                textcoords="offset points", ha="center", va="top", fontsize=8.5,
                color="#" + ORANGE_TEXT, fontweight="semibold")
    ax.annotate("Факт", (fx[0], fact[0]), xytext=(-2, -9), textcoords="offset points",
                ha="left", va="top", fontsize=8, color=ink)
    ax.annotate("План", (x[-1], plan[-1]), xytext=(0, 8), textcoords="offset points",
                ha="right", va="bottom", fontsize=8, color="#" + GRAY)
    ax.annotate(fmt_num(plan[-1]), (x[-1], plan[-1]), xytext=(6, 0),
                textcoords="offset points", ha="left", va="center", fontsize=8,
                color="#" + GRAY)

    # оси и сетка: только горизонтальная, #eeebe3; ось 0,5 pt #c6c0b2
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.axhline(0, color=plan_c, lw=0.5, zorder=1)
    ax.yaxis.grid(True, color="#" + SUBSTRATE, lw=0.5, zorder=0)
    ax.xaxis.grid(False)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0, labelsize=8, pad=4)
    ax.yaxis.set_major_locator(MultipleLocator(400))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "0" if v == 0 else fmt_num(v)))
    labels = []
    for q in D.QUARTERS:
        n, _, y = q.split(" ")[0], None, q.split(" ")[-1]
        labels.append(f"{n} кв.\n{y}" if n == "1" else f"{n} кв.")
    ax.set_xticks(x, labels)
    ax.set_xlim(-0.4, len(x) - 0.4)
    ax.set_ylim(-850, 1300)
    fig.subplots_adjust(left=0.075, right=0.955, top=0.97, bottom=0.17)
    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- страницы

def clear_hf_refs(section):
    sp = section._sectPr
    for tag in ("w:headerReference", "w:footerReference", "w:titlePg"):
        for el in sp.findall(qn(tag)):
            sp.remove(el)


def title_page(doc, tmp):
    """Титул, вариант А «Бумага» (README, раздел 8)."""
    s = doc.sections[0]
    # Сетка титула — 20 мм от левого и правого края, как у логотипа
    set_page(s, top=20, bottom=12, left=20, right=20, header=10, footer=10)
    s.different_first_page_header_footer = True
    empty_hf(s.first_page_header)
    empty_hf(s.first_page_footer)
    empty_hf(s.header)
    empty_hf(s.footer)

    W = 170.0
    t = doc.add_table(rows=5, cols=4)
    setup_table(t, [W / 4] * 4, indent_mm=0, cell_mar=(0, 0, 0, 0), borders_nil=True)
    r0, r1, r2, r3, r4 = t.rows
    for r in (r0, r1, r4):
        r.cells[0].merge(r.cells[3])

    # высоты строк: логотип в 20 мм от верха; подпись — на 40% высоты листа (118,8 мм);
    # нижний блок заканчивается в 22 мм от нижнего края
    row_height(r0, 118.8 - 20)
    row_height(r1, 254 - 118.8)
    row_height(r2, 7)
    row_height(r3, 6)
    row_height(r4, 8)

    # строка 0: логотип 70 мм и статус справа
    c = r0.cells[0]
    p = c.paragraphs[0]
    p.style = "Титул: статус"
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.0
    lh = height_for_width(LOGO_H, 70)
    p.add_run().add_picture(LOGO_H, width=Mm(70), height=Mm(lh))
    # статус поднят на 2,5 pt — до линии букв логотипа
    run(p, "\tЧЕРНОВИК", size=8, position=5)
    add_tabs(p, [(W, "right")])

    # строка 1: подпись, заголовок, подзаголовок
    c = r1.cells[0]
    cap = c.paragraphs[0]
    cap.style = "Подпись раздела"
    cap.add_run("Финансовая модель")
    cap.paragraph_format.space_after = Pt(8)
    ttl = c.add_paragraph(style="Title")
    title_with_dot(ttl, "Финансовая модель жилого комплекса")
    ttl.paragraph_format.right_indent = Mm(W - 150)   # ширина заголовка не больше 150 мм
    sub = c.add_paragraph(style="Subtitle")
    sub.add_run("ЖК «Пример»: продажи квартир, затраты на стройку и потребность "
                "в финансировании до 2028 года")
    sub.paragraph_format.right_indent = Mm(W - 150)

    # строки 2–3: линия 1,5 pt и четыре колонки
    labels = ["Клиент", "Проект", "Дата", "Версия"]
    values = ["ООО «Пример»", "ЖК «Пример»", "05.12.2026", "1.0"]
    for i in range(4):
        lc = r2.cells[i]
        lp = lc.paragraphs[0]
        lp.style = "Титул: метка"
        lp.add_run(labels[i])
        cell_borders(lc, top=(12, INK))
        cell_margins(lc, top=2.6, right=3)
        vc = r3.cells[i]
        vp = vc.paragraphs[0]
        vp.style = "Титул: значение"
        vp.add_run(values[i])
        cell_margins(vc, right=3)

    # строка 4: конфиденциально
    c = r4.cells[0]
    cp = c.paragraphs[0]
    cp.style = "Титул: метка"
    cp.add_run("Конфиденциально. Только для ООО «Пример»")
    cell_valign(c, "bottom")

    # разрыв раздела; в этом же абзаце — фон листа #f7f5ef за текстом
    doc.add_section(WD_SECTION.NEW_PAGE)
    # абзац с sectPr титула — последний абзац перед новым разделом
    brk = None
    for p_ in doc.paragraphs:
        ppr = p_._p.find(qn("w:pPr"))
        if ppr is not None and ppr.find(qn("w:sectPr")) is not None:
            brk = p_
            break
    brk.paragraph_format.line_spacing = Pt(1)
    brk.paragraph_format.space_after = Pt(0)
    brk.paragraph_format.space_before = Pt(0)
    bg = solid_png(PAPER, os.path.join(tmp, "paper.png"))
    anchor_picture(brk.add_run(), bg, 210, 297, 0, 0, behind=True, z=1,
                   name="Фон титула #f7f5ef")
    for r_ in brk.runs:
        r_.font.size = Pt(1)


def body_section(doc, orient="portrait"):
    s = doc.sections[-1]
    clear_hf_refs(s)
    if orient == "portrait":
        set_page(s, "portrait", 22, 22, 25, 25, 10, 10)
        width = 160
    else:
        # поля 15 мм; колонтитул, как и на книжных страницах, в 10 мм от края
        set_page(s, "landscape", 15, 15, 15, 15, 10, 8)
        width = 267
    s.different_first_page_header_footer = False
    hdr = header_wordmark(s, DOC_NAME, width)
    if orient != "portrait":
        # воздух между линией колонтитула и текстом, как на книжных страницах
        hdr.paragraphs[0].paragraph_format.space_after = Mm(4)
    footer_page(s, CONF, width)
    return s


def key_figures(doc):
    """Четыре ключевые цифры таблицей без рамок; над каждой — линия 1,5 pt чернилами."""
    gap = 6
    colw = (160 - 3 * gap) / 4
    widths = [colw, gap, colw, gap, colw, gap, colw]
    t = doc.add_table(rows=3, cols=7)
    setup_table(t, widths, cell_mar=(0, 0, 0, 0), borders_nil=True)
    items = [
        ("Выручка", fmt_num(D.REVENUE), "млн ₽ от продажи квартир"),
        ("Прибыль", fmt_num(D.PROFIT), "млн ₽ до налога"),
        ("Доходность", f"{D.MARGIN:.1f}%".replace(".", ","), "прибыль к выручке"),
        ("Пик потребности в деньгах", fmt_num(D.PEAK_NEED), "млн ₽, 3 кв. 2026"),
    ]
    for i, (label, fig, unit) in enumerate(items):
        ci = i * 2
        c0, c1, c2 = t.rows[0].cells[ci], t.rows[1].cells[ci], t.rows[2].cells[ci]
        p = c0.paragraphs[0]
        p.style = "Служебная пометка"
        p.add_run(label)
        cell_borders(c0, top=(12, INK))
        cell_margins(c0, top=2.2)
        p = c1.paragraphs[0]
        p.style = "Ключевая цифра"
        p.add_run(fig)
        p = c2.paragraphs[0]
        p.style = "Подпись и источник"
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.add_run(unit)
    return t


def summary_page(doc):
    para(doc, "Шаблон: замените текст, стили — в панели стилей", "Подпись и источник") \
        .paragraph_format.space_after = Pt(14)
    para(doc, "Резюме для руководителя", "Подпись раздела")
    para(doc, "Проект прибыльный, но до конца 2027 года ему нужен кредит", "Heading 1")

    key_figures(doc)
    p = para(doc, "Цифры условные.", "Подпись и источник")
    p.paragraph_format.space_before = Pt(6)

    p = para(doc, "", "Вывод")
    run(p, "Главное. ", font=F_TEXT_SB)
    p.add_run("Проект заработает 1 060 млн ₽ до налога. Но своих денег не хватит: "
              "до 4 кв. 2027 расходы на стройку обгоняют продажи. Чтобы не останавливать "
              "стройку, кредит с лимитом 700 млн ₽ нужно согласовать до конца года.")

    para(doc, "Три вывода", "Heading 3")
    for t in [
        "Проект прибыльный: прибыль до налога — 21,9% от выручки.",
        "Пик потребности в деньгах пройден в 3 кв. 2026: 610 млн ₽, на 35 млн ₽ больше плана.",
        "Деньги проекта выходят в плюс в 4 кв. 2027, если продажи идут по плану.",
    ]:
        para(doc, t, "List Bullet")

    para(doc, "Главные риски", "Heading 3")
    for t in [
        "Продажи отстают от плана на 12%. Если отставание сохранится, кредит понадобится "
        "на 120 млн ₽ больше.",
        "Подрядчик просит поднять цену второго этапа стройки на 6%.",
    ]:
        para(doc, t, "List Bullet")

    para(doc, "Что сделать", "Heading 3")
    for date, t in [
        ("До 15.12.2026", "согласовать с банком лимит кредита 700 млн ₽."),
        ("До 25.12.2026", "зафиксировать цену второго этапа в договоре подряда."),
        ("До 15.01.2027", "обновить план продаж по факту 4 кв. 2026."),
    ]:
        p = para(doc, "", "List Bullet")
        run(p, date + " — ", font=F_TEXT_SB)
        p.add_run(t)


def section1(doc):
    p = heading_with_number(doc, 1, "Исходные данные")
    p.paragraph_format.page_break_before = True
    para(doc, "ЖК «Пример» — жилой комплекс из трёх корпусов: 42 000 м² квартир. "
              "Стройка идёт с 1 кв. 2026 по 4 кв. 2028, продажи — со 2 кв. 2026 до конца "
              "стройки.")
    para(doc, "Здесь собраны допущения модели: цены, темпы продаж, затраты на стройку "
              "и условия кредита. Все цифры условные — замените их цифрами проекта.")

    para(doc, "Продажи и цены", "Heading 2")
    para(doc, "Средняя цена — 115 000 ₽ за м², без НДС. Площадь продаётся за 11 кварталов, "
              "быстрее всего — в 2027 году, когда готовы два корпуса из трёх.")
    for t in ["Продажи начинаются во 2 кв. 2026.",
              "Покупатель платит всю сумму в момент покупки.",
              "Рост цен не закладываем: так проще сверить расчёт."]:
        para(doc, t, "List Bullet")
    para(doc, "Как считали выручку", "Heading 3")
    para(doc, "Выручка квартала — проданная площадь, умноженная на среднюю цену. "
              "Деньги приходят в том же квартале.")

    para(doc, "Затраты и прибыль", "Heading 2")
    para(doc, "Главная статья затрат — стройка: 2 830 млн ₽, или 75% всех затрат. "
              "Проценты по кредиту начинаются в 2027 году.")
    h = para(doc, "Доходы и затраты по годам", "Heading 3")
    h.paragraph_format.space_after = Pt(6)
    total = [sum(v[i] for _, v in D.ANNUAL) for i in range(3)]
    rows = [(n, v + [sum(v)]) for n, v in D.ANNUAL]
    fin_table(doc, ["млн ₽, без НДС"] + D.YEARS + ["Всего"], rows,
              total=(D.ANNUAL_TOTAL_NAME, total + [sum(total)]),
              widths_mm=[72, 22, 22, 22, 22])
    para(doc, "Источник: финансовая модель NerdMark, лист «Расчёт». Цифры условные.",
         "Подпись и источник")
    p = para(doc, "", "Вывод")
    p.add_run("Прибыль проекта сильнее всего зависит от стройки: каждые +5% к её "
              "стоимости снижают прибыль на 140 млн ₽.")


def section2_landscape(doc):
    heading_with_number(doc, 2, "Деньги по кварталам")
    para(doc, "План движения денег проекта: сколько приходит от продаж и сколько уходит "
              "на землю, стройку и проценты. Широкие таблицы ставим на альбомную страницу.")
    header = ["млн ₽, без НДС"]
    for q in D.QUARTERS:
        n, y = q.split(" ")[0], q.split(" ")[-1]
        header.append(f"{n} кв.\n{y}")
    header.append("Всего")
    rows = [
        ("Поступления от продаж", D.SALES),
        ("Земля", D.LAND),
        ("Строительство", D.BUILD),
        ("Проектирование, продажи", D.OTHER),
        ("Проценты по кредиту", D.INTEREST),
    ]
    rows = [(n, v + [sum(v)]) for n, v in rows]
    total = ("Денежный поток за квартал", D.FLOW + [sum(D.FLOW)])
    extra = [("Накопленный поток", D.CUMULATIVE + [""])]
    widths = [52] + [16] * 12 + [23]   # 267 мм — ширина текста на альбомной странице
    p = para(doc, "Движение денег по кварталам, план", "Heading 3")
    p.paragraph_format.space_after = Pt(6)
    fin_table(doc, header, rows, total=total, widths_mm=widths, extra_rows=extra)
    para(doc, "Источник: финансовая модель NerdMark, лист «Расчёт». Цифры условные.",
         "Подпись и источник")


def section3_chart(doc, chart_path):
    heading_with_number(doc, 3, "Потребность в деньгах")
    para(doc, "Пик потребности в деньгах пройден: 610 млн ₽ в 3 кв. 2026", "Heading 2") \
        .paragraph_format.space_before = Pt(4)
    para(doc, "Накопленный денежный поток проекта на конец квартала, млн ₽. "
              "Факт — 1–3 кв. 2026, дальше план", "Подзаголовок графика")
    p = para(doc)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(chart_path, width=Mm(160), height=Mm(80))
    para(doc, "Источник: финансовая модель NerdMark, выписки по счетам проекта. "
              "Цифры условные.", "Подпись и источник")
    para(doc, "С 4 кв. 2026 продажи покрывают текущие расходы на стройку, и накопленный "
              "минус начинает сокращаться. Деньги проекта выходят в плюс в 4 кв. 2027.")
    para(doc, "График строим по правилам брендбука: факт — чернилами, план — светло-серым, "
              "одна выделенная точка — оранжевым. Значения подписываем прямо на графике.")


def build():
    tmp = tmpdir()
    doc = new_document(DOC_NAME, "Шаблон отчёта NerdMark")
    title_page(doc, tmp)

    body_section(doc, "portrait")
    summary_page(doc)
    section1(doc)

    doc.add_section(WD_SECTION.NEW_PAGE)
    body_section(doc, "landscape")
    section2_landscape(doc)

    doc.add_section(WD_SECTION.NEW_PAGE)
    body_section(doc, "portrait")
    chart = make_chart(os.path.join(tmp, "chart.png"))
    section3_chart(doc, chart)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("Готово:", OUT)


if __name__ == "__main__":
    build()
