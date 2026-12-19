"""Shared content model, independent web and print settings for each edition."""
from pathlib import Path
import math
import re

ASSETS = Path(__file__).resolve().parents[1]/'assets'
PROFILES = ('executive','research','technical','editorial')
WIDTHS = {'mobile': (360,390,430), 'desktop': (1024,1280,1440)}
PAPER = {'mobile': (283.46,504.57), 'portrait': (595.28,841.89), 'landscape': (841.89,595.28)}
COMMANDS = {'dep':None,'depx':'executive','depr':'research','dept':'technical','depe':'editorial'}
MOBILE = {'mep':None,'mepb':'brief','mepe':'editorial','mept':'technical','mepm':'magazine','mepi':'brief','mepj':None}


def prepare(source, target, profile=None, orientation=None):
    data = dict(source)
    desktop = target == 'desktop'
    if target not in WIDTHS:
        raise ValueError('Unknown edition')
    kind = data.get('kind')
    auto = {'research':'research','investment':'research','technical':'technical',
            'comparison':'technical','executive':'executive','decision':'executive',
            'event':'executive','schedule':'executive'}.get(kind,
            {'technical':'technical','brief':'executive'}.get(data.get('style'),'editorial'))
    data['_target'] = target
    mode = profile or source.get('desktop_style') or auto
    if mode not in PROFILES:
        raise ValueError('Unknown desktop_style')
    data['_profile'] = mode if desktop else None
    blocks = []
    widest = 0
    for b in source['blocks']:
        if isinstance(b,dict) and 'break' in b:
            if b.get('for','mobile') not in ('both','mobile','desktop'):
                raise ValueError('Invalid break target')
            if b.get('for','mobile') not in (target,'both'):
                continue
        if isinstance(b,dict) and 'table' in b:
            rows = b['table']
            if not isinstance(rows,list) or len(rows)<2 or not all(isinstance(r,list) and r and len(r)==len(rows[0]) for r in rows):
                raise ValueError('表格各列欄數須相同')
            widest = max(widest,len(rows[0]))
        blocks.append(b)
    paper = orientation or data.get('orientation','auto')
    if paper == 'auto':
        paper = 'landscape' if widest>=7 else 'portrait'
    if paper not in ('portrait','landscape'):
        raise ValueError('Unknown orientation')
    data['_paper'] = paper if desktop else 'mobile'
    limit = (10 if paper=='landscape' else 6) if desktop else 3
    data['blocks'] = []
    for b in blocks:
        if isinstance(b,dict) and 'table' in b and len(b['table'][0])>limit:
            rows = b['table']
            for i in range(1,len(rows[0]),limit-1):
                data['blocks'].append(dict(b,table=[[r[0]]+r[i:i+limit-1] for r in rows]))
        else:
            data['blocks'].append(b)
    return data


def extra(block, prose):
    if 'metrics' in block:
        rows = block['metrics']
        if not isinstance(rows,list) or not 1<=len(rows)<=4:
            raise ValueError('metrics 須有一至四項')
        return '<div class="metrics">'+''.join(
            '<div><small>'+prose(x['label'])+'</small><strong>'+prose(x['value'])+'</strong></div>' for x in rows)+'</div>'
    charts = block['charts']
    if not isinstance(charts,list) or not 1<=len(charts)<=2:
        raise ValueError('charts 須有一至兩張圖')
    parts = []
    for chart in charts:
        values = chart['rows']
        if not values or not all(len(x)==2 and type(x[1]) in (int,float) and math.isfinite(x[1]) and x[1]>=0 for x in values):
            raise ValueError('長條圖數值需為非負有限數')
        top = max(x[1] for x in values) or 1
        bars = ''.join(f'<div class="bar"><span>{prose(label)}</span><span>{v:,}</span><i style="width:{100*v/top:.4f}%"></i></div>' for label,v in values)
        parts.append('<figure class="chart"><figcaption>'+prose(chart['title'])+'</figcaption>'+bars+'</figure>')
    return '<div class="charts">'+''.join(parts)+'</div>'


def finish(html,data):
    if data.get('_target')!='desktop':
        return html
    css = (ASSETS/'desktop.css').read_text(encoding='utf8')
    js = (ASSETS/'desktop.js').read_text(encoding='utf8')
    links = []
    def anchor(m):
        key = 'part-'+str(len(links)+1)
        links.append(f'<a href="#{key}">{m[2]}</a>')
        return f'<h2 id="{key}"{m[1]}>{m[2]}</h2>'
    html = re.sub(r'<h2([^>]*)>(.*?)</h2>',anchor,html,flags=re.S)
    nav = '<nav aria-label="目錄"><a href="#start">目錄　／　回到頂端</a>'+''.join(links)+'<a href="#sources">資料來源</a></nav>'
    css += '\n@page{size:A4 '+data['_paper']+';margin:14mm 15mm 12mm}'
    return (html.replace('</style>',css+'</style>',1)
            .replace('<body ',f'<body data-profile="{data["_profile"]}" ',1)
            .replace('<main>',nav+'<main id="start">',1)
            .replace('<footer>', '<footer id="sources">',1)
            .replace('</body>', '<script>'+js+'</script></body>',1))
