"""Собирает templates/word/NerdMark-blank.docx — бланк письма и заключения.

Запуск: python3 build_word_blank.py
Первая страница: горизонтальный логотип 55 мм вверху, контакты и реквизиты внизу.
Следующие страницы: словесный знак в колонтитуле и номер страницы.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx.shared import Mm, Pt

from nm_docx import (F_TEXT_SB, GRAPHITE, GRAY, LINE, LOGO_H, LOGO_WORD, TEMPLATES,
                     add_field, add_tabs, height_for_width, new_document, para, run,
                     set_page, top_border, width_for_height)

OUT = os.path.join(TEMPLATES, "word", "NerdMark-blank.docx")


def letterhead(doc):
    s = doc.sections[0]
    set_page(s, "portrait", top=22, bottom=26, left=25, right=25, header=10, footer=10)
    s.different_first_page_header_footer = True

    # Первая страница: логотип 55 мм; отступ после него — охранное поле и воздух до текста
    h = s.first_page_header
    h.is_linked_to_previous = False
    p = h.paragraphs[0]
    p.style = "Header"
    lh = height_for_width(LOGO_H, 55)
    p.add_run().add_picture(LOGO_H, width=Mm(55), height=Mm(lh))
    p.paragraph_format.space_before = Mm(5)   # логотип в 15 мм от верхнего края
    p.paragraph_format.space_after = Mm(12)

    # Первая страница внизу: контакты и реквизиты, Golos 7,5 pt серым
    f = s.first_page_footer
    f.is_linked_to_previous = False
    p = f.paragraphs[0]
    p.style = "Footer"
    p.add_run("Почта · Телефон · Сайт — добавим позже")
    top_border(p, sz=4, color=LINE, space=6)
    p2 = f.add_paragraph(style="Footer")
    p2.add_run("Юридическое название и реквизиты — добавим позже")
    p2.paragraph_format.space_before = Pt(2)

    # Следующие страницы: только словесный знак и номер страницы
    h2 = s.header
    h2.is_linked_to_previous = False
    p = h2.paragraphs[0]
    p.style = "Header"
    wh = 3.5
    p.add_run().add_picture(LOGO_WORD, width=Mm(width_for_height(LOGO_WORD, wh)),
                            height=Mm(wh))
    f2 = s.footer
    f2.is_linked_to_previous = False
    p = f2.paragraphs[0]
    p.style = "Footer"
    p.add_run("\t")
    add_field(p, "PAGE", "2")
    p.add_run(" / ")
    add_field(p, "NUMPAGES", "2")
    add_tabs(p, [(160, "right")])


def meta_line(doc, label, value, after=2):
    p = para(doc)
    run(p, label, color=GRAY, size=9)
    p.add_run("\t")
    run(p, value, size=9.5)
    add_tabs(p, [(22, "left")])
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.left_indent = Mm(22)
    p.paragraph_format.first_line_indent = Mm(-22)
    return p


def content(doc):
    meta_line(doc, "№ и дата", "14/2026 от 05.12.2026")
    meta_line(doc, "Кому", "Генеральному директору ООО «Пример», Имя Фамилия", after=22)

    para(doc, "Заключение", "Подпись раздела")
    para(doc, "Заключение по аудиту финансовой модели", "Заголовок письма")

    p = para(doc, "", "Вывод")
    run(p, "Вывод. ", font=F_TEXT_SB)
    p.add_run("Модель ЖК «Пример» можно передавать в банк после трёх исправлений. "
              "Ошибки занижают пик потребности в деньгах на 85 млн ₽, но не меняют "
              "главного: проект прибыльный.")

    para(doc, "Мы проверили модель версии 3.2 от 28.11.2026 по заказу ООО «Пример». "
              "Ниже — что проверили, что нашли и чего не проверяли.")

    para(doc, "Что проверили", "Heading 3")
    for t in ["Формулы на всех листах: 1 240 уникальных формул.",
              "Связь вводных с расчётом и отчётами.",
              "Выручку от продажи квартир и график поступлений.",
              "Затраты на стройку и график платежей подрядчику.",
              "Кредит: лимит, выборку, проценты и погашение.",
              "Налоги: НДС и налог на прибыль."]:
        para(doc, t, "List Bullet")

    para(doc, "Что нашли", "Heading 3")
    for t in ["НДС с денег покупателей не попадает в движение денег. Из-за этого "
              "потребность в деньгах занижена на 60 млн ₽.",
              "Проценты по кредиту начисляются на квартал позже, чем требует банк: "
              "минус 25 млн ₽ в 2027 году.",
              "Площадь третьего корпуса на листе «Вводные» на 1 200 м² больше, "
              "чем в проектной декларации."]:
        para(doc, t, "List Bullet")

    para(doc, "Что сделать", "Heading 3")
    para(doc, "Исправить три ошибки выше и пересчитать потребность в деньгах. "
              "После исправлений мы бесплатно проверим модель ещё раз — на это нужно "
              "три рабочих дня.")

    para(doc, "Основания", "Heading 3")
    for t in ["Модель ЖК «Пример» версии 3.2 от 28.11.2026.",
              "Договоры подряда, проектная декларация, предложение банка.",
              "Ответы финансового директора на наши вопросы от 02.12.2026."]:
        para(doc, t, "List Bullet")

    para(doc, "Ограничения", "Heading 3")
    para(doc, "Мы проверяли расчёты, а не исходные данные. Договоры подряда, проектную "
              "декларацию и предложение банка мы получили от заказчика и не проверяли их "
              "подлинность. Цены квартир и темпы продаж взяты из модели как есть.")
    para(doc, "Заключение относится только к версии модели, указанной выше. Если модель "
              "изменится, выводы нужно проверить заново.")

    p = para(doc, "Имя Фамилия, должность")
    p.paragraph_format.space_before = Pt(28)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    run(para(doc), "NerdMark", color=GRAPHITE)

    p = para(doc, "Шаблон: замените текст, стили — в панели стилей. Цифры условные.",
             "Подпись и источник")
    p.paragraph_format.space_before = Pt(24)


def build():
    doc = new_document("Заключение по аудиту финансовой модели",
                       "Бланк письма и заключения NerdMark")
    letterhead(doc)
    content(doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print("Готово:", OUT)


if __name__ == "__main__":
    build()
