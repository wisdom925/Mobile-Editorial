"""Render an editorial JSON document and check its offline mobile and PDF layouts."""
import argparse, base64, json, os, re, shutil, unicodedata
from pathlib import Path
from html import escape
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def e(value):
    check(isinstance(value, str) and value.strip(), '請提供非空白文字')
    return escape(value.strip())


def render(data, folder):
    theme = data.get('style', 'editorial')
    check(theme in ('technical', 'brief', 'editorial', 'magazine'), '未知版型')
    title = e(data['title'])
    sources = data['sources']
    check(isinstance(sources, list) and sources and isinstance(data['blocks'], list) and data['blocks'], '缺少來源或正文')
    def prose(value):
        def ref(m):
            i = int(m[1])
            check(1 <= i <= len(sources), '來源編號超出範圍')
            return f'<a href="#ref{i}">[{i}]</a>'
        return re.sub(r'\[([0-9]{1,3})\]', ref, e(value))

    heading = e(data.get('kicker', theme.upper()))
    if data.get('date'):
        heading += '　/　' + e(data['date'])
    css = (ASSETS / 'layout.css').read_text(encoding='utf8')
    parts = [f'''<!doctype html><html lang="zh-Hant-TW"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'">
<title>{title}</title><style>{css}</style><body class="{theme}"><main>
<header><button onclick="window.print()">另存 PDF</button>{heading}</header>
<h1>{title}</h1><p class="lead">{prose(data['lead'])}</p>''']
    br = False
    for b in data['blocks']:
        if isinstance(b, str):
            block = f'<p>{prose(b)}</p>'
        else:
            check(isinstance(b, dict) and len(set(b) & set('h note quote stat steps image table break'.split())) == 1, '區塊格式錯誤')
            if b.get('break') is True:
                check(not br, '連續分頁')
                br = True
                continue
            if 'h' in b:
                block = f'<h2>{e(b["h"])}</h2>'
            elif 'note' in b:
                block = f'<aside>{prose(b["note"])}</aside>'
            elif 'quote' in b:
                block = f'<blockquote>「{prose(b["quote"])}」<small>{prose(b["by"])}</small></blockquote>'
            elif 'steps' in b:
                check(isinstance(b['steps'], list) and b['steps'], '空白步驟')
                block = '<ol>' + ''.join(f'<li>{prose(x)}</li>' for x in b['steps']) + '</ol>'
            elif 'table' in b:
                rows = b['table']
                check(isinstance(rows, list) and len(rows)>1 and all(isinstance(r,list) and len(r)==len(rows[0])<=3 and r for r in rows), '請拆分或修正表格')
                def row(r, t):
                    return '<tr>'+''.join(f'<{t}>{prose(x)}</{t}>' for x in r)+'</tr>'
                block = '<table><thead>'+row(rows[0],'th')+'</thead><tbody>'+''.join(row(r,'td') for r in rows[1:])+'</tbody></table>'
            else:
                if 'image' in b:
                    p = (folder / b['image']).resolve()
                    check(folder in p.parents and p.is_file(), '圖片須在素材目錄內')
                    raw = p.read_bytes()
                    mime = next((v for k,v in [(b'\x89PNG\r\n\x1a\n','png'),(b'\xff\xd8\xff','jpeg'),(b'RIFF','webp')] if raw.startswith(k)), None)
                    check(mime and (mime!='webp' or raw[8:12]==b'WEBP'), '不支援的圖片')
                    src = base64.b64encode(raw).decode('ascii')
                    obj = f'<img alt="{e(b["alt"])}" src="data:image/{mime};base64,{src}">'
                else:
                    obj = f'<strong>{e(b["stat"])}</strong>'
                block = f'<figure>{obj}<figcaption>{prose(b["caption"])}</figcaption></figure>'
        if br:
            block = block.replace('>', ' class="new">', 1)
            br = False
        parts.append(block)
    check(not br, '結尾不應分頁')
    parts.append('<footer><b>資料來源與註記</b><ol>')
    for i, s in enumerate(sources, 1):
        label = e(s['label'])
        if s.get('url'):
            u = urlsplit(s['url'])
            check(u.scheme in ('http','https') and u.hostname and not u.username and not u.password and not re.search(r'[\s\\]', s['url']), '來源網址有誤')
            label = f'<a rel="noreferrer" href="{e(s["url"])}">{label}</a>'
        parts.append(f'<li id="ref{i}">{label}</li>')
    return '\n'.join(parts) + '</ol></footer></main></body></html>'


def clean(s):
    return ''.join(unicodedata.normalize('NFKC', s).split())


