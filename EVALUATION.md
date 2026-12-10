# QNX RT-Guard — 독립 평가 (Independent Evaluation)

- **평가자:** 제출물을 만들지 않은 독립 평가자. 심사위원 관점, 바이어스 없이 엄격 평가.
- **평가 시점 (스냅샷):** 2026-12-11 01:47–01:55 KST. **2차 개발이 병렬로 진행 중이므로 이 보고서는 해당 시점 스냅샷이며, 이후 변경분은 반영하지 않는다.**
- **마감:** 2026-12-16 04:00 KST (RESEARCH.md 기준, 공식 2026-12-15 14:00 EST). 평가 시점 기준 남은 시간 약 4일 2시간.
- **대상:** `~/workspace/hackathons/qnx/` — README.md, RESEARCH.md, `qrtguard/` (Python 호스트 도구), `target/rt_watchdog.c` + `target/qnx-demo.build`, `tests/test_qrtguard.py`, `docs/CODELAB.md`, `docs/TRACE_FORMAT.md`, `examples/trace-demo.csv`, `report.html`, LICENSE (MIT).
- **평가 방법:** 주장 인용이 아니라 직접 실행·확인. 테스트 스위트 실행, CLI 4개 명령 직접 실행, HTML 리포트 재생성(`/tmp`에만 출력), Linux gcc 스모크 빌드·실행, 소스 전수 대조, README 재현 경로 추적. 코드는 고치지 않았고, 계정 생성·제출·결제는 하지 않았다.

---

## 1. 직접 검증 결과 (재현 기록)

### 1.1 테스트 스위트 — 통과, 단 커버리지 약함

```text
$ python3 -m unittest discover -s tests -v
Ran 9 tests in 0.476s — OK (9/9, Python 3.12.3)
```

1차 보고의 "9/9 통과"는 **사실이다.** 다만 테스트 자체가 약하다:

- `test_inversion_detected_and_bounded_by_inheritance`는 ON+OFF 합쳐서 역전이 1건이라도 있으면 통과하고, ON이 bounded / OFF가 unbounded라는 핵심 대비를 단언하지 않는다. 데모의 존재 이유가 되는 명제가 테스트로 고정돼 있지 않다.
- 데모 수치(역전 4건, 1050–1650 us)를 단언하는 테스트가 없다. 시뮬레이터가 나중에 바뀌어 수치가 달라져도 테스트는 그대로 통과한다.

### 1.2 호스트 도구 CLI — 전부 동작, 수치 재현됨

| 명령 | 직접 실행 결과 |
|---|---|
| `python3 -m qrtguard demo` | WARN — inversions 4건 (1650/1050/1050/1650 us, bounded), deadline miss 0, control max response 2650 us. README 표와 **일치**. 종료 코드 **1** (아래 §3.1 참조) |
| `python3 -m qrtguard demo --no-inheritance` | FAIL — critical real-time violation, inversions 4건 전부 1650 us unbounded. README 표와 **일치**. 종료 코드 1 |
| `python3 -m qrtguard check-trace examples/trace-demo.csv` | PASS — within real-time budget, (no findings), 113 events, 19,350 us. **그러나 이 PASS는 무의미하다 (§3.2)** |
| `python3 -m qrtguard check-buildfile target/qnx-demo.build` | OK, `qnx_version_mentioned: True, target_mentioned: 'QEMU'` |
| `python3 -m qrtguard report --out /tmp/rtguard-report-test.html` | 생성됨 (3.4K), verdict WARN. 기존 `report.html`과 내용·크기 동일 — 커밋된 리포트는 최신 데모와 일치한다 |

### 1.3 Linux 스모크 빌드 — 동작, 단 QNX 증거가 아님

```text
$ gcc -I target -o /tmp/rt_watchdog_linux target/rt_watchdog.c -lpthread
$ timeout 10 /tmp/rt_watchdog_linux
control: done / logger: done
sensor: 200 samples, max jitter 57761794 ns
rt_watchdog: max sensor jitter 57761794 ns (QNX target: see README)
```

