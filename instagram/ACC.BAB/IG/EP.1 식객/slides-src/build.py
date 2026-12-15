"""EP.1 식객 코스 캐러셀 — 슬라이드 HTML 생성 (1080x1350)

글자 고치기: slides.csv의 '내용' 칸만 고친다 (엑셀·구글시트·넘버스 가능, 저장은 CSV UTF-8)
실행: sh render.sh  → slides.csv를 읽어 01.html … 08.html을 만들고 ../slides/에 PNG로 저장
누끼: ../cutouts/ (cutout.swift, macOS Vision으로 기기 안에서 배경 제거)
도보: 카카오맵 도보 길찾기, 출발 'ACC 어린이문화원'(식객 전시관), 2026-12-08 확인
지도: 카카오맵 화면을 보고 큰길·순서만 옮겨 그린 약도 (축척 정확하지 않음)
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = '../photos/'
C = '../cutouts/'

with open(HERE / 'slides.csv', encoding='utf-8-sig', newline='') as f:
    T = {(r['장'].strip().zfill(2), r['항목'].strip()): (r['내용'] or '').strip() for r in csv.DictReader(f)}

def t(slide, key):
    return T.get((slide, key), '')

def photo_ok(name):
    return bool(name) and (HERE.parent / 'photos' / name).exists()

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap');
:root{--navy:#082E73;--blue:#105AFB;--sky:#A4C1F9;--ink:#151922;--warn:#FFD54A}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden;background:#000}
body{font-family:'Noto Sans KR',sans-serif;color:#fff;letter-spacing:-0.015em}
.s{position:relative;width:1080px;height:1350px;overflow:hidden;background:#C9CED8}
.ph{position:absolute;inset:0;background-size:cover;background-position:center}
.ph.empty{background:#C9CED8;display:flex;align-items:center;justify-content:center;color:#5A6170;font:500 30px 'Noto Sans KR'}
.fadeB{position:absolute;left:0;right:0;bottom:0;height:620px;background:linear-gradient(to bottom,rgba(0,0,0,0),rgba(0,0,0,.35) 55%,rgba(0,0,0,.62))}
.title{position:absolute;left:60px;width:960px;font:700 67px/1.36 'Noto Sans KR';letter-spacing:-0.07em;white-space:nowrap}
.label{position:absolute;left:0;right:0;bottom:52px;text-align:center;font:700 17px 'Noto Sans KR';letter-spacing:.1em;opacity:.9}
.stop{position:absolute;left:0;right:0;bottom:110px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:14px}
.num{width:58px;height:58px;border-radius:50%;background:#fff;color:var(--ink);font:900 30px/58px 'Noto Sans KR'}
.name{font:700 66px/1.2 'Noto Sans KR';letter-spacing:-0.03em}
.desc{font:400 34px/1.6 'Noto Sans KR';letter-spacing:-0.02em;opacity:.95}
.walk{font:500 26px 'Noto Sans KR';color:#E3E8F2;opacity:.9}
.walk b.todo{color:var(--warn)}
.tag{position:absolute;display:flex;flex-direction:column;gap:8px}
.tag .sw{display:flex;gap:6px}.tag .sw i{width:36px;height:36px;border:3px solid #fff;display:block}
.tag .lb{background:#fff;color:var(--ink);border:2px solid var(--ink);font:500 26px 'Noto Sans KR';padding:10px 18px;letter-spacing:-0.02em;white-space:nowrap}
.cut{position:absolute;filter:drop-shadow(0 22px 30px rgba(0,0,0,.45))}
"""

def page(body):
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="s">{body}</div></body></html>'

def tag(x, y, text, sw=True):
    if not text:
        return ''
    s = '<div class="sw"><i style="background:#082E73"></i><i style="background:#105AFB"></i><i style="background:#A4C1F9"></i></div>' if sw else ''
    return f'<div class="tag" style="left:{x}px;top:{y}px">{s}<div class="lb">{text}</div></div>'

STOPS = []
for i, sl in enumerate(['S1', 'S2', 'S3', 'S4', 'S5']):
    STOPS.append(dict(n=i + 1, name=t(sl, '장소'), kind=t(sl, '구분'), stay=t(sl, '머무는 시간'),
                      walk=t(sl, '도보').replace('○분', '<b class="todo">○분</b>'),
                      desc=t(sl, '설명 1줄') + '<br>' + t(sl, '설명 2줄'),
                      photo=t(sl, '사진') if photo_ok(t(sl, '사진')) else None, hint=t(sl, '사진 없을 때 안내'), tag=t(sl, '태그')))

