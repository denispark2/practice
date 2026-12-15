"""관람 후 추천만 담은 독립 Apps Script 파일을 만든다. 전시 추천 코드는 내보내지 않는다."""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SRC = HERE / 'appscript'
OUT = HERE / 'after-visit'


def main():
    OUT.mkdir(exist_ok=True)
    code = (SRC / 'Code.gs').read_text()
    web = code[code.index('function doGet('):code.index('/** 설문 →')]
    web = web.replace("var file=p.screen==='after-visit'?'AfterVisit':'Index';", "var file='Index';")
    helper = code[code.index('function key_()'):]
    constants = "var TMAP = 'https://apis.openapi.sk.com/tmap';\nvar Q = { '문화창조원': '국립아시아문화전당 문화창조원', '박물관': '국립아시아문화전당 아시아문화박물관', '어린이문화원': '국립아시아문화전당 어린이문화원' };\n"
    (OUT / 'Code.gs').write_text('/** 관람 후 추천 전용 서버. export_after_visit.py로 생성. */\n'+constants+web+helper)
    for f in ['Tour.gs', 'Data.gs']:
        (OUT / f).write_bytes((SRC / f).read_bytes())
    html = (SRC / 'Index.html').read_text()
    head = html[:html.index('<div class="ph">')]
    body = html[html.index(' <!-- 3. 관람 끝나고 어디 갈까? -->'):html.index('<script>')]
    body = body.replace('<div id="s3" hidden>', '<div id="s3">')
    body = body.replace('<button class="back" onclick="show(2)">‹ 전시 추천으로</button>', '''<div id="companionFallback" hidden><div class="q">누구와 왔어요?</div><div class="chips" data-companion><button data-v="혼자">혼자</button><button data-v="친구·커플">친구·커플</button><button data-v="가족">가족</button></div></div>''')
    script = re.search(r'<script>(.*?)</script>', html, re.S).group(1)
    context = script[:script.index('var L=')]
    behavior = script[script.index('function esc('):]
    behavior = re.sub(r'^function toStores\(\).*\n', '', behavior, flags=re.M)
    behavior += '''\ndocument.querySelector('[data-companion]').addEventListener('click',function(e){var b=e.target.closest('button');if(b){setVisitContext({who:b.dataset.v});clearTour();}});\n'''
    result = head + '<div class="ph"><div class="hd"><div class="brand">OUR ACC JOURNEY</div><h1 id="title">관람 끝나고 어디 갈까?</h1></div>\n' + body + '<script>\n' + context + behavior + '</script>\n</body></html>\n'
    (OUT / 'Index.html').write_text(result)
    (SRC / 'AfterVisit.html').write_text(result)
    print('after-visit: Code.gs, Tour.gs, Data.gs, Index.html (전시 추천 구현 제외)')


if __name__ == '__main__':
    main()
