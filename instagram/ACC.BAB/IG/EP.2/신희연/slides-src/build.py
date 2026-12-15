"""EP.2 신희연 국물 캐러셀 — 슬라이드 HTML 생성 (1080x1350, 7장)

글자 고치기: slides.csv의 '내용' 칸만 고친다 (CSV UTF-8로 저장)
실행: sh render.sh → 01~07.html을 만들고 ../slides/에 PNG로 저장
사진: ../photos/ (모두 직접 촬영)
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = '../photos/'

with open(HERE / 'slides.csv', encoding='utf-8-sig', newline='') as f:
    T = {(r['장'].strip().zfill(2), r['항목'].strip()): (r['내용'] or '').strip() for r in csv.DictReader(f)}

def t(s, k):
    return T.get((s, k), '')

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap');
:root{--navy:#082E73;--blue:#105AFB;--sky:#A4C1F9;--ink:#151922}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden;background:#000}
body{font-family:'Noto Sans KR',sans-serif;color:#fff;letter-spacing:-0.015em}
.s{position:relative;width:1080px;height:1350px;overflow:hidden}
.ph{position:absolute;inset:0;background-size:cover;background-position:center}
.fadeB{position:absolute;left:0;right:0;bottom:0;height:640px;background:linear-gradient(to bottom,rgba(0,0,0,0),rgba(0,0,0,.4) 55%,rgba(0,0,0,.7))}
.title{position:absolute;left:60px;width:960px;font:700 75px/1.36 'Noto Sans KR';letter-spacing:-0.07em;white-space:nowrap}
.label{position:absolute;left:0;right:0;bottom:52px;text-align:center;font:700 17px 'Noto Sans KR';letter-spacing:.1em;opacity:.9}
.src{position:absolute;right:47px;top:39px;font:700 17px/1.4 'Noto Sans KR';letter-spacing:-0.08em;text-align:right}
.stop{position:absolute;left:0;right:0;bottom:110px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:14px}
.num{width:58px;height:58px;border-radius:50%;background:#fff;color:var(--ink);font:900 30px/58px 'Noto Sans KR'}
.name{font:700 66px/1.2 'Noto Sans KR';letter-spacing:-0.03em}
.desc{font:400 34px/1.6 'Noto Sans KR';letter-spacing:-0.02em;opacity:.95}
.walk{font:500 26px 'Noto Sans KR';color:#E3E8F2}
.tag{position:absolute;display:flex;flex-direction:column;gap:8px}
.tag .sw{display:flex;gap:6px}.tag .sw i{width:36px;height:36px;border:3px solid #fff;display:block}
.tag .lb{background:#fff;color:var(--ink);border:2px solid var(--ink);font:500 26px 'Noto Sans KR';padding:10px 18px;letter-spacing:-0.02em;white-space:nowrap}
.panel{position:absolute;inset:0;background:linear-gradient(160deg,#0b3a8c,#082E73 55%,#061f4f)}
.center{position:absolute;left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:22px}
.eyebrow{font:500 32px 'Noto Sans KR';color:var(--sky)}
.big{font:900 92px/1.2 'Noto Sans KR';letter-spacing:-0.05em}
.line{width:80px;height:4px;background:var(--sky);margin:10px 0}
.info{font:500 34px/1.6 'Noto Sans KR'}
.small{font:400 28px 'Noto Sans KR';color:#C9D6F2}
"""

SW = '<div class="sw"><i style="background:#082E73"></i><i style="background:#105AFB"></i><i style="background:#A4C1F9"></i></div>'

def page(body):
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="s">{body}</div></body></html>'

slides = {}
slides['01'] = page(f"""<div class="ph" style="background-image:url({P}{t('01','사진')})"></div><div class="fadeB"></div>
<div class="title" style="bottom:168px">{t('01','제목 1줄')}<br>{t('01','제목 2줄')}</div>
<div class="label">{t('01','라벨')}</div>""")

# 02 노마드 — EP.1 식객 장처럼 포스터를 흐리게 깔고 가운데에 포스터 원본
POSTER = t('02', '포스터')
slides['02'] = page(f"""<div class="ph" style="background-image:url({P}{POSTER});filter:blur(28px) brightness(.55);transform:scale(1.15)"></div>
<div class="src">{t('02','출처')}</div>
<img src="{P}{POSTER}" style="position:absolute;left:50%;top:110px;transform:translateX(-50%);width:540px;box-shadow:0 24px 60px rgba(0,0,0,.5)">
<div class="stop" style="bottom:90px;gap:12px"><div class="eyebrow">{t('02','위 문구')}</div>
<div class="desc">{t('02','설명 1줄')} {t('02','설명 2줄')}</div>
<div class="walk">{t('02','정보')} · {t('02','기간')}</div></div>""")

# 장소 장: 사진 위 이름표 위치(가로, 세로)는 사진마다 음식이 있는 곳에 맞춤
TAG_POS = {'S1': (640, 700), 'S2': (90, 230), 'S3': (560, 520), 'S4': (520, 300)}
for i, s in enumerate(['S1', 'S2', 'S3', 'S4']):
    x, y = TAG_POS[s]
    slides[f'{i + 3:02d}'] = page(f"""<div class="ph" style="background-image:url({P}{t(s,'사진')})"></div><div class="fadeB"></div>
<div class="tag" style="left:{x}px;top:{y}px">{SW}<div class="lb">{t(s,'태그')}</div></div>
<div class="stop"><div class="num">{i + 1}</div><div class="name">{t(s,'장소')}</div><div class="desc">{t(s,'설명')}</div><div class="walk">{t(s,'도보')}</div></div>""")

# 07 마지막 — EP.1 마지막 장처럼 포스터 배경 + 어두운 막
slides['07'] = page(f"""<div class="ph" style="background-image:url({P}{POSTER});filter:blur(6px);transform:scale(1.05)"></div><div style="position:absolute;inset:0;background:rgba(18,22,32,.78)"></div>
<div class="center"><div class="big" style="font-size:80px">{t('07','제목 1줄')}<br>{t('07','제목 2줄')}</div><div class="line"></div>
<div class="info">{t('07','행동 1줄')}<br>{t('07','행동 2줄')}</div><div class="small" style="margin-top:24px">{t('07','안내')}</div></div>""")

for k, html in slides.items():
    (HERE / f'{k}.html').write_text(html, encoding='utf-8')
print('HTML', len(slides), '장')