slides = {}

# 01 표지 — Figma 표지와 같은 구성 (제목 2줄 + 맨 아래 라벨)
slides['01'] = page(f"""
<div class="ph" style="background-image:url({P}{t('01','사진')});background-position:center 70%"></div><div class="fadeB"></div>
<div class="title" style="bottom:168px">{t('01','제목 1줄')}<br>{t('01','제목 2줄')}</div>
<div class="label">{t('01','라벨')}</div>""")

# 02 코스 지도 — 배경(포스터) 어둡게 + 목록 + 누끼 + 약도
bg = t('02', '배경 사진')
bg_html = (f'<div class="ph" style="background-image:url({P}{bg})"></div><div style="position:absolute;inset:0;background:rgba(18,22,32,.62)"></div>'
           if photo_ok(bg) else '<div style="position:absolute;inset:0;background:linear-gradient(160deg,#2a3142,#161a24)"></div>')
items = ''.join(f'<li><span class="d"></span><b>{s["name"]}</b><em>| {s["kind"]} · {s["stay"]}</em></li>' for s in STOPS)
# 카카오맵 화면에서 옮긴 위치 (1080x1350 좌표): 1 ACC 어린이문화원, 2 아라타, 3 여행자의 ZIP, 4 비미
# 5 여덟번째파장하우스 (장동로 23-59, 카카오맵 위치를 보고 옮김)
PTS = {1: (470, 1240), 2: (640, 688), 3: (896, 853), 4: (966, 522), 5: (790, 935)}
roads = [  # 큰길 (약도)
    [(584, 1340), (586, 1180), (592, 880), (712, 756), (746, 592), (770, 470)],
    [(380, 900), (592, 880), (760, 830), (896, 853), (1060, 900)],
    [(560, 680), (650, 661), (818, 637), (1060, 560)],
    [(840, 470), (812, 605), (800, 707), (764, 899), (720, 1100)],
    [(390, 1160), (586, 1180), (760, 1200), (1060, 1170)],
]
route = [(470, 1240), (586, 1180), (592, 880), (712, 756), (640, 688), (712, 756), (760, 830), (896, 853), (760, 830), (800, 707), (812, 605), (966, 522), (812, 605), (800, 707), (764, 899), (790, 935)]
pl = lambda pts: ' '.join(f'{x},{y}' for x, y in pts)
road_svg = ''.join(f'<polyline points="{pl(r)}" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" opacity=".9"/>' for r in roads)
dot_svg = ''.join(f'<circle cx="{x}" cy="{y}" r="24" fill="#151922" stroke="#fff" stroke-width="4"/><text x="{x}" y="{y + 10}" text-anchor="middle" font-family="Noto Sans KR" font-weight="900" font-size="26" fill="#fff">{n}</text>' for n, (x, y) in PTS.items())
slides['02'] = page(f"""
<style>ul{{position:absolute;left:60px;top:300px;list-style:none;display:flex;flex-direction:column;gap:40px}}
li{{display:flex;align-items:center;gap:20px;font:500 36px 'Noto Sans KR';letter-spacing:-0.02em}} li b{{font-weight:500}} li em{{font:400 25px 'Noto Sans KR';font-style:normal;opacity:.85}}
.d{{width:12px;height:12px;border-radius:50%;background:#fff;flex:none}} .rail{{position:absolute;left:65px;top:318px;height:300px;border-left:2px dotted rgba(255,255,255,.55)}}</style>
{bg_html}
<div style="position:absolute;left:60px;top:110px;font:700 34px 'Noto Sans KR';letter-spacing:-0.02em">{t('02','윗줄')}</div>
<div style="position:absolute;left:60px;top:160px;font:700 58px 'Noto Sans KR';letter-spacing:-0.03em">{t('02','제목')}</div>
<div class="rail"></div><ul>{items}</ul>
<svg width="1080" height="1350" style="position:absolute;inset:0">
 <path d="M400 1350 L380 900 C 420 720, 520 600, 700 520 L 860 440 L 1080 430 L 1080 1350 Z" fill="#D9DDE4" opacity=".93"/>
 {road_svg}
 <polyline points="{pl(route)}" fill="none" stroke="#151922" stroke-width="5" stroke-dasharray="2 12" stroke-linecap="round" stroke-linejoin="round"/>
 {dot_svg}
</svg>
<img class="cut" src="{C}arata-1-1.png" style="width:360px;right:30px;top:270px">
<img class="cut" src="{C}bimi-2-1.png" style="width:300px;right:360px;top:560px">
<img class="cut" src="{C}bimi-1-1.png" style="width:300px;left:40px;top:860px">
""")

