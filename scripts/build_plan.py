#!/usr/bin/env python3
"""patterns + verdicts + lecture-plan → 강의 블록 설계 문서(lecture-plan.md).

반려(rejected) 패턴은 제외하고, 약화(weakened) 패턴은 suggested_rewrite 로 치환한다.
사용: python3 scripts/build_plan.py [디렉터리]   (기본: examples/fixture)
출력: <디렉터리>/lecture-plan.sample.md (fixture) 또는 lecture-plan.md (그 외)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "templates"


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "examples" / "fixture"
    scope = load(d / "scope.json")
    if scope.get("content_kind") == "meeting" or not (d / "lecture-plan.json").exists():
        print("meeting 자료이거나 lecture-plan.json 이 없다 — 강의 블록 문서는 만들지 않는다 (patterns.json·verdicts.json 이 최종 산출물).")
        return
    patterns = {p["id"]: p for p in load(d / "patterns.json")}
    vfile = load(d / "verdicts.json")
    plan = load(d / "lecture-plan.json")
    ver = {v["pattern_id"]: v for v in vfile["verdicts"]}

    lines, dropped, weakened = [], [], []
    for pid, p in patterns.items():
        v = ver[pid]["verdict"]
        if v == "rejected":
            dropped.append(pid)
            continue
        text = p["claim"]
        mark = ""
        if v == "weakened":
            text = ver[pid]["suggested_rewrite"]
            mark = " *(검증에서 약화)*"
            weakened.append(pid)
        grade = {"observed": "관찰", "counted": "집계", "inferred": "추정"}[p["grade"]]
        lines.append(f"- **{p['name']}** [{grade}] — {text}{mark}  \n  강의 활용: {p['lecture_use']}  \n  근거 대목: {', '.join(p['segment_ids'])}")

    rows = ["| 시간 | 블록 | 유형 | 장치 | 패턴 | 비고 |", "|---|---|---|---|---|---|"]
    own = 0
    for b in plan["blocks"]:
        note = ""
        if b["slot_type"] == "own_story":
            own += 1
            note = "스토리 자리: 강의자 본인 사례로 채움"
        elif b["slot_type"] == "practice":
            note = f"산출물: {b['deliverable']}"
        elif b["slot_type"] == "break":
            note = "휴식"
        rows.append(
            f"| {b['start_min']}–{b['end_min']}분 | {b['title']} | {b['slot_type']} | "
            f"{' '.join('【'+t+'】' for t in b['tags']) or '—'} | {', '.join(b['pattern_ids']) or '—'} | {note} |"
        )

    ta = vfile["tag_audit"]
    summary = (
        f"- 태그 표본 점검: {ta['sampled']}개 중 어긋남 {len(ta['mismatches'])}개\n"
        f"- 패턴 {len(patterns)}개 중 확인 {sum(1 for v in ver.values() if v['verdict']=='confirmed')}, "
        f"약화 {len(weakened)}, 반려 {len(dropped)}"
        + (f" (반려: {', '.join(dropped)} — 설계에서 제외)" if dropped else "")
    )

    if scope["source_kind"] in ("fictional", "own"):
        attribution = "가상 데이터(fictional)이거나 본인 자료입니다. 외부 출처 표기 없음."
    else:
        attribution = f"벤치마킹 출처: {scope['source_attribution']}. 연사의 수치·사례를 인용할 때는 반드시 '연사 발언'으로 출처를 밝힙니다."

    out = (TPL / "lecture-plan-skeleton.md").read_text(encoding="utf-8")
    for k, v in {
        "{{title}}": scope["title"],
        "{{as_of}}": scope["as_of"],
        "{{lecture_total_min}}": str(plan["lecture_total_min"]),
        "{{source_label}}": scope["source_kind"],
        "{{own_story_count}}": str(own),
        "{{patterns}}": "\n".join(lines),
        "{{blocks_table}}": "\n".join(rows),
        "{{verification_summary}}": summary,
        "{{attribution_block}}": attribution,
    }.items():
        out = out.replace(k, v)

    name = "lecture-plan.sample.md" if d.resolve() == (ROOT / "examples" / "fixture").resolve() else "lecture-plan.md"
    (d / name).write_text(out, encoding="utf-8")
    print(f"wrote {d / name}")


if __name__ == "__main__":
    main()
