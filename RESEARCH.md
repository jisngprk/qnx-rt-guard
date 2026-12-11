# QNX Global Hackathon — 리서치 + 개발 진척

> 조사일: 2026-12-11 (KST). 공식 Devpost 페이지를 2026-12-10 15:55 UTC 크롤 기준으로 직접 확인함.
> 공식 페이지: https://qnx.devpost.com/
> 규칙 페이지: https://qnx.devpost.com/rules
> 주최: BlackBerry Ltd (QNX), 운영: Devpost, Inc. — 온라인, 참가비 무료.

## 1. 기본 정보 (공식 페이지 확인됨)

| 항목 | 내용 |
|---|---|
| 대회 | QNX Global Hackathon — QNX 8.0 실시간 OS 위에 앱·드라이버·도구 구축 |
| 접수·제출 기간 | 2026-11-02 11:00 ET ~ **2026-12-15 14:00 ET** |
| **마감 (공식)** | **2026-12-15 14:00 EST** |
| **마감 (KST 환산)** | **2026-12-16 04:00 KST (수요일)** — `date -d '2026-12-15 14:00 EST'`로 검증. EST=UTC-5, KST=UTC+9라 +14시간 |
| 심사 | 2027-01-15 10:00 ET ~ 2027-01-29 17:00 ET (2단계: Stage One pass/fail → Stage Two 채점) |
| 커뮤니티 투표 | 2027-01-15 ~ 2027-01-29 (Community Choice, 비현금) |
| 수상 발표 | 2027-02-04경 14:00 ET |
| 상금 총액 | **$50,000 현금** (아래 배분표 참조) |
| 등록자 수 | 2026-12-07 기준 약 3,986명 등록 (2차 출처 tierones.io — 공식 페이지에서 직접 확인은 안 됨, 참고용) |

### 상금 배분 (공식 규칙 §8 + 메인 페이지 확인됨 — 합계 $50,000 검증됨)

| 상 | 금액 | 수 |
|---|---|---|
| Grand Prize (대상) | $10,000 + Code the Future 팟캐스트 + QNX CEO(John Wall) 커피챗 | 1 |
| 카테고리별 최우수 (5개 카테고리) | $4,000씩 + 임원 커피챗 | 5 ($20,000) |
| 카테고리별 Runner-Up (5개) | $2,000씩 | 5 ($10,000) |
| Honorable Mention | $1,000씩 | 3 ($3,000) |
| Best Codelab / Tutorial (보너스) | $3,500 | 1 |
| Best Use of QNX-specific Technologies (보너스) | $3,500 | 1 |
| Community Choice | 현금 없음 (블로그·소셜 피처 + 스웩) | 1 |

합계: 10,000 + 20,000 + 10,000 + 3,000 + 3,500 + 3,500 = **$50,000** ✓.
한 프로젝트는 Overall 상 1개 + 보너스 1개 + Community Choice 1개까지 받을 수 있음.

### 심사 기준 (공식 규칙 §6, 4개 동일 가중치 — 비중 %는 명시 안 됨)

1. **Technological Implementation** — 얼마나 잘 만들었고 QNX 8.0을 얼마나 효과적으로 쓰는가. 실제로 빌드·동작하는 non-trivial 구현인가.
2. **Design** — 기술 PoC가 아닌 완전하고 일관된 제품 경험인가.
3. **Potential Impact** — QNX가 serving하는 시장의 실제 문제를 구체적으로 푸는가, 실시간 기반이 왜 맞는 선택인가.
4. **Innovation & AI Creativity** — 창의적이고 non-obvious한 QNX 활용인가, 문제 공간을 진짜 이해하는가.
동점 시 첫 번째 기준 점수 → 다음 기준 순으로 비교. 심사 방식은 주최 재량 (전문가 패널, 동료 심사, AI 자동 분석 포함 가능).

## 2. 참가 자격 — 한국 거주 Park 참가 가능 (공식 규칙 §3 확인됨)

