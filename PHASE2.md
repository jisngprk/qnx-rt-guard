# QNX Global Hackathon — Phase 2 진행 기록

> 작업일: 2026-12-11 (KST). 1차 상태는 `RESEARCH.md` §6 (테스트 9/9, 데모 수치
> 재현됨, qcc/QEMU 미검증). 이 파일은 2차 작업의 기록이다.
> 마감: **2026-12-16 04:00 KST** (2026-12-15 14:00 EST). 상금 $50,000 (대상 $10,000).
> 절대 금지 준수: 계정 생성·제출·결제 없음.

## 1. 2차에서 한 일 (계정 없이 가능한 검증의 상한까지)

### 1.1 독립 평가(EVALUATION.md, 01:47–01:55 KST 스냅샷)의 결함을 전부 수정

평가자가 1차 스냅샷에서 직접 확인한 결함 4건 + 종료 코드 1건:

| 평가 지적 | 조치 | 검증 |
|---|---|---|
| §3.2 데모 트레이스 `check-trace` PASS가 공허함 (priority 전부 0, 선점을 BLOCK으로 오표기) | `demo.py:render_trace_csv` 재작성 — 실제 QNX 우선순위 기록, 선점은 PREEMPT, 역전 구간만 BLOCK/RUN 쌍으로 기록. `demo --trace-out` 옵션 추가 | `check-trace examples/trace-demo.csv` → WARN, 역전 4건 (1650/1050/1050/1650 us) — 시뮬레이터와 동일 수치 |
| §3.3 메시지 패싱 미구현 (`MsgSend` 0건, `(void)msg`로 버림) | `target/rt_watchdog.c` 재구조화 — control이 서버(`ChannelCreate`+`name_attach`, `MsgReceive`/`MsgReply`), sensor가 클라이언트(`name_open` 재시도, `MsgSend`, 순서 어긋남 검출). `qnx_stubs.h`에 MsgSend/Receive/Reply 랑데부 스텁 구현 | Linux 스모크: 200/200 왕복, late 0, `-Wall -Wextra` clean |
| §3.5 트레이스 변환기 부재 + 없는 파일(`scripts/trace_to_csv.py`) 참조 | `traceprinter-to-csv` 서브커맨드 + `parse_traceprinter` 구현 (QNX 8.0 공식 `traceprinter` 문서 포맷 기준: `t:0x%08c CPU:%02C`, `TRACE_CYCLES_PER_SEC`, `THREAD:THRUNNING/THMUTEX…`, `PROCCREATE_NAME` 다중행). `trace.py` 독스트링의 없는 파일 참조를 실제 명령으로 정정. 픽스처 `examples/traceprinter-sample.txt` 추가 | 픽스처 변환 → 6 이벤트, 4000 us, `check-trace`에서 `long_block` 보고 |
| §3.1 `demo`가 WARN이어도 종료 코드 1 (성공한 데모가 실패처럼 보임) | 종료 코드 정책 변경: PASS/WARN → 0, FAIL → 1 (`check-trace`도 동일). `demo --no-inheritance`만 1 | `demo` exit 0, `demo --no-inheritance` exit 1, 테스트로 고정 |
| §3.4 buildfile이 워치독을 자동 실행하지 않음 | `.script`에 `/proc/boot/rt_watchdog &` 추가, CODELAB Step 4 문구 정정 | 테스트에서 buildfile 내 자동 실행 라인 단언 |

### 1.2 그 외 Phase 2 강화

- **정직성 규칙 코드화** (`analyze_trace`): priority를 알 수 없는 트레이스
  (traceprinter 기본 포맷은 priority를 안 실음)의 긴 BLOCK은 `long_block`
  증거로만 보고하고 `priority_inversion`으로 절대 라벨링하지 않음. 새
  finding kind `long_block` + 테스트.
- **자율 루프를 코드로** (`qrtguard loop`): 탐지 → 처방(상속 켜기) → 시뮬레이션
  재검증의 모니터-진단-수정-검증 루프를 서사가 아니라 실행 가능한 명령으로
  구현. 출력: "4 unbounded → 4 bounded; FAIL → WARN". 평가의 Innovation
  지적("AI 에이전트 루프는 서사만 있고 코드가 없다")에 대한 직접 대응.
- **테스트 9개 → 31개**: 역전 수치 고정(ON 1050/1050/1650/1650 bounded,
  OFF 1650×4 unbounded), 결정성(동일 입력 → 동일 타임라인), 데모 트레이스
  왕복, traceprinter 픽스처(타임스탬프 변환·스레드명·`long_block`),
  JSONL 정렬, unknown 이벤트, `long_block` vs inversion 구분, buildfile
  음성 케이스(libc 누락·절대경로), starvation, `to_dict`, HTML 리포트 내용,
  CLI 종료 코드·`loop`·`traceprinter-to-csv` 엔드투엔드.
