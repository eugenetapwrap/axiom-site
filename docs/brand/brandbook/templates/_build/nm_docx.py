"""Общие функции для шаблонов Word NerdMark.

Цвета, шрифты, размеры — по docs/brand/brandbook/README.md, разделы 3–8.
Используется скриптами build_word_otchet.py и build_word_blank.py.
"""
import os
import re
import tempfile

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Emu, Mm, Pt
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.dirname(HERE)
BRANDBOOK = os.path.dirname(TEMPLATES)
LOGO = os.path.join(BRANDBOOK, "logo")

LOGO_H = os.path.join(LOGO, "nerdmark-h.png")            # 2400×296
LOGO_H_LIGHT = os.path.join(LOGO, "nerdmark-h-light.png")
LOGO_WORD = os.path.join(LOGO, "nerdmark-word.png")      # 1600×266

# Цвета — раздел 3
INK = "15191E"
PAPER = "F7F5EF"
WHITE = "FFFFFF"
ORANGE = "E8501C"        # только точка, полосы, маркеры
ORANGE_TEXT = "B33A0E"   # оранжевый для текста, статус «Черновик»
TONE = "FCEAE4"          # заливка блока «Вывод»
GRAPHITE = "434B54"
GRAY = "5C636B"
SUBSTRATE = "EEEBE3"
LINE = "DDD8CC"
LINE_DENSE = "C6C0B2"

# Шрифты — раздел 4. Literata 500 = «Literata Medium», Golos 600 = «Golos Text SemiBold»
F_HEAD = "Literata Medium"
F_SERIF = "Literata"
F_TEXT = "Golos Text"
F_TEXT_SB = "Golos Text SemiBold"

TW_PER_MM = 1440 / 25.4


def tw(mm):
    """Миллиметры в twips (1/20 pt)."""
    return int(round(mm * TW_PER_MM))


def img_size(path):
    with Image.open(path) as im:
        return im.size


def height_for_width(path, width_mm):
    w, h = img_size(path)
    return width_mm * h / w


def width_for_height(path, height_mm):
    w, h = img_size(path)
    return height_mm * w / h


# ---------------------------------------------------------------- XML-кирпичики

def rfonts(name):
    return (f'<w:rFonts w:ascii="{name}" w:hAnsi="{name}" w:cs="{name}" '
            f'w:eastAsia="{name}"/>')


def rpr(font=None, size=None, color=None, italic=False, caps=False,
        spacing=None, position=None, kern=None, extra=""):
    """Свойства текста в правильном порядке схемы."""
    out = []
    if font:
        out.append(rfonts(font))
    if italic:
        out.append("<w:i/><w:iCs/>")
    if caps:
        out.append("<w:caps/>")
    if color:
        out.append(f'<w:color w:val="{color}"/>')
    if spacing is not None:
        out.append(f'<w:spacing w:val="{spacing}"/>')
    if kern is not None:
        out.append(f'<w:kern w:val="{kern}"/>')
    if position is not None:
        out.append(f'<w:position w:val="{position}"/>')
    if size:
        hp = int(round(size * 2))
        out.append(f'<w:sz w:val="{hp}"/><w:szCs w:val="{hp}"/>')
    out.append(extra)
    return "<w:rPr>" + "".join(out) + "</w:rPr>"


def spacing_xml(before=None, after=None, line=None, rule="auto"):
    a = []
    if before is not None:
        a.append(f'w:before="{int(before * 20)}"')
    if after is not None:
        a.append(f'w:after="{int(after * 20)}"')
    if line is not None:
        if rule == "auto":
            a.append(f'w:line="{int(round(line * 240))}" w:lineRule="auto"')
        else:  # exact / atLeast, line в pt
            a.append(f'w:line="{int(round(line * 20))}" w:lineRule="{rule}"')
    return "<w:spacing " + " ".join(a) + "/>"


def golos_line(mult_em):
    """Golos Text: естественная высота строки 1,2 em. Возвращает множитель Word."""
    return mult_em / 1.2


def literata_line(mult_em):
    """Literata: естественная высота строки 1,485 em."""
    return mult_em / 1.485


# ---------------------------------------------------------------- стили

TABULAR = '<w14:numSpacing w14:val="tabular"/>'


def _style(kind, sid, name, ppr="", rpr_="", based="Normal", next_=None,
           custom=True, ui=None, qformat=True, extra_head="", tail=""):
    head = [f'<w:name w:val="{name}"/>']
    if based:
        head.append(f'<w:basedOn w:val="{based}"/>')
    if next_:
        head.append(f'<w:next w:val="{next_}"/>')
    head.append(extra_head)
    if ui is not None:
        head.append(f'<w:uiPriority w:val="{ui}"/>')
    if qformat:
        head.append("<w:qFormat/>")
    body = ""
    if ppr:
        body += "<w:pPr>" + ppr + "</w:pPr>"
    if rpr_:
        body += rpr_
    c = ' w:customStyle="1"' if custom else ""
    return (f'<w:style {nsdecls("w", "w14")} w:type="{kind}"{c} w:styleId="{sid}">'
            + "".join(head) + body + tail + "</w:style>")


