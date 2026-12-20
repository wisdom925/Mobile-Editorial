"""Mobile Editorial 1.1: shared naming, style and grouped-list rules."""
from datetime import date
from html import escape
import re
import unicodedata as ud

STYLES = {'executive':'brief','decision':'brief','event':'brief', 'schedule':'brief', 'research':'brief',
          'investment':'brief', 'interview':'magazine', 'blog':'magazine',
          'technical':'technical', 'comparison':'technical', 'feature':'editorial'}


def style(data):
    return data.get('style') or STYLES.get(data.get('kind'), 'editorial')


def filename(data):
    value = data.get('filename') or data['title']
    name = ud.normalize('NFC', value)
    name = re.sub(r'(?i)\.(html?|pdf)$', '', name.strip())
    name = re.sub(r'[\s<>:"/\\|?*\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]+', '_', name)
    name = name[:60].encode()[:180].decode(errors='ignore').strip('._ ')
    if not name or re.fullmatch(r'(?i)(article|output|report|final|con|aux|prn|nul|com\d|lpt\d)(\..*)?',name):
        raise ValueError('請使用可辨識的主題檔名')
    day = re.fullmatch(r'(\d{4})[./年-]?(\d{1,2})[./月-]?(\d{1,2})日?', str(data.get('date','')).strip())
    if day:
        stamp = date(*map(int,day.groups())).strftime('%Y%m%d')
        if not name.endswith(stamp):
            name += '_' + stamp
    return name


def units(text):
    return sum(2 if ud.east_asian_width(c) in 'WFA' else 1 for c in text)


def columns(rows):
    weights = []
    for col in zip(*rows):
        lengths = [units(str(cell)) for cell in col]
        # Respect labels and typical contents without letting one outlier dominate.
        body = lengths[1:]
        typical = sum(body)/len(body)
        weights.append(max(7, min(36, max(lengths[0], .55*max(body)+.45*typical))))
    return '<colgroup>'+''.join(f'<col style="width:{100*w/sum(weights):.2f}%">' for w in weights)+'</colgroup>'


def grouped(g, e, prose):
    groups = g['groups']
    if not isinstance(groups,list) or not groups:
        raise ValueError('缺少分組')
    names = []
    roles = g.get('roles',{})
    sections = []
    for part in groups:
        items = part['items']
        if not isinstance(items,list) or not items or any(not isinstance(n,str) or not n.strip() for n in items):
            raise ValueError('項目須為非空白文字陣列')
        items = [n.strip() for n in items]
        if part.get('count',len(items)) != len(items):
            raise ValueError('分組數量不符')
        names.extend(items)
        longest = max(map(units,items))
        ncols = 3 if longest<=10 else 2 if longest<=16 else 1
        label = f'<h4>{e(part["label"])} · {len(items)}</h4>'
        cells = ''.join('<span class="member'+(' marked' if name in roles else '')+'">'+e(name)+'</span>' for name in items)
        sections.append(f'<section class="subgroup">{label}<div class="cols{ncols}">{cells}</div></section>')
    if len(names)!=g.get('total',len(names)):
        raise ValueError('總數不符')
    if g.get('unique',True) and len(set(names))!=len(names):
        raise ValueError('名單重複，請核對原文')
    if not isinstance(roles,dict) or set(roles)-set(names):
        raise ValueError('角色指定的項目不在名單內')
    title = f'<h3>{prose(g["title"])} · {len(names)}{e(g.get("unit","項"))}</h3>'
    roles_html = ''.join(f'<div class="role">{e(role)}　{e(name)}</div>' for name,role in roles.items())
    return '<section class="roster">'+title+roles_html+''.join(sections)+'</section>'
