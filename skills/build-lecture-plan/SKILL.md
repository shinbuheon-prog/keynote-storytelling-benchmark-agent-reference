---
name: build-lecture-plan
description: 검증을 통과한 패턴과 세션 지도를 사용자의 강의(예: 2시간 온보딩) 시간 블록으로 환산해 lecture-plan.json 을 만들 때 사용. 반려된 패턴은 쓰지 않고, 스토리 자리는 사용자 본인 사례로 비워 둔다.
---

# build-lecture-plan

벤치마킹의 *출구*입니다. 연사의 내용이 아니라 **장치의 위치와 리듬**을 사용자의 강의 시간표로 옮깁니다.

## 원칙

1. **반려(`rejected`)된 패턴은 쓰지 않는다.** 약화(`weakened`)된 패턴은 `suggested_rewrite` 문장으로 쓴다.
2. **블록 시간은 이어지고 합이 맞는다.** 0분에서 시작해 목표 강의 길이에서 끝나며, 빈틈·겹침이 없다.
3. **스토리 자리는 비워 둔다.** `slot_type: own_story` 블록은 `fill_with: "presenter_own_case"`, `use_original_story: false`. 연사의 사례는 가져오지 않는다.
4. **휴식 블록에는 패턴이 없다.** (`slot_type: break`)
5. **실습 블록에는 산출물을 적는다.** (`deliverable`: 참가자가 그 시간에 무엇을 만들어 내는가)
6. **각 블록에 근거 파트를 단다.** `source_parts` 는 세션 지도에 있는 파트 ID.

## 기본 블록 틀 (120분 예)

| 분 | 블록 | slot_type | 가져오는 장치 |
|----|------|-----------|---------------|
| 0–5 | 오프닝: 질문 한 줄 + 세 가지 예고 + 오늘의 결과물 | structure | 오프닝·프레임 |
| 5–20 | 문제 제기 스토리 | own_story | 문제제기·스토리 |
| 20–45 | 개념 프레임 2개 + 각각 실제 사례 | own_story | 프레임·스토리·숫자 |
| 45–50 | 휴식 | break | — |
| 50–70 | 대화형 구간 | dialogue | 질문·응대 |
| 70–95 | 실습 | practice | 비유·핵심 |
| 95–115 | Q&A | qa | 응대·유보·솔직 |
| 115–120 | 클로징: 한 문장 + 행동 질문 | closing | 클로징·질문 |

이 틀은 예시이며, 세션 지도의 파트 비율에 따라 바뀝니다.

## 절차

1. `verdicts.json` 에서 `confirmed`/`weakened` 패턴만 추린다.
2. 세션 지도의 `lecture_equiv_min` 을 출발점으로 블록 길이를 정한다.
3. 블록마다 `pattern_ids`, `tags`, `source_parts` 를 단다.
4. `data/lecture-plan.json` 에 쓴다. 스키마: `templates/lecture-plan.schema.json`.

## 체크

- [ ] 블록이 0분에서 목표 길이까지 이어진다
- [ ] 반려된 패턴 ID가 어떤 블록에도 없다
- [ ] `own_story` 블록은 모두 `use_original_story: false`
- [ ] `break` 블록에 `pattern_ids` 가 없다
- [ ] 연사 수치를 인용한 블록에는 `attribution` 이 있다