def style_definitions():
    """Все стили шаблонов. Возвращает список (styleId, xml)."""
    S = []
    ink = INK

    # Обычный текст: шрифт и интерлиньяж заданы в docDefaults,
    # чтобы стиль таблицы мог переопределять их внутри ячеек.
    S.append(("Normal", _style("paragraph", "Normal", "Normal", based=None,
                                custom=False, ui=0)))

    S.append(("Title", _style(
        "paragraph", "Title", "Title", custom=False, ui=10, next_="Subtitle",
        ppr=spacing_xml(0, 12, 34 * 1.1, "exact") + '<w:ind w:right="0"/>',
        rpr_=rpr(F_HEAD, 34, ink, kern=28))))

    S.append(("Subtitle", _style(
        "paragraph", "Subtitle", "Subtitle", custom=False, ui=11, next_="Normal",
        ppr=spacing_xml(0, 0, golos_line(1.35)),
        rpr_=rpr(F_TEXT, 12, GRAPHITE))))

    S.append(("Heading1", _style(
        "paragraph", "Heading1", "heading 1", custom=False, ui=9, next_="Normal",
        ppr="<w:keepNext/><w:keepLines/>" + spacing_xml(6, 14, 26, "exact")
            + '<w:outlineLvl w:val="0"/>',
        rpr_=rpr(F_HEAD, 22, ink, kern=24))))

    S.append(("Heading2", _style(
        "paragraph", "Heading2", "heading 2", custom=False, ui=9, next_="Normal",
        ppr="<w:keepNext/><w:keepLines/>" + spacing_xml(16, 6, 19, "exact")
            + '<w:outlineLvl w:val="1"/>',
        rpr_=rpr(F_HEAD, 15, ink))))

    S.append(("Heading3", _style(
        "paragraph", "Heading3", "heading 3", custom=False, ui=9, next_="Normal",
        ppr="<w:keepNext/><w:keepLines/>" + spacing_xml(10, 3, golos_line(1.3))
            + '<w:outlineLvl w:val="2"/>',
        rpr_=rpr(F_TEXT_SB, 11, ink))))

    # Подпись раздела: курсив Literata 11 pt, графит, перед ней оранжевая точка —
    # точка ставится автоматически через нумерацию (numId 91).
    S.append(("NMSectionCaption", _style(
        "paragraph", "NMSectionCaption", "Подпись раздела", ui=12, next_="Heading1",
        ppr='<w:keepNext/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="91"/></w:numPr>'
            + spacing_xml(0, 4, literata_line(1.4)) + '<w:ind w:left="0" w:hanging="0"/>',
        rpr_=rpr(F_SERIF, 11, GRAPHITE, italic=True))))

    # Маркированный список: оранжевая точка «•» через нумерацию (numId 90).
    S.append(("ListBullet", _style(
        "paragraph", "ListBullet", "List Bullet", custom=False, ui=13,
        ppr='<w:numPr><w:ilvl w:val="0"/><w:numId w:val="90"/></w:numPr>'
            + spacing_xml(0, 3) + '<w:ind w:left="284" w:hanging="284"/>')))

    S.append(("NMConclusion", _style(
        "paragraph", "NMConclusion", "Вывод", ui=14,
        ppr=("<w:pBdr>"
             f'<w:top w:val="single" w:sz="4" w:space="7" w:color="{TONE}"/>'
             f'<w:left w:val="single" w:sz="24" w:space="10" w:color="{ORANGE}"/>'
             f'<w:bottom w:val="single" w:sz="4" w:space="7" w:color="{TONE}"/>'
             f'<w:right w:val="single" w:sz="4" w:space="10" w:color="{TONE}"/>'
             "</w:pBdr>"
             f'<w:shd w:val="clear" w:color="auto" w:fill="{TONE}"/>'
             + spacing_xml(12, 12) + '<w:ind w:left="284" w:right="227"/>'),
        rpr_=rpr(F_TEXT, None, ink))))

    S.append(("NMSource", _style(
        "paragraph", "NMSource", "Подпись и источник", ui=15,
        ppr=spacing_xml(4, 10, golos_line(1.35)),
        rpr_=rpr(F_TEXT, 8, GRAY))))

    S.append(("NMKeyFigure", _style(
        "paragraph", "NMKeyFigure", "Ключевая цифра", ui=16,
        ppr=spacing_xml(6, 2, 32, "exact"),
        rpr_=rpr(F_HEAD, 28, ink, extra=TABULAR))))

    S.append(("NMTag", _style(
        "paragraph", "NMTag", "Служебная пометка", ui=17,
        ppr=spacing_xml(0, 2, golos_line(1.3)),
        rpr_=rpr(F_TEXT_SB, 7.5, GRAY, caps=True, spacing=10))))

    S.append(("NMChartSubtitle", _style(
        "paragraph", "NMChartSubtitle", "Подзаголовок графика", ui=18,
        next_="Normal", ppr="<w:keepNext/>" + spacing_xml(0, 6, golos_line(1.35)),
        rpr_=rpr(F_TEXT, 9, GRAPHITE))))

    S.append(("NMDocTitle", _style(
        "paragraph", "NMDocTitle", "Заголовок письма", ui=19, next_="Normal",
        ppr="<w:keepNext/><w:keepLines/>" + spacing_xml(2, 14, 28, "exact"),
        rpr_=rpr(F_HEAD, 24, ink))))

    # Таблицы: шрифт и размер приходят из стиля таблицы, здесь только выравнивание.
    S.append(("NMTableText", _style(
        "paragraph", "NMTableText", "Таблица: текст", ui=30, qformat=False,
        ppr=spacing_xml(0, 0, golos_line(1.3)) + '<w:jc w:val="left"/>')))
    S.append(("NMTableNum", _style(
        "paragraph", "NMTableNum", "Таблица: число", ui=31, qformat=False,
        ppr=spacing_xml(0, 0, golos_line(1.3)) + '<w:jc w:val="right"/>',
        rpr_="<w:rPr>" + TABULAR + "</w:rPr>")))

    # Титул
    S.append(("NMTitleStatus", _style(
        "paragraph", "NMTitleStatus", "Титул: статус", ui=40, qformat=False,
        ppr=spacing_xml(0, 0, golos_line(1.2)) + '<w:jc w:val="right"/>',
        rpr_=rpr(F_TEXT_SB, 8, ORANGE_TEXT, caps=True, spacing=11))))
    S.append(("NMTitleLabel", _style(
        "paragraph", "NMTitleLabel", "Титул: метка", ui=41, qformat=False,
        ppr=spacing_xml(0, 0, golos_line(1.25)),
        rpr_=rpr(F_TEXT, 7.5, GRAY))))
    S.append(("NMTitleValue", _style(
        "paragraph", "NMTitleValue", "Титул: значение", ui=42, qformat=False,
        ppr=spacing_xml(0, 0, golos_line(1.25)),
        rpr_=rpr(F_TEXT, 10, ink))))

    # Колонтитулы — Golos 7,5 pt, серый
    S.append(("Header", _style(
        "paragraph", "Header", "header", custom=False, ui=99, qformat=False,
        ppr=spacing_xml(0, 0, 1.0), rpr_=rpr(F_TEXT, 7.5, GRAY))))
    S.append(("Footer", _style(
        "paragraph", "Footer", "footer", custom=False, ui=99, qformat=False,
        ppr=spacing_xml(0, 0, 1.0), rpr_=rpr(F_TEXT, 7.5, GRAY))))

    # Знаковые стили: выделите символ и примените
    S.append(("NMDot", _style("character", "NMDot", "Оранжевая точка",
                              based="DefaultParagraphFont", ui=20,
                              rpr_=rpr(color=ORANGE))))
    S.append(("NMSectionNum", _style("character", "NMSectionNum", "Номер раздела",
                                     based="DefaultParagraphFont", ui=21,
                                     rpr_=rpr(color=GRAY))))
    S.append(("NMOrangeText", _style("character", "NMOrangeText", "Оранжевый текст",
                                     based="DefaultParagraphFont", ui=22,
                                     rpr_=rpr(color=ORANGE_TEXT))))

    # Стиль таблицы — раздел 6
    tbl = (
        f'<w:style {nsdecls("w")} w:type="table" w:customStyle="1" w:styleId="NMTable">'
        '<w:name w:val="Таблица NerdMark"/><w:basedOn w:val="TableNormal"/>'
        '<w:uiPriority w:val="5"/><w:qFormat/>'
        '<w:pPr>' + spacing_xml(0, 0, golos_line(1.3)) + '</w:pPr>'
        + rpr(F_TEXT, 9, ink) +
        '<w:tblPr><w:tblBorders>'
        # линия над шапкой — она же верх таблицы: 1,5 pt чернилами
        f'<w:top w:val="single" w:sz="12" w:space="0" w:color="{INK}"/><w:left w:val="nil"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{LINE}"/>'
        '<w:right w:val="nil"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{LINE}"/>'
        '<w:insideV w:val="nil"/></w:tblBorders>'
        '<w:tblCellMar><w:top w:w="57" w:type="dxa"/><w:left w:w="57" w:type="dxa"/>'
        '<w:bottom w:w="57" w:type="dxa"/><w:right w:w="57" w:type="dxa"/></w:tblCellMar>'
        '</w:tblPr>'
        '<w:tblStylePr w:type="firstRow">'
        + rpr(F_TEXT_SB, 8, GRAY) +
        '<w:tblPr/><w:trPr><w:tblHeader/></w:trPr>'
        '<w:tcPr><w:tcBorders>'
        f'<w:top w:val="single" w:sz="12" w:space="0" w:color="{INK}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{INK}"/>'
        '</w:tcBorders><w:vAlign w:val="bottom"/></w:tcPr></w:tblStylePr>'
        '<w:tblStylePr w:type="lastRow">'
        + rpr(F_TEXT_SB) +
        '<w:tblPr/><w:tcPr><w:tcBorders>'
        f'<w:top w:val="single" w:sz="8" w:space="0" w:color="{INK}"/>'
        '<w:bottom w:val="nil"/>'
        '</w:tcBorders></w:tcPr></w:tblStylePr>'
        '</w:style>')
    S.append(("NMTable", tbl))
    return S


