"""Render an editorial JSON document and check its offline mobile and PDF layouts."""
import argparse, base64, json, os, platform, re, shutil, unicodedata
from pathlib import Path
from html import escape
from editions import prepare, finish, extra, WIDTHS, PAPER, PROFILES, COMMANDS, MOBILE
from readability import check_page, comparison, dense, measure, semantic
from editorial import filename, style, columns, grouped
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def e(value):
    check(isinstance(value, str) and value.strip(), '請提供非空白文字')
    return escape(value.strip())


def render(data, folder):
    theme = style(data)
    palette = data.get('palette','default')
    check(palette in ('default','indigo','ink'), '未知配色')
    terms = data.get('terms',[])
    check(isinstance(terms,list) and all(isinstance(x,str) and x.strip() for x in terms),'專名格式錯誤')
    pattern = re.compile('|'.join(map(re.escape,sorted(set(terms),key=len,reverse=True)))) if terms else None
    check(theme in ('technical', 'brief', 'editorial', 'magazine'), '未知版型')
    title = e(data['title'])
    alt = ' alternate-type' if data.get('_alternate') else ''
    sources = data['sources']
    check(isinstance(sources, list) and sources and isinstance(data['blocks'], list) and data['blocks'], '缺少來源或正文')
    def prose(value):
        def ref(m):
            i = int(m[1])
            check(1 <= i <= len(sources), '來源編號超出範圍')
            return f'<a href="#ref{i}">[{i}]</a>'
        e(value)
        def fragment(text):
            chunks, pos = [], 0
            for m in re.finditer(r'\[([0-9]{1,3})\]',text):
                chunks.extend((semantic(text[pos:m.start()]),ref(m)))
                pos=m.end()
            return ''.join(chunks)+semantic(text[pos:])
        if not pattern:
            return fragment(value)
        out, start = [], 0
        for match in pattern.finditer(value):
            out.extend([fragment(value[start:match.start()]), '<span class="term">'+e(match[0])+'</span>'])
            start = match.end()
        return ''.join(out)+fragment(value[start:])

    heading = e(data.get('kicker', theme.upper()))
    if data.get('date'):
        heading += '　/　' + e(data['date'])
    css = (ASSETS / 'layout.css').read_text(encoding='utf8')
    parts = [f'''<!doctype html><html lang="zh-Hant-TW"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'">
<title>{title}</title><style>{css}</style><body class="{theme}{alt}" data-palette="{palette}"><main>
<header><button onclick="window.print()">另存 PDF</button>{heading}</header>
<h1>{title}</h1><p class="lead">{prose(data['lead'])}</p>''']
    br = False
    number = 0
    numbered = data.get('numbered',sum(isinstance(b,dict) and 'h' in b for b in data['blocks'])>=2)
    check(isinstance(numbered,bool),'numbered 必須是布林值')
    for index,b in enumerate(data['blocks']):
        if isinstance(b, str):
            block = f'<p>{prose(b)}</p>'
        else:
            check(isinstance(b, dict) and len(set(b) & set('h note quote stat steps image table grouped-list metrics charts break'.split())) == 1, '區塊格式錯誤')
            if b.get('break') is True:
                check(not br, '連續分頁')
                br = True
                continue
            if 'h' in b:
                number += 1
                prefix = f'<span class="chapter">{number:02d}</span>' if numbered else ''
                block = f'<h2>{prefix}{e(b["h"])}</h2>'
            elif 'note' in b:
                tone = b.get('tone')
                signals = dict(conclusion='結論',fact='已確認',insight='分析',warning='風險',
                               unverified='待查證',critical='重大異常')
                check(tone is None or tone in signals,'未知提示類別')
                block = (f'<aside data-tone="{tone}"><span class="signal">{signals[tone]}</span>{prose(b["note"])}</aside>'
                         if tone else f'<aside>{prose(b["note"])}</aside>')
            elif 'quote' in b:
                block = f'<blockquote>「{prose(b["quote"])}」<small>{prose(b["by"])}</small></blockquote>'
            elif 'steps' in b:
                check(isinstance(b['steps'], list) and b['steps'], '空白步驟')
                block = '<ol>' + ''.join(f'<li>{prose(x)}</li>' for x in b['steps']) + '</ol>'
            elif 'grouped-list' in b:
                block = grouped(b['grouped-list'],e,prose)
            elif 'metrics' in b or 'charts' in b:
                block = extra(b,prose)
            elif 'table' in b:
                rows = b['table']
                check(isinstance(rows, list) and len(rows)>1 and all(isinstance(r,list) and len(r)==len(rows[0])<=(10 if data.get('_target')=='desktop' else 3) and r for r in rows), '請拆分或修正表格')
                def row(r, t):
                    return '<tr>'+''.join(f'<{t}>{prose(x)}</{t}>' for x in r)+'</tr>'
                layout = b.get('layout','auto')
                check(layout in ('auto','table','compare'),'未知表格版面')
                mobile = data.get('_target','mobile')=='mobile'
                if mobile and (layout=='compare' or (layout=='auto' and (dense(rows) or index in data.get('_stack',())))):
                    block = comparison(rows,prose)
                else:
                    tag = f'<table data-index="{index}">' if mobile and layout=='auto' else '<table>'
                    block = tag+columns(rows)+'<thead>'+row(rows[0],'th')+'</thead><tbody>'+''.join(row(r,'td') for r in rows[1:])+'</tbody></table>'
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
            block = re.sub(r'^<([a-z0-9]+)(?: class="([^"]+)")?',lambda m:'<'+m[1]+' class="new '+(m[2] or '')+'"',block)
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
    from html import unescape
    visible = unescape(re.sub('<[^>]+>', '', ' '.join(parts).split('<main>',1)[1].split('<footer>',1)[0]))
    for term in terms:
        check(term in visible, '缺少指定原文專名：'+term)
    output = finish('\n'.join(parts) + '</ol></footer></main></body></html>',data)
    reader_theme = data.get('reader_theme','original')
    check(reader_theme in ('original','paper','minimal','blueprint','financial','magazine'),'未知閱讀主題')
    reader_css = (ASSETS/'reader.css').read_text(encoding='utf8')
    reader_js = (ASSETS/'reader.js').read_text(encoding='utf8')
    export = escape(data.get('_export') or filename(data))
    return (output.replace('</style>',reader_css+'</style>',1)
            .replace('<body ',f'<body data-theme="{reader_theme}" data-export="{export}" ',1)
            .replace('</body>','<script>'+reader_js+'</script></body>',1))


