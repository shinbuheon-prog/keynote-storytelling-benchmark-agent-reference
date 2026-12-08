# keynote-storytelling-benchmark-agent-reference

> **강연·키노트 벤치마킹** — 잘 짜인 강연 한 편의 전사본을 **말하기 장치 태그 → 세션 구조 지도 → 반복 패턴 → 내 강의의 시간 블록**으로 환산하는 작업을, **AI 에이전트 + 스킬 구조**로 재현할 수 있게 남겨 둔 레퍼런스 설계 저장소입니다.

이 저장소에는 **전사본 원문, 연사의 문장·수치·사례가 들어 있지 않습니다.** 들어 있는 것은 "어떤 에이전트가, 어떤 스킬을, 어떤 순서로, 어떤 출처·증거 규칙 아래 돌리면 같은 종류의 벤치마킹 문서가 나오는가"라는 **설계 구조**뿐입니다. 플러그인으로 설치해 써도 되고, 구조만 복제해 자기 환경에 맞게 바꿔도 됩니다.

## 핵심 아이디어

1. **내용이 아니라 장치를 본다.** "무슨 말을 했나"가 아니라 "오프닝·프레임·스토리·전환·질문·핵심·응대·클로징(+문제제기·비유·숫자·유보·솔직)" 같은 *말하기 장치*가 어디에 놓였는가를 기록합니다.
2. **원문을 옮기지 않는다.** 대목은 바꿔 쓴 한 문장으로 요약합니다. 연사의 수치·사례는 값을 옮기지 않고, 인용할 때는 "연사 발언"으로 출처를 밝힙니다.
3. **패턴은 반증 가능한 주장이다.** 모든 패턴에 대목 ID와 증거 등급(관찰/집계/추정)이 붙고, 집계는 다시 세어 볼 수 있습니다.
4. **분석자와 검증자를 분리한다.** 검증자는 태깅 요약과 패턴 이름을 보지 못한 채 원본을 다시 읽고 *확인·약화·반려*를 냅니다. 검증자의 보고도 게이트가 재계산으로 점검합니다.
5. **장치의 위치만 가져오고 스토리 자리는 비워 둔다.** 강의 블록 설계에서 스토리 자리는 `own_story` 로 고정되어 강의자 본인의 사례로 채워집니다.

## 구조

```
.
├── .claude-plugin/
│   ├── plugin.json                 # 플러그인 매니페스트
│   └── marketplace.json            # 단독 마켓플레이스(설치용)
├── commands/
│   └── talk-benchmark.md           # /talk-benchmark — 전체 파이프라인 진입점
├── agents/
│   ├── talk-benchmarker.md         # 오케스트레이터(범위·권리→…→게이트→조립)
│   ├── transcript-tagger.md        # 대목 나누기 + 태그 + 바꿔 쓴 요약
│   └── tag-verifier.md             # 태그 표본 점검 + 패턴 반증 (분석 추론을 보지 않음)
├── skills/
│   ├── talk-benchmark-intake/      # 전사본을 붙여넣으면 출처·권리 확인 후 파이프라인 시작
│   ├── normalize-transcript/       # 오탈자·말더듬 정리, [확인 필요] 표시
│   ├── tag-speech-devices/         # 13개 태그 부여 + references/tag-definitions.md
│   ├── map-session-structure/      # 파트·길이·역할·태그 분포·강의 환산
│   ├── extract-speaking-patterns/  # 패턴 후보 → 대목 ID·증거 등급·재계산 규칙
│   └── build-lecture-plan/         # 검증 통과 패턴 → 강의 블록 설계
├── docs/
│   ├── ARCHITECTURE.md             # 파이프라인·파일 계약·신뢰 경계·게이트
│   ├── TAGS.md                     # 태그 어휘와 구분 규칙
│   ├── PATTERNS.md                 # 증거 등급·표현 규칙·후보 목록
│   ├── LECTURE_MAPPING.md          # 비율 환산·블록 유형·기본 틀
│   ├── ATTRIBUTION.md              # 출처·저작권·공개 범위 원칙
│   └── DESIGN_DECISIONS.md         # 왜 이렇게 설계했는가
├── templates/
│   ├── tags.json                   # 태그 어휘 (검증기가 읽는 기준)
│   ├── scope / segment / session-map / pattern / verdicts / lecture-plan .schema.json
│   └── lecture-plan-skeleton.md    # 결과 문서 골격
├── scripts/
│   ├── validate.py                 # 스키마 + 교차 규칙 검증 (조립 전 게이트)
│   └── build_plan.py               # 반려 제외·약화 치환 후 강의 설계 문서 조립
├── examples/fixture/               # 가상 데이터 한 세트 (scope→verdicts→lecture-plan.sample.md)
└── data/                           # 작업 폴더 (git 추적 제외)
```

