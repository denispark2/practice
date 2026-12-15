# OAJ 시뮬레이션 — 다른 컴퓨터·계정에서 이어 하기

정리일: 2026-12-11 · 신희연

이 파일은 실행 환경 준비와 명령만 적는다. 수집 규칙·판정 기준·보고 형식은 [`../ax/oaj-simulation.md`](../ax/oaj-simulation.md)가 기준이고, 여기에 다시 적지 않는다.

## 0. 무엇이 어디에 있나

| 구분 | 위치 | GitHub |
|---|---|---|
| 실행 순서·규칙 | `신희연/ax/oaj-simulation.md` | 올라가 있음 |
| 선별 기준 | `신희연/research/blog-collection-screening.md` | 올라가 있음 |
| 수집기 | `신희연/ax/automation/collect_daily.py` (+ `storelist_places.py`, `storelist_tags.py`) | 올라가 있음 |
| 수집 결과 | `신희연/research/storelist.md`, `storelist(출처).md`, `맛집카페_블로그CCL확인_<날짜>.md` | 올라가 있음 (`store-candidates.json`은 다음 수집 때 처음 생김) |
| 실행 기록 | `신희연/research/storeresearch-record.md` 끝 `날짜별 실행 기록` | 올라가 있음 |
| 앱 데이터 생성 | `신희연/project/oaj-simulation/build_data.py`, `신희연/project/tour-app/build_data.py`, `신희연/project/oaj-simulation/export_after_visit.py` | 올라가 있음 |
| 실행 폴더 `신희연/ax/automation/runs/` | 원문 URL·CCL 사진이 들어 있음 | **올리지 않음** (`.gitignore`) |
| 제외 이력 `신희연/research/collection-exclusions.json` | 원문 URL이 들어 있음 | **올리지 않음** |
| NCP 키 | 각 컴퓨터의 키체인 | **올리지 않음** |

`collection-exclusions.json`은 원래 컴퓨터에만 있다. 새 컴퓨터에서는 이 파일 없이도 수집기가 돌아가고(2026-12-11 수정), storelist·출처·실행 기록의 URL과 대조해 중복을 거른다. 다만 대조할 URL이 2,021개에서 1,260개로 줄어(2026-12-11 확인), 예전에 뺀 원문 761개가 다시 후보로 검토될 수 있다. 같은 결과를 원하면 이 파일을 GitHub이 아닌 방법(USB, 개인 클라우드 등)으로 새 컴퓨터의 같은 경로에 복사한다.

## 1. 새 컴퓨터 준비 (한 번만)

1. 저장소 받기

   ```bash
   git clone https://github.com/starlike2you/ADS_team4.git
   ```

2. Python 3 (표준 라이브러리만 씀, 따로 설치할 패키지 없음)
3. Node.js (앱 테스트용). 없으면 `brew install node`
4. NCP 키를 키체인에 저장. 키는 NCP 콘솔 → NAVER API HUB → Application `placelist`에서 본인이 직접 확인한다. **채팅·파일·로그에 붙여 넣지 않는다.**

   ```bash
   security add-generic-password -a "$USER" -s oaj-ncp-client-id -U -w
   ```

   ```bash
   security add-generic-password -a "$USER" -s oaj-ncp-client-secret -U -w
   ```

   터미널 숨김 입력이 계속 "passwords don't match"로 실패하면, 숨김 입력 창으로 넣는다(2026-12-10 이 방법으로 저장함).

   ```bash
   for svc in oaj-ncp-client-id oaj-ncp-client-secret; do v=$(osascript -e "text returned of (display dialog \"$svc 붙여 넣기 (키체인에만 저장)\" default answer \"\" with hidden answer)") || continue; v=$(printf '%s' "$v" | tr -d '[:space:]'); security add-generic-password -a "$USER" -s "$svc" -U -w "$v" >/dev/null && echo "$svc: saved (${#v} chars)"; unset v; done
   ```

   macOS가 아닌 컴퓨터에서는 키체인 대신 환경 변수 `OAJ_NCP_ID`, `OAJ_NCP_SECRET`에 넣고, 아래 2절의 키 읽기 부분만 바꾼다.

## 2. 한 번 실행하기

저장소 맨 위 폴더에서 실행한다. `D`는 수집할 게시일(보통 어제, Asia/Seoul), `RUN`은 실행 폴더다.

```bash
git pull --rebase
```

**① 수집** — 키는 키체인에서 읽어 수집기에 바로 넘긴다(화면·파일에 남지 않음).