GALLERY = {"Normal", "Title", "Subtitle", "Heading1", "Heading2", "Heading3",
           "NMSectionCaption", "ListBullet", "NMConclusion", "NMSource",
           "NMKeyFigure", "NMTag", "NMChartSubtitle", "NMDocTitle", "NMDot",
           "NMSectionNum", "NMOrangeText", "NMTable"}


def numbering_xml():
    """Два определения: 90 — маркер «•» для списков, 91 — точка «●» для подписи раздела."""
    bullet = (
        f'<w:abstractNum {nsdecls("w")} w:abstractNumId="90">'
        '<w:multiLevelType w:val="hybridMultilevel"/>'
        '<w:name w:val="NerdMark: список с оранжевой точкой"/>'
    )
    lvls = []
    for i in range(3):
        left = 284 * (i + 1)
        lvls.append(
            f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
            '<w:lvlText w:val="•"/><w:lvlJc w:val="left"/>'
            f'<w:pPr><w:tabs><w:tab w:val="num" w:pos="{left}"/></w:tabs>'
            f'<w:ind w:left="{left}" w:hanging="284"/></w:pPr>'
            + rpr(F_TEXT, None, ORANGE) + '</w:lvl>')
    bullet += "".join(lvls) + "</w:abstractNum>"

    dot = (
        f'<w:abstractNum {nsdecls("w")} w:abstractNumId="91">'
        '<w:multiLevelType w:val="singleLevel"/>'
        '<w:name w:val="NerdMark: точка перед подписью раздела"/>'
        '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/>'
        '<w:suff w:val="space"/><w:lvlText w:val="●"/><w:lvlJc w:val="left"/>'
        '<w:pPr><w:ind w:left="0" w:hanging="0"/></w:pPr>'
        + rpr("Arial", 7.5, ORANGE, position=0) + '</w:lvl></w:abstractNum>')
    nums = [f'<w:num {nsdecls("w")} w:numId="90"><w:abstractNumId w:val="90"/></w:num>',
            f'<w:num {nsdecls("w")} w:numId="91"><w:abstractNumId w:val="91"/></w:num>']
    return [bullet, dot], nums


