# 기본 보고서 입력 계약

`build_report.py`는 한국 시간의 **발급 코호트**와 원화 금액을 다룬다. 날짜 양 끝을 포함하며 사용 행은 발급일·사용일이 모두 해당 범위여야 한다. 다른 집계 방식이나 통화는 데이터만 바꿔 끼우지 말고 모델과 표시를 함께 바꾼다.

`meta.demo: true`는 가상 데이터 예시용이며, 보고서에 샘플 표시를 붙이고 관리자 링크를 비활성화한다. 실제 조회 결과에는 지정하지 않는다.

입력 JSON의 구조는 다음과 같다. 예시의 식별자·수치는 가상이다.

```json
{
  "meta": {
    "shop_name": "예시 쇼핑몰",
    "mall_id": "example-mall",
    "admin_origin": "https://example-mall.cafe24.com",
    "start_date": "2025-02-01",
    "end_date": "2025-02-28",
    "as_of": "2025-03-01T09:20:00+09:00",
    "capture_window": "2025.03.01 09:00–09:20 KST",
    "currency": "KRW",
    "collection_complete": true
  },
  "catalog_count": 2,
  "checked_count": 2,
  "no_period_issue_count": 1,
  "records": [
    {
      "id": "example-coupon",
      "name": "봄 프로모션 5% 쿠폰",
      "category": "프로모션",
      "created": "2025-01-20 10:00:00",
      "validity": "2025-02-01 ~ 2025-02-28",
      "campaign_date": "2025-02-01",
      "benefit": "5% 할인",
      "condition": "20,000원 이상",
      "issued": 10,
      "used": 1,
      "order_ids": ["example-order"],
      "source": "https://example-mall.cafe24.com/verified-coupon-view",
      "used_rows": [
        {"issued_at": "2025-02-02 10:00:00", "used_at": "2025-02-03 12:00:00", "order_id": "example-order"}
      ]
    }
  ],
  "orders": [
    {"order_id": "example-order", "original_amount": 30000, "paid_amount": 28500, "payment_status": "결제완료", "cancelled_quantity": 0, "return_quantity": 0, "refund_amount": null}
  ]
}
```

- `collection_complete`: 모든 대상 쿠폰·사용 페이지와 연결 주문을 확인한 뒤에만 true.
- `catalog_count`: 삭제 등을 포함해 확인한 쿠폰 목록 종수. `checked_count`: 기간에 관계있어 발급·사용 조회를 수행한 종수. `no_period_issue_count`: 그중 기간 내 발급이 없었던 종수. `records`는 기간 발급 수가 1 이상인 쿠폰만 담는다. `records` 종수 + `no_period_issue_count`는 `checked_count`와 같아야 한다.
- `records.id`: 쿠폰 번호. 이름이 같아도 번호가 다르면 별도 레코드. 보고서의 쿠폰명 요약에서만 합산한다. 삭제 표기는 이름에서 빼더라도 실제 원본 상태와 근거는 실행 폴더에 유지한다.
- `category`: 기본 분류는 `프로모션`, `신규가입`, 이름에 명시적으로 검증·테스트가 표시된 `검증용`. 다른 유형도 가능하다. 발급량이 작거나 특정 고객에게 발급됐다는 이유만으로 테스트로 단정하지 않는다.
- `issued`: 기간 필터로 확인한 장수. `used`: 해당 발급분이 기간 내 사용된 장수로, `used_rows` 길이와 같아야 한다. 한 주문에 여러 장이 쓰일 수 있으므로 장수와 주문 수를 같다고 가정하지 않는다.
- `used_rows`: 사용 이벤트만 포함. 발급·사용 타임스탬프는 Cafe24에 표시된 한국 현지 시간으로 보관한다. 이름·연락처·회원 ID를 넣지 않는다. 동일 쿠폰에서 동일 주문에 여러 장이 사용된 경우 임의로 사용 행을 중복 제거하지 않는다. 원본 행 식별자가 있으면 별도 원본 근거로 보관한다.
- `order_ids`: 사용 행에서 얻은 고유 주문번호 집합. 생략하면 렌더러가 파생한다. 제공하면 실제 사용 행과 일치해야 한다.
- `orders`: 위 주문번호들의 금액 목록. 중복 주문번호나 미연결·누락 주문은 오류다. `original_amount`는 **총 주문금액**, `paid_amount`는 **총 실결제금액**의 정수 원화 값이다. 미확인 값은 0이 아니라 수집 보완 대상이다.
- 취소·반품 수량이 있는 주문은 `claim_note`에 확인 결과와 표시 금액의 처리 기준을 적는다. `refund_amount`는 확인된 정수 금액 또는 null이며 null을 환불 0원으로 표현하지 않는다. 실제 결제 완료 여부는 주문 화면대로 기록한다.
- `source`: 이번 실행에서 관찰한 HTTPS 관리자 조회 링크. `admin_origin`과 같은 origin이어야 한다. 예시 URL을 실제 링크로 사용하지 않는다.
- `as_of`: 조회 시점, `capture_window`: 데이터 수집 시각 범위. 기간 종료가 과거라면 조회일과 분석 종료일을 구분한다. 수집 중 변동이 있으면 시간 범위를 그대로 밝힌다.

출력은 자체 포함 HTML과 `<출력 stem>.validation.json`이다. 검증 JSON에는 주문 중복 제거 합계, 유형별 집계, HTML 해시가 들어간다. 입력에 고객 필드가 섞여 있어도 렌더러는 허용된 집계 필드만 HTML에 포함한다.
