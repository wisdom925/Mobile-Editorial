"""Optional static fallback. Screen previews are simulations, not browser tests."""
import base64
import fitz
from editions import WIDTHS
from weasyprint import HTML, CSS


def fallback(html, pdf, qa, report, web_only):
    report['engine'] = 'WeasyPrint'
    report['warnings'].append('網頁版為靜態模擬，未做瀏覽器實測')
    source = html.read_text(encoding='utf8')
    screen = HTML(string=source, media_type='screen')
    root = screen.etree_element
    for img in root.iter('img'):
        pix = fitz.Pixmap(base64.b64decode(img.attrib['src'].split(',',1)[1]))
        if not pix.width:
            raise ValueError('圖片讀取失敗')
    for w in WIDTHS[report['target']]:
        def layout(height):
            css = CSS(string='@page{size:%dpx %dpx!important;margin:0!important}' % (w,height))
            return screen.render(stylesheets=[css])
        trial = layout(100000)
        main = next(b for b in trial.pages[0]._page_box.descendants() if b.element_tag=='main')
        pages = layout(int(main.margin_height())+8)
        if len(pages.pages)!=1:
            report['errors'].append('請拆分過長的網頁預覽')
        boxes = pages.pages[0]._page_box.descendants()
        right = max(b.position_x + b.border_width() for b in boxes)
        report['overflow_px'][w] = max(0,right-w)
        if right>w+1:
            report['errors'].append(f'{w}px 橫向溢出')
        with fitz.open(stream=pages.write_pdf(),filetype='pdf') as preview:
            preview[0].get_pixmap(matrix=fitz.Matrix(4/3,4/3)).save(str(qa/f"{report['target']}-{w}.png"))
    if web_only:
        return
    HTML(string=source).write_pdf(str(pdf))
    expected,headings = [],[]
    for group in root.iter('div'):
        if group.get('class')=='metrics':
            expected.extend(''.join(x.itertext()) for x in group.iter('small'))
        if group.get('class')=='bar':
            expected.extend(''.join(x.itertext()) for x in group.iter('span'))
    for el in root.iter():
        if el.tag in 'h1 h2 h3 h4 p aside blockquote figcaption strong li td th b'.split() or el.get('class','').split(' ')[0] in ('member','role'):
            value = ''.join(el.itertext())
            expected.append(value)
            if el.tag in ('h1','h2','h3','h4','b'):
                headings.append(value)
    return expected,headings,{a.attrib['href'] for a in root.find('body/main/footer').iter('a')}
