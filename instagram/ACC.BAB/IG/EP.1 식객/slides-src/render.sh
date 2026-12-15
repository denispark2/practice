#!/bin/sh
# slides.csv를 고친 뒤 실행: sh render.sh  (macOS, 크롬 필요)
cd "$(dirname "$0")" || exit 1
python3 build.py || exit 1
CH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for i in 01 02 03 04 05 06 07 08 09; do
  "$CH" --headless=new --disable-gpu --hide-scrollbars --allow-file-access-from-files --virtual-time-budget=6000 \
    --window-size=1080,1350 --screenshot="$PWD/../slides/$i.png" "file://$PWD/$i.html" >/dev/null 2>&1
done
echo "PNG 9장 저장: ../slides/"