```bash
D=2026-12-10; RUN=신희연/ax/automation/runs/$D-daily; python3 -c 'import json,subprocess as s,os; g=lambda n:s.run(["security","find-generic-password","-a",os.environ["USER"],"-s",n,"-w"],capture_output=True,text=True,check=True).stdout.strip(); print(json.dumps({"client_id":g("oaj-ncp-client-id"),"client_secret":g("oaj-ncp-client-secret")}))' | python3 신희연/ax/automation/collect_daily.py collect --date $D --run-dir $RUN
```

환경 변수를 쓰는 경우 앞부분만 바꾼다.

```bash
python3 -c 'import json,os; print(json.dumps({"client_id":os.environ["OAJ_NCP_ID"],"client_secret":os.environ["OAJ_NCP_SECRET"]}))' | python3 신희연/ax/automation/collect_daily.py collect --date $D --run-dir $RUN
```

호출 상한 옵션: `--daily-calls 30`(A 일반 검색어), `--store-calls 108`(A 가게 이름), `--gap-calls 60`(B 태그 보강). 실행 전에 NCP 콘솔에서 블로그 검색 사용량이 무료 한도 안인지 확인한다(12/10 확인: 하루 25,000회, 월 775,000회 무료).

**② 기록** — storelist·출처·CCL 목록·후보 파일·장소 표를 갱신한다.

```bash
python3 신희연/ax/automation/collect_daily.py write --run-dir $RUN
```

**③ 1차 커밋·푸시 → 실행 폴더 삭제** — 바뀐 research 파일만 올린다. `runs/`와 `collection-exclusions.json`은 올리지 않는다. 푸시를 확인한 뒤 `rm -rf $RUN`으로 실행 폴더를 지운다(로컬에 수집 데이터를 남기지 않음, 2026-12-09 사용자 지정).

**④ 앱 데이터 재생성**

```bash
python3 신희연/project/oaj-simulation/build_data.py
```

```bash
python3 신희연/project/tour-app/build_data.py
```

```bash
python3 신희연/project/oaj-simulation/export_after_visit.py
```

**⑤ 테스트**

```bash
python3 -m unittest discover -s 신희연/ax/automation/tests
```

```bash
python3 -m unittest discover -s 신희연/project/tour-app/tests -p 'test_*.py'
```

```bash
node --test 신희연/project/oaj-simulation/tests/tour.test.cjs
```

```bash
node --test 신희연/project/tour-app/tests/recommendation.test.cjs
```

**⑥ 실행 기록 추가 → 2차 커밋·푸시** — `storeresearch-record.md` 끝에 날짜·통과 수·호출 수·제외 사유를 적고, Data.gs와 함께 올린다.

## 3. Apps Script 배포 (요청할 때만)

- 프로젝트: Google Apps Script "OAJ 시뮬레이션" (배포 계정으로 로그인해야 열림)
- `신희연/project/oaj-simulation/appscript/`의 파일(Code.gs·Tour.gs·Data.gs·Index.html·AfterVisit.html)을 편집기에 같은 이름으로 붙여 넣는다.
- 배포 → 배포 관리 → 연필 → 새 버전 → 배포. 같은 웹앱 주소가 유지된다.
- 배포 후 공개 링크와 `?screen=after-visit`가 열리는지 확인하고, 버전 번호를 `신희연/project/oaj-simulation/README.md`와 실행 기록에 적는다. 마지막 배포는 버전 15(2026-12-10)다.
- 다른 계정에서는 이 프로젝트의 편집 권한이 없으면 배포할 수 없다. 편집 권한은 프로젝트 소유 계정에서 공유해야 한다(미정).

## 4. 다른 계정의 Claude에게 줄 지시

Claude의 개인 기억은 컴퓨터·계정마다 따로라서 옮겨지지 않는다. 새 환경에서는 처음에 아래 문장을 붙여 넣는다.

> "OAJ 시뮬레이션"이라고 하면 `신희연/research/oaj-simulation-workflow.md`와 `신희연/ax/oaj-simulation.md`를 먼저 읽고 그 순서대로 실행해 줘. 작일 게시 블로그를 A(전일)·B(태그 보강) 각각 100건 목표로 수집해서 `storelist.md` 표 맨 아래에 중복 없이 추가하고, 커밋·푸시한 뒤 그 실행의 `runs/` 폴더를 지워. 다음에 Data.gs를 다시 만들고 테스트한 뒤 다시 푸시해. 키는 출력하지 말고, `runs/`·`collection-exclusions.json`·다른 팀원 파일은 올리지 마. 유료 전환이 필요하면 멈추고 알려 줘. 누락 날짜 보충과 Apps Script 배포는 내가 요청할 때만 해.
