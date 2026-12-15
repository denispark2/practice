#!/bin/zsh
# 매일 실행: ego-browser로 네이버 블로그 통계 수집 → 입력 파일 채우기 → blog-insight.md · sheet-일별노출.tsv 갱신
set -e
DIR="${0:A:h}"
ego-browser nodejs < "$DIR/collect_naver_stats.mjs"
python3 "$DIR/update_blog_insight.py" --ingest