- **모델 검증 추가**: `phase_us < 0` 거부, deadline 기본값=period 테스트.
- **빌드 스크립트 정리**: `scripts/verify.sh` (호스트 검증 12개, 한 명령),
  `scripts/build_linux.sh` (스모크 빌드+실행, 200/200·late 0 단언),
  `scripts/build_qnx.sh` (**qcc 없으면 exit 2로 차단**하며 Park 단계를 출력 —
  성공을 가장하지 않음), `Makefile` (`test demo loop trace report linux verify qnx`).
- **문서**: `docs/DESIGN.md` (아키텍처·심사 기준→증거 매핑·검증 매트릭스),
  `docs/DEMO_SCRIPT.md` (3분 이내, QEMU 버전 A + 호스트 전용 폴백 버전 B),
  `docs/SUBMISSION.md` (Devpost 필드별 가이드·설명문 초안·12-14 초안 저장),
  `docs/TRACE_FORMAT.md` (컨버터 매핑표 + priority 한계 명시),
  `docs/CODELAB.md` (컨버터 반영, 테스트 수 갱신), README 전면 갱신
  (검증 매트릭스·정직한 상태·31 테스트). 버전 0.1.0 → 0.2.0.
- **예제·리포트 재생성**: `examples/trace-demo.csv` (122행, 역전 4건 포함),
  `report.html` 재생성. `.gitignore` 추가 (`__pycache__`).

## 2. 최종 검증 결과 (2026-12-11 KST, 이 VM)

```
$ sh scripts/verify.sh
PASS: unit tests (31 tests)
PASS: demo inheritance ON: WARN, 4 bounded inversions
PASS: demo ON inversion durations 1050/1650us
PASS: demo inheritance OFF: FAIL, unbounded inversions
PASS: loop prescribes the fix and re-verifies (4 unbounded -> 4 bounded)
PASS: demo trace -> check-trace flags 4 priority inversions
PASS: check-trace examples/trace-demo.csv
PASS: check-buildfile target/qnx-demo.build
PASS: traceprinter-to-csv fixture
PASS: converted fixture -> check-trace reports long_block (priority unknown)
PASS: report --out writes HTML
PASS: Linux smoke build + run (200 MsgSend/MsgReceive, 0 late)
verify: 12 passed, 0 failed

$ sh scripts/build_qnx.sh   -> exit 2 (의도된 차단: qcc/SDP 없음, Park 단계 출력)
$ python3 -m unittest discover -s tests  -> Ran 31 tests, OK
```

## 3. myQNX 계정으로만 가능한 검증 (Park 직접 단계 — 분리 정리)

아래는 에이전트가 계정 없이 절대 할 수 없고, `scripts/build_qnx.sh`가
exit 2로 차단하는 항목이다. 상세 절차·링크는 `RESEARCH.md` §7과
`docs/SUBMISSION.md`에 있다.

| # | 항목 | Park 단계 | 기한 |
|---|---|---|---|
| 1 | Devpost 등록 | qnx.devpost.com → Join Hackathon (무료) | 12-11 중 |
| 2 | myQNX 라이선스 | qnx.com/getqnx → 계정 → 무료 QNX Everywhere 라이선스 **accept + deploy** | 12-11 중 |
| 3 | SDP 8.0 설치 | QNX Software Center → `~/qnx800` (~6.4 GB) | 12-12 |
| 4 | qcc 컴파일 + QEMU 검증 | `sh scripts/build_qnx.sh` → QEMU 부팅 → `./rt_watchdog` 실행·지터 수치 확보, 실패 시 로그를 에이전트에 전달 | 12-12 |
| 5 | GitHub 공개 레포 | Park 계정에 공개 레포 생성 후 `~/workspace/hackathons/qnx/` 푸시 (MIT 포함 확인) | 12-13 |
| 6 | 데모 영상 | `docs/DEMO_SCRIPT.md` 기준 녹화, YouTube **공개** 업로드 (<3분) | 12-13 |
| 7 | Devpost 제출 | `docs/SUBMISSION.md` 필드대로 입력, 초안 저장 12-14까지, 최종 제출 마감 엄수 | **12-16 04:00 KST** |

## 4. 남은 리스크 (솔직한 평가)

