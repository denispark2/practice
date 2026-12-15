#!/bin/zsh
set -eu
workflow_dir="$(cd -- "$(dirname -- "$0")" && pwd -P)"
python3 - "$workflow_dir" <<'PY' | ego-browser nodejs
import sys,json
from pathlib import Path
base=Path(sys.argv[1])
print('const task=await taskSpace("ACC 주간 검색·취향 검토");')
print('const {run}=await import('+json.dumps((base/'collect-browser.mjs').as_uri())+');')
print('const result=await run(task,'+json.dumps(str(base))+');')
print('if(result.code!==0)throw Error("중단: 실행 기록의 stopped.json을 확인하세요. 자동 재시도하지 않습니다.");')
print('await task.finish({keep:[]});')
PY