- **가능:** 만 18세 이상 개인, 그런 개인들로 된 팀, 조직(법인·비영리·LLC 등). 한 사람이 여러 팀 + 개인 참가도 가능.
- **불가능 (제외 국가):** 미국법 또는 현지법상 참가·수상이 금지된 국가 거주자 — 명시 목록은 **브라질, 러시아, 크림, 쿠바, 이란, 북한 및 미국 재무부 OFAC 포괄 제재국**. 그 외 주최·운영사(Promotion Entities) 관계자·임직원·가족, 심사위원 등.
- **한국:** 제외 목록에 없음. 규칙에 국가별 허용 목록(allowlist)은 없고 제외 목록(blocklist)만 있으므로, **한국 거주자는 참가 가능**으로 판단됨. 단, 최종 해석은 주최 재량이며, 상금 수령 시 비미국 거주자는 W-8BEN 제출이 필요할 수 있음 (규칙 §8 — 원천징수·세금·송금 수수료는 수상자 부담).
- 제출 언어: 영어 (비영어 자료는 영어 번역 필수).
- 프로젝트는 2026-11-02~12-15 기간에 신규 작성되거나, 기존 프로젝트면 해당 기간에 대폭 업데이트 + 업데이트 내용 설명 필요.

## 3. 제출 요건 (공식 규칙 §4 확인됨)

1. **공개 코드 레포 URL** (GitHub / GitLab / Bitbucket) — 소스·에셋·빌드/실행 지침 전부 포함, 오픈소스 라이선스 파일이 레포 상단(About)에 보여야 함. "QNX 8.0이라는 말만 README에 있는" 수준은 불합격 — 실제로 QNX 8.0용으로 빌드·동작함을 보여야 함.
2. **카테고리 1개 선택** (아래 5개 중 1개).
3. **빌드·실행 지침** — QNX 버전, 타깃(하드웨어 또는 QEMU), 툴체인 명시.
4. **텍스트 설명** — 기능·동작 설명 + QNX를 어떻게 쓰는지/지원하는지 근거 제시 (QNX 전용 소스·API, 라이브러리·헤더·빌드파일·툴체인·시스템 이미지, QNX 8.0에서 도는 데모, 또는 호스트 도구의 QNX 전용 출력/기능 등).
5. **데모 영상 3분 미만, YouTube 공개 업로드** — 프로젝트가 빌드된 디바이스에서 동작하는 장면 포함. 심사위원은 3분 초과 시청 의무 없음. 제3자 상표·저작권 음악 금지(허락 있는 경우 제외).
6. 카테고리가 Open-Source Contribution & Ports면 upstream URL (+ PR URL 있으면) 추가. Best Codelab 보너스면 codelab/tutorial URL을 지정 필드에 추가.
7. 한 참가자 복수 제출 가능하나, 각 제출은 실질적으로 달라야 함.

### 카테고리 5개 (공식)

1. Robotics & Medical — 타이밍·안전·신뢰성이 critical한 실시간 앱
2. Automotive & Mobility — 소프트웨어 정의 차량 등 모빌리티
3. Low-level Software — QNX Driver Development Kit 기반 보드 지원·디바이스 드라이버
4. **Developer Tooling & Host Tools** — QNX 개발을 쉽게 하는 도구 (호스트 또는 타깃) ← **본 프로젝트 선택**
5. Open-Source Contribution & Ports — 기존 오픈소스 QNX 포팅 / QNX 오픈소스 생태계 기여

## 4. QNX 8.0 무료·QEMU 가능 여부 — 검증됨

여기서 “검증됨”은 대회에서 QEMU 사용이 허용된다는 조사 결과다.
이 프로젝트의 qcc 빌드나 QEMU 실행을 검증했다는 뜻이 아니다.
`target/rt_watchdog.c`에 MsgSend/MsgReceive/MsgReply 호출은 구현되어 있으나,
현재 실행 증거는 `target/qnx_stubs.h`의 호스트 스텁으로 단일 슬롯
랑데부 의미론을 재현한 Linux 스모크뿐이다. QNX 커널 메시지 패싱과
QEMU 실행은 여전히 미검증이다.