- **가장 큰 리스크는 그대로 QEMU 실증 미검증.** 호스트 검증은 상한까지
  끌어올렸고(12/12), 평가 지적 5건은 전부 수정했으나, Stage One의
  "QNX 8.0용으로 실제로 빌드·동작" 증거는 여전히 Park의 2–4번 단계에
  달려 있다. 12-13까지 QEMU 검증이 안 되면 Version B(호스트 전용) 영상 +
  정직한 폴백 문구로 제출하고 기대치를 낮추는 것이 맞다
  (`docs/SUBMISSION.md` "If QEMU verification fails" 참조).
- **Linux 지터 수치는 실행마다 크게 달라진다** (이번 스모크 ~75.8 ms,
  평가 시점 57.7 ms, RESEARCH 인용 ~72 ms — 전부 비실시간 Linux 공유 VM
  수치). 영상·제출 설명에 절대 인용 금지. QNX 지터는 QEMU 검증 후에만
  기재한다.
- **Codelab Steps 1–3, 6은 여전히 미재현** (공식 가이드 인용). 컨버터는
  픽스처로 테스트됐으나 실제 SDP 빌드의 traceprinter 출력으로 재확인이
  필요하다 (QEMU 검증 후).
- **buildfile 검증기는 여전히 스모크 체크 수준** (문자열 포함 여부).
  `mkqnximage` 자체가 미검증이라 buildfile이 실제 이미지를 만드는지는
  Park 단계 4에서 확인된다.

## 5. 다음 행동

1. **Park (지금 바로)**: Devpost 등록 + myQNX 라이선스 accept/deploy.
2. **Park (12-12)**: SDP 설치 → `sh scripts/build_qnx.sh` → QEMU 검증,
   결과·로그를 에이전트에 전달 (실패 시 에이전트가 수정).
3. **Park (12-13)**: GitHub 푸시 + 데모 영상 녹화·YouTube 업로드.
4. **Park (12-14)**: Devpost 초안 저장 (QEMU 수치 나오면 교체).
5. **에이전트**: Park이 QEMU 로그·수치를 주면 README·SUBMISSION·영상
   스크립트의 `[QEMU: …]` 부분을 실제 수치로 교체하고, 실제 tracelogger
   출력으로 컨버터를 재확인한다.

---

## 6. EVALUATION LOOP (2026-12-11 02:00–02:04 KST — 독립 평가 지적 재검증 + 수정)

평가 스냅샷 01:45–01:56 KST는 2차 개발과 병렬 진행이라, 결함별로
"2차에서 이미 수정" 주장을 코드·테스트로 직접 재검증했다. 아래 표의
검증은 전부 이 VM에서 직접 실행한 결과다 (계정 생성·제출·결제 없음).

### 6.1 결함별 수정 여부 (검증 테스트 결과 포함)