def clean(s):
    return ''.join(unicodedata.normalize('NFKC', s).split())


def chromium(html, pdf, qa, report, web_only, reflow):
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
        page.on('pageerror',lambda err: errors.append('JavaScript: '+str(err)))
        page.goto(html.as_uri())
        page.evaluate('document.fonts.ready')
        report['browser'] = browser.version
        if report['target']=='mobile':
            bad = measure(page)
            if bad:
                reflow(bad)
                page.reload()
                page.evaluate('document.fonts.ready')
                report['info'].append('實測後改用逐筆比較的區塊：'+str(sorted(i+1 for i in bad)))
        report['comparisons'] = page.locator('.compare').count()
        if not page.evaluate('Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)'):
            errors.append('圖片載入失敗')
        for w in WIDTHS[report['target']]:
            page.set_viewport_size({'width':w,'height':844})
            overflow = page.evaluate('''() => Math.max(document.documentElement.scrollWidth-innerWidth,
              ...Array.from(document.querySelectorAll("main *"), x=>Math.max(0,x.getBoundingClientRect().right-innerWidth,-x.getBoundingClientRect().left)))''')
            report['overflow_px'][w] = overflow
            if overflow>1:
                errors.append(f'{w}px 橫向溢出')
            page.screenshot(path=str(qa/f"{report['target']}-{w}.png"),full_page=True)
        if report['target']=='desktop':
            for table in page.locator('table').all():
                if not table.evaluate('''t => {
                    const controls=t.previousElementSibling;
                    const box=controls.querySelector('input');
                    if (!box) return false;
                    box.value='__qa_not_found_7729__';
                    box.dispatchEvent(new Event('input'));
                    const hidden=Array.from(t.tBodies[0].rows).every(r=>r.offsetHeight===0);
                    controls.querySelector('button').click();
                    return hidden && Array.from(t.tBodies[0].rows).every(r=>r.offsetHeight>0);
                }'''):
                    errors.append('表格篩選驗收失敗')
        if web_only:
            browser.close()
            return
        page.emulate_media(media='print')
        # Measure the usable paper width, excluding the print margins.
        width = {'mobile':332, 'portrait':680, 'landscape':1009}[report['paper']]
        page.set_viewport_size({'width':width,'height':844})
        if page.evaluate('''() => Array.from(document.querySelectorAll("td,th")).some(
              c=>c.scrollWidth>c.clientWidth+1)'''):
            errors.append('列印表格內文超過欄寬，請精簡欄名或改為逐筆比較')
        expected = page.evaluate('''() => Array.from(document.querySelectorAll("header,h1,h2,h3,h4,.metrics small,.bar span,.member,.role,p,aside,blockquote,figcaption,strong,li,td,th,footer b"),x=>x.innerText)''')
        headings = page.locator('h1,h2,h3,h4,footer b').all_inner_texts()
        links = set(page.locator('footer a').evaluate_all('els => els.map(e=>e.getAttribute("href"))'))
        page.pdf(path=str(pdf),prefer_css_page_size=True,print_background=True,tagged=True)
        browser.close()
    return expected, headings, links