- 컴파일·실행은 된다. 그러나 이번 실행 지터는 **57.7 ms**로, RESEARCH.md가 인용한 "~72 ms"와 다르다. 실행마다 달라지는 Linux 스케줄링 수치이며, README/RESEARCH가 "Linux 수치는 QNX 수치가 아니다, 인용 금지"라고 명시한 것은 정확하고 정직하다. 이 수치를 데모 영상이나 제출 설명에 쓰면 안 된다.

### 1.4 QNX 검증 — 불가능함을 확인 (미검증, 미확인 아님)

- `which qcc mkqnximage` → 없음. `~/qnx800` → 없음. 이 VM에는 QNX SDP 8.0이 없다.
- 따라서 `qcc` 컴파일, `mkqnximage`, QEMU 부팅·실행은 **이 평가에서 검증 불가**이며, 제출물 내부에서도 미검증으로 명시돼 있다. README·RESEARCH·C 파일 헤더·buildfile·CODELAB 모두 이 점을 숨기지 않는다. 정직성은 높으나, 심사 통과 여부에는 직접 타격이다 (아래 §5).

---

## 2. 공식 심사 기준별 채점 (RESEARCH.md §1 인용, 각 10점)

공식 기준 4개는 동일 가중치라고 RESEARCH.md에 기록돼 있다 (Technological Implementation / Design / Potential Impact / Innovation & AI Creativity).

| 공식 기준 | 점수 | 근거 |
|---|---|---|
| Technological Implementation — 얼마나 잘 만들었고 QNX 8.0을 얼마나 효과적으로 쓰는가. 실제로 빌드·동작하는 non-trivial 구현인가 | **4/10** | 호스트 도구는 실제로 동작하는 non-trivial 구현이다 (시뮬레이터·파서·분석·리포트). 그러나 QNX 타깃 측은 컴파일조차 검증되지 않았고, 더 심각하게 **메시지 패싱이 실제로 구현돼 있지 않다 (§3.3)**. 심사위원이 "QNX 8.0용으로 빌드·동작"을 본다면 이 항목이 가장 취약하다 |
| Design — 기술 PoC가 아닌 완전하고 일관된 제품 경험인가 | **7/10** | CLI 4개 명령 + HTML 리포트 + Codelab + 트레이스 형식 문서까지 일관된 제품 형태를 갖췄다. README의 Quick start가 그대로 동작한다. 다만 HTML 리포트는 평범한 표 수준이고, `check-trace` 데모 경로가 비어 있다 (§3.2) |
| Potential Impact — QNX가 serving하는 시장의 실제 문제를 구체적으로 푸는가 | **7/10** | 문제 자체는 실제다 (데드라인·우선순위 역전은 QNX 개발자의 실제 고통, 인퓨전 펌프 서사도 구체적). 단, 증거가 시뮬레이터 내부 수치뿐이라 "실제 문제를 풀었다"가 아니라 "실제 문제를 시뮬레이션으로 설명했다" 수준에 머문다 |
| Innovation & AI Creativity — 창의적이고 non-obvious한 QNX 활용인가 | **4/10** | 우선순위 역전 + 상속은 실시간 OS 교과서의 고전 사례다. 시뮬레이터·진단·수정안 제시는 잘 엮였으나 non-obvious한 QNX 활용이라 보기 어렵다. "AI 에이전트 루프(모니터→탐지→진단→수정안→검증)"는 RESEARCH.md의 서사일 뿐, 코드에 에이전트·자율 루프·LLM 연동이 **일절 없다** |
| **공식 기준 평균** | **5.5/10** | |

---

## 3. 직접 확인한 결함·과장 (심사위원이 발견할 것들)

### 3.1 [중] `qrtguard demo`가 성공해도 종료 코드 1을 반환한다

