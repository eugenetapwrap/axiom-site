import re,sys
import os
d=os.path.dirname(os.path.abspath(__file__))+'/'
s=open(d+'src.html').read()
m=open(d+'mocks.html').read()
parts=dict(re.findall(r'<!--@(\w+)-->\n(.*?)(?=\n<!--@|\Z)',m,re.S))
sprite=open(d+'sprite.svg').read().replace('</defs>','<g id="lg-av"><rect width="32" height="32" fill="#15191e"/><g transform="translate(16 16) scale(.66) translate(-16 -16)" color="#f7f5ef"><use href="#lg-icon"/></g></g></defs>')
def fig(k,name,note,cls=''):
    return f'<figure{" class=\"wide\"" if cls else ""}>{parts[k]}<figcaption class="cap"><b>{name}.</b> {note}</figcaption></figure>'
docs=''.join([
 fig('coverA','Титул А «Бумага»','Основной: модели, отчёты, разборы.'),
 fig('coverB','Титул Б «Чернила»','Итоговые документы для собственника и банка, заключения.'),
 fig('memo','Записка В','Короткие документы до 5 страниц: текст начинается сразу.'),
 fig('summary','Резюме для руководителя','Одна страница сразу после титула: цифры, вывод, риски, что сделать.'),
 fig('toc','Содержание','Номера разделов с точкой, страницы справа.'),
 fig('divider','Разделитель раздела','Большой номер, название и о чём раздел.'),
 fig('page','Обычная страница','Колонтитулы, текст, таблица, отметка ·m, один вывод.'),
 fig('chartpage','Страница с графиком','Заголовок-вывод, график, вывод, сценарии.'),
 fig('letter','Заключение на бланке','Номер, адресат, вывод в первом абзаце, подпись.'),
 fig('land','Альбомная страница','Широкие таблицы по месяцам и кварталам. Поля 15 мм.','w'),
 fig('offer','Предложение клиенту','После титула А: задача, что сделаем, сроки, что нужно от вас.'),
])
def sfig(k,name,note,wide=False):
    return f'<figure{" style=\"grid-column:1/-1\"" if wide else ""}>{parts[k]}<figcaption class="cap"><b>{name}.</b> {note}</figcaption></figure>'
slides=''.join([
 sfig('s1','Титул','Горизонтальный логотип, подпись курсивом, заголовок 54 pt с точкой.'),
 sfig('s8','Выводы списком','Три пункта с оранжевыми точками, по одной мысли.'),
 sfig('s2','Раздел','Чернила, номер с точкой.'),
 sfig('s3','Вывод и график','Заголовок — вывод, подзаголовок — что показано и в чём.'),
 sfig('s4','Ключевые цифры','Три-четыре цифры, линия над каждой.'),
 sfig('s5','Таблица','Те же правила, что в документах.'),
 sfig('s6','Две колонки','Сравнение или «было — стало».'),
 sfig('s7','Последний слайд','Следующий шаг и контакты.'),
])
hero=parts['coverA']+parts['coverB']+parts['page']
s=s.replace('<!--SPRITE-->',sprite).replace('<!--HERO-->',hero).replace('<!--DOCS-->',docs).replace('<!--SLIDES-->',slides)
VB={'H':('lh','-0.8 -81.6 759.05 93.77','lg-h'),'W':('lw','-0.8 -81.6 529.33 88','lg-word')}
def tok(mo):
    k,extra=mo.group(1),(mo.group(2) or '').strip()
    c,vb,id=VB[k]
    return f'<svg class="{c}{" "+extra if extra else ""}" viewBox="{vb}" aria-hidden="true"><use href="#{id}"/></svg>'
s=re.sub(r'\{\{([HW])( [\w-]+)?\}\}',tok,s)
assert '{{' not in s and '<!--@' not in s
open(d+'index.html','w').write(s)
print(len(s))

# печатные версии
style=re.search(r'<style>.*?</style>',s,re.S).group(0)
script=re.search(r'<script>.*?</script>',s,re.S).group(0)
head='<!doctype html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;500;600;700&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,500;1,7..72,400&display=swap" rel="stylesheet">'+style
tail='<dialog id="zoom"><div class="zb"></div></dialog><p id="dlnote"></p>'+script+'</body></html>'
pc='<style>@page{size:A4;margin:0}@page land{size:A4 landscape;margin:0}body{background:#fff;margin:0}.ps{width:210mm;height:297mm;overflow:hidden;break-after:page}.ps .sheet{width:210mm;outline:0;cursor:auto}.ps:last-of-type{break-after:auto}#dlnote{display:none}.ps.l{page:land;width:297mm;height:210mm}.ps.l .sheet{width:297mm}</style></head><body>'
order=['coverA','coverB','memo','summary','toc','divider','page','chartpage','letter','land','offer']
sheets=''.join(f'<div class="ps{" l" if k=="land" else ""}">{parts[k]}</div>' for k in order)
a4=re.sub(r'\{\{([HW])( [\w-]+)?\}\}',tok,head+pc+sprite+sheets+tail)
open(d+'print-a4.html','w').write(a4)
cards=re.findall(r'<div class="sheet bc[^"]*".*?</div></div>',s,re.S)
cc='<style>@page{size:90mm 50mm;margin:0}body{background:#fff;margin:0}.ps{width:90mm;height:50mm;overflow:hidden;break-after:page}.ps .sheet{width:90mm;outline:0}.ps:last-of-type{break-after:auto}#dlnote{display:none}</style></head><body>'
card=head+cc+sprite+''.join(f'<div class="ps">{c}</div>' for c in cards)+tail
open(d+'print-card.html','w').write(card)
print('print', len(a4), len(cards))