def verify(html, pdf, qa, report, web_only, static, reflow):
    report['engine'] = 'Chromium'
    if static:
        from portable import fallback
        result = fallback(html,pdf,qa,report,web_only)
    else:
        try:
            result = chromium(html,pdf,qa,report,web_only,reflow)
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
        report['fonts'] = sorted({(font[3] or font[2]) for pg in doc for font in pg.get_fonts()})
        report['pymupdf'] = fitz.VersionBind
        report['pages'] = len(doc)
        report['bytes'] = pdf.stat().st_size
        if report['bytes']>5000000:
            report['warnings'].append('超過 5 MB，請檢查圖片大小')
        texts,uris = [],set()
        for i,pg in enumerate(doc,1):
            pix = pg.get_pixmap(matrix=fitz.Matrix(2,2))
            check_page(pg,i,report,pix)
            pix.save(str(qa/f'page-{i:03}.png'))
            rect = pg.rect
            pw,ph = PAPER[report['paper']]
            if abs(rect.width-pw)>2 or abs(rect.height-ph)>2:
                errors.append(f'第 {i} 頁紙張尺寸錯誤')
            t = clean(pg.get_text(clip=fitz.Rect(0,0,rect.width,rect.height-20)))
            if f'{i}/{len(doc)}' not in clean(pg.get_text(clip=fitz.Rect(0,rect.height-24,rect.width,rect.height))):
                report['warnings'].append(f'第 {i} 頁缺少頁碼')
            texts.append(t)
            if not t or '\ufffd' in t or any(c[2]==0 for span in pg.get_texttrace() for c in span['chars'] if not chr(c[0]).isspace()):
                errors.append(f'第 {i} 頁空白或可能缺字')
            if any(t.endswith(clean(h)) for h in headings):
                errors.append(f'第 {i} 頁標題孤立')
            uris.update(l['uri'] for l in pg.get_links() if l.get('uri'))
        report['external_links'] = len(uris)
        if len(uris)<len(links):
            errors.append('來源連結遺失')
        full = ''.join(texts)
        if len(doc)>1:
            last = doc[-1]
            bottom = max((x[3] for x in last.get_text('blocks') if x[1]<last.rect.height-24),default=0)
            if bottom<last.rect.height*.24 and not last.get_image_info():
                report['warnings'].append('末頁正文不足四分之一頁，請檢查分頁與留白')
        for line in expected:
            if clean(line) not in full:
                errors.append('請核對 PDF 文字或跨頁順序：'+line[:28])


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('--out',type=Path,default=Path('build'))
    parser.add_argument('--draft',action='store_true')
    parser.add_argument('--html-only',action='store_true')
    parser.add_argument('--static',action='store_true',help='Use optional WeasyPrint fallback')
    parser.add_argument('--target',choices=['mobile','desktop','both'])
    parser.add_argument('--profile',choices=PROFILES)
    parser.add_argument('--orientation',choices=['auto','portrait','landscape'])
    parser.add_argument('--mode',choices=[*MOBILE,*COMMANDS,'aep'])
    args = parser.parse_args()
    folder = args.out.resolve()
    qa = folder/'qa'
    qa.mkdir(parents=True,exist_ok=True)
    data = json.loads(args.input.read_text(encoding='utf8'))
    mode = args.mode or data.get('mode')
    if mode in MOBILE:
        if MOBILE[mode]:
            data['style'] = MOBILE[mode]
        target = 'mobile'
    elif mode in COMMANDS:
        target = 'desktop'
    elif mode=='aep':
        target = 'both'
    elif mode is None:
        target = data.get('target','mobile')
    else:
        parser.error('Unknown mode')
    target = args.target or target
    if target not in ('mobile','desktop','both'):
        parser.error('Unknown target')
    outputs = {}
    for device in (('mobile','desktop') if target=='both' else (target,)):
        article = prepare(data,device,args.profile or COMMANDS.get(mode),args.orientation)
        stem = filename(article)
        if device=='desktop':
            stem += '_電腦版'
        elif target=='both':
            stem += '_手機版'
        dest = qa/device if target=='both' else qa
        dest.mkdir(exist_ok=True)
        outputs[device] = publish(args,article,folder,dest,stem)
    if args.draft:
        return
    if target=='both':
        result = dict(version='2.2',target=target,editions=outputs,
                      errors=[k for k,v in outputs.items() if v['errors']],
                      warnings=[k for k,v in outputs.items() if v['warnings']],
                      info=['各版檢查詳情請見 editions'])
        (qa/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    if any(v['errors'] for v in outputs.values()):
        raise SystemExit(1)


def publish(args,data,folder,qa,stem):
    html,pdf = folder/(stem+'.html'),folder/(stem+'.pdf')
    data = dict(data,_alternate=False,_export=stem)
    def reflow(indices):
        html.write_text(render(dict(data,_stack=indices),args.input.resolve().parent),encoding='utf8')
    reflow(set())
    if args.draft:
        print('僅草稿，未驗證',html)
        return
    base = dict(version='2.2',platform=platform.system()+' '+platform.machine(),target=data['_target'],paper=data['_paper'],profile=data['_profile'],
                  style=style(data),html=html.name,
                  pdf=None if args.html_only else pdf.name)
    def inspect():
        result = dict(base, overflow_px={}, errors=[], warnings=[], info=[])
        verify(html,pdf,qa,result,args.html_only,args.static,reflow)
        return result

    report = inspect()
    # Never waive a failed check. Rebuild both outputs once with another print
    # font stack and rerun the identical checks, retaining the original report.
    if not args.html_only and report['engine']=='Chromium' and any(
            reason in err for err in report['errors'] for reason in
            ('文字座標超界','請核對 PDF 文字','可能缺字','疑似裁切')):
        previous = report
        data['_alternate'] = True
        reflow(set())
        report = inspect()
        report['first_attempt'] = previous
        report['warnings'].append('初次 PDF 文字檢查異常，已替換列印標題及引言字型重跑，請查看頁面影像')
        for n in range(report['pages']+1,previous['pages']+1):
            (qa/f'page-{n:03}.png').unlink(missing_ok=True)
    report['info'].append('已完成 '+report['engine']+' 排版檢查')
    report.setdefault('comparisons',html.read_text(encoding='utf8').count('class="compare"'))
    if not args.html_only:
        import fitz
        with fitz.open(pdf) as doc:
            if clean(doc.metadata.get('title') or '') != clean(data['title']):
                report['errors'].append('PDF 標題不符')
            lines = {clean(''.join(span['text'] for span in line['spans']))
                     for page in doc for block in page.get_text('dict',flags=0)['blocks']
                     for line in block.get('lines',[])}
            for term in data.get('terms',[]):
                if not any(clean(term) in line for line in lines):
                    report['errors'].append('請核對專名斷行或字形：'+term)
            for b in data['blocks']:
                if isinstance(b,dict) and 'grouped-list' in b:
                    for group in b['grouped-list']['groups']:
                        for name in group['items']:
                            if not any(clean(name) in line for line in lines):
                                report['errors'].append('名單項目斷行或缺失：'+name)
    result = json.dumps(report,ensure_ascii=False,indent=2)
    (qa/'report.json').write_text(result,encoding='utf8')
    print(result)
    return report


if __name__ == '__main__':
    cli()
