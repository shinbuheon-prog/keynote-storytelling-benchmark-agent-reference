---
name: talk-benchmark-intake
description: 사용자가 강연·키노트·세미나 전사본(한국어·영어·일본어 등)을 붙여넣거나 첨부하며 분석·벤치마킹·강의 설계에 쓰고 싶다고 할 때 사용. Use when the user pastes or attaches a talk, keynote or seminar transcript and wants it analyzed, benchmarked or turned into a lecture plan. 講演・基調講演・セミナーの文字起こしを貼り付け、分析・ベンチマーク・講義設計に使いたいとき。출처·권리 상태를 한 번 확인한 뒤 talk-benchmarker 파이프라인을 시작한다.
---

# talk-benchmark-intake

전사본이 대화에 들어왔을 때의 *입구*입니다. 파이프라인 자체는 `/talk-benchmark` 와 `talk-benchmarker` 에이전트가 같습니다.

## 언제 쓰나

- 전사본(자막·회의록·자동 전사 텍스트)이 붙여넣어지거나 첨부되었고, 사용자가 "분석", "벤치마킹", "구조 뽑아줘", "내 강의에 쓰고 싶다" 류의 의도를 보일 때.
- 단순 요약·번역·교정 요청에는 쓰지 않는다.

## 절차

1. **전사본을 파일로 저장한다.** 붙여넣은 텍스트는 `data/inputs/transcript.txt` 로 옮긴다. 길면 통째로 대화에 되풀이하지 않는다.
2. **한 번에 묻는다** (이미 말한 것은 묻지 않는다):
   - 출처: 연사·행사·날짜·URL (본인 강연이면 "본인")
   - 권리 상태: `own` / `licensed_transcript` / `public_talk_with_attribution` (불명확하면 `public_talk_with_attribution` 로 두고 출처 표기를 필수로 한다)
   - 목표 강의 길이(분). 모르면 120.
   - 산출물 언어(`output_language`: ko/en/ja). 모르면 사용자가 쓰는 언어. 전사본 언어(`language`)와 달라도 된다.
3. **자료 종류를 확인한다.** 연설·강연(`talk`)이 아니라 사내 회의(`meeting`)·인터뷰(`interview`)이면 사용자에게 알린다: 태그 어휘(오프닝·프레임·스토리 …)가 맞지 않는 대목이 많다. `meeting` 은 패턴 추출·검증까지만 하고 강의 블록 설계는 하지 않는다(목표 강의 길이도 묻지 않는다). `interview` 는 강의 블록 설계까지 가능하다. 개인 식별 정보가 있는 자료는 `contains_personal_data: true` 로 두고, 산출물에 이름을 옮기지 않으며 `data/` 밖으로 내보내지 않는다.
4. **총 길이를 확인한다.** 전사본에 시각이 있으면 마지막 시각, 없으면 사용자에게 묻는다. 시각이 전혀 없으면 `[시각 없음]` 모드로 진행하되 구조 지도의 길이 항목은 신뢰할 수 없다고 `scope.json` 의 `notes` 에 적는다.
5. `normalize-transcript` 의 품질 점검과 용어집 초안(제품명·회사명 오인식)을 먼저 거친다. 걸리면 거기서 멈추고 이유와 필요한 것(더 나은 전사본, 화자 수동 지정)을 알린다.
6. `data/scope.json` 을 만들고 `talk-benchmarker` 에이전트에 넘긴다.
7. 끝나면 핵심 패턴 3개, 강의 블록 표, 검증에서 걸러진 항목 수, 산출물 위치만 답한다.

## 하지 않는 것

- 전사본 원문을 답변이나 산출물에 길게 되풀이하기.
- 출처·권리 상태가 정해지기 전에 분석 시작하기.
