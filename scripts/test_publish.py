"""Offline regression checks. Run with python scripts/test_publish.py."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
import fitz
from publish import render, ASSETS


class Publishing(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ASSETS/'example.json').read_text(encoding='utf8'))

    def test_rejections(self):
        for b in [{'image':'../other.png'}, {'table':[['a']*4,['b']*4]}, '錯誤來源 [2]']:
            with self.assertRaises(ValueError):
                render(dict(self.data,blocks=[b]),ASSETS)
        self.data['sources'][0]['url']='javascript:alert(1)'
        with self.assertRaises(ValueError):
            render(self.data,ASSETS)

    def test_escaping(self):
        self.assertIn('&lt;script&gt;',render(dict(self.data,title='<script>'),ASSETS))

    def test_all_styles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            art = fitz.open()
            sheet = art.new_page(width=240,height=90)
            sheet.draw_rect((10,10,230,80),fill=(.1,.4,.5))
            sheet.get_pixmap().save(str(root/'fig.png'))
            self.data['sources'][0]['url']='https://example.org/'
            self.data['blocks'].extend([
                {'image':'fig.png','alt':'色塊','caption':'圖一　離線測試 [1]'},
                {'quote':'先決定讀者使用的螢幕。','by':'排版示例'},
                {'steps':['檢查文字','確認圖說']},
                {'table':[['序號','文字']]+[[str(i),'分頁測試'] for i in range(30)]}])
            for theme in ('technical','magazine','brief','editorial'):
                with self.subTest(theme=theme):
                    self.data['style']=theme
                    src=root/'input.json'
                    src.write_text(json.dumps(self.data),encoding='utf8')
                    out=root/theme
                    subprocess.run([sys.executable,str(Path(__file__).with_name('publish.py')),str(src),'--out',str(out)],check=True)
                    with fitz.open(out/'article.pdf') as doc:
                        self.assertTrue(any(p.get_images() for p in doc))
                        self.assertGreater(len(doc),3)
                        self.assertTrue(any(l.get('uri')=='https://example.org/' for p in doc for l in p.get_links()))


if __name__=='__main__':
    unittest.main()