- **무료 (비상업용):** 공식 Devpost 메인 페이지 "QNX 8.0 is free for non-commercial use" + 규칙 §4 "Free access to QNX SDP 8.0 is available at qnx.software …/qnx-everywhere". QNX 공식 codelab(qnx.github.io)도 "free Non-Commercial QNX 8.0 License, myQNX account 필요, 라이선스 accept + deploy"로 확인. 상용 개발은 별도 라이선스 필요.
- **QEMU 가능:** 규칙 §4 "on any target hardware QNX supports, **including QEMU**", 메인 페이지 "No target hardware required; QEMU works, and so does a Raspberry Pi 5" — **검증됨**. 하드웨어 구매 불필요.
- **획득 절차 (2차 출처 다수 일치 — JetBrains CLion 블로그 2026-11-30, qnx-trace-lens codelab, dev.to WSL2 가이드):** ① qnx.com/getqnx에서 myQNX 계정 생성 → ② 무료 라이선스 요청 → ③ myQNX에서 accept **+ deploy** (accept만으로는 부족) → ④ QNX Software Center(Linux/Windows용, ~104 MB) 다운로드 → ⑤ SDP 8.0 설치(≈6.4 GB, `~/qnx800`) → ⑥ `mkqnximage --type=qemu --arch=x86_64 --build`로 이미지 생성 → ⑦ QEMU 부팅(SSH localhost:2222). Quick Start QEMU 이미지 패키지는 20 GB라 건너뛰고 로컬 빌드가 권장됨.
- **미확인:** 이 VM에서 SDP 설치·QEMU 부팅을 직접 해보지 못함 (myQNX 계정이 Park 몫이라 계정 생성 단계에서 막힘 — 아래 참조). 따라서 절차 세부사항은 2차 출처 + 공식 가이드 인용이며, Park 계정으로 진행 시 실제 화면과 다를 수 있음.

## 5. 아이디어 — QNX RT-Guard (선택: Developer Tooling & Host Tools)

Park 강점(AI 에이전트·웹앱·자동화)에 맞춘 방향으로, 5일 마감 + QNX SDP 미보유라는 제약을 정면으로 반영해 **호스트 도구를 본체, QNX 타깃 에이전트를 동반물**로 설계함. 순수 웹앱 제출은 규칙상 "QNX 8.0용으로 빌드·동작" 근거가 약해 탈락 위험이 크고, 드라이버/로우레벨은 5일에 검증 불가라 제외.

**QNX RT-Guard — QNX 8.0용 실시간 deadline·우선순위 역전 워치독**

- 문제: QNX는 실시간 OS인데, 개발자는 자기 스레드 집합이 데드라인을 지킬지, 우선순위 역전(priority inversion)이 어디서 일어나는지 눈으로 보기 전엔 모른다. `tracelogger`/`traceprinter` 출력은 사람이 읽기 어렵다.
- 해결: ① 호스트 도구 `qrtguard`가 QNX 고정우선순위 선점 스케줄링 + 우선순위 상속을 시뮬레이션해 데드라인 미스·지터·역전을 수치로 진단하고, 구체적 수정안(우선순위 조정, critical section 단축, 상속 뮤텍스, ceiling)을 제시한다. ② `tracelogger` 트레이스(CSV/JSONL)를 분석한다. ③ QNX `.build` 파일을 정적 검증한다. ④ HTML 리포트 생성.
- QNX 전용 기술 근거 (보너스 "Best Use of QNX-specific Technologies" 노림): 타깃 에이전트가 QNX 네이티브 메시지 패싱(`name_attach`/`name_open`, `ChannelCreate`, `MsgSend/Receive/Reply`), `ClockCycles()` 나노초 타임스탬프, `PTHREAD_PRIO_INHERIT` 뮤텍스, QNX 우선순위(1–255, SCHED_FIFO)를 사용. 규칙이 명시한 보너스 대상 기술 목록에 native message passing·resource managers·real-time services가 그대로 있음.
- AI 에이전트 각도: 워치독은 모니터→탐지→진단→수정안 제시→시뮬레이션으로 검증하는 자율 루프(에이전트 패턴)이며, 데모 시나리오는 의료용 인퓨전 펌프 제어기(Robotics & Medical flavour)라 Potential Impact 서사가 있다.
- Codelab 보너스 노림: `docs/CODELAB.md` — "역전을 QEMU에서 재현하고 상속으로 고쳐 측정하는 90분 실습".

