# data/

파이프라인이 실행되는 작업 폴더입니다. **이 폴더의 내용은 git 에 올라가지 않습니다** (`.gitignore`).

| 파일 | 만드는 단계 | 내용 |
|------|-------------|------|
| `scope.json` | 범위 확정 | 전사본 출처·권리 상태·총 길이·목표 강의 길이 |
| `inputs/transcript.*` | 사용자가 둠 | 전사본 원문(권리가 확인된 것만) |
| `transcript.normalized.md` | normalize-transcript | 오탈자·말더듬 정리본, 불확실 대목 표시 |
| `segments.jsonl` | tag-speech-devices | 대목 1개 = 1줄, 태그·요약(원문 아님) |
| `session-map.json` | map-session-structure | 파트·길이·역할·강의 환산 |
| `patterns.json` | extract-speaking-patterns | 반복되는 말하기 패턴 |
| `verdicts.json` | tag-verifier | 태그 표본 점검 + 패턴 판정 |
| `lecture-plan.json` | build-lecture-plan | 강의 블록 설계 |

전사본 원문은 `data/inputs/` 에만 둡니다. 가상 데이터 한 세트는 `examples/fixture/` 에 있습니다.