## 파이프라인

```
/talk-benchmark
   │
   ▼
[benchmarker] 범위·권리 확정 (전사본 출처, 총 길이, 목표 강의 길이)
   │
   ▼
[skill: normalize-transcript] ─► transcript.normalized.md
   │
   ▼
[transcript-tagger + skill: tag-speech-devices] ─► segments.jsonl
   │
   ▼
[skill: map-session-structure] ─► session-map.json
[skill: extract-speaking-patterns] ─► patterns.json
   │
   ▼
[tag-verifier] 분석 추론을 보지 않고 반증 ─► verdicts.json (확인/약화/반려)
   │
   ▼
[skill: build-lecture-plan] ─► lecture-plan.json
   │
   ▼
[scripts/validate.py] 게이트 ─► [scripts/build_plan.py] ─► lecture-plan.md
```

## 태그 어휘

| 구분 | 태그 |
|------|------|
| 핵심 8 | 오프닝 · 스토리 · 프레임 · 전환 · 질문 · 핵심 · 응대 · 클로징 |
| 확장 5 | 문제제기 · 비유 · 숫자 · 유보 · 솔직 |

정의와 구분 규칙은 [`docs/TAGS.md`](docs/TAGS.md).

## 사용법

### 플러그인으로 설치

```
/plugin marketplace add <owner>/keynote-storytelling-benchmark-agent-reference
/plugin install keynote-benchmark@keynote-storytelling-benchmark-agent-reference
```

전사본을 대화에 붙여넣거나 첨부하면 `talk-benchmark-intake` 스킬이 출처·권리 상태를 한 번 묻고 시작합니다. 명령으로 직접 시작하려면 `/talk-benchmark` 를 씁니다.

필요한 입력은 **전사본 한 편**(`data/inputs/` 에 둠)과 **출처·권리 상태**뿐입니다. 외부 커넥터는 필요 없습니다.

### 언어

전사본은 한국어·영어·일본어 어느 쪽이든 됩니다(`scope.json` 의 `language`). 요약·패턴·설계 문서는 `output_language`(ko/en/ja, 기본 ko)로 쓰입니다. 언어별 판단 메모는 [`docs/TAGS.md`](docs/TAGS.md).

### 가상 데이터로 먼저 돌려 보기

```bash
pip install jsonschema                 # 없어도 교차 규칙은 검사됨
python3 scripts/validate.py            # examples/fixture 검증 → OK
python3 scripts/build_plan.py          # examples/fixture/lecture-plan.sample.md 생성
python3 scripts/validate.py data       # 실제 실행 결과(data/)를 조립 전에 검증
```

일본어 확인용 가상 데이터는 `examples/fixture-ja/` 에 있습니다 (`python3 scripts/validate.py examples/fixture-ja`). 완곡 표현(「かもしれません」)을 `유보`로 잘못 세는 함정을 `PT-03` 반려로 담았습니다.

회의 자료용 가상 데이터는 `examples/fixture-meeting/` 에 있습니다 (`python3 scripts/validate.py examples/fixture-meeting`). `content_kind: meeting`(강의 블록 설계 생략), 용어집(`glossary`), 화자 경계 보정(`diarization: partial`)을 보여 줍니다.

픽스처에는 확인·약화·반려 판정이 모두 들어 있어 (`PT-04` 약화, `PT-06` 반려) 검증이 설계에 어떻게 반영되는지 볼 수 있습니다.

### 구조만 복제

`agents/` 와 `skills/` 의 마크다운은 다른 에이전트 런타임의 지침으로 옮겨 쓸 수 있도록 도구 이름에 의존하는 부분을 최소화했습니다. 입력부는 `skills/normalize-transcript/SKILL.md` 한 곳이므로, 전사본 형식(자막 파일, 회의록 도구 export 등)이 다르면 그 파일만 바꾸면 됩니다.

## 이 저장소에 *없는* 것

- 벤치마킹 대상 강연의 전사본 원문, 연사의 문장·수치·사례
- 실제 연사·행사·소속의 식별 정보
- 실행 결과물 (`data/` 는 `.gitignore` 로 제외)

자세한 원칙은 [`docs/ATTRIBUTION.md`](docs/ATTRIBUTION.md).

## 라이선스

MIT — [LICENSE](LICENSE)
