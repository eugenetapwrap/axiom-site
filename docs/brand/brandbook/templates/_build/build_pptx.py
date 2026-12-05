"""Собирает templates/powerpoint/NerdMark-prezentaciya.pptx — презентация 16:9.

Запуск: python3 build_pptx.py
Размер 13,333 × 7,5 дюйма. Сетка в пикселях макета 1920 × 1080, поля 96 px.
Подвал (словесный знак, название, номер слайда) лежит в макетах слайдов,
поэтому появляется и на новых слайдах. На титуле подвала нет.
"""
import copy
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_MARK
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

import nm_data as D
from nm_docx import (GRAPHITE, GRAY, INK, LINE, LINE_DENSE, LOGO_H, LOGO_H_LIGHT, LOGO_WORD,
                     ORANGE, ORANGE_TEXT, PAPER, SUBSTRATE, TEMPLATES, fmt_num, img_size)

LOGO_WORD_LIGHT = LOGO_WORD.replace("nerdmark-word.png", "nerdmark-word-light.png")
OUT = os.path.join(TEMPLATES, "powerpoint", "NerdMark-prezentaciya.pptx")
DECK_NAME = "Финансовая модель ЖК «Пример»"

F_HEAD = "Literata Medium"   # Literata 500
F_SERIF = "Literata"         # Literata 400 курсив
F_TEXT = "Golos Text"        # Golos 400
F_TEXT_SB = "Golos Text SemiBold"  # Golos 600
SECOND_ON_DARK = "A3A8AE"    # вторичный текст на чернилах (README, титул Б)

EMU_PX = 6350                # 1 px макета 1920 × 1080 = 6350 EMU
M = 96                       # поля, px
W, H = 1920, 1080
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
NSDECL = " ".join(f'xmlns:{k}="{v}"' for k, v in NS.items())


def px(v):
    return Emu(int(round(v * EMU_PX)))


def rgb(h):
    return RGBColor.from_string(h)


# ---------------------------------------------------------------- текст

def style_run(r, font, size, color=INK, italic=False, caps=False, spc=None):
    """Шрифт задаём явно в каждом фрагменте: latin и cs."""
    f = r.font
    f.name = font
    f.size = Pt(size)
    f.italic = italic
    f.bold = False
    f.color.rgb = rgb(color)
    rpr = r._r.get_or_add_rPr()
    rpr.set("lang", "ru-RU")
    for tag in ("a:cs",):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", font)
    if caps:
        rpr.set("cap", "all")
    if spc is not None:
        rpr.set("spc", str(int(spc)))
    return r


def add_runs(p, parts):
    """parts: [(text, font, size, color, opts)]"""
    for part in parts:
        text, font, size, color = part[:4]
        opts = part[4] if len(part) > 4 else {}
        r = p.add_run()
        r.text = text
        style_run(r, font, size, color, **opts)
    return p


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP, name=None):
    tb = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    return tb, tf


def para(tf, first=False, align=PP_ALIGN.LEFT, line_pt=None, before=0, after=0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    if line_pt:
        p.line_spacing = Pt(line_pt)
    p.space_before = Pt(before)
    p.space_after = Pt(after)
    return p


def bullet(p, indent_px=34):
    """Маркер списка — оранжевая точка, с висячим отступом."""
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(px(indent_px))))
    pPr.set("indent", str(-int(px(indent_px))))
    for el in etree.fromstring(
            f'<root {NSDECL}><a:buClr><a:srgbClr val="{ORANGE}"/></a:buClr>'
            f'<a:buSzPct val="100000"/><a:buFont typeface="{F_TEXT}"/><a:buChar char="•"/></root>'):
        pPr.append(el)
    return p


def hline(slide, x1, x2, y, width_pt=2, color=INK):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, px(x1), px(y), px(x2), px(y))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width_pt)
    return c