`qrtguard/cli.py`의 `cmd_demo`는 verdict가 PASS일 때만 0을 반환한다. 데모 ON은 WARN, OFF는 FAIL이므로 **두 데모 모두 종료 코드 1**이다. 직접 확인했다 (`demo ON exit:1`, `demo OFF exit:1`). 심사위원·CI가 "종료 코드 0 = 성공"으로 판단하면 데모가 실패한 것처럼 보인다. WARN은 도구의 정상 출력이지 실행 실패가 아니다. `check-trace`는 반대로 항상 0을 반환한다 (발견이 있어도 0) — 종료 코드 정책이 명령마다 일관되지 않다.

### 3.2 [중] 데모 트레이스 `check-trace`의 PASS는 공허하다 (vacuous pass)

`examples/trace-demo.csv` 113행을 직접 셌다: **priority가 전부 0**이고, 이벤트는 RUN 57 / BLOCK 56뿐이다. 원인:

- `qrtguard/demo.py`의 `render_trace_csv()`가 우선순위를 하드코딩 `0`으로 쓰고, 선점을 `BLOCK … preempted`로 잘못 표기한다. 선점(PREEMPT)과 블록(BLOCK)은 다른 사건이다.
- `qrtguard/analyze.py`의 `analyze_trace()`는 `priority >= 20`인 스레드의 긴 BLOCK만 역전으로 플래그한다. priority가 전부 0이라 **어떤 트레이스도 역전으로 잡을 수 없는 구조**다.

결과: 시뮬레이터가 역전 4건을 검출한 바로 그 시나리오에서 파생된 트레이스가 `check-trace`에서는 "PASS, no findings"가 된다. 심사위원이 `demo`와 `check-trace`를 연달아 실행하면 두 도구가 서로 모순되는 답을 내놓는 것을 보게 된다. 트레이스 분석 기능 자체가 데모 경로에서 검증되지 않은 셈이다.

### 3.3 [중] 메시지 패싱이 구현돼 있지 않다 — README·RESEARCH의 핵심 주장과 불일치

README는 타깃 에이전트가 "QNX native message passing (`name_attach` / `name_open`, `ChannelCreate`)"으로 통신한다고 하고, RESEARCH.md는 이를 "Best Use of QNX-specific Technologies" 보너스의 전면에 둔다. 그러나 `target/rt_watchdog.c`를 전수 확인한 결과:

- `MsgSend` / `MsgReceive` / `MsgReply` 호출이 **단 한 줄도 없다** (grep 확인).
- `sample_msg_t msg`를 만들어 놓고 `(void)msg;`로 버린다. 센서는 메시지를 보내지 않는다.
- `control_thread`는 `name_open()`만 하고 그 결과(`coid`)를 사용하지 않으며, 수신 루프가 없다. `verdict_msg_t` 타입도 정의만 되고 사용되지 않는다.
- `ChannelCreate` + `name_attach`는 존재하지만, 채널을 열고 이름을 붙인 뒤 아무것도 주고받지 않는 것은 "메시지 패싱을 사용한다"는 주장의 근거가 되지 않는다. `qnx_stubs.h`에도 `MsgSend` 등의 스텁이 없는 이유가 이것이다.

즉, QNX 전용 기술의 실질적 구현은 `PTHREAD_PRIO_INHERIT` 뮤텍스 + `ClockCycles()` 타임스탬프 + QNX 우선순위뿐이다. 심사위원이 QNX 엔지니어라면 이 간극을 즉시 알아본다. **보너스(Best Use) 노림의 근거가 현재 코드로는 성립하지 않는다.** README 문구를 "메시지 패싱 준비(채널·이름 등록)까지 구현, 송수신은 미구현"으로 정정하거나, `MsgSend`/`MsgReceive`/`MsgReply` 왕복을 실제로 구현해야 한다.

### 3.4 [중] buildfile이 워치독을 자동 실행하지 않는다