### 대안 아이디어 (검토 후 보류)

- QNX용 AI 에이전트 런타임/오케스트레이터를 타깃에 직접 올리는 안: QNX에서 LLM 추론·네트워크 스택 검증이 5일에 불가, 근거가 약함. 보류.
- 단순 QNX 대시보드 웹앱: QNX 연결 근거가 약해 Stage One 탈락 위험. 보류.
- 드라이버 포팅 (Open-Source Contribution): SDP 없이 검증 불가. 보류.

## 6. 개발 진척 (2026-12-11, 이 워크스페이스 기준)

위치: `~/workspace/hackathons/qnx/` — README, LICENSE(MIT), 테스트, 데모 포함.

| 항목 | 상태 | 비고 |
|---|---|---|
| 공식 규칙·마감·상금·자격 검증 | ✅ 완료 | 위 §1–§4, 출처는 공식 Devpost 페이지 |
| 호스트 도구 `qrtguard` (Python, 의존성 0개) | ✅ 완료 | 스케줄러 시뮬레이터, 트레이스 파서(CSV/JSONL), 분석·진단, buildfile 검증, HTML 리포트, CLI |
| 테스트 | ✅ 41/41 통과 (Wave 2 Loop 1 재실행) | `python3 -m unittest discover -s tests` (2026-12-11 확인) |
| 데모 시나리오 (인퓨전 펌프) | ✅ 수치 재현됨 | 상속 ON: WARN, 역전 4건 1050–1650us bounded / OFF: **FAIL, 역전 4건 1650us unbounded (critical)**. `python3 -m qrtguard demo [--no-inheritance]` |
| 트레이스 분석 | ✅ 동작 | `examples/trace-demo.csv` (시뮬레이터 파생, 121 이벤트) → WARN, 역전 4건 |
| buildfile 검증 | ✅ 동작 | `target/qnx-demo.build` → OK (QNX 8.0, QEMU x86_64 명시) |
| 타깃 C 에이전트 `target/rt_watchdog.c` | ⚠️ 코드 완료, QNX 검증 미완 | SDP 8.0 헤더 기준으로 작성. Linux 스모크 빌드(gcc)는 호스트 스텁 랑데부로 200/200 왕복, late replies 0 (순서 불일치 카운터)을 확인. QNX 커널 메시지 패싱 검증은 아님. **Linux 지터 수치(~72ms)는 Linux 수치이며 QNX 수치가 아님 — 인용 금지** |
| QNX 빌드파일 `target/qnx-demo.build` | ⚠️ 미검증 | `mkqnximage` 실행 전 (SDP 필요) |
| Codelab (`docs/CODELAB.md`) | ✅ 초안 완료 | Steps 1–3, 6은 공식 가이드 인용이며 미재현이라 문서에 명시 |
| 트레이스 형식 문서 | ✅ 완료 | `docs/TRACE_FORMAT.md` (traceprinter 변환기는 fixture로 검증됨; 실제 QNX 출력은 미검증) |
| **qcc 컴파일 + QEMU 부팅·실행** | ❌ **미검증 — 가장 큰 리스크** | Park의 myQNX 계정 + SDP 다운로드 필요 |
| GitHub 공개 레포 | ❌ 아직 없음 | Park 계정으로 생성해야 함 (아래) |
| 데모 영상 (<3분, YouTube 공개) | ❌ 아직 없음 | QEMU 화면 녹화가 필요 — Park 또는 QEMU 검증 후 제작 |
| Devpost 등록·제출 | ❌ 아직 없음 | **Park 직접 단계** (아래) |