def _replace_theme(doc):
    for part in doc.part.package.iter_parts():
        if part.partname.endswith("theme1.xml"):
            xml = part.blob.decode("utf-8")
            xml = re.sub(r'(<a:majorFont>\s*<a:latin typeface=")[^"]*(")',
                         r"\g<1>" + F_HEAD + r"\g<2>", xml)
            xml = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*(")',
                         r"\g<1>" + F_TEXT + r"\g<2>", xml)
            colors = {"dk1": INK, "lt1": WHITE, "dk2": GRAPHITE, "lt2": PAPER,
                      "accent1": "15191E", "accent2": "52647F", "accent3": "536A5B",
                      "accent4": "835553", "accent5": "685D7D", "accent6": "4B696F",
                      "hlink": ORANGE_TEXT, "folHlink": GRAPHITE}
            for k, v in colors.items():
                xml = re.sub(rf"(<a:{k}>\s*)<a:(sysClr|srgbClr)[^>]*/>",
                             rf'\g<1><a:srgbClr val="{v}"/>', xml)
            part._blob = xml.encode("utf-8")


def _font_table(doc):
    """Описания шрифтов с семейством и panose — Word подберёт похожую замену, если шрифта нет."""
    for part in doc.part.package.iter_parts():
        if part.partname.endswith("fontTable.xml"):
            xml = part.blob.decode("utf-8")
            entries = ""
            for name, fam, panose, alt in [
                (F_HEAD, "roman", "02040502050405020303", "Georgia"),
                (F_SERIF, "roman", "02040502050405020303", "Georgia"),
                (F_TEXT, "swiss", "020B0503020202020204", "Arial"),
                (F_TEXT_SB, "swiss", "020B0503020202020204", "Arial"),
            ]:
                entries += (f'<w:font w:name="{name}"><w:altName w:val="{alt}"/>'
                            f'<w:panose1 w:val="{panose}"/><w:charset w:val="CC"/>'
                            f'<w:family w:val="{fam}"/><w:pitch w:val="variable"/></w:font>')
            xml = xml.replace("</w:fonts>", entries + "</w:fonts>")
            part._blob = xml.encode("utf-8")