| # | 평가 지적 | 상태 | 검증 (직접 실행, 2026-12-11) |
|---|---|---|---|
| 1 | 메시지 패싱 미구현 (§3.3) — `MsgSend` 0건, `(void)msg`로 버림 | ✅ **수정 확인됨 (2차, 재검증 완료)** | `grep` 결과: `rt_watchdog.c`에 `MsgSend`(L120), `MsgReceive`(L148), `MsgReply`(L160), `ChannelCreate`+`name_attach`(L139–141), sensor `name_open` 재시도(L93–99) 전부 존재. `qnx_stubs.h`에 single-slot 랑데부 스텁으로 실제 송수신 교환. `sh scripts/build_linux.sh` → `sensor: 200 samples sent via MsgSend … late replies 0` / `control: received 200 samples via MsgReceive, replied 200 verdicts` / `Linux smoke test OK: 200 MsgSend/MsgReceive round-trips, 0 late replies.` 이번 실행 Linux 지터 69,010,105 ns — Linux 수치라 QNX 수치로 인용 금지. 추가 수정 없음. |
| 2 | 데모 트레이스 PASS 공허 (§3.2) — priority 전부 0, 선점을 BLOCK으로 오표기 | ✅ **수정 확인됨 (2차, 재검증 완료)** | `examples/trace-demo.csv` 121 이벤트: priority가 sensor 30 / control 20 / telemetry 15 / logger 10으로 실제 기록됨, 이벤트 RUN 61 / PREEMPT 56 / BLOCK 4. `python3 -m qrtguard check-trace examples/trace-demo.csv` → WARN, 역전 4건 (1650/1050/1050/1650 us) — 시뮬레이터 수치와 동일. `verify.sh`의 `demo trace -> check-trace flags 4 priority inversions` PASS. 추가 수정 없음. |
| 3 | 데모 종료 코드 1 (§3.1) — WARN인 ON 데모도 exit 1 | ✅ **수정 확인됨 (2차, 재검증 완료)** | `demo` (ON, WARN) exit **0**, `demo --no-inheritance` (FAIL) exit **1**, `check-trace` (WARN) exit **0**. 종료 코드 정책 PASS/WARN→0, FAIL→1로 테스트에 고정됨. 추가 수정 없음. |
| 4 | buildfile에 rt_watchdog 자동 실행 누락 (§3.4) | ✅ **수정 확인됨 (2차, 재검증 완료)** | `target/qnx-demo.build` `.script`에 `/proc/boot/rt_watchdog &` 존재 (esh 세션 유지). `check-buildfile` OK, buildfile 자동 실행 라인 테스트 단언됨. 단, 자동 실행 자체는 QEMU에서만 확인 가능 (아래 §6.2 참조). 추가 수정 없음. |
| 5 | QEMU 실증이 임계 경로 (§7-1) — Park myQNX 계정 없이 할 수 있는 준비 | ⚠️ **준비 완료 (실증은 Park 단계로 남음)** | `sh scripts/build_qnx.sh` → exit **2** (의도된 차단, qcc/SDP 없음 — 성공 가장 안 함). 이번 루프에서 새로 한 일: ① `docs/QEMU.md` 신규 작성 — `mkqnximage --run` 표준 부팅 경로, stock 이미지 우선 + SSH(localhost:2222) 배포, `sshd-auth` 누락 고지, user-mode 네트워킹 폴백, Park이 보내야 할 로그 체크리스트 (§6). JetBrains CLion 가이드(2026-11-30) + dev.to WSL2 가이드(2026-11-09 재현) 2차 출처 기준, **미재현이라 문서에 명시**. ② `scripts/build_qnx.sh`가 성공 시 QEMU 다음 단계를 출력하게 개선 + custom buildfile 소비 미검증 경고 추가. ③ `docs/CODELAB.md` Step 3의 플레이스홀더 `qemu-system-x86_64 … <image> …`를 `mkqnximage --run` 절차로 교체. ④ `docs/SUBMISSION.md`의 `[QEMU: …]`를 빈칸 채우기 형식(SDP 빌드 번호·지터 ns·late replies·수신/응답 수)으로 정리 + 폴백 문구 분리. ⑤ README의 미검증 주장 수정 (`mkqnximage … uses qnx-demo.build` 삭제) + `docs/QEMU.md` 연결, 낡은 숫자 정정 (verify 11→12 checks, 테스트 29→31개). |

**이번 루프 최종 검증 (수정 후 재실행):** `sh scripts/verify.sh` →
`verify: 12 passed, 0 failed`; `python3 -m unittest discover -s tests` →
31 tests OK (verify.sh 경유); `sh -n scripts/build_qnx.sh` syntax OK;
`python3 -m py_compile qrtguard/*.py` OK.

**새로 발견한 주의점 (이번 루프, 수정은 문서화에 그침):** custom
buildfile `target/qnx-demo.build`를 `mkqnximage`가 실제로 소비하는지는
어느 출처에서도 확인되지 않았다. `scripts/build_qnx.sh`가 `target/`에서
`mkqnximage --build`를 돌리는 것이 buildfile을 이미지 IFS로 쓰는지는
미확인이다. 그래서 QEMU 절차는 stock 이미지 + SSH 배포를 정식 경로로
하고, buildfile 자동 실행은 두 번째 단계로 분리했다. QEMU 실증 시
자동 실행 여부를 반드시 확인해 보고할 것.

### 6.2 공개 repo 준비 상태 (Park 지시 2026-12-11 01:59 KST 반영)

- **Repo명:** `qnx-rt-guard` (kebab-case, `docs/SUBMISSION.md` 초안과 동일).
- **Remote:** `https://github.com/jisngprk/qnx-rt-guard.git`
  (`git remote -v` 확인 — fetch/push 모두 위 URL, origin).
- **Git 상태:** `git init -b main` 완료, 로컬 커밋 1개
  (`c18b2c9`, "QNX RT-Guard v0.2.0…", 33개 파일, 작업 트리 clean).
  커밋 작성자 로컬 설정: Jisung Park <jisng.prk@gmail.com>.
- **푸시 여부:** ❌ **실행하지 않음.** Park이 푸시 인증(토큰 등)을 아직
  제공하지 않았고, GitHub에 `jisngprk/qnx-rt-guard` repo가 생성됐는지도
  미확인이다. `git push`는 인증이 제공된 뒤에만 실행한다.
