"""Issue #1 regression. Run with the host Chromium and fonts, including on macOS."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import fitz

import publish
from editions import prepare
from readability import check_page, semantic

FIXTURE = publish.ASSETS/'issue-1.json'


class Regression(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.data = json.loads(FIXTURE.read_text(encoding='utf8'))

    def build(self, name, *flags):
        src = self.root/(name+'.json')
        src.write_text(json.dumps(self.data,ensure_ascii=False),encoding='utf8')
        out = self.root/name
        result = subprocess.run([sys.executable,publish.__file__,src,'--out',out,*flags],
                                capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        report = json.loads((out/'qa/report.json').read_text(encoding='utf8'))
        self.assertEqual(report['errors'],[])
        self.assertTrue(all(x<=1 for x in report['overflow_px'].values()))
        print(name,report['platform'],report['engine'],report.get('browser',''),report['pages'],
              'pages',report['warnings'])
        return report,out

    def check_fixture(self, name, *flags):
        r,out = self.build(name,*flags)
        self.assertEqual(r['engine'], 'WeasyPrint' if '--static' in flags else 'Chromium')
        self.assertEqual(r['version'],'2.1.1')
        if r['engine']=='Chromium':
            self.assertNotIn('first_attempt',r,'Issue #2: first render must pass without a font retry')
            self.assertEqual(r['warnings'],[])
        self.assertEqual(r['pages'],1)
        self.assertEqual(r['comparisons'],0)
        with fitz.open(out/r['pdf']) as doc:
            page = doc[0]
            text = publish.clean(page.get_text())
            self.assertIn(publish.clean(self.data['title']),text)
            self.assertIn(publish.clean('「'+self.data['blocks'][2]['quote']+'」'),text)
            self.assertRegex(text,r'資料來源與註記(?:1\.)?測試來源')
            chars = [c for b in page.get_text('rawdict',flags=0,clip=fitz.INFINITE_RECT())['blocks']
                     for line in b.get('lines',[]) for span in line['spans'] for c in span['chars']]
            for ch in chars:
                if not ch['c'].isspace():
                    self.assertTrue(page.rect.contains(fitz.Rect(ch['bbox'])),ch)
            if self.data['title'].startswith('一'):
                k = next(i for i,c in enumerate(chars) if c['c']=='份')
                self.assertEqual(chars[k-1]['c'],'一')
                self.assertAlmostEqual(chars[k-1]['origin'][1],chars[k]['origin'][1],delta=1)
            for token in ('2025/4/3','-29.83%','SOXL','TQQQ','26 點'):
                self.assertTrue(any(publish.clean(token) in publish.clean(line)
                                    for line in page.get_text().splitlines()),token)

    def test_original(self):
        self.check_fixture('original')

    def test_control(self):
        self.data['title']='全年交易只佔 1/20'
        self.check_fixture('control')

    def test_technical(self):
        self.data['style']='technical'
        self.check_fixture('technical')

    def test_font_priority(self):
        # The current host may not have either macOS font installed.
        css=(publish.ASSETS/'layout.css').read_text(encoding='utf8')
        stack=re.search(r'--sans:([^;]+);',css).group(1)
        names=[item.strip().strip('"') for item in stack.split(',')]
        self.assertEqual(names[:4],['Noto Sans CJK TC','Noto Sans TC','Heiti TC','PingFang TC'])

    def test_static(self):
        try:
            import weasyprint
        except (ImportError,OSError):
            self.skipTest('Optional WeasyPrint unavailable')
        self.check_fixture('static','--static')

    def test_multi_page_sources(self):
        self.data['sources']=[{'label':f'測試來源 {n} 相關資料說明和註記'} for n in range(1,65)]
        r,out=self.build('sources')
        with fitz.open(out/r['pdf']) as doc:
            self.assertGreater(len(doc),2)
            pages=[publish.clean(p.get_text()) for p in doc]
            self.assertTrue(any('資料來源與註記1.測試來源1' in t for t in pages))
            self.assertIn('測試來源64',pages[-1])

    def test_metrics_and_comparison(self):
        rows=self.data['blocks'][1]['table']
        rows[1]=['長文字測試跨欄排版以及不同寬度時呈現的方式與限制']*3
        r,out=self.build('measure')
        if r['engine']=='Chromium':
            self.assertEqual(r['comparisons'],1)
            self.assertTrue(any('實測後' in note for note in r['info']))
        rows[1][1]*=2
        for target,stack in [('mobile',True),('desktop',False)]:
            html=publish.render(prepare(self.data,target),self.root)
            self.assertEqual('class="compare"' in html,stack)
            self.assertIn(rows[1][1],html)

    def test_real_clipping_is_rejected(self):
        with fitz.open() as doc:
            pg=doc.new_page(width=283,height=505)
            pg.insert_text((17,10),'A',fontsize=21)
            report=dict(errors=[],warnings=[])
            check_page(pg,1,report,pg.get_pixmap())
            self.assertTrue(any('座標超界' in e for e in report['errors']))
            self.assertLess(report['geometry'][0]['sample'][0]['bbox'][1],-1)

    def test_no_silent_waiver(self):
        qa=self.root/'qa'
        qa.mkdir()
        args=SimpleNamespace(input=FIXTURE,draft=False,html_only=False,static=False)
        def fail(html,pdf,qa,report,*rest):
            with fitz.open() as doc:
                doc.new_page()
                doc.set_metadata({'title':self.data['title']})
                doc.save(pdf)
            report.update(engine='Chromium',pages=1,errors=['第 1 頁文字座標超界'])
        with patch.object(publish,'verify',side_effect=fail) as mocked:
            report=publish.publish(args,prepare(self.data,'mobile'),self.root,qa,'rerun')
        self.assertEqual(mocked.call_count,2)
        self.assertTrue(report['errors'])
        self.assertTrue(report['first_attempt']['errors'])
        self.assertIn('alternate-type',(self.root/report['html']).read_text(encoding='utf8'))

    def test_tokens(self):
        tokens=re.findall('<span class="atom">(.*?)</span>',semantic('SOXL 2025/4/3 -29.83% 26 點 200 Gbps'))
        self.assertEqual(tokens,['SOXL','2025/4/3','-29.83%','26 點','200 Gbps'])


if __name__=='__main__':
    unittest.main()