def picture(slide, path, x, y, w=None, h=None):
    iw, ih = img_size(path)
    if w is not None:
        h = w * ih / iw
    else:
        w = h * iw / ih
    return slide.shapes.add_picture(path, px(x), px(y), px(w), px(h))


def set_title(slide, text, color=INK, size=36):
    t = slide.shapes.title
    tf = t.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.word_wrap = True
    tf.text = ""
    p = tf.paragraphs[0]
    p.line_spacing = Pt(size * 1.15)
    add_runs(p, [(text, F_HEAD, size, color)])
    return t


def remove_empty_placeholders(slide, keep_title=True):
    for ph in list(slide.placeholders):
        if keep_title and ph.placeholder_format.type in (1, 3):  # TITLE, CENTER_TITLE
            continue
        if ph.has_text_frame and ph.text_frame.text.strip():
            continue
        ph._element.getparent().remove(ph._element)


def caption(slide, x, y, w, text, color=GRAPHITE):
    """Курсивная подпись Literata 18 pt с оранжевой точкой перед ней."""
    tb, tf = textbox(slide, x, y, w, 40)
    p = para(tf, first=True)
    add_runs(p, [("● ", "Arial", 11, ORANGE), (text, F_SERIF, 18, color, {"italic": True})])
    return tb


# ---------------------------------------------------------------- тема, мастер, макеты