def new_document(title, subject=""):
    """Пустой документ со стилями, нумерацией, темой NerdMark."""
    doc = Document()
    styles = doc.styles.element

    # docDefaults: Golos Text 10,5 pt, чернила, русский язык, интерлиньяж 1,4
    dd = styles.find(qn("w:docDefaults"))
    styles.remove(dd)
    dd = parse_xml(
        f'<w:docDefaults {nsdecls("w")}><w:rPrDefault>'
        + rpr(F_TEXT, 10.5, INK,
              extra='<w:lang w:val="ru-RU" w:eastAsia="en-US" w:bidi="ar-SA"/>')
        + '</w:rPrDefault><w:pPrDefault><w:pPr>'
        + spacing_xml(0, 6, golos_line(1.4))
        + '</w:pPr></w:pPrDefault></w:docDefaults>')
    styles.insert(0, dd)

    # Убираем стандартные табличные стили-образцы и связанные «Char»-стили
    for st in list(styles.findall(qn("w:style"))):
        sid = st.get(qn("w:styleId"))
        typ = st.get(qn("w:type"))
        if typ == "table" and sid not in ("TableNormal", "TableGrid"):
            styles.remove(st)
        elif sid in ("TitleChar", "SubtitleChar", "Heading1Char", "Heading2Char",
                     "Heading3Char", "HeaderChar", "FooterChar"):
            styles.remove(st)

    # Свои стили вместо встроенных
    existing = {st.get(qn("w:styleId")): st for st in styles.findall(qn("w:style"))}
    for sid, xml in style_definitions():
        el = parse_xml(xml)
        if sid in existing:
            existing[sid].addprevious(el)
            styles.remove(existing[sid])
        else:
            styles.append(el)

    # В галерее стилей оставляем только фирменные
    for st in styles.findall(qn("w:style")):
        sid = st.get(qn("w:styleId"))
        q = st.find(qn("w:qFormat"))
        if q is not None and sid not in GALLERY:
            st.remove(q)
    # Латентные: встроенные заголовки 4–9, цитаты и т. п. не показываем в галерее
    ls = styles.find(qn("w:latentStyles"))
    if ls is not None:
        keep = {"Normal", "heading 1", "heading 2", "heading 3", "Title", "Subtitle",
                "List Bullet"}
        for ex in ls.findall(qn("w:lsdException")):
            if ex.get(qn("w:qFormat")) == "1" and ex.get(qn("w:name")) not in keep:
                ex.set(qn("w:qFormat"), "0")

    # Нумерация
    numbering = doc.part.numbering_part.element
    abstracts, nums = numbering_xml()
    first_num = numbering.find(qn("w:num"))
    for a in abstracts:
        first_num.addprevious(parse_xml(a))
    for n in nums:
        numbering.append(parse_xml(n))

    # Настройки: режим совместимости Word 2013+, язык темы
    settings = doc.settings.element
    for cs in settings.iter(qn("w:compatSetting")):
        if cs.get(qn("w:name")) == "compatibilityMode":
            cs.set(qn("w:val"), "15")
    tfl = parse_xml(f'<w:themeFontLang {nsdecls("w")} w:val="ru-RU"/>')
    clr = settings.find(qn("w:clrSchemeMapping"))
    if clr is not None:
        clr.addprevious(tfl)
    dts = settings.find(qn("w:defaultTabStop"))
    if dts is not None:
        dts.set(qn("w:val"), str(tw(12.5)))

    _replace_theme(doc)
    _font_table(doc)

    cp = doc.core_properties
    cp.title = title
    cp.subject = subject
    cp.author = "NerdMark"
    cp.last_modified_by = "NerdMark"
    cp.language = "ru-RU"
    cp.keywords = "NerdMark, шаблон"
    cp.comments = "Шаблон NerdMark. Стили — в панели стилей. Правила — брендбук, README.md."
    return doc


# ---------------------------------------------------------------- абзацы и текст

def para(container, text="", style=None, align=None):
    p = container.add_paragraph(style=style)
    if text:
        p.add_run(text)
    if align:
        p.alignment = align
    return p


def run(p, text, font=None, size=None, color=None, italic=None, style=None,
        caps=None, position=None, spacing=None):
    r = p.add_run(text, style=style)
    if font or size or color or italic is not None or caps or position is not None \
            or spacing is not None:
        rp = r._r.get_or_add_rPr()
        if font:
            rp.append(parse_xml(f'<w:rFonts {nsdecls("w")} w:ascii="{font}" w:hAnsi="{font}" '
                                f'w:cs="{font}" w:eastAsia="{font}"/>'))
        if italic is not None:
            r.italic = italic
        if caps:
            r.font.all_caps = True
        if color:
            rp.append(parse_xml(f'<w:color {nsdecls("w")} w:val="{color}"/>'))
        if spacing is not None:
            rp.append(parse_xml(f'<w:spacing {nsdecls("w")} w:val="{spacing}"/>'))
        if position is not None:
            rp.append(parse_xml(f'<w:position {nsdecls("w")} w:val="{position}"/>'))
        if size:
            r.font.size = Pt(size)
        _sort_rpr(rp)
    return r


_RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps",
              "strike", "dstrike", "outline", "shadow", "emboss", "imprint", "noProof",
              "snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern",
              "position", "sz", "szCs", "highlight", "u", "effect", "bdr", "shd",
              "fitText", "vertAlign", "rtl", "cs", "em", "lang", "eastAsianLayout",
              "specVanish", "oMath"]


def _sort_rpr(rp):
    def key(el):
        local = el.tag.split("}")[1]
        try:
            return _RPR_ORDER.index(local)
        except ValueError:
            return 100
    kids = sorted(list(rp), key=key)
    for k in kids:
        rp.remove(k)
    for k in kids:
        rp.append(k)


def heading_with_number(doc, number, text, level=1):
    """H1 вида «1· Исходные данные»: номер серым, точка оранжевая."""
    p = doc.add_paragraph(style=f"Heading {level}")
    p.add_run(str(number), style="Номер раздела")
    p.add_run("·", style="Оранжевая точка")
    p.add_run(" " + text)
    return p


def title_with_dot(p, text):
    p.add_run(text)
    p.add_run(".", style="Оранжевая точка")
    return p