def chromium(html, pdf, qa, report, web_only):
    from playwright.sync_api import sync_playwright
    errors = report['errors']
    with sync_playwright() as pw:
        exe = os.environ.get('CHROMIUM_PATH')
        if not exe and not Path(pw.chromium.executable_path).exists():
            for name in ('chromium','google-chrome'):
                path = shutil.which(name)
                if path and not (path=='/usr/bin/chromium' and Path('/usr/lib/chromium').is_symlink() and not Path('/usr/lib/chromium/chromium').exists()):
                    exe = path
                    break
        browser = pw.chromium.launch(executable_path=exe)
        page = browser.new_page(offline=True)
        page.goto(html.as_uri())
        page.evaluate('document.fonts.ready')
        if not page.evaluate('Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)'):
            errors.append('圖片載入失敗')
        for w in (360,390,430):
            page.set_viewport_size({'width':w,'height':844})
            overflow = page.evaluate('''() => Math.max(document.documentElement.scrollWidth-innerWidth,
              ...Array.from(document.querySelectorAll("main *"), x=>Math.max(0,x.getBoundingClientRect().right-innerWidth,-x.getBoundingClientRect().left)))''')
            report['overflow_px'][w] = overflow
            if overflow>1:
                errors.append(f'{w}px 橫向溢出')
            page.screenshot(path=str(qa/f'mobile-{w}.png'),full_page=True)
        if web_only:
            browser.close()
            return
        page.emulate_media(media='print')
        expected = page.evaluate('''() => Array.from(document.querySelectorAll("header,h1,h2,p,aside,blockquote,figcaption,strong,li,td,th,footer b"),x=>x.innerText)''')
        headings = page.locator('h1,h2,footer b').all_inner_texts()
        links = set(page.locator('footer a').evaluate_all('els => els.map(e=>e.getAttribute("href"))'))
        page.pdf(path=str(pdf),prefer_css_page_size=True,print_background=True,tagged=True)
        browser.close()
    return expected, headings, links


def verify(html, pdf, qa, report, web_only, static):
    report['engine'] = 'Chromium'
    if static:
        from portable import fallback
        result = fallback(html,pdf,qa,report,web_only)
    else:
        try:
            result = chromium(html,pdf,qa,report,web_only)
        except Exception as exc:
            if not any(s in str(exc) for s in ('BrowserType.launch', 'No module named \'playwright\'', 'Executable doesn')) or os.getenv('CHROMIUM_PATH'):
                raise
            from portable import fallback
            result = fallback(html,pdf,qa,report,web_only)
    if web_only:
        return
    errors = report['errors']
    expected, headings, links = result
    import fitz
    with fitz.open(pdf) as doc:
        report['pages'] = len(doc)
        report['bytes'] = pdf.stat().st_size
        if report['bytes']>5000000:
            report['warnings'].append('超過 5 MB，請檢查圖片大小')
        texts,uris = [],set()
        for i,pg in enumerate(doc,1):
            pg.get_pixmap(matrix=fitz.Matrix(2,2)).save(str(qa/f'page-{i:03}.png'))
            rect = pg.rect
            if abs(rect.width-283.46)>2 or abs(rect.height-504.57)>2:
                errors.append(f'第 {i} 頁紙張尺寸錯誤')
            t = clean(pg.get_text())
            texts.append(t)
            if not t or '\ufffd' in t or any(c[2]==0 for span in pg.get_texttrace() for c in span['chars'] if not chr(c[0]).isspace()):
                errors.append(f'第 {i} 頁空白或可能缺字')
            if any(t.endswith(clean(h)) for h in headings):
                errors.append(f'第 {i} 頁標題孤立')
            for x in pg.get_text('blocks') + [v['bbox'] for v in pg.get_image_info()]:
                if x[0]<-1 or x[1]<-1 or x[2]>rect.width+1 or x[3]>rect.height+1:
                    errors.append(f'第 {i} 頁內容超界')
            uris.update(l['uri'] for l in pg.get_links() if l.get('uri'))
        report['external_links'] = len(uris)
        if len(uris)<len(links):
            errors.append('來源連結遺失')
        full = ''.join(texts)
        for line in expected:
            if clean(line) not in full:
                errors.append('請核對 PDF 文字或跨頁順序：'+line[:28])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('--out',type=Path,default=Path('build'))
    parser.add_argument('--draft',action='store_true')
    parser.add_argument('--html-only',action='store_true')
    parser.add_argument('--static',action='store_true',help='Use optional WeasyPrint fallback')
    args = parser.parse_args()
    folder = args.out.resolve()
    qa = folder/'qa'
    qa.mkdir(parents=True,exist_ok=True)
    data = json.loads(args.input.read_text(encoding='utf8'))
    html,pdf = folder/'article.html',folder/'article.pdf'
    html.write_text(render(data,args.input.resolve().parent),encoding='utf8')
    if args.draft:
        print('僅草稿，未驗證',html)
        return
    report = dict(overflow_px={},errors=[],warnings=[])
    verify(html,pdf,qa,report,args.html_only,args.static)
    result = json.dumps(report,ensure_ascii=False,indent=2)
    (qa/'report.json').write_text(result,encoding='utf8')
    print(result)
    if report['errors']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