def setup_theme(prs):
    part = prs.slide_master.part.part_related_by(RT.THEME)
    xml = part.blob.decode("utf-8")
    xml = re.sub(r'(<a:majorFont>\s*<a:latin typeface=")[^"]*(")', r"\g<1>" + F_HEAD + r"\g<2>", xml)
    xml = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*(")', r"\g<1>" + F_TEXT + r"\g<2>", xml)
    colors = {"dk1": INK, "lt1": "FFFFFF", "dk2": GRAPHITE, "lt2": PAPER,
              "accent1": "15191E", "accent2": "52647F", "accent3": "536A5B",
              "accent4": "835553", "accent5": "685D7D", "accent6": "4B696F",
              "hlink": ORANGE_TEXT, "folHlink": GRAPHITE}
    for k, v in colors.items():
        xml = re.sub(rf"(<a:{k}>\s*)<a:(sysClr|srgbClr)[^>]*/>", rf'\g<1><a:srgbClr val="{v}"/>', xml)
    xml = re.sub(r'(<a:clrScheme name=")[^"]*(")', r"\g<1>NerdMark\g<2>", xml)
    xml = re.sub(r'(<a:fontScheme name=")[^"]*(")', r"\g<1>NerdMark\g<2>", xml)
    part._blob = xml.encode("utf-8")


def _lvl_xml(lvl, size, font_ref, color, bullet=None, marL=0, indent=0, line_pct=None):
    bu = '<a:buNone/>'
    if bullet:
        bu = (f'<a:buClr><a:srgbClr val="{ORANGE}"/></a:buClr><a:buSzPct val="100000"/>'
              f'<a:buFont typeface="{F_TEXT}"/><a:buChar char="{bullet}"/>')
    ln = f'<a:lnSpc><a:spcPct val="{line_pct}"/></a:lnSpc>' if line_pct else ""
    return (f'<a:lvl{lvl}pPr marL="{marL}" indent="{indent}" algn="l" rtl="0" eaLnBrk="1" '
            f'latinLnBrk="0" hangingPunct="1">{ln}<a:spcBef><a:spcPts val="600"/></a:spcBef>'
            f'{bu}<a:defRPr sz="{size * 100}" kern="1200" lang="ru-RU">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            f'<a:latin typeface="{font_ref}"/><a:ea typeface="{font_ref}"/>'
            f'<a:cs typeface="{font_ref}"/></a:defRPr></a:lvl{lvl}pPr>')


def setup_master(prs):
    master = prs.slide_master
    master.background.fill.solid()
    master.background.fill.fore_color.rgb = rgb(PAPER)

    tx = master._element.find(qn("p:txStyles"))
    title = tx.find(qn("p:titleStyle"))
    for ch in list(title):
        title.remove(ch)
    title.append(etree.fromstring(
        f'<a:lvl1pPr {NSDECL} algn="l" rtl="0" eaLnBrk="1" latinLnBrk="0" hangingPunct="1">'
        '<a:lnSpc><a:spcPct val="80000"/></a:lnSpc><a:spcBef><a:spcPct val="0"/></a:spcBef>'
        '<a:buNone/><a:defRPr sz="3600" kern="1200" lang="ru-RU">'
        f'<a:solidFill><a:srgbClr val="{INK}"/></a:solidFill>'
        '<a:latin typeface="+mj-lt"/><a:ea typeface="+mj-ea"/><a:cs typeface="+mj-cs"/>'
        '</a:defRPr></a:lvl1pPr>'))
    body = tx.find(qn("p:bodyStyle"))
    for ch in list(body):
        body.remove(ch)
    sizes = [20, 18, 16, 14, 14, 14, 14, 14, 14]
    for i, s in enumerate(sizes, start=1):
        marL = int(px(30 * i))
        body.append(etree.fromstring(
            f'<root {NSDECL}>' + _lvl_xml(i, s, "+mn-lt", INK, "•", marL, -int(px(30)), 95000)
            + '</root>')[0])

    # мастер: заголовок и текст по сетке 96 px
    for ph in master.placeholders:
        t = ph.placeholder_format.type
        if t == 1:
            ph.left, ph.top, ph.width, ph.height = px(M), px(M), px(W - 2 * M), px(180)
            ph.text_frame.vertical_anchor = MSO_ANCHOR.TOP
        elif t == 2:
            ph.left, ph.top, ph.width, ph.height = px(M), px(330), px(W - 2 * M), px(600)
        else:
            ph._element.getparent().remove(ph._element)


def _layout_footer(layout, light=False, shape_id=200):
    """Подвал в макете: словесный знак 18 px слева, название по центру, номер справа."""
    logo = LOGO_WORD_LIGHT if light else LOGO_WORD
    color = SECOND_ON_DARK if light else GRAY
    _, rId = layout.part.get_or_add_image_part(logo)
    iw, ih = img_size(logo)
    lh = 18
    lw = lh * iw / ih
    cy = H - 56                     # центр строки подвала
    sptree = layout.shapes._spTree
    pic = etree.fromstring(
        f'<p:pic {NSDECL}><p:nvPicPr><p:cNvPr id="{shape_id}" name="Подвал: словесный знак"/>'
        '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr>'
        f'<p:blipFill><a:blip r:embed="{rId}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
        f'<p:spPr><a:xfrm><a:off x="{int(px(M))}" y="{int(px(cy - lh / 2))}"/>'
        f'<a:ext cx="{int(px(lw))}" cy="{int(px(lh))}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>')
    sptree.append(pic)

    def tbox(sid, name, x, w, algn, inner):
        return etree.fromstring(
            f'<p:sp {NSDECL}><p:nvSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvSpPr txBox="1"/>'
            '<p:nvPr userDrawn="1"/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{int(px(x))}" y="{int(px(cy - 16))}"/>'
            f'<a:ext cx="{int(px(w))}" cy="{int(px(32))}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="ctr">'
            '<a:noAutofit/></a:bodyPr><a:lstStyle/>'
            f'<a:p><a:pPr algn="{algn}"/>{inner}</a:p></p:txBody></p:sp>')

    rpr = (f'<a:rPr lang="ru-RU" sz="1200" dirty="0"><a:solidFill><a:srgbClr val="{color}"/>'
           f'</a:solidFill><a:latin typeface="{F_TEXT}"/><a:cs typeface="{F_TEXT}"/></a:rPr>')
    sptree.append(tbox(shape_id + 1, "Подвал: название", 560, W - 1120, "ctr",
                       f'<a:r>{rpr}<a:t>{DECK_NAME}</a:t></a:r>'))
    sptree.append(tbox(shape_id + 2, "Подвал: номер слайда", W - M - 200, 200, "r",
                       '<a:fld id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}" type="slidenum">'
                       f'{rpr}<a:t>‹#›</a:t></a:fld>'))


def setup_layouts(prs):
    layouts = prs.slide_layouts
    # оставляем: 0 титул, 1 заголовок и текст, 2 раздел, 3 две колонки, 5 только заголовок, 6 пустой
    keep = {0: "Титул", 1: "Заголовок и текст", 2: "Раздел", 3: "Две колонки",
            5: "Только заголовок", 6: "Пустой"}
    all_l = list(layouts)
    for i, l in enumerate(all_l):
        if i not in keep:
            layouts.remove(l)
    result = {}
    for i, l in zip(sorted(keep), list(layouts)):
        l._element.cSld.set("name", keep[i])
        result[keep[i]] = l
        for ph in list(l.placeholders):
            t = ph.placeholder_format.type
            if t in (13, 15, 16):      # номер, подвал, дата — свои в подвале
                ph._element.getparent().remove(ph._element)

    # Титул: заголовок 54 pt и подзаголовок
    l = result["Титул"]
    for ph in l.placeholders:
        t = ph.placeholder_format.type
        if t == 3:
            ph.left, ph.top, ph.width, ph.height = px(M), px(470), px(1350), px(250)
            _ph_text_style(ph, F_HEAD, 54, INK, anchor="t", line_pct=None, line_pts=59.4)
        elif t == 4:
            ph.left, ph.top, ph.width, ph.height = px(M), px(745), px(1350), px(90)
            _ph_text_style(ph, F_TEXT, 20, GRAPHITE, anchor="t")

    # Раздел: фон чернила, светлый текст
    l = result["Раздел"]
    l.background.fill.solid()
    l.background.fill.fore_color.rgb = rgb(INK)
    for ph in l.placeholders:
        t = ph.placeholder_format.type
        if t == 1:
            ph.left, ph.top, ph.width, ph.height = px(M), px(600), px(1400), px(130)
            _ph_text_style(ph, F_HEAD, 44, PAPER, anchor="t", line_pts=50)
        elif t == 2:
            ph.left, ph.top, ph.width, ph.height = px(M), px(740), px(1100), px(140)
            _ph_text_style(ph, F_TEXT, 20, SECOND_ON_DARK, anchor="t", bullet=False)
    _layout_footer(l, light=True)

    for name in ("Заголовок и текст", "Две колонки", "Только заголовок", "Пустой"):
        l = result[name]
        for ph in l.placeholders:
            t = ph.placeholder_format.type
            if t == 1:
                ph.left, ph.top, ph.width, ph.height = px(M), px(M), px(W - 2 * M), px(180)
                _ph_text_style(ph, F_HEAD, 36, INK, anchor="t", line_pts=41.4)
        if name == "Две колонки":
            bodies = [ph for ph in l.placeholders if ph.placeholder_format.type not in (1,)]
            for k, ph in enumerate(bodies):
                ph.left, ph.top = px(M + k * (816 + 96)), px(330)
                ph.width, ph.height = px(816), px(580)
        if name == "Заголовок и текст":
            for ph in l.placeholders:
                if ph.placeholder_format.type != 1:
                    ph.left, ph.top, ph.width, ph.height = px(M), px(330), px(W - 2 * M), px(580)
        _layout_footer(l, light=False)
    return result


def _ph_text_style(ph, font, size, color, anchor="t", line_pct=None, line_pts=None, bullet=False):
    """Стиль текста плейсхолдера в макете (lstStyle уровня 1)."""
    txBody = ph._element.find(qn("p:txBody"))
    bodyPr = txBody.find(qn("a:bodyPr"))
    bodyPr.set("anchor", anchor)
    bodyPr.set("lIns", "0")
    bodyPr.set("rIns", "0")
    bodyPr.set("tIns", "0")
    bodyPr.set("bIns", "0")
    for ch in list(bodyPr):
        bodyPr.remove(ch)
    etree.SubElement(bodyPr, qn("a:noAutofit"))
    lst = txBody.find(qn("a:lstStyle"))
    for ch in list(lst):
        lst.remove(ch)
    ln = ""
    if line_pts:
        ln = f'<a:lnSpc><a:spcPts val="{int(line_pts * 100)}"/></a:lnSpc>'
    elif line_pct:
        ln = f'<a:lnSpc><a:spcPct val="{line_pct}"/></a:lnSpc>'
    lst.append(etree.fromstring(
        f'<a:lvl1pPr {NSDECL} marL="0" indent="0" algn="l">{ln}<a:spcBef><a:spcPts val="0"/></a:spcBef>'
        f'<a:buNone/><a:defRPr sz="{int(size * 100)}" lang="ru-RU"><a:solidFill><a:srgbClr val="{color}"/>'
        f'</a:solidFill><a:latin typeface="{font}"/><a:cs typeface="{font}"/></a:defRPr></a:lvl1pPr>'))


# ---------------------------------------------------------------- слайды

def slide_title(prs, L):
    s = prs.slides.add_slide(L["Титул"])
    picture(s, LOGO_H, M, M, w=480)
    # статус справа вверху
    tb, tf = textbox(s, W - M - 400, M + 22, 400, 30)
    p = para(tf, first=True, align=PP_ALIGN.RIGHT)
    add_runs(p, [("Черновик", F_TEXT_SB, 12, ORANGE_TEXT, {"caps": True, "spc": 84})])

    caption(s, M, 420, 1200, "Финансовая модель")
    t = s.shapes.title
    tf = t.text_frame
    tf.text = ""
    p = tf.paragraphs[0]
    p.line_spacing = Pt(59.4)
    add_runs(p, [("Финансовая модель жилого комплекса", F_HEAD, 54, INK), (".", F_HEAD, 54, ORANGE)])
    sub = [ph for ph in s.placeholders if ph.placeholder_format.type == 4][0]
    sub.text_frame.text = ""
    add_runs(sub.text_frame.paragraphs[0],
             [("ЖК «Пример»: продажи квартир, затраты на стройку и финансирование до 2028 года",
               F_TEXT, 20, GRAPHITE)])

    # внизу: линия 2 pt и четыре колонки
    y = 872
    hline(s, M, W - M, y, 2, INK)
    cols = [("Клиент", "ООО «Пример»"), ("Проект", "ЖК «Пример»"), ("Дата", "05.12.2026"),
            ("Версия", "1.0")]
    cw = (W - 2 * M) / 4
    for i, (lab, val) in enumerate(cols):
        tb, tf = textbox(s, M + i * cw, y + 18, cw - 24, 80)
        add_runs(para(tf, first=True), [(lab, F_TEXT, 12, GRAY)])
        add_runs(para(tf, before=2), [(val, F_TEXT, 18, INK)])
    return s


def slide_section(prs, L):
    s = prs.slides.add_slide(L["Раздел"])
    tb, tf = textbox(s, M, 250, 800, 300, anchor=MSO_ANCHOR.BOTTOM)
    p = para(tf, first=True, line_pt=170)
    add_runs(p, [("2", F_HEAD, 160, PAPER), ("·", F_HEAD, 160, ORANGE)])
    t = s.shapes.title
    t.text_frame.text = ""
    p = t.text_frame.paragraphs[0]
    p.line_spacing = Pt(50)
    add_runs(p, [("Продажи и деньги проекта", F_HEAD, 44, PAPER)])
    body = [ph for ph in s.placeholders if ph.placeholder_format.type == 2][0]
    body.text_frame.text = ""
    add_runs(body.text_frame.paragraphs[0],
             [("Как идут продажи квартир, хватает ли денег на стройку и когда нужен кредит",
               F_TEXT, 20, SECOND_ON_DARK)])
    return s


def slide_chart(prs, L):
    s = prs.slides.add_slide(L["Только заголовок"])
    set_title(s, "Продажи в 3 кв. 2026 отстали от плана на 12%")
    tb, tf = textbox(s, M, 196, 1400, 40)
    add_runs(para(tf, first=True), [("Продажи квартир по кварталам, тыс. м²", F_TEXT, 20, GRAPHITE)])

    cd = CategoryChartData(number_format='0.0')
    cats = D.QUARTERS[:8]
    cd.categories = cats
    cd.add_series("План", D.SALES_M2_PLAN)
    cd.add_series("Факт", D.SALES_M2_FACT + [None] * (len(cats) - len(D.SALES_M2_FACT)))
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, px(M - 10), px(260),
                            px(W - 2 * M + 20), px(630), cd)
    ch = gf.chart
    ch.font.name = F_TEXT
    ch.font.size = Pt(12)
    ch.font.color.rgb = rgb(GRAY)
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.TOP
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(12)
    ch.legend.font.name = F_TEXT
    ch.legend.font.color.rgb = rgb(GRAY)

    plot = ch.plots[0]
    plot.gap_width = 70
    plot.overlap = -8
    plot.vary_by_categories = False
    s_plan, s_fact = plot.series
    for ser, col in ((s_plan, LINE_DENSE), (s_fact, INK)):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(col)
        ser.format.line.fill.background()
        ser.invert_if_negative = False
        dl = ser.data_labels
        dl.show_value = True
        dl.number_format = '0.0'
        dl.number_format_is_linked = False
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
        dl.font.size = Pt(12)
        dl.font.name = F_TEXT
        dl.font.color.rgb = rgb(GRAY if ser is s_plan else INK)
    # одна выделенная колонка — #E8501C
    pt = s_fact.points[2]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = rgb(ORANGE)
    pt.data_label.font.color.rgb = rgb(ORANGE_TEXT)
    pt.data_label.font.size = Pt(12)
    pt.data_label.font.name = F_TEXT_SB
    pt.data_label.position = XL_LABEL_POSITION.OUTSIDE_END

    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb(SUBSTRATE)
    va.major_gridlines.format.line.width = Pt(0.75)
    va.format.line.fill.background()
    va.major_tick_mark = XL_TICK_MARK.NONE
    va.minor_tick_mark = XL_TICK_MARK.NONE
    va.maximum_scale = 6
    va.minimum_scale = 0
    va.major_unit = 2
    va.tick_labels.font.size = Pt(12)
    va.tick_labels.font.color.rgb = rgb(GRAY)
    va.tick_labels.number_format = '0'
    va.tick_labels.number_format_is_linked = False
    ca = ch.category_axis
    ca.format.line.color.rgb = rgb(LINE_DENSE)
    ca.format.line.width = Pt(0.5)
    ca.major_tick_mark = XL_TICK_MARK.NONE
    ca.minor_tick_mark = XL_TICK_MARK.NONE
    ca.tick_labels.font.size = Pt(12)
    ca.tick_labels.font.color.rgb = rgb(GRAY)

    tb, tf = textbox(s, M, 910, 1400, 30)
    add_runs(para(tf, first=True),
             [("Источник: отчёт отдела продаж, план из финансовой модели. Цифры условные.",
               F_TEXT, 12, GRAY)])
    return s