`target/qnx-demo.build`의 `.script`는 `esh`만 띄우고 `rt_watchdog`을 실행하지 않는다. `[data=copy] rt_watchdog=/proc/boot/rt_watchdog`로 이미지에 복사만 된다. QEMU에서 부팅한 심사위원은 셸에서 수동으로 `./rt_watchdog`을 쳐야 하며, README·CODELAB에도 그 수동 단계가 명시돼 있지 않다 (CODELAB Step 4는 "copy to the target … `./rt_watchdog`"이라 적지만, buildfile이 이미 복사한다는 점과 연결되지 않는다). 또한 `mkqnximage` 문법 자체가 미검증이라 이 buildfile이 실제로 이미지를 만드는지도 모른다.

### 3.5 [하] 트레이스 변환 스크립트 부재 + 존재하지 않는 파일 참조

- 실제 `tracelogger` 출력 → CSV 변환기는 미구현이며, 이는 README·TRACE_FORMAT.md에 정직하게 명시돼 있다. 그러나 `qrtguard/trace.py` 독스트링은 "`scripts/trace_to_csv.py` (in the target repo docs)가 만드는 형식"이라 적는데, **그 스크립트 파일은 레포에 존재하지 않는다.** 심사위원이 찾아보면 없는 파일을 참조한 문서가 된다.
- `docs/CODELAB.md` Steps 1–3, 6은 공식 가이드 인용이며 미재현이라고 문서 말미에 명시돼 있다. 정직하나, Codelab 보너스($3,500) 제출물로서는 "따라 했을 때 되는가"가 검증되지 않았다는 뜻이다. 특히 Step 3의 QEMU 부팅 명령이 "`qemu-system-x86_64 … <image> …`"라는 플레이스홀더 수준이다.

### 3.6 [하] 빌드파일 검증기는 얕다

`validate_buildfile()`은 문자열 포함 여부(`procnto`, `startup-*`, `libc`, 버전 언급)만 본다. 잘못된 문법, 없는 바이너리 참조, `[data=copy]` 경로 오류는 잡지 못한다. "검증"이라기보다 "스모크 체크"이며, 문서도 그 점을 밝히고 있다. 기능 자체는 동작하나 심사 기준의 깊이로 보긴 어렵다.

---

## 4. AI-slop 검사 — 이 부분은 양호하다 (과장 거의 없음)

- **진부한 카피·과장 수식어 없음.** grep으로 `revolutionary / cutting-edge / world-class / best-in-class / unprecedented` 등을 전수 검색 — **0건**. README의 표현은 "numbers, not adjectives"를 표방하고 실제로 수치를 앞세운다.
- **모의 데이터가 실제인 것처럼 포장되지 않았다.** 시뮬레이터 수치는 "simulator numbers"로, Linux 지터는 "Linux timing, never QNX timing"으로, 미검증 항목은 "❌ Not yet verified"로 명시돼 있다. `examples/trace-demo.csv`는 README에서 "simulator-derived trace"라 밝히고 있고, CSV 내부 detail도 `simulated`라 적혀 있다. `qnx_stubs.h`는 "NOT QNX behaviour"를 헤더에 못 박았다.
- **유일한 과장 지점:** §3.3의 메시지 패싱 주장. "통신한다"는 현재형 서술이 실제 코드(송수신 없음)와 맞지 않는다. 의도적 속임수라기보다 구현이 서술을 따라오지 못한 경우로 보이지만, 심사위원 입장에서는 과장 주장으로 읽힌다.
- **정직성 자체는 강점이다.** RESEARCH.md의 리스크 절("QEMU 실증 미검증 — 가장 큰 리스크", "수상 확률이 크게 떨어진다")과 README의 "Honest status"는 심사위원 신뢰를 얻는 요소다. 다만 정직성이 점수를 올려주지는 않는다 — 미검증을 밝혔다고 미검증이 면제되지 않는다.

---

## 5. 제출 준비 상태