def add_tabs(p, stops):
    """stops: [(mm, 'right'|'left'|'center')]"""
    ppr = p._p.get_or_add_pPr()
    tabs = parse_xml(f'<w:tabs {nsdecls("w")}>' + "".join(
        f'<w:tab w:val="{a}" w:pos="{tw(mm)}"/>' for mm, a in stops) + "</w:tabs>")
    # tabs идут после pStyle/keepNext/…/pBdr/shd, перед spacing
    anchor = None
    for tag in ("w:spacing", "w:ind", "w:jc", "w:rPr", "w:sectPr"):
        anchor = ppr.find(qn(tag))
        if anchor is not None:
            break
    if anchor is not None:
        anchor.addprevious(tabs)
    else:
        ppr.append(tabs)


def bottom_border(p, sz=4, color=LINE, space=4):
    ppr = p._p.get_or_add_pPr()
    bdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" '
                    f'w:space="{space}" w:color="{color}"/></w:pBdr>')
    anchor = None
    for tag in ("w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr"):
        anchor = ppr.find(qn(tag))
        if anchor is not None:
            break
    if anchor is not None:
        anchor.addprevious(bdr)
    else:
        ppr.append(bdr)


def top_border(p, sz=12, color=INK, space=6):
    ppr = p._p.get_or_add_pPr()
    bdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:top w:val="single" w:sz="{sz}" '
                    f'w:space="{space}" w:color="{color}"/></w:pBdr>')
    anchor = None
    for tag in ("w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr"):
        anchor = ppr.find(qn(tag))
        if anchor is not None:
            break
    if anchor is not None:
        anchor.addprevious(bdr)
    else:
        ppr.append(bdr)


def add_field(p, instr, placeholder="1"):
    def fc(kind):
        r = p.add_run()
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), kind)
        r._r.append(el)
    fc("begin")
    r = p.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r._r.append(it)
    fc("separate")
    p.add_run(placeholder)
    fc("end")


def page_break_before(p):
    p.paragraph_format.page_break_before = True


# ---------------------------------------------------------------- картинки

def anchor_picture(run_, path, width_mm, height_mm, x_mm, y_mm, behind=False,
                   rel_h="page", rel_v="page", z=10, name="Рисунок"):
    """Вставить картинку и сделать её плавающей: позиция от края листа, без обтекания."""
    shape = run_.add_picture(path, width=Mm(width_mm), height=Mm(height_mm))
    inline = shape._inline
    graphic = inline.find(qn("a:graphic"))
    doc_pr = inline.find(qn("wp:docPr"))
    pid = doc_pr.get("id")
    anchor = parse_xml(
        f'<wp:anchor {nsdecls("wp", "a", "r")} distT="0" distB="0" distL="0" distR="0" '
        f'simplePos="0" relativeHeight="{z}" behindDoc="{1 if behind else 0}" '
        f'locked="{1 if behind else 0}" layoutInCell="1" allowOverlap="1">'
        '<wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="{rel_h}"><wp:posOffset>{int(Mm(x_mm))}</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="{rel_v}"><wp:posOffset>{int(Mm(y_mm))}</wp:posOffset></wp:positionV>'
        f'<wp:extent cx="{int(Mm(width_mm))}" cy="{int(Mm(height_mm))}"/>'
        '<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/>'
        f'<wp:docPr id="{pid}" name="{name}"/>'
        '<wp:cNvGraphicFramePr/></wp:anchor>')
    anchor.append(graphic)
    inline.getparent().replace(inline, anchor)
    return anchor


def solid_png(color_hex, path, size=(21, 30)):
    Image.new("RGB", size, "#" + color_hex).save(path)
    return path


def tmpdir():
    return tempfile.mkdtemp(prefix="nerdmark_")


# ---------------------------------------------------------------- таблицы

def _tcpr(cell):
    return cell._tc.get_or_add_tcPr()


def cell_borders(cell, **sides):
    """sides: top=(sz, color) | None(=nil); bottom=…; left; right."""
    tcpr = _tcpr(cell)
    old = tcpr.find(qn("w:tcBorders"))
    if old is not None:
        tcpr.remove(old)
    parts = []
    for side in ("top", "left", "bottom", "right"):
        if side not in sides:
            continue
        v = sides[side]
        if v is None:
            parts.append(f'<w:{side} w:val="nil"/>')
        else:
            sz, color = v
            parts.append(f'<w:{side} w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>')
    el = parse_xml(f'<w:tcBorders {nsdecls("w")}>' + "".join(parts) + "</w:tcBorders>")
    # порядок: tcW, gridSpan, vMerge, tcBorders, shd, noWrap, tcMar, …, vAlign
    anchor = None
    for tag in ("w:shd", "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText",
                "w:vAlign", "w:hideMark"):
        anchor = tcpr.find(qn(tag))
        if anchor is not None:
            break
    if anchor is not None:
        anchor.addprevious(el)
    else:
        tcpr.append(el)