### 개발 중 발견·수정한 버그 (루프 반영용 기록)

1. 시뮬레이터 무한 루프: 차단된 잡을 ready 큐에 다시 넣어 매 틱 재차단되며 시간 전진 안 됨 → 차단 잡은 뮤텍스 대기열에만 두도록 수정, faulthandler로 확인.
2. C 스모크 빌드 무한 대기: RT 우선순위 스폰 실패 시 control/logger 스레드가 생성되지 않았는데 join을 시도 → 전 스레드에 fallback 스폰 적용.
3. CLI `NameError: load` — `load_trace`로 import했으면서 `load()` 호출 → 수정.
4. Verdict 문구 오류: unbounded 역전도 "deadline missed"라 표기 → "critical real-time violation"로 정정.
5. 시뮬레이터 데모 시나리오가 역전을 재현하지 못함 (위상 부재) → Task에 `phase_us` 추가 + 중간 우선순위 telemetry 스레드 추가로 고전적 역전 재현.

## 7. Park 직접 단계 (에이전트가 절대 하지 않음 — 계정 생성·제출·결제 금지)

마감 **2026-12-16 04:00 KST**까지, 순서대로. 예상 소요는 Park 기준 합 ~1–2시간 + SDP 다운로드(~30분) + 영상 녹화·업로드(~1시간).

1. **[지금 바로] Devpost 가입·해커톤 등록:** https://qnx.devpost.com/ → "Join Hackathon" → 무료 Devpost 계정 생성(또는 로그인). 참가 의사만 등록하는 단계, 결제 없음.
2. **[지금 바로] myQNX 계정 + 무료 라이선스:** https://www.qnx.com/getqnx → myQNX 계정 생성(이메일 인증 대기 필요) → 무료 QNX Everywhere 라이선스 요청 → myQNX License Manager에서 **accept + deploy**까지 완료. 이게 안 되면 SDP 다운로드 자체가 안 됨.
3. **QNX SDP 8.0 설치 (Park PC 또는 이 VM 접근 권한이 있는 머신):** QNX Software Center(Linux용) 다운로드 → SDP 8.0을 `~/qnx800`에 설치 (~6.4 GB). 이 VM 디스크는 133 GB 여유 있어 설치 자체는 가능하나, 라이선스는 Park 계정으로 로그인해야 함.
4. **qcc 컴파일 + QEMU 검증 (검증 후 에이전트에 결과 전달):** `target/` 코드로 `qcc -Vgcc_ntox86_64` 컴파일, `mkqnximage --type=qemu --arch=x86_64 --build`, QEMU 부팅 후 `./rt_watchdog` 실행 및 지터 수치 확보. 실패 시 로그를 에이전트에 주면 수정함.
5. **GitHub 공개 레포 생성 + 코드 푸시:** Park GitHub 계정에 공개 레포 생성, `~/workspace/hackathons/qnx/` 내용을 푸시, MIT LICENSE 포함 확인 (레포 상단 About에 라이선스 보여야 함).
6. **데모 영상 녹화·YouTube 공개 업로드 (<3분):** QEMU에서 돌아가는 화면 + 호스트 도구 데모(`qrtguard demo` ON/OFF 대비)를 녹화. 저작권 음악·제3자 상표 사용 금지.
7. **Devpost 제출 (마감 12-16 04:00 KST 엄수):** "Enter a Submission"에서 레포 URL, 카테고리 **Developer Tooling & Host Tools**, 빌드·실행 지침(QNX 8.0 / QEMU x86_64 / qcc), 텍스트 설명, YouTube 링크, (보너스용) codelab URL(`docs/CODELAB.md` 레포 링크) 입력 후 제출. 초안 저장은 마감 전 가능.
8. **(수상 시, 2027-02-04 발표 후)** Devpost에서 보내는 수상자 확인서·Required Forms를 10영업일 내 반환, 비미국 거주자 W-8BEN 등 세금 서류 대응. 상금은 확인서 접수 후 60일 내 지급.