| 제출 요건 (공식 규칙 §4, RESEARCH.md 기준) | 상태 |
|---|---|
| 공개 코드 레포 URL (GitHub/GitLab, LICENSE 포함) | ❌ **없음.** 로컬 디렉토리만 존재, `.git` 자체가 없다 (`git status` → not a git repository). MIT LICENSE 파일은 로컬에 있음 |
| 카테고리 선택 | ✅ Developer Tooling & Host Tools (README·RESEARCH에 명시) |
| 빌드·실행 지침 (QNX 버전·타깃·툴체인) | △ 호스트 도구 지침은 완벽히 동작. QNX 타깃 지침은 미검증 명령 나열 수준 |
| 텍스트 설명 (기능 + QNX 사용 근거) | △ README에 있으나 §3.3의 메시지 패싱 근거가 코드와 불일치 |
| 데모 영상 3분 미만, YouTube 공개 (디바이스에서 동작하는 장면 포함) | ❌ **없음.** QEMU 화면 자체가 아직 없음 |
| Codelab 보너스용 URL | △ `docs/CODELAB.md` 초안은 있으나 미재현 단계 포함, 레포 URL 없음 |
| Devpost 등록·제출 | ❌ 없음 (Park 직접 단계로 RESEARCH.md에 기록됨) |

**요약: 제출 가능한 상태가 아니다.** 코드 자체는 푸시 직전까지 와 있으나, 제출의 3대 기둥(공개 레포·데모 영상·QEMU 실증)이 모두 비어 있다. 마감까지 약 4일이 남은 시점에서 Park 직접 단계(myQNX 계정·SDP 설치·QEMU 검증·영상 녹화)가 병목이다. RESEARCH.md의 제안대로 12-14까지 Devpost 초안을 저장해 두는 것이 안전하나, 그 초안도 현재 상태로는 Stage One pass/fail에서 위험하다. 규칙은 호스트 도구도 적격이라 명시하지만, "QNX 8.0용으로 빌드·동작"의 증거가 시뮬레이터뿐이면 탈락 사유가 되기 쉽다.

---

## 6. 스코어카드 (각 10점 만점)

| 항목 | 점수 | 근거 1줄 |
|---|---|---|
| 실행 가능성 | **5/10** | 호스트 도구·테스트·Linux 스모크는 직접 동작 확인, 그러나 QNX 타깃(qcc·QEMU)은 검증 불가하고 데모 종료 코드도 1이다 |
| 완성도 | **6/10** | 호스트 도구·리포트·Codelab까지 갖춘 완결된 형태이나, 메시지 송수신·트레이스 변환기·자동 실행이 비어 있다 |
| 심사 기준 부합 | **6/10** | Design·Impact는 7점이나 Technological Implementation·Innovation이 4점으로 끌려내린다 (공식 기준 평균 5.5) |
| UX / 이해 용이성 | **7/10** | README Quick start가 그대로 동작하고 정직한 상태 표기가 뛰어나나, 데모–트레이스 모순과 종료 코드가 심사를 방해한다 |
| 독창성 | **4/10** | 우선순위 역전+상속은 교과서 고전 사례, AI 에이전트 루프는 서사만 있고 코드가 없다 |
| 제출 준비도 | **3/10** | 로컬 코드는 푸시 직전이나 공개 레포·데모 영상·QEMU 증거·Devpost 제출이 전부 없다 |
| **총점** | **31/60** | |
| **수상 가능성 (1–10)** | **2/10** | 현재 스냅샷 그대로 제출하면 Stage One 통과부터 불확실하고, 현금 수상 16건 / 등록자 ~3,986명 구조에서 경쟁력이 낮다 |

**수상 가능성 근거:** 현금 수상은 16건(Grand 1 + 카테고리 최우수 5 + Runner-Up 5 + Honorable Mention 3 + 보너스 2)인데 등록자는 약 3,986명(2차 출처)이다. 이 프로젝트는 호스트 도구 완성도는 중상이나, 심사위원이 QNX 엔지니어인 대회에서 "QNX에서 실제로 돌았다"는 증거가 없고, 메시지 패싱 미구현·트레이스 데모 모순 같은 검증 가능한 결함이 있다. QEMU 검증 + 실제 메시지 왕복 + 3분 이내 QEMU 데모 영상이 갖춰지면 수상 가능성은 **5–6/10**까지 오를 수 있다. 그 3가지가 없으면 2/10이 적절하다.

