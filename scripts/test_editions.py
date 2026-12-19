"""Integration tests for dual publishing, print and desktop controls."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright
from editions import ASSETS, PROFILES, prepare
from publish import render

SCRIPT = Path(__file__).with_name('publish.py')
INPUT = ASSETS/'desktop-example.json'


class Editions(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(INPUT.read_text(encoding='utf8'))

    def test_adaptive(self):
        for n in (4,7,11,18):
            rows = [[str(i) for i in range(n)],['x']*n]
            for device,limit in [('mobile',3),('desktop',6)]:
                doc = prepare(dict(self.data,blocks=[{'table':rows}]),device,orientation='portrait')
                chunks = [b['table'][0] for b in doc['blocks']]
                self.assertTrue(all(len(c)<=limit and c[0]=='0' for c in chunks))
                self.assertEqual([v for c in chunks for v in c[1:]],rows[0][1:])

    def test_layouts(self):
        for profile in PROFILES:
            doc = prepare(self.data,'desktop',profile)
            self.assertIn(f'data-profile="{profile}"',render(doc,ASSETS))
            self.assertEqual(doc['_paper'],'landscape')
        with self.assertRaises(ValueError):
            render(prepare(dict(self.data,blocks=[{'charts':[{'title':'x','rows':[['a',-1]]}]}]),'desktop'),ASSETS)

    def test_four_files_and_interaction(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            subprocess.run([sys.executable,SCRIPT,INPUT,'--mode','aep','--out',out],check=True)
            reports = json.loads((out/'qa/report.json').read_text(encoding='utf8'))['editions']
            self.assertEqual(len(list(out.glob('*.html'))),2)
            self.assertEqual(len(list(out.glob('*.pdf'))),2)
            for device,r in reports.items():
                self.assertFalse(r['errors'])
                with fitz.open(out/r['pdf']) as doc:
                    self.assertEqual(doc[0].rect.width>doc[0].rect.height,device=='desktop')
                    self.assertIn('零漏項',''.join(p.get_text() for p in doc))
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))
                page = browser.new_page(offline=True)
                page.goto((out/reports['desktop']['html']).as_uri())
                page.locator('th').nth(5).click()
                self.assertEqual(page.locator('tbody td').first.inner_text(),'歸檔')
                page.locator('input').fill('歸檔')
                self.assertEqual(page.locator('tbody tr:visible').count(),1)
                page.locator('h2').last.click()
                self.assertFalse(page.locator('table').is_visible())
                with fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype='pdf') as doc:
                    self.assertIn('零漏項',''.join(p.get_text() for p in doc))
                page.locator('nav a').nth(2).click()
                self.assertTrue(page.locator('table').is_visible())
                page.locator('.tools button').click()
                self.assertEqual(page.locator('tbody tr:visible').count(),3)
                browser.close()


if __name__=='__main__':
    unittest.main()
