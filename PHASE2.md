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
