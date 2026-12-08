#!/usr/bin/env python3
"""data/ (또는 examples/fixture/) 의 파이프라인 산출물을 스키마와 교차 규칙으로 검증한다.

사용: python3 scripts/validate.py [디렉터리]   (기본: examples/fixture)
스키마 검증에는 `pip install jsonschema` 가 필요하다. 없으면 교차 규칙만 검사한다.
종료 코드: 0 통과 / 1 실패
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = ROOT / "templates"

try:
    import jsonschema
except ImportError:
    jsonschema = None

errors = []


def err(msg):
    errors.append(msg)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def schema_check(instance, schema_name, label):
    if jsonschema is None:
        return
    schema = load(TPL / schema_name)
    v = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    for e in v.iter_errors(instance):
        path = "/".join(str(p) for p in e.absolute_path) or "(root)"
        err(f"{label}: {path}: {e.message}")


def to_sec(ts):
    h, m, s = (int(x) for x in ts.split(":"))
    return h * 3600 + m * 60 + s


# 언어별 한도: 글자 수 기준이므로 영어는 단어 밀도가 낮아 더 길게 잡는다.
LIMITS = {"ko": {"quote": 40, "summary": 140}, "ja": {"quote": 40, "summary": 140}, "en": {"quote": 100, "summary": 280}}
QUOTE_LIMIT = 40
QUOTE_RE = re.compile(r"[“\"「『]([^”\"」』]{41,})[”\"」』]")


def quote_guard(text, label):
    """따옴표로 감싼 구간이 언어별 한도를 넘으면 원문 복사로 의심한다."""
    if isinstance(text, str) and QUOTE_RE.search(text):
        err(f"{label}: {QUOTE_LIMIT}자를 넘는 따옴표 구간이 있다 (원문 인용 금지, docs/ATTRIBUTION.md)")


def main():
    d = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "examples" / "fixture"
    scope = load(d / "scope.json")
    smap = load(d / "session-map.json")
    patterns = load(d / "patterns.json")
    vfile = load(d / "verdicts.json")
    plan_path = d / "lecture-plan.json"
    segs = [json.loads(l) for l in (d / "segments.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    meeting = scope.get("content_kind") == "meeting"
    plan = load(plan_path) if plan_path.exists() else None
    if plan is None and not meeting:
        err("lecture-plan.json 이 없다 (content_kind=meeting 일 때만 생략할 수 있다)")
    vocab_doc = load(TPL / "tags.json")
    vocab = set(vocab_doc["core"]) | set(vocab_doc["extended"])

    # ---- 스키마 ----
    schema_check(scope, "scope.schema.json", "scope")
    schema_check(smap, "session-map.schema.json", "session-map")
    schema_check(vfile, "verdicts.schema.json", "verdicts")
    if plan is not None:
        schema_check(plan, "lecture-plan.schema.json", "lecture-plan")
    for s in segs:
        schema_check(s, "segment.schema.json", f"segment {s.get('id')}")
    for p in patterns:
        schema_check(p, "pattern.schema.json", f"pattern {p.get('id')}")

    # ---- 규칙 0a: 언어별 한도 ----
    global QUOTE_LIMIT, QUOTE_RE
    out_lang = scope.get("output_language", "ko")
    if out_lang not in LIMITS:
        err(f"scope: output_language '{out_lang}' 는 ko/en/ja 중 하나여야 한다")
    lim = LIMITS.get(out_lang, LIMITS["ko"])
    QUOTE_LIMIT = lim["quote"]
    QUOTE_RE = re.compile(r"[“\"「『]([^”\"」』]{%d,})[”\"」』]" % (QUOTE_LIMIT + 1))
    for s in segs:
        if len(s["summary"]) > lim["summary"]:
            err(f"segment {s['id']}: 요약이 {out_lang} 한도 {lim['summary']}자를 넘는다 (바꿔 쓴 한 문장이어야 한다)")

    # ---- 규칙 0b: 전사본 품질 게이트 ----
    q = scope.get("quality")
    if q and not q.get("override_reason"):
        if q["coverage_ratio"] < 0.6:
            err(f"quality: 정상 인식 구간이 {q['coverage_ratio']:.0%} 로 60% 미만 — 분석 중단 (더 나은 전사본이 필요하다)")
        if q["fragment_ratio"] > 0.3:
            err(f"quality: 파편 발화가 {q['fragment_ratio']:.0%} 로 30% 초과 — 분석 중단")
        if q["diarization"] == "partial":
            if scope.get("content_kind") not in ("meeting", "interview"):
                err("quality: diarization=partial 은 meeting·interview 에서만 허용된다 (강연은 화자 경계가 구조 지도의 근거)")
            if q.get("diarization_repairs") is None:
                err("quality: diarization=partial 인데 diarization_repairs(고친 경계 오류 수)가 없다")
        elif q["diarization"] != "reliable":
            err("quality: 화자 구분이 신뢰되지 않는다 — 화자(host/speaker) 구분 없이는 구조 지도가 틀린다. 화자 수동 지정 후 override_reason 필요")

    # ---- 규칙 0: 출처·권리 ----
    kind = scope["source_kind"]
    external = kind not in ("fictional", "own")
    if external and not scope.get("source_attribution"):
        err(f"scope: source_kind={kind} 인데 source_attribution(연사·행사·날짜·URL)이 없다")

    # ---- 규칙 1: 대목 ----
    ids = [s["id"] for s in segs]
    if len(ids) != len(set(ids)):
        err("segments: 중복 ID가 있다")
    seg = {s["id"]: s for s in segs}
    prev = -1
    for s in segs:
        t = to_sec(s["ts"])
        if t < prev:
            err(f"segment {s['id']}: 시각이 이전 대목보다 앞선다")
        prev = t
        for tag in s["tags"]:
            if tag not in vocab:
                err(f"segment {s['id']}: 어휘 밖 태그 '{tag}'")
        quote_guard(s["summary"], f"segment {s['id']} summary")

    # ---- 규칙 1b: 용어집 — ASR 오인식 표기가 산출물에 남지 않았는가 ----
    gl = scope.get("glossary", [])
    for g in gl:
        if g["heard"] == g["canonical"]:
            err(f"glossary: '{g['heard']}' 의 heard 와 canonical 이 같다")
    def gloss_guard(text, label):
        for g in gl:
            if isinstance(text, str) and g["heard"] in text:
                err(f"{label}: ASR 오인식 표기 '{g['heard']}' 가 남아 있다 (→ '{g['canonical']}')")
    for s_ in segs:
        gloss_guard(s_["summary"], f"segment {s_['id']} summary")
    for p_ in patterns:
        for f in ("name", "claim", "lecture_use"):
            gloss_guard(p_.get(f), f"pattern {p_['id']} {f}")

    # ---- 규칙 2: 세션 지도 ----
    parts = smap["parts"]
    pid = {p["id"]: p for p in parts}
    if len(pid) != len(parts):
        err("session-map: 중복 파트 ID")
    cursor = 0
    for p in parts:
        if to_sec(p["start"]) != cursor:
            err(f"session-map {p['id']}: 시작 {p['start']} 이 이전 파트 끝과 이어지지 않는다")
        cursor = to_sec(p["start"]) + p["length_sec"]
    if cursor != smap["total_sec"]:
        err(f"session-map: 파트 길이 합 {cursor}s != total_sec {smap['total_sec']}s")
    if smap["total_sec"] != scope["total_sec"]:
        err("session-map.total_sec 이 scope.total_sec 과 다르다")
    if meeting:
        if smap.get("lecture_total_min") or any("lecture_equiv_min" in p for p in parts):
            err("session-map: meeting 은 강의 환산(lecture_total_min·lecture_equiv_min)을 쓰지 않는다")
    else:
        if smap.get("lecture_total_min") != scope.get("lecture_total_min"):
            err("session-map.lecture_total_min 이 scope 와 다르다")
        if any("lecture_equiv_min" not in p for p in parts):
            err("session-map: lecture_equiv_min 이 없는 파트가 있다")
        else:
            eq = sum(p["lecture_equiv_min"] for p in parts)
            if abs(eq - smap["lecture_total_min"]) > 0.05:
                err(f"session-map: lecture_equiv_min 합 {eq:.2f} != {smap['lecture_total_min']}")

    counts = {p["id"]: Counter() for p in parts}
    for s in segs:
        if s["part"] not in pid:
            err(f"segment {s['id']}: 지도에 없는 파트 {s['part']}")
            continue
        p = pid[s["part"]]
        lo, hi = to_sec(p["start"]), to_sec(p["start"]) + p["length_sec"]
        if not (lo <= to_sec(s["ts"]) < hi):
            err(f"segment {s['id']}: 시각 {s['ts']} 이 파트 {p['id']} 범위 밖")
        counts[s["part"]].update(s["tags"])
    for p in parts:
        want = {k: v for k, v in p["tag_counts"].items() if v}
        have = dict(counts[p["id"]])
        if want != have:
            err(f"session-map {p['id']}: tag_counts 가 segments 재계산과 다르다 (지도 {want} / 재계산 {have})")

    # ---- 규칙 3: 패턴 ----
    tag_total = Counter(t for s in segs for t in s["tags"])
    pat = {p["id"]: p for p in patterns}
    if len(pat) != len(patterns):
        err("patterns: 중복 ID")
    actual_ok = {}
    for p in patterns:
        for sid in p["segment_ids"]:
            if sid not in seg:
                err(f"pattern {p['id']}: 대목 {sid} 가 segments.jsonl 에 없다")
        if p["grade"] == "counted":
            rc = p.get("recount")
            if not rc:
                err(f"pattern {p['id']}: counted 인데 recount 가 없다")
            else:
                if rc["tag"] not in vocab:
                    err(f"pattern {p['id']}: recount 태그 '{rc['tag']}' 가 어휘 밖")
                actual = sum(
                    1 for s in segs if rc["tag"] in s["tags"] and (s["box"] or not rc.get("box_only"))
                )
                actual_ok[p["id"]] = (actual == rc["expected"])
        if p["grade"] == "inferred" and not p.get("alternative"):
            err(f"pattern {p['id']}: inferred 인데 alternative 가 없다")
        if external and any(seg[sid].get("figure") for sid in p["segment_ids"] if sid in seg) and not p.get("attribution"):
            err(f"pattern {p['id']}: 연사 수치(figure) 대목을 인용하는데 attribution 이 없다")
        quote_guard(p["claim"], f"pattern {p['id']} claim")
        quote_guard(p["lecture_use"], f"pattern {p['id']} lecture_use")

    # ---- 규칙 4: 판정 ----
    ver = {v["pattern_id"]: v for v in vfile["verdicts"]}
    for pid_ in sorted(set(pat) - set(ver)):
        err(f"pattern {pid_}: 판정이 없다 (검증 없이 사용 불가)")
    for pid_ in sorted(set(ver) - set(pat)):
        err(f"verdict {pid_}: 대응 패턴이 없다")
    for pid_, v in ver.items():
        c = v["checks"]
        if v["verdict"] == "confirmed" and not (c["segments_exist"] and c["notation_ok"]):
            err(f"verdict {pid_}: confirmed 인데 checks 가 통과하지 않았다")
        if v["verdict"] == "confirmed" and c.get("recount_reproduced") is False:
            err(f"verdict {pid_}: 재계산이 재현되지 않았는데 confirmed")
        if v["verdict"] == "weakened" and not v.get("suggested_rewrite"):
            err(f"verdict {pid_}: weakened 인데 suggested_rewrite 가 없다")
        if pid_ in actual_ok:
            claimed = c.get("recount_reproduced")
            if claimed is None:
                err(f"verdict {pid_}: counted 패턴인데 recount_reproduced 가 비어 있다")
            elif claimed != actual_ok[pid_]:
                err(f"verdict {pid_}: recount_reproduced={claimed} 이지만 실제 재계산 결과는 {actual_ok[pid_]}")
            if not actual_ok[pid_] and v["verdict"] == "confirmed":
                err(f"verdict {pid_}: 실제 재계산이 어긋나는데 confirmed")
    ta = vfile["tag_audit"]
    need = min(6, len(segs))
    if ta["sampled"] < need:
        err(f"tag_audit: 표본 {ta['sampled']} < 최소 {need}")
    if ta["sampled"] and len(ta["mismatches"]) / ta["sampled"] > 0.2:
        err("tag_audit: 어긋남 비율이 20% 초과 — 전체 재태깅 필요")
    for m in ta["mismatches"]:
        if m["segment_id"] not in seg:
            err(f"tag_audit: 없는 대목 {m['segment_id']}")

    # ---- 규칙 5: 강의 블록 ----
    blocks = plan["blocks"] if plan else []
    if plan and plan["lecture_total_min"] != scope.get("lecture_total_min"):
        err("lecture-plan.lecture_total_min 이 scope 와 다르다")
    cur = 0
    for b in blocks:
        if b["start_min"] != cur:
            err(f"block {b['id']}: 시작 {b['start_min']}분이 이전 블록 끝({cur}분)과 이어지지 않는다")
        if b["end_min"] <= b["start_min"]:
            err(f"block {b['id']}: 끝이 시작보다 앞선다")
        cur = b["end_min"]
        for pp in b["source_parts"]:
            if pp not in pid:
                err(f"block {b['id']}: 지도에 없는 파트 {pp}")
        for tag in b["tags"]:
            if tag not in vocab:
                err(f"block {b['id']}: 어휘 밖 태그 '{tag}'")
        for ptid in b["pattern_ids"]:
            if ptid not in pat:
                err(f"block {b['id']}: 없는 패턴 {ptid}")
            elif ver.get(ptid, {}).get("verdict") == "rejected":
                err(f"block {b['id']}: 반려된 패턴 {ptid} 를 사용했다")
        if b["slot_type"] == "break" and (b["pattern_ids"] or b["tags"]):
            err(f"block {b['id']}: 휴식 블록에 패턴·태그가 있다")
        if b["slot_type"] == "own_story" and b.get("use_original_story") is not False:
            err(f"block {b['id']}: own_story 블록은 use_original_story=false 여야 한다")
        if b["slot_type"] == "own_story" and b.get("fill_with") != "presenter_own_case":
            err(f"block {b['id']}: own_story 블록은 fill_with=presenter_own_case 여야 한다")
        if b["slot_type"] == "practice" and not b.get("deliverable"):
            err(f"block {b['id']}: practice 블록에 deliverable 이 없다")
        quote_guard(b["title"], f"block {b['id']} title")
    if plan and cur != plan["lecture_total_min"]:
        err(f"lecture-plan: 마지막 블록 끝 {cur}분 != 목표 {plan['lecture_total_min']}분")

    if errors:
        print(f"FAIL ({len(errors)})")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    note = "" if jsonschema else "  (jsonschema 미설치: 스키마 검사는 건너뜀)"
    print(f"OK — segments {len(segs)}, patterns {len(patterns)}, blocks {len(blocks)}{' (meeting: 강의 블록 설계 생략)' if meeting and plan is None else ''}{note}")


if __name__ == "__main__":
    main()
