"""Exercise the actual standalone HTML offline in Chromium."""
import json
import os
import tempfile
import unittest
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright

from editions import prepare
from publish import ASSETS, render


class Reader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'))

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.data = json.loads((ASSETS/'desktop-example.json').read_text(encoding='utf8'))
        self.data.update(reader_theme='paper')
        self.data['blocks'][-1]['tone']='warning'

    def open(self,device='mobile',**options):
        path = self.folder/(device+'.html')
        path.write_text(render(prepare(self.data,device),self.folder),encoding='utf8')
        width=360 if device=='mobile' else 1280
        p = self.browser.new_page(offline=True,viewport=dict(width=width,height=800),**options)
        self.addCleanup(p.close)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        self.addCleanup(lambda:self.assertEqual(errors,[]))
        p.set_default_timeout(5000)
        p.goto(path.as_uri())
        return p

    def test_themes_zoom_and_progress(self):
        p=self.open(color_scheme='dark')
        self.assertEqual(p.get_attribute('body','data-dark'),'true')
        p.click('#toggle')
        self.assertEqual(p.input_value('#theme'),'paper')
        p.select_option('#mode','light')
        backgrounds=set()
        for theme in ('paper','minimal','blueprint','financial','magazine'):
            p.select_option('#theme',theme)
            backgrounds.add(p.evaluate('getComputedStyle(document.body).backgroundColor'))
        self.assertEqual(len(backgrounds),5)
        for _ in range(4):
            p.click('#larger')
        p.reload()
        self.assertEqual(p.text_content('#reset'),'160%')
        self.assertEqual(p.get_attribute('body','data-theme'),'magazine')
        self.assertEqual(p.get_attribute('body','data-dark'),'false')
        for w in (360,390,430):
            p.set_viewport_size(dict(width=w,height=800))
            self.assertTrue(p.evaluate('document.documentElement.scrollWidth<=innerWidth'))
            self.assertTrue(p.evaluate('Array.from(document.querySelectorAll("td")).every(c=>c.scrollWidth<=c.clientWidth+1)'))
        p.evaluate('scrollTo(0,document.documentElement.scrollHeight)')
        p.wait_for_function("document.querySelector('#percent').textContent==='100%'")

    def test_mark_and_erase(self):
        p=self.open()
        p.click('#toggle')
        p.click('#annotate')
        p.evaluate("""() => {
          const s=getSelection(),r=new Range(),x=document.querySelector('.lead').firstChild;
          r.setStart(x,0);r.setEnd(x,4);s.removeAllRanges();s.addRange(r);
        }""")
        p.wait_for_function("document.querySelector('#toggle').textContent.includes('儲存標記')")
        p.click('#toggle')
        p.reload()
        self.assertEqual(p.text_content('mark'),'先改善資')
        p.click('#toggle')
        p.click('#clear')
        p.reload()
        self.assertEqual(p.locator('mark').count(),0)

    def test_print_isolation(self):
        for device in ('mobile','desktop'):
            p=self.open(device)
            self.assertEqual(p.locator('main .chapter').all_text_contents(),['01','02'])
            self.assertEqual(p.text_content('.signal'),'風險')
            def pages():
                with fitz.open(stream=p.pdf(prefer_css_page_size=True),filetype='pdf') as doc:
                    return [pg.get_pixmap().samples for pg in doc]
            before=pages()
            p.click('#toggle')
            p.select_option('#mode','dark')
            p.select_option('#theme','blueprint')
            p.click('#larger')
            self.assertEqual(before,pages())

    def test_png(self):
        for device in ('mobile','desktop'):
            p=self.open(device)
            p.click('#toggle')
            with p.expect_download() as d:
                p.click('#png')
            path=self.folder/(device+'.png')
            d.value.save_as(path)
            pix=fitz.Pixmap(str(path))
            self.assertGreater(pix.width,350)
            self.assertGreater(pix.height,300)
            self.assertGreater(len(set(pix.samples[::57])),10)

    def test_no_script(self):
        p=self.open(java_script_enabled=False)
        self.assertTrue(p.locator('h1').is_visible())
        self.assertTrue(p.locator('footer').is_visible())
        self.assertTrue(p.locator('table').first.is_visible())

    def test_semantic_notes(self):
        self.data['blocks']=[dict(note='測試文字',tone=t) for t in
            ('conclusion','fact','insight','warning','unverified','critical')]
        self.data['numbered']=False
        p=self.open()
        self.assertEqual(p.locator('.signal').all_text_contents(),
                         ['結論','已確認','分析','風險','待查證','重大異常'])
        self.data['blocks'][0]['tone']='unrecognized'
        with self.assertRaises(ValueError):
            render(self.data,self.folder)


if __name__=='__main__':
    unittest.main()