def slide_figures(prs, L):
    s = prs.slides.add_slide(L["Только заголовок"])
    set_title(s, "Проект прибыльный, но до конца 2027 года ему нужен кредит")
    items = [
        ("Выручка", fmt_num(D.REVENUE), "млн ₽ от продажи квартир"),
        ("Прибыль", fmt_num(D.PROFIT), "млн ₽ до налога"),
        ("Доходность", f"{D.MARGIN:.1f}%".replace(".", ","), "прибыль к выручке"),
        ("Пик потребности", fmt_num(D.PEAK_NEED), "млн ₽ денег в 3 кв. 2026"),
    ]
    gap = 48
    cw = (W - 2 * M - 3 * gap) / 4
    y = 400
    for i, (lab, fig, unit) in enumerate(items):
        x = M + i * (cw + gap)
        hline(s, x, x + cw, y, 2, INK)
        tb, tf = textbox(s, x, y + 22, cw, 320)
        add_runs(para(tf, first=True), [(lab, F_TEXT_SB, 12, GRAY, {"caps": True, "spc": 84})])
        add_runs(para(tf, before=14, line_pt=66), [(fig, F_HEAD, 60, INK)])
        add_runs(para(tf, before=8, line_pt=26), [(unit, F_TEXT, 20, GRAPHITE)])
    tb, tf = textbox(s, M, 910, 1400, 30)
    add_runs(para(tf, first=True), [("Источник: финансовая модель NerdMark, версия 1.0. Цифры условные.",
                                     F_TEXT, 12, GRAY)])
    return s