def cell_margins(cell, top=None, bottom=None, left=None, right=None):
    tcpr = _tcpr(cell)
    parts = []
    for side, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        if v is not None:
            parts.append(f'<w:{side} w:w="{tw(v)}" w:type="dxa"/>')
    el = parse_xml(f'<w:tcMar {nsdecls("w")}>' + "".join(parts) + "</w:tcMar>")
    anchor = None
    for tag in ("w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark"):
        anchor = tcpr.find(qn(tag))
        if anchor is not None:
            break
    if anchor is not None:
        anchor.addprevious(el)
    else:
        tcpr.append(el)


def cell_valign(cell, v="top"):
    tcpr = _tcpr(cell)
    old = tcpr.find(qn("w:vAlign"))
    if old is not None:
        tcpr.remove(old)
    tcpr.append(parse_xml(f'<w:vAlign {nsdecls("w")} w:val="{v}"/>'))


def cell_fill(cell, color):
    tcpr = _tcpr(cell)
    el = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{color}"/>')
    anchor = None
    for tag in ("w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign"):
        anchor = tcpr.find(qn(tag))
        if anchor is not None:
            break
    if anchor is not None:
        anchor.addprevious(el)
    else:
        tcpr.append(el)


def setup_table(table, widths_mm, style=None, indent_mm=0, look=None,
                cell_mar=(1.0, 1.0, 1.0, 1.0), borders_nil=False):
    """Фиксированная ширина колонок, отступ, стиль, поля ячеек (мм: верх, лево, низ, право)."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    if style:
        table.style = style
    for tag in ("w:tblW", "w:tblInd", "w:tblLayout", "w:tblCellMar", "w:tblLook",
                "w:tblBorders", "w:jc"):
        el = tblPr.find(qn(tag))
        if el is not None:
            tblPr.remove(el)
    total = sum(widths_mm)
    xml = [f'<w:tblW {nsdecls("w")} w:w="{tw(total)}" w:type="dxa"/>']
    xml.append(f'<w:jc {nsdecls("w")} w:val="left"/>')
    xml.append(f'<w:tblInd {nsdecls("w")} w:w="{tw(indent_mm)}" w:type="dxa"/>')
    if borders_nil:
        xml.append(f'<w:tblBorders {nsdecls("w")}><w:top w:val="nil"/><w:left w:val="nil"/>'
                   '<w:bottom w:val="nil"/><w:right w:val="nil"/><w:insideH w:val="nil"/>'
                   '<w:insideV w:val="nil"/></w:tblBorders>')
    xml.append(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>')
    t, l, b, r = cell_mar
    xml.append(f'<w:tblCellMar {nsdecls("w")}><w:top w:w="{tw(t)}" w:type="dxa"/>'
               f'<w:left w:w="{tw(l)}" w:type="dxa"/><w:bottom w:w="{tw(b)}" w:type="dxa"/>'
               f'<w:right w:w="{tw(r)}" w:type="dxa"/></w:tblCellMar>')
    lk = look or {}
    first_row = lk.get("firstRow", 0)
    last_row = lk.get("lastRow", 0)
    xml.append(f'<w:tblLook {nsdecls("w")} w:val="0000" w:firstRow="{first_row}" '
               f'w:lastRow="{last_row}" w:firstColumn="0" w:lastColumn="0" '
               'w:noHBand="1" w:noVBand="1"/>')
    for x in xml:
        tblPr.append(parse_xml(x))
    # порядок элементов tblPr: tblStyle, tblpPr, tblOverlap, bidiVisual, tblStyleRowBandSize,
    # tblStyleColBandSize, tblW, jc, tblCellSpacing, tblInd, tblBorders, shd, tblLayout,
    # tblCellMar, tblLook
    order = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
             "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders",
             "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription"]
    kids = sorted(list(tblPr), key=lambda e: order.index(e.tag.split("}")[1])
                  if e.tag.split("}")[1] in order else 99)
    for k in kids:
        tblPr.remove(k)
    for k in kids:
        tblPr.append(k)
    # сетка
    grid = tbl.tblGrid
    for gc in list(grid):
        grid.remove(gc)
    for w in widths_mm:
        grid.append(parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{tw(w)}"/>'))
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            if i < len(widths_mm):
                cell.width = Mm(widths_mm[i])
    return table


def row_height(row, mm, rule="exact"):
    row.height = Mm(mm)
    row.height_rule = {"exact": WD_ROW_HEIGHT_RULE.EXACTLY,
                       "atLeast": WD_ROW_HEIGHT_RULE.AT_LEAST}[rule]


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))


def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.insert(0, parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))


def cell_text(cell, text, style, font=None, size=None, color=None):
    p = cell.paragraphs[0]
    p.style = style
    if text:
        run(p, text, font=font, size=size, color=color)
    return p


def fmt_num(v, decimals=0):
    """12450.5 → «12 450,5»; отрицательные с «−»; ноль — «–». Разряды — неразрывный пробел."""
    if v is None:
        return ""
    if abs(v) < 0.5 * 10 ** (-decimals):
        return "–"
    s = f"{abs(v):,.{decimals}f}".replace(",", " ").replace(".", ",")
    return ("−" if v < 0 else "") + s


def fin_table(doc, header, rows, total=None, widths_mm=None, extra_rows=None,
              header_lines=None):
    """Финансовая таблица по разделу 6 README.

    header: список заголовков (первый — текстовая колонка);
    rows: [(название, [числа…])]; total: (название, [числа…]) — итог жирный, линия 1 pt.
    Стиль «Таблица NerdMark» назначен, а линии и шрифты продублированы прямым форматированием,
    чтобы таблица выглядела одинаково в Word, LibreOffice и Google Документах.
    """
    extra_rows = extra_rows or []
    n_rows = 1 + len(rows) + (1 if total else 0) + len(extra_rows)
    ncol = len(header)
    t = doc.add_table(rows=n_rows, cols=ncol)
    setup_table(t, widths_mm, style="Таблица NerdMark",
                look={"firstRow": 1, "lastRow": 1 if total else 0},
                cell_mar=(1.0, 1.0, 1.0, 1.0))
    t.alignment = WD_TABLE_ALIGNMENT.LEFT

    ink_thick = (12, INK)    # 1,5 pt
    ink_thin = (4, INK)      # 0,5 pt
    ink_total = (8, INK)     # 1 pt
    line = (4, LINE)         # 0,5 pt #ddd8cc

    # шапка
    hr = t.rows[0]
    repeat_header(hr)
    for i, h in enumerate(header):
        c = hr.cells[i]
        p = c.paragraphs[0]
        p.style = "Таблица: текст" if i == 0 else "Таблица: число"
        lines = h.split("\n")
        for j, ln in enumerate(lines):
            r = run(p, ln, font=F_TEXT_SB, size=8, color=GRAY)
            if j < len(lines) - 1:
                r.add_break()
        cell_borders(c, top=ink_thick, bottom=ink_thin, left=None, right=None)
        cell_valign(c, "bottom")
        cell_margins(c, top=1.4, bottom=1.4)

    body = list(rows)
    all_rows = [(r, "body") for r in body]
    if total:
        all_rows.append((total, "total"))
    all_rows += [(r, "extra") for r in extra_rows]

    for ri, ((name, vals), kind) in enumerate(all_rows, start=1):
        row = t.rows[ri]
        cant_split(row)
        is_last_body = (kind == "body" and ri == len(body) and total)
        for ci in range(ncol):
            c = row.cells[ci]
            if ci == 0:
                p = c.paragraphs[0]
                p.style = "Таблица: текст"
                run(p, name, font=F_TEXT_SB if kind == "total" else F_TEXT, size=9)
            else:
                v = vals[ci - 1]
                txt = v if isinstance(v, str) else fmt_num(v)
                p = c.paragraphs[0]
                p.style = "Таблица: число"
                run(p, txt, font=F_TEXT_SB if kind == "total" else F_TEXT, size=9)
            top = ink_thin if ri == 1 else (ink_total if kind == "total" else line)
            if kind == "extra" and all_rows[ri - 2][1] == "total":
                top = line
            bottom = ink_total if is_last_body else line
            if kind == "total":
                bottom = line if extra_rows else None
            if ri == len(all_rows) and kind != "total":
                bottom = line
            cell_borders(c, top=top, bottom=bottom, left=None, right=None)
            cell_valign(c, "top")
    return t


# ---------------------------------------------------------------- колонтитулы

def header_wordmark(section, title_text, text_width_mm):
    """Верхний колонтитул: словесный знак 3,5 мм слева, название справа, линия 0,5 pt."""
    hdr = section.header
    hdr.is_linked_to_previous = False
    p = hdr.paragraphs[0]
    p.style = "Header"
    h = 3.5
    w = width_for_height(LOGO_WORD, h)
    p.add_run().add_picture(LOGO_WORD, width=Mm(w), height=Mm(h))
    if title_text:
        p.add_run("\t" + title_text)
    add_tabs(p, [(text_width_mm, "right")])
    bottom_border(p, sz=4, color=LINE, space=5)
    return hdr


def footer_page(section, left_text, text_width_mm, total=True):
    """Нижний колонтитул: текст слева, «3 / 12» справа (поля PAGE и NUMPAGES)."""
    ftr = section.footer
    ftr.is_linked_to_previous = False
    p = ftr.paragraphs[0]
    p.style = "Footer"
    if left_text:
        p.add_run(left_text)
    p.add_run("\t")
    add_field(p, "PAGE", "2")
    if total:
        p.add_run(" / ")
        add_field(p, "NUMPAGES", "2")
    add_tabs(p, [(text_width_mm, "right")])
    return ftr


def empty_hf(hf):
    hf.is_linked_to_previous = False
    p = hf.paragraphs[0]
    p.style = "Header"
    # пустой абзац 1 pt, чтобы колонтитул не занимал места
    p.paragraph_format.line_spacing = Pt(1)
    p.paragraph_format.space_after = Pt(0)
    return hf


def set_page(section, orient="portrait", top=22, bottom=22, left=25, right=25,
             header=10, footer=10):
    from docx.enum.section import WD_ORIENT
    if orient == "portrait":
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width, section.page_height = Mm(210), Mm(297)
    else:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = Mm(297), Mm(210)
    section.top_margin = Mm(top)
    section.bottom_margin = Mm(bottom)
    section.left_margin = Mm(left)
    section.right_margin = Mm(right)
    section.header_distance = Mm(header)
    section.footer_distance = Mm(footer)
    section.gutter = Mm(0)
