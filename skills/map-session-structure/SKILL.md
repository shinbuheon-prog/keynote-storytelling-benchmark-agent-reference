---
name: map-session-structure
description: 태그가 붙은 segments.jsonl 로 세션의 파트 구성(시각·길이·역할)과 파트별 태그 분포를 계산하고, 각 파트를 사용자의 강의 시간으로 환산해 session-map.json 을 만들 때 사용.
---

# map-session-structure

"이 세션은 시간을 어떻게 썼는가"를 숫자로 고정합니다. 해석은 다음 단계(`extract-speaking-patterns`)의 일입니다.

## 원칙

1. **파트는 전사본의 구분(사회자 전환, 형식 전환)을 따른다.** 분석자가 임의로 묶지 않는다.
2. **시간은 계산한다.** 길이는 다음 파트 시작 − 이번 파트 시작. 손으로 적은 길이를 쓰지 않는다.
3. **합이 맞아야 한다.** 파트 길이의 합 = 총 길이.
4. **환산은 비율로.** 강의 환산 분(`lecture_equiv_min`)은 `목표 강의 길이 × (파트 길이 ÷ 총 길이)` 를 기본값으로 하되, 사람 손으로 조정한 값은 `adjusted: true` 와 이유를 적는다.

## 절차

1. 사회자·형식 전환 대목(`전환`, `오프닝`, `클로징` + 화자 변경)으로 파트 경계를 잡는다.
2. 파트마다 `id`(P0…), `name`, `start`, `length_sec`, `role`(한 줄), `tag_counts`(파트 안 태그별 개수)를 계산한다.
3. 강의 환산 분을 채운다. 환산 합이 목표 강의 길이와 일치하는지 본다(반올림 차이는 가장 긴 파트에 흡수).
4. `data/session-map.json` 에 쓴다. 스키마: `templates/session-map.schema.json`.

## 체크

- [ ] 파트가 시간 순서대로 이어지고 빈틈·겹침이 없다
- [ ] `length_sec` 합 = `total_sec`
- [ ] `tag_counts` 합 = 해당 파트 대목들의 태그 총합
- [ ] 모든 대목의 `part` 가 지도에 있는 파트다