---

## 7. 상위 3개 개선점 (마감 전 우선순위순)

1. **QEMU 실증이 최우선 — 그 외는 전부 차선이다.** Park 직접 단계(myQNX 계정 → SDP 설치 → `qcc` 컴파일 → `mkqnximage` → QEMU 부팅 → `./rt_watchdog` 실행)를 12-13까지 끝내고, 부팅 화면·실행 로그·QNX 지터 수치를 README와 영상에 넣을 것. 이것 없이는 Stage One 통과 자체가 위험하고, 나머지 개선은 의미가 반감된다. 안 되면 "QEMU 없이 제출하되 기대치를 낮춘다"는 RESEARCH.md의 판단이 맞다.
2. **메시지 패싱을 실제로 구현하거나 주장을 정정하라.** `sensor_thread`에서 `MsgSend`로 샘플을 보내고 `control_thread`에서 `MsgReceive`/`MsgReply`로 받는 왕복을 구현하는 것이 정공법이다 (수 시간 규모로 보이며, QNX 전용 기술 보너스의 핵심 근거가 된다). 시간이 없으면 README·RESEARCH·C 헤더의 "통신한다"는 서술을 "채널·이름 등록까지 구현, 송수신 미구현"으로 즉시 정정할 것 — 심사위원이 직접 읽는 코드와 문서가 모순되는 것이 가장 나쁜 경우다.
3. **데모 경로의 모순 2건을 고쳐라 (코드 수정 없이 심사위원이 마주치는 함정 제거).** (a) `demo` 종료 코드를 WARN/정상 출력은 0으로 (FAIL만 1로) 바꾸고, (b) `render_trace_csv()`가 실제 우선순위를 쓰고 선점을 PREEMPT로 표기하게 해서 `check-trace` 데모가 역전을 잡아내게 할 것. 이 둘은 합쳐서 작은 수정이지만, 심사위원이 Quick start를 따라 하는 5분 안에 "실패처럼 보인다 / 두 도구가 모순된다"는 인상을 주는 것을 막는다. 그 다음으로 buildfile `.script`에 `rt_watchdog` 자동 실행을 추가할 것.

## 8. 부록 — 검증 로그 요약

- 테스트: `python3 -m unittest discover -s tests -v` → 9/9 OK, 0.476s, Python 3.12.3.
- 데모 ON: WARN, 역전 4건 bounded (1650/1050/1050/1650 us), miss 0, control max response 2650 us, 종료 코드 1.
- 데모 OFF: FAIL, 역전 4건 전부 1650 us unbounded, 종료 코드 1.
- 트레이스: 113 events, priority 전부 0, RUN 57 / BLOCK 56, PASS (no findings), 종료 코드 0.
- 빌드파일: OK.
- 리포트: `/tmp/rtguard-report-test.html` 재생성, verdict WARN, 기존 `report.html`과 일치.
- Linux 스모크: gcc 컴파일·실행 성공, 지터 57,761,794 ns (이번 실행; RESEARCH 인용 ~72 ms와 상이 — Linux 수치의 비결정성 확인).
- QNX: `qcc`·`mkqnximage` 없음, `~/qnx800` 없음 — 검증 불가.
- grep: `MsgSend|MsgReceive|MsgReply` → `rt_watchdog.c` 0건; 과장 수식어(revolutionary 등) → 0건; `scripts/trace_to_csv.py` 참조 존재하나 파일 없음; `.git` 없음.
- 평가 중 생성한 파일: 본 보고서(`EVALUATION.md`)와 `/tmp`의 테스트 리포트·Linux 바이너리뿐이다. 제출물 코드는 수정하지 않았다.
