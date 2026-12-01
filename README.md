# Cafe24 쿠폰 보고서 · ego lite

[![Tests](https://github.com/csm-kr/cafe24-coupon-report/actions/workflows/test.yml/badge.svg)](https://github.com/csm-kr/cafe24-coupon-report/actions/workflows/test.yml)

**ego lite에 로그인된 Cafe24 관리자에서 쿠폰 발급·실사용·주문금액을 확인하고, 검색 가능한 HTML 보고서를 만드는 Codex 스킬입니다.**

쿠폰명별 요약, 발급 회차별 상세, 프로모션 일정별 표를 제공합니다. 같은 주문에 쿠폰이 여러 장 사용돼도 전체 주문금액은 주문번호로 중복을 제거합니다.

![쿠폰 보고서 전체 요약 화면. 아래 수치는 모두 가상 데이터입니다.](docs/images/overview.jpg)

> 이 README의 캡처와 `examples/`, `docs/demo/`는 모두 가상 데이터입니다. 실제 고객 정보나 운영 쇼핑몰의 실적을 포함하지 않습니다.

## 1. 설치

필요한 환경은 Codex의 로컬 스킬 기능, ego lite 브라우저와 `ego-browser` CLI, Python 3.10 이상입니다. Python 코드는 표준 라이브러리만 사용합니다. 사용 흐름은 macOS·Linux 기준입니다.

```bash
git clone https://github.com/csm-kr/cafe24-coupon-report.git
cd cafe24-coupon-report
python3 scripts/install_skill.py
```

기본 설치 위치는 `~/.codex/skills/cafe24-coupon-report`입니다. `CODEX_HOME`이 설정돼 있으면 그 아래의 `skills/`를 사용합니다. 설치기는 스킬 실행에 필요한 파일만 복사합니다.

예전 이름(`cafe24-coupon-report-aside`, Aside용)으로 설치했다면 `~/.codex/skills/cafe24-coupon-report-aside` 폴더를 지우고 새로 설치합니다.

기존 설치를 업데이트하려면 다음 명령을 실행합니다. 직접 추가한 파일은 유지하고 관리 대상 파일을 갱신합니다.

```bash
python3 scripts/install_skill.py --update
```

별도 위치를 쓰려면 `--skills-dir <스킬 상위 폴더>`를 지정합니다.

## 2. ego lite에서 Cafe24 로그인

ego lite 브라우저에서 사용할 쇼핑몰의 Cafe24 관리자에 로그인합니다. CLI 연결은 다음 명령으로 확인할 수 있습니다.

```bash
ego-browser skill
```

실행 시 Codex가 ego lite에 작업 공간(task space)을 열고, 같은 로그인 정보로 Cafe24 관리자에 들어갑니다. 관리자 주소나 몰 ID를 요청에 함께 적으면 바로 시작하고, 없으면 Codex가 묻습니다. 로그인 화면이 표시되면 제어를 사용자에게 넘기고, 로그인을 마치면 같은 공간에서 재개합니다.

## 3. Codex에서 실행

다음처럼 요청합니다.

```text
$cafe24-coupon-report 최근 1개월 쿠폰 성과 보고서 만들어줘.
```

기간을 지정할 수도 있습니다.

```text
$cafe24-coupon-report 2026-10-01부터 2026-10-31까지
쿠폰별 발급 수, 실사용 수, 사용률, 주문금액과 실결제금액을 HTML 표로 정리해줘.
```

기간이 없으면 한국 시간 기준 최근 달력 1개월부터 오늘 조회 시점까지를 사용합니다. 실행 흐름은 다음과 같습니다.

1. ego lite의 Cafe24 관리자 연결과 쇼핑몰·기간 확인
2. 쿠폰 목록과 기간 내 발급·사용 내역 조회
3. 사용 주문번호에 총 주문금액·총 실결제금액 연결
4. 건수·기간·금액 누락과 주문 중복 검사
5. 자체 포함 HTML 보고서 생성과 화면 확인

이 스킬은 조회와 로컬 보고서 생성을 수행합니다. 쿠폰 발급·회수, 설정 변경, 고객 메시지 발송은 포함하지 않습니다.

## 보고서 사용법

상단에서 발급 수, 사용 수, 사용률, 쿠폰 사용 주문 실결제금액을 확인합니다. 유형별 비교에서는 프로모션·신규가입 등 서로 다른 쿠폰을 구분합니다.

상세 표에서는 다음 기능을 사용할 수 있습니다.

| 기능 | 확인하는 내용 |
| --- | --- |
| 쿠폰명별 요약 | 같은 이름의 쿠폰을 합산한 결과 |
| 발급 회차별 상세 | 쿠폰 번호와 회차별 발급·사용 결과 |
| 프로모션 일정별 | 사용 가능 시작일별 프로모션 실적 |
| 검색·유형 필터 | 쿠폰명·번호와 쿠폰 유형별 결과 |
| 정렬 | 발급 수·사용 수·사용률·실결제금액 순 |
| 사용 이력만 보기 | 사용된 쿠폰이 있는 행 |
| 인쇄 / PDF 저장 | 브라우저 인쇄 기능으로 보고서 저장 |

![프로모션 쿠폰을 회차별로 보고 실결제금액 순으로 정렬한 실제 데모 화면](docs/images/table.jpg)

모바일에서는 표를 좌우로 밀어 수량과 금액을 볼 수 있습니다.

<img src="docs/images/mobile.png" alt="모바일 쿠폰 보고서 예시" width="360">

## 집계 기준

- 기본 집계는 **기간 내 발급된 쿠폰 중 같은 기간에 사용된 쿠폰**입니다. 이전에 발급된 쿠폰의 기간 중 사용 실적은 별도 기준입니다.
- 발급·사용 수는 장수입니다. 한 고객에게 여러 장이 발급될 수 있으므로 고유 고객 수와 다릅니다.
- 사용률은 `전체 사용 수 ÷ 전체 발급 수 × 100`으로 계산합니다.
- 주문금액은 Cafe24의 **총 주문금액**, 실결제금액은 **총 실결제금액**입니다.
- 전체 주문 수와 금액은 주문번호로 중복 제거합니다. 쿠폰별 행 금액의 단순 합과 전체 합계가 다를 수 있습니다.
- 실결제금액은 쿠폰 때문에 추가 발생한 매출이나 환불을 차감한 순매출을 뜻하지 않습니다. 취소·반품·환불이 있으면 확인한 처리 기준을 보고서에 남깁니다.
- 금액이 조회되지 않은 주문은 0원으로 채우지 않고 수집을 보완합니다.

현재 기본 렌더러는 한국 시간·원화·발급 코호트를 지원합니다. Cafe24 관리자 UI가 바뀌면 Codex가 현재 헤더와 메뉴를 다시 확인하도록 조회 절차에 명시돼 있습니다.

## Cafe24 연결 없이 데모 실행

설치 전에도 가상 데이터로 결과를 확인할 수 있습니다.

```bash
python3 scripts/create_demo.py
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs/demo
```

브라우저에서 `http://127.0.0.1:8765/coupon-report.html`을 엽니다. 서버는 `Ctrl+C`로 종료합니다. 데모는 입력·결과가 매번 동일하며, 여러 쿠폰이 한 주문에 적용된 사례도 포함합니다.

- [가상 입력 데이터](examples/sample-input.json)
- [생성된 데모 HTML](docs/demo/coupon-report.html)
- [집계 검증 JSON](docs/demo/coupon-report.validation.json)

HTML에는 CSS·JavaScript·집계 데이터가 포함돼 있어 파일 하나로 열 수 있습니다. 스킬도 완성한 보고서를 위처럼 로컬 HTTP로 제공해 ego lite에서 확인합니다.

## 정규화 데이터로 보고서만 생성

스킬은 Codex가 ego lite를 제어해 조회하는 작업 흐름입니다. 아래 명령은 이미 수집한 JSON으로 보고서를 만드는 로컬 렌더러이며, Cafe24에 접속해 수집하는 명령은 아닙니다.

```bash
python3 scripts/build_report.py \
  --input examples/sample-input.json \
  --output output/coupon-report.html
```

출력은 `coupon-report.html`과 `coupon-report.validation.json`입니다. 입력 형식과 취소·환불 처리 필드는 [데이터 계약](references/data-contract.md)을 참고하세요.

실제 조회 원본과 생성 보고서는 `runs/`, `output/`, `evidence/` 등 로컬 폴더에 보관하세요. 이 폴더들은 Git 추적에서 제외됩니다. 보고서에는 고객명·전화·이메일·회원 ID를 넣지 않습니다.

## 개발과 검증

```bash
python3 -m unittest discover -s scripts -p 'test_*.py' -v
```

테스트는 주문 중복 제거, 기간 경계, 누락 금액, 미완료 수집, 취소·반품 확인, 설치·업데이트, 캡처 도구와 재현 가능한 가상 데이터를 검사합니다. GitHub Actions는 Python 3.10·3.13에서 같은 검사를 실행하고 데모 산출물이 최신 코드와 일치하는지 확인합니다.

| 경로 | 역할 |
| --- | --- |
| [SKILL.md](SKILL.md) | Codex가 읽는 실행 절차 |
| [references/ego-cafe24.md](references/ego-cafe24.md) | 실제 UI 조회 방법과 주의할 집계 차이 |
| [scripts/build_report.py](scripts/build_report.py) | 정규화 데이터 검증·HTML 생성 |
| [scripts/ego_capture.py](scripts/ego_capture.py) | ego-browser 스크립트 실행과 로컬 근거 보관 |
| [scripts/install_skill.py](scripts/install_skill.py) | 필요한 스킬 파일 설치·업데이트 |
| [scripts/create_demo.py](scripts/create_demo.py) | 가상 입력과 데모 보고서 생성 |
| [assets/report_template.html](assets/report_template.html) | 보고서 화면과 표·검색·정렬 |

캡처는 실제 데모 HTML을 브라우저에서 열어 촬영했습니다. 운영 관리자 화면이나 실제 쇼핑몰 실적은 공개 예시에 사용하지 않았습니다.
