# 아키텍처

강연 전사본 한 편을 **"장치 태그 → 구조 지도 → 반복 패턴 → 강의 블록"** 으로 환산하는 파이프라인입니다. 에이전트는 3개, 스킬은 5개이며, 단계 사이의 약속은 모두 `data/` 안의 **파일 계약**으로 고정되어 있습니다.

## 파이프라인

```mermaid
flowchart TD
    U["/talk-benchmark"] --> A["talk-benchmarker<br/>범위·권리 확정"]
    A --> N["skill: normalize-transcript"]
    N -->|transcript.normalized.md| T["transcript-tagger<br/>+ skill: tag-speech-devices"]
    T -->|segments.jsonl| M["skill: map-session-structure"]
    M -->|session-map.json| P["skill: extract-speaking-patterns"]
    P -->|patterns.json| V["tag-verifier<br/>(분석 추론을 보지 않음)"]
    V -->|verdicts.json| L["skill: build-lecture-plan"]
    L -->|lecture-plan.json| G{{"scripts/validate.py<br/>게이트"}}
    G -->|통과| R["scripts/build_plan.py"]
    G -->|실패| A
    R --> O["lecture-plan.md"]
```

## 파일 계약

| 단계 | 읽는 것 | 쓰는 것 | 스키마 |
|------|---------|---------|--------|
| 범위 확정 | 사용자 인자 | `scope.json` | `scope.schema.json` |
| 정리 | `inputs/transcript.*` | `transcript.normalized.md` | (형식은 스킬 문서) |
| 태깅 | 정리본, `tags.json` | `segments.jsonl` | `segment.schema.json` |
| 구조 지도 | `segments.jsonl`, `scope.json` | `session-map.json` | `session-map.schema.json` |
| 패턴 추출 | `segments.jsonl`, `session-map.json` | `patterns.json` | `pattern.schema.json` |
| 검증 | 정리본, `tags.json`, 대목 ID·태그, 패턴 주장 | `verdicts.json` | `verdicts.schema.json` |
| 강의 설계 | `session-map.json`, `patterns.json`, `verdicts.json` | `lecture-plan.json` | `lecture-plan.schema.json` |
| 조립 | 위 전부 | `lecture-plan.md` | `lecture-plan-skeleton.md` |

각 단계는 **앞 단계의 파일만** 읽습니다. 대화 기억으로 이어 붙이지 않기 때문에, 단계를 다른 런타임·다른 사람에게 넘겨도 계약만 지키면 이어집니다.

## 신뢰 경계

```
태깅자(transcript-tagger)      패턴 추출(skill)              검증자(tag-verifier)
  요약·태그를 씀        ──►     주장·대목 ID를 씀    ──►     읽는 것: 정리본 + 태그 + 주장·ID
                                                            못 보는 것: 요약 문장, 패턴 이름,
                                                                       해석 메모, 강의 활용안
```

검증자가 태깅자의 *요약 문장*을 보지 않는 이유: 요약이 태그를 정당화하도록 쓰여 있으면 검증이 같은 눈으로 읽게 됩니다. 검증자는 원본(정리본)을 다시 읽고 판단합니다.

## 게이트(`scripts/validate.py`)가 막는 것

- 전사본 품질 미달(정상 인식 60% 미만, 파편 발화 30% 초과, 화자 구분 불신)
- 어휘 밖 태그, 시각이 거꾸로 가는 대목, 파트 범위를 벗어난 대목
- 세션 지도의 길이 합·`tag_counts` 가 대목 재계산과 다름
- 인용된 대목 ID가 없음, `counted` 패턴의 재계산 불일치, 판정 없는 패턴
- `recount_reproduced` 가 실제 재계산과 다르게 적힘 (검증자의 거짓 보고)
- 반려된 패턴을 강의 블록에 사용, 블록 시간의 빈틈·겹침, 휴식 블록의 패턴
- `own_story` 블록이 연사 사례를 쓰도록 표시됨
- 외부 출처인데 출처 표기가 없음, 40자 넘는 따옴표 구간(원문 복사 의심)

게이트가 실패하면 조립(`build_plan.py`)을 하지 않는 것이 규칙입니다.
