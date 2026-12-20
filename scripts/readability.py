"""Editorial Publisher 2.1.1: semantic tokens, table layout and PDF diagnostics."""
from html import escape
import re

from editorial import units

# Match raw text before escaping it. Never rewrite attributes or source links.
TOKEN = re.compile(
    r'(?<![A-Za-z0-9_])(?:'
    r'(?:\d{4}[-/.])?\d{1,2}[-/]\d{1,2}(?![0-9])'
    r'|(?:單日[ ]?)?[+−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
    r'(?:[ \u00a0]?(?:[%％]|[萬億千]?[元股點件人次天場倍頁台套片買賣]|分鐘|小時|公里|公尺|美元|日圓|Gbps|Tbps|GB/s|MHz|GHz|nm|mm|dBm|dB|kg|mW|W|GB|TB)(?![A-Za-z]))?'
    r'|[A-Z][A-Z0-9]{1,9}(?:[.-][A-Z0-9]{1,5})?)(?![A-Za-z0-9_])'
)


def semantic(text):
    out, start = [], 0
    for m in TOKEN.finditer(text):
        out.append(escape(text[start:m.start()]))
        token = escape(m[0])
        out.append('<span class="atom">'+token+'</span>' if units(m[0])<=22 else token)
        start = m.end()
    return ''.join(out)+escape(text[start:])


def comparison(rows,prose):
    tables = []
    for record in rows[1:]:
        cells = ''.join(f'<tr><th scope="row">{prose(k)}</th><td>{prose(v)}</td></tr>'
                        for k,v in zip(rows[0],record))
        tables.append('<table><tbody>'+cells+'</tbody></table>')
    return '<div class="compare">'+''.join(tables)+'</div>'


def dense(rows):
    # Static engine / draft heuristic. Chromium also checks actual line boxes.
    return len(rows[0])>=2 and any(units(str(x))>48 for row in rows for x in row)


def measure(page):
    """Evaluate each mobile table in its narrowest screen and print layouts."""
    bad = set()
    for media,width in [('screen',360),('print',332)]:
        page.emulate_media(media=media)
        page.set_viewport_size({'width':width,'height':844})
        bad.update(page.evaluate("""() => Array.from(document.querySelectorAll('table[data-index]'))
          .filter(t=>Array.from(t.querySelectorAll('td,th')).some(c=>{
            const s=getComputedStyle(c), h=parseFloat(s.lineHeight);
            const lines=(c.clientHeight-parseFloat(s.paddingTop)-parseFloat(s.paddingBottom))/h;
            return lines>3.4 || c.scrollWidth>c.clientWidth+1 ||
              Array.from(c.querySelectorAll('.atom,.term')).some(a=>a.offsetHeight>h*1.5);
          })).map(t=>Number(t.dataset.index))"""))
    page.emulate_media(media='screen')
    return bad


def check_page(pg, index, report, pix):
    """Keep geometry failures separate from missing text and page-edge ink."""
    import fitz
    rect = pg.rect
    def outside(b):
        return b[0]<-1 or b[1]<-1 or b[2]>rect.width+1 or b[3]>rect.height+1
    errors = report['errors']
    bad = []
    raw = pg.get_text('rawdict',flags=0,clip=fitz.INFINITE_RECT())
    for block in raw['blocks']:
        if 'lines' not in block:
            continue
        for line in block['lines']:
            for span in line['spans']:
                for c in span['chars']:
                    if not c['c'].isspace() and outside(c['bbox']):
                        bad.append(dict(char=c['c'],bbox=list(c['bbox']),font=span['font']))
    if bad:
        report.setdefault('geometry',[]).append(dict(page=index,count=len(bad),sample=bad[:6]))
        errors.append(f'第 {index} 頁文字座標超界，請檢查字型與頁面影像')
    if any(outside(v['bbox']) for v in pg.get_image_info()):
        errors.append(f'第 {index} 頁圖片超界')
    # Margin is at least 6 mm. Ink in the outermost pixel is not a normal footer.
    view = pix.samples_mv
    stride = pix.stride
    if (min(view[:stride])<230 or min(view[-stride:])<230 or
        any(min(view[k::stride])<230 for k in (0,1,2,stride-3,stride-2,stride-1))):
        errors.append(f'第 {index} 頁邊緣有墨跡，疑似裁切')
    if not bad and any(outside(v) for v in pg.get_text('blocks',flags=0)):
        report['warnings'].append(f'第 {index} 頁文字區塊外框異常，請核對逐字座標及預覽')