- **푸시에 필요한 것 (Park 단계, 둘 중 하나):**
  1. Park이 GitHub에서 공개 repo `jisngprk/qnx-rt-guard`를 생성하고,
     PAT(classic, `repo` scope) 또는 fine-grained 토큰(repo contents
     쓰기 권한)을 제공 → 에이전트가 `git push -u origin main` 실행.
     (토큰은 채팅이 아니라 Secure Vault 등 안전한 경로로 전달할 것 —
     토큰 값을 파일·보고서에 적지 마라.)
  2. 또는 Park이 `gh CLI`로 인증한 뒤 직접 푸시
     (`gh auth login` → `git push -u origin main`).
  어느 쪽이든 repo 생성은 Park 계정에서만 가능하다 (에이전트는
  계정 생성 금지).
- **비밀정보 점검 (푸시 전, 2026-12-11 02:03 KST 실행):** ✅ 통과.
  `ghp_`/`github_pat_`/`AKIA…`/개인 키(`BEGIN … PRIVATE KEY`)/`api_key=`/
  `password=` 패턴 grep — **0건**. `.env`/`*.pem`/`*.key`/`*credentials*`/
  `*.token` 파일 — **0개**. `.gitignore`를 비밀정보 제외 중심으로
  강화했다 (`.env*`, `*.pem`, `*.key`, `id_rsa*`/`id_ed25519*` — 단
  공개 키 `id_ed25519.pub`는 QEMU `--ssh-ident`용이라 예외,
  `*credentials*`, `*secret*`, `*.token`, `*.pat`, 빌드 산출물
  `rt_watchdog`, `*.ifs`, `*.img`, `qnxvm/` 등). `__pycache__` 제거 후
  커밋했고, 추적 파일 33개(`git ls-files`)에 비밀정보·바이너리 없음.
  LICENSE는 MIT (Copyright (c) 2026 Jisung Park), README·CODELAB·
  SUBMISSION의 repo URL은 `https://github.com/jisngprk/qnx-rt-guard`로
  통일했다.

### 6.3 Park 직접 단계 (남은 것 — 에이전트가 할 수 없음)

| # | 항목 | Park 단계 | 기한 |
|---|---|---|---|
| 1 | Devpost 등록 | qnx.devpost.com → Join Hackathon (무료) | 12-11 중 |
| 2 | myQNX 라이선스 | qnx.com/getqnx → 계정 → 무료 QNX Everywhere 라이선스 accept + deploy | 12-11 중 |
| 3 | SDP 8.0 설치 | QNX Software Center → `~/qnx800` (~6.4 GB) | 12-12 |
| 4 | qcc 컴파일 + QEMU 검증 | `sh scripts/build_qnx.sh` → `docs/QEMU.md` 절차로 부팅 → `./rt_watchdog` 실행, 4줄 출력 + SDP 빌드 번호를 에이전트에 전달 | 12-12 |
| 5 | GitHub 공개 repo 생성 + 푸시 인증 제공 | github.com/jisngprk → 공개 repo `qnx-rt-guard` 생성 → PAT 제공 (또는 gh CLI 직접 푸시). repo 생성되면 에이전트가 `git push -u origin main` 실행 | 12-13 |
| 6 | 데모 영상 | `docs/DEMO_SCRIPT.md` 기준 녹화, YouTube **공개** 업로드 (<3분) | 12-13 |
| 7 | Devpost 제출 | `docs/SUBMISSION.md` 필드대로 입력, 초안 저장 12-14까지, 최종 제출 마감 엄수 | **12-16 04:00 KST** |

### 6.4 다음 행동

1. **Park (지금 바로):** Devpost 등록 + myQNX 라이선스 accept/deploy +
   GitHub에 `jisngprk/qnx-rt-guard` 공개 repo 생성.
2. **Park (12-12):** SDP 설치 → `docs/QEMU.md` 절차로 QEMU 검증,
   결과·로그를 에이전트에 전달 (실패 시 에이전트가 수정).
3. **에이전트 (repo 생성 + 인증 제공되면):** `git push -u origin main`
   실행 후 remote·공개 여부 확인, README·SUBMISSION의 repo 링크 동작
   확인.
4. **에이전트 (QEMU 로그 오면):** `docs/SUBMISSION.md`의 `[QEMU: …]`
   빈칸을 실제 수치로 교체, README 검증 매트릭스의 QEMU 행 갱신,
   실제 tracelogger 출력으로 컨버터 재확인, buildfile 자동 실행 여부
   확인 결과 기록.
5. **Park (12-13):** 데모 영상 녹화·YouTube 업로드.
6. **Park (12-14):** Devpost 초안 저장 (QEMU 수치 나오면 교체).