# 장소 장: 03 식객 · 04 아라타 · 05 여행자의 ZIP · 06 비미 · (07 비미 쇼케이스) · 08 여덟번째파장하우스
STOP_SLIDE = {1: '03', 2: '04', 3: '05', 4: '06', 5: '08'}
for s in STOPS:
    if s['photo'] and 'poster' in s['photo']:  # 포스터는 해상도가 낮아 흐린 배경 + 가운데 원본으로 놓는다
        ph = (f'<div class="ph" style="background-image:url({P}{s["photo"]});filter:blur(28px) brightness(.7);transform:scale(1.15)"></div>'
              f'<img src="{P}{s["photo"]}" style="position:absolute;left:290px;top:110px;width:500px;box-shadow:0 24px 50px rgba(0,0,0,.45)">')
    elif s['photo']:
        ph = f'<div class="ph" style="background-image:url({P}{s["photo"]})"></div>'
    else:
        ph = f'<div class="ph empty">{s["hint"]}</div>'
    if s['n'] == 2:
        extra = tag(560, 120, s['tag'])
    elif s['n'] == 4:
        extra = f'<img class="cut" src="{C}bimi-1-1.png" style="width:330px;left:50px;top:110px">' + tag(560, 420, s['tag'])
    else:
        extra = tag(90, 120, s['tag'])
    slides[STOP_SLIDE[s['n']]] = page(f"""{ph}<div class="fadeB"></div>{extra}
<div class="stop"><div class="num">{s['n']}</div><div class="name">{s['name']}</div><div class="desc">{s['desc']}</div><div class="walk">↳ {s['walk']}</div></div>""")

# 07 비미 쇼케이스
slides['07'] = page(f"""
<div class="ph" style="background-image:url({P}{t('쇼케이스','사진')})"></div><div class="fadeB" style="height:440px"></div>
{tag(90, 360, t('쇼케이스','태그 1'))}{tag(250, 880, t('쇼케이스','태그 2'), sw=False)}{tag(700, 1080, t('쇼케이스','태그 3'), sw=False)}
<div style="position:absolute;left:60px;bottom:110px;font:700 58px/1.36 'Noto Sans KR';letter-spacing:-0.03em">{t('쇼케이스','제목 1줄')}<br>{t('쇼케이스','제목 2줄')}</div>""")

# 09 마지막 장
slides['09'] = page(f"""
<style>.s{{background:var(--navy)}}</style>
<div class="ph" style="background-image:url({P}{t('02','배경 사진')})"></div><div style="position:absolute;inset:0;background:rgba(18,22,32,.74)"></div>
<div style="position:absolute;left:96px;top:150px;font:900 120px 'Noto Sans KR';letter-spacing:-0.03em">acc.bab</div>
<div style="position:absolute;left:96px;top:420px;width:888px;font:700 60px/1.38 'Noto Sans KR';letter-spacing:-0.03em">{t('마지막','가치 제안 1줄')}<br>{t('마지막','가치 제안 2줄')}<br>{t('마지막','가치 제안 3줄')}</div>
<div style="position:absolute;left:96px;top:900px;background:var(--blue);border-radius:999px;padding:26px 48px;font:700 36px 'Noto Sans KR';letter-spacing:-0.015em">{t('마지막','버튼')}</div>
<div style="position:absolute;left:96px;bottom:110px;font:500 30px 'Noto Sans KR';color:var(--sky);letter-spacing:-0.015em">{t('마지막','보조 문구')}</div>""")

for k, html in slides.items():
    (HERE / f'{k}.html').write_text(html, encoding='utf-8')
print('slides', sorted(slides))