## 8. 리스크·솔직한 평가

- **가장 큰 리스크: QEMU 실증 미검증.** Stage One은 "QNX 8.0용으로 실제로 빌드·동작"을 pass/fail로 본다. 호스트 도구 + 시뮬레이터만으로는 "QNX 언급만 한 README"와 구분이 약하다는 지적을 받을 수 있다. 규칙은 호스트 도구도 적격이라 명시하고, POSIX 코드도 "의미 있는 QNX 연결이 명확하면" 적격이라 적혀 있어 제출 자체는 가능하지만, **qcc 컴파일 + QEMU 실행 스크린샷/영상 없이는 수상 확률이 크게 떨어진다.** Park이 단계 2–4를 12-13까지 못 하면, 제출은 하되 기대치를 낮춰야 한다.
- **경쟁 강도:** 등록자 ~3,986명(2차 출처), 현금 수상 16건. 순수 확률은 낮고, 심사위원이 QNX 엔지니어들이라 QNX 전용 기술 깊이가 승패를 가른다 — 그래서 메시지 패싱·상속·ClockCycles를 전면에 뒀다.
- **시간:** 마감까지 5일이나, Park 직접 단계(계정·라이선스·SDP)가 병목. 계정 인증 메일 지연 같은 변수가 생기면 QEMU 검증이 마감 당일로 밀릴 수 있다. 호스트 도구 제출물은 이미 제출 가능한 상태이므로, **12-14까지는 "QEMU 없이도 제출 가능한 버전"을 Devpost 초안으로 저장**해 두고, QEMU 검증이 되면 영상·수치를 교체하는 것이 안전하다.
- **미확인 사항:** ① 등록자 수(2차 출처만 있음) ② 실제 tracelogger 출력→CSV 변환 (QEMU 검증 후) ③ SDP 8.0 정확한 빌드 번호 (설치 시 확인 필요) ④ 수상 시 원천징수율 (수상 후 안내에 따름).

## 9. 남은 일정 (제안)

| 기한 | 할 일 | 담당 |
|---|---|---|
| 12-11 중 | Devpost 등록 + myQNX 라이선스 accept/deploy | Park |
| 12-12 | SDP 설치, qcc 컴파일·QEMU 부팅 검증, 결과·로그를 에이전트에 전달 | Park + 에이전트 수정 |
| 12-13 | GitHub 공개 레포 푸시, 데모 영상 녹화·YouTube 업로드 | Park(녹화·업로드) + 에이전트(스크립트) |
| 12-14 | Devpost 초안 제출(영상·수치 포함), 최종 검수 | Park(제출 클릭) |
| 12-15 | 여유분 — 마감 직전 최종 확인만 | Park |
| **12-16 04:00 KST** | **마감** | — |

## 10. 출처

- 공식 규칙·메인 페이지: https://qnx.devpost.com/rules, https://qnx.devpost.com/ (2026-12-10 15:55 UTC 크롤로 직접 확인)
- QNX 무료 라이선스 codelab: https://qnx.github.io/codelabs/get-non-commercial-qnx-license/index.html
- QNX 8.0 QEMU codelab (SDP 설치·mkqnximage 절차): https://masboyalexandria.github.io/qnx-trace-lens/codelab.html
- QNX 8.0 on WSL2 + trace: https://dev.to/adedayoke/run-qnx-80-on-windows-with-wsl2-and-capture-your-first-kernel-trace-5ekg
- CLion QNX 가이드 (SDP·QEMU): https://blog.jetbrains.com/clion/2026/11/getting-started-with-qnx
- 상금·등록자 수 2차 출처: https://tierones.io/opportunities/qnx-global-hackathon-2026, https://earnkit.com/programs/qnx-global-hackathon-2026