def _cell_border_xml(top=None, bottom=None):
    def ln(tag, spec):
        if spec is None:
            return f'<a:{tag} w="0"><a:noFill/></a:{tag}>'
        w_pt, color = spec
        return (f'<a:{tag} w="{int(w_pt * 12700)}" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                '<a:prstDash val="solid"/><a:round/></a:' + tag + '>')
    return ln("lnL", None) + ln("lnR", None) + ln("lnT", top) + ln("lnB", bottom)


def slide_table(prs, L):
    s = prs.slides.add_slide(L["Только заголовок"])
    set_title(s, "Стройка — 75% всех затрат проекта")
    header = ["млн ₽, без НДС"] + D.YEARS + ["Всего"]
    rows = [(n, v + [sum(v)]) for n, v in D.ANNUAL]
    tot = [sum(v[i] for _, v in D.ANNUAL) for i in range(3)]
    rows_all = rows + [(D.ANNUAL_TOTAL_NAME, tot + [sum(tot)])]
    n_rows = 1 + len(rows_all)
    widths = [500, 170, 170, 170, 170]
    x0, y0 = M, 290
    gf = s.shapes.add_table(n_rows, len(header), px(x0), px(y0), px(sum(widths)), px(n_rows * 56))
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    for a in ("bandRow", "firstRow", "lastRow", "bandCol"):
        tblPr.set(a, "0")
    tblPr.set("firstRow", "1")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # без стиля и без сетки
    for i, w in enumerate(widths):
        tbl.columns[i].width = px(w)
    last = n_rows - 1
    for r in range(n_rows):
        tbl.rows[r].height = px(56 if r else 52)
        for c in range(len(header)):
            cell = tbl.cell(r, c)
            cell.margin_left = px(8)
            cell.margin_right = px(8)
            cell.margin_top = px(6)
            cell.margin_bottom = px(6)
            cell.vertical_anchor = MSO_ANCHOR.BOTTOM if r == 0 else MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.text = ""
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.RIGHT
            if r == 0:
                add_runs(p, [(header[c], F_TEXT_SB, 12, GRAY)])
            else:
                name, vals = rows_all[r - 1]
                txt = name if c == 0 else fmt_num(vals[c - 1])
                add_runs(p, [(txt, F_TEXT_SB if r == last else F_TEXT, 14, INK)])
            # линии: над шапкой 1,5 pt, под шапкой 0,5 pt чернилами, между строками 0,5 pt #ddd8cc,
            # над итогом 1 pt чернилами
            if r == 0:
                top, bottom = (1.5, INK), (0.5, INK)
            elif r == last:
                top, bottom = (1.0, INK), None
            elif r == last - 1:
                top, bottom = ((0.5, INK) if r == 1 else (0.5, LINE)), (1.0, INK)
            else:
                top, bottom = ((0.5, INK) if r == 1 else (0.5, LINE)), (0.5, LINE)
            tcPr = cell._tc.get_or_add_tcPr()
            for ch_ in list(tcPr):
                tcPr.remove(ch_)
            for el in etree.fromstring(f"<root {NSDECL}>" + _cell_border_xml(top, bottom)
                                       + "<a:noFill/></root>"):
                tcPr.append(el)
    tb, tf = textbox(s, M, y0 + n_rows * 56 + 24, 1400, 30)
    add_runs(para(tf, first=True), [("Источник: финансовая модель NerdMark, лист «Расчёт». "
                                     "Цифры условные.", F_TEXT, 12, GRAY)])
    # пояснение справа от таблицы
    tb, tf = textbox(s, M + sum(widths) + 96, y0, W - 2 * M - sum(widths) - 96, 400)
    hline(s, M + sum(widths) + 96, W - M, y0, 2, INK)
    add_runs(para(tf, first=True, before=16), [("Что важно", F_TEXT_SB, 18, INK)])
    add_runs(para(tf, before=10, line_pt=28),
             [("Каждые +5% к стоимости стройки снижают прибыль на 140 млн ₽.", F_TEXT, 20, INK)])
    return s


def slide_two_cols(prs, L):
    s = prs.slides.add_slide(L["Только заголовок"])
    set_title(s, "До конца года нужно закрыть два вопроса")
    cols = [
        ("Кредит", ["Согласовать с банком лимит 700 млн ₽ до 15.12.2026.",
                    "Без кредита стройка остановится в феврале 2027.",
                    "Нужны: модель, график продаж, договор подряда."]),
        ("Подрядчик", ["Зафиксировать цену второго этапа до 25.12.2026.",
                       "Рост цены на 6% снизит прибыль на 85 млн ₽.",
                       "Предлагаем фиксированную цену с оплатой по этапам."]),
    ]
    cw = (W - 2 * M - 96) / 2
    y = 330
    for i, (head, items) in enumerate(cols):
        x = M + i * (cw + 96)
        hline(s, x, x + cw, y, 2, INK)
        tb, tf = textbox(s, x, y + 20, cw, 520)
        add_runs(para(tf, first=True), [(head, F_TEXT_SB, 18, INK)])
        for it in items:
            p = para(tf, before=14, line_pt=28)
            bullet(p)
            add_runs(p, [(it, F_TEXT, 20, INK)])
    return s


def slide_contacts(prs, L):
    s = prs.slides.add_slide(L["Пустой"])
    picture(s, LOGO_H, M, 300, w=960)
    tb, tf = textbox(s, M, 520, 1200, 300)
    add_runs(para(tf, first=True), [("Имя Фамилия, должность", F_TEXT_SB, 20, INK)])
    add_runs(para(tf, before=10), [("Почта · Телефон · Сайт — добавим позже", F_TEXT, 20, GRAPHITE)])
    add_runs(para(tf, before=28), [("NerdMark — финансовый консалтинг для девелопмента и строительства",
                                    F_TEXT, 20, GRAPHITE)])
    return s


def build():
    prs = Presentation()
    prs.slide_width = px(W)    # 13,333 дюйма
    prs.slide_height = px(H)   # 7,5 дюйма
    setup_theme(prs)
    setup_master(prs)
    L = setup_layouts(prs)

    for fn in (slide_title, slide_section, slide_chart, slide_figures, slide_table,
               slide_two_cols, slide_contacts):
        sl = fn(prs, L)
        remove_empty_placeholders(sl)

    cp = prs.core_properties
    cp.title = DECK_NAME
    cp.author = "NerdMark"
    cp.last_modified_by = "NerdMark"
    cp.language = "ru-RU"
    cp.subject = "Шаблон презентации NerdMark"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print("Готово:", OUT)


if __name__ == "__main__":
    build()
