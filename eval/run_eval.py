"""Run the eval suite and emit `eval/report.md`.

Loads `eval/eval_questions.json`, runs each question through the full
pipeline, and scores three things:

    Retrieval hit rate -- did at least one of `expected_sources_contain`
                          appear in any top-5 chunk URL?
    Topic coverage     -- fraction of `expected_topics` strings that
                          appear (case-insensitive substring) in the
                          model's answer.
    Latency            -- per-stage and end-to-end wall-clock seconds.
                          Reported as p50 and p95.

Output: `eval/report.md`. Each run overwrites the previous report.

Usage:
    python eval/run_eval.py
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.pipeline import ask

_EVAL_QUESTIONS_PATH = _ROOT / "eval" / "eval_questions.json"
_REPORT_PATH = _ROOT / "eval" / "report.md"


def _percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile. `pct` is in [0, 1].

    Args:
        values: Numeric samples (any order).
        pct: Quantile, e.g. 0.5 for median, 0.95 for p95.

    Returns:
        The sample at the requested rank, or 0.0 for an empty input.
    """
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, int(round(pct * (len(ordered) - 1)))))
    return ordered[idx]


def _score_retrieval(
    expected_sources: list[str], retrieved_urls: list[str]
) -> tuple[bool, list[str]]:
    """Did at least one expected URL substring appear in the retrieved set?

    Args:
        expected_sources: Lower-cased URL substrings the question
            was authored to require.
        retrieved_urls: Lower-cased URLs of the top-k retrieved chunks.

    Returns:
        (hit, list_of_matched_substrings)
    """
    matched: list[str] = []
    for expected in expected_sources:
        if any(expected in url for url in retrieved_urls):
            matched.append(expected)
    return bool(matched), matched


def _score_topics(
    expected_topics: list[str], answer_text: str
) -> tuple[float, list[str], list[str]]:
    """Fraction of expected topics that appear in `answer_text`.

    Args:
        expected_topics: Lower-cased substrings expected in the answer.
        answer_text: The model's answer (will be lower-cased).

    Returns:
        (coverage in [0, 1], list_of_hit_topics, list_of_missed_topics)
    """
    if not expected_topics:
        return 1.0, [], []
    lower = answer_text.lower()
    hits: list[str] = []
    misses: list[str] = []
    for topic in expected_topics:
        if topic in lower:
            hits.append(topic)
        else:
            misses.append(topic)
    return len(hits) / len(expected_topics), hits, misses


def _evaluate_one(question_data: dict) -> dict:
    """Run one eval question through the pipeline and score it.

    Args:
        question_data: One entry from `eval_questions.json`.

    Returns:
        A dict combining the question metadata, scores, latency, and
        the model's answer. Includes an `error` key if the pipeline
        raised.
    """
    question = question_data["question"]
    expected_topics = [t.lower() for t in question_data.get("expected_topics", [])]
    expected_sources = [
        s.lower() for s in question_data.get("expected_sources_contain", [])
    ]
    category = question_data.get("category", "")

    record: dict = {
        "category": category,
        "question": question,
        "expected_topics": expected_topics,
        "expected_sources_contain": expected_sources,
    }
    try:
        result = ask(question, k=5)
    except Exception as exc:  # noqa: BLE001 - we surface every failure mode
        record["error"] = f"{type(exc).__name__}: {exc}"
        return record

    retrieved_urls = [
        c.metadata.get("source_url", "").lower() for c in result.chunks
    ]
    retrieval_hit, sources_matched = _score_retrieval(
        expected_sources, retrieved_urls
    )
    topic_coverage, topics_hit, topics_missed = _score_topics(
        expected_topics, result.answer.answer
    )

    record.update(
        {
            "answer": result.answer.answer,
            "retrieved_urls": retrieved_urls,
            "retrieval_hit": retrieval_hit,
            "sources_matched": sources_matched,
            "topic_coverage": topic_coverage,
            "topics_hit": topics_hit,
            "topics_missed": topics_missed,
            "latency_total_s": result.latency.total_seconds,
            "latency_retrieve_s": result.latency.retrieve_seconds,
            "latency_generate_s": result.latency.generate_seconds,
            "tokens_used": result.answer.tokens_used,
        }
    )
    return record


def _aggregate(records: list[dict]) -> dict:
    """Compute headline metrics over all per-question records."""
    total = len(records)
    successful = [r for r in records if "error" not in r]
    retrieval_hits = sum(1 for r in successful if r.get("retrieval_hit"))
    topic_coverages = [
        r["topic_coverage"]
        for r in successful
        if r.get("topic_coverage") is not None
    ]
    latencies = [r["latency_total_s"] for r in successful]
    return {
        "total_questions": total,
        "successful": len(successful),
        "errored": total - len(successful),
        "retrieval_hit_rate": retrieval_hits / total if total else 0.0,
        "retrieval_hits": retrieval_hits,
        "mean_topic_coverage": (
            statistics.mean(topic_coverages) if topic_coverages else 0.0
        ),
        "latency_p50_s": _percentile(latencies, 0.50),
        "latency_p95_s": _percentile(latencies, 0.95),
        "latency_mean_s": statistics.mean(latencies) if latencies else 0.0,
        "total_tokens": sum(r.get("tokens_used", 0) for r in successful),
    }


def _category_breakdown(records: list[dict]) -> dict[str, dict]:
    """Per-category aggregates: hit rate and topic coverage."""
    by_cat: dict[str, list[dict]] = {}
    for r in records:
        if "error" in r:
            continue
        by_cat.setdefault(r["category"] or "(uncategorized)", []).append(r)

    out: dict[str, dict] = {}
    for cat, rs in sorted(by_cat.items()):
        n = len(rs)
        hits = sum(1 for r in rs if r["retrieval_hit"])
        cov = statistics.mean(r["topic_coverage"] for r in rs)
        out[cat] = {
            "n": n,
            "hits": hits,
            "hit_rate": hits / n if n else 0.0,
            "topic_coverage": cov,
        }
    return out


def _failure_modes(records: list[dict]) -> dict[str, list[dict]]:
    """Bucket failure cases for the report."""
    return {
        "errored": [r for r in records if "error" in r],
        "retrieval_miss": [
            r
            for r in records
            if "error" not in r and not r.get("retrieval_hit")
        ],
        "low_topic_coverage": [
            r
            for r in records
            if "error" not in r
            and r.get("topic_coverage", 1.0) < 0.5
            and r.get("retrieval_hit")
        ],
    }


def _write_report(records: list[dict]) -> None:
    """Render `eval/report.md` from the per-question records."""
    agg = _aggregate(records)
    by_cat = _category_breakdown(records)
    failures = _failure_modes(records)

    lines: list[str] = []
    lines.append("# Analytics Co-pilot — Evaluation Report")
    lines.append("")
    lines.append(f"_Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}_")
    lines.append("")
    lines.append("## Headline metrics")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Questions | {agg['total_questions']} |")
    lines.append(
        f"| Retrieval hit rate | "
        f"{agg['retrieval_hits']}/{agg['total_questions']} = "
        f"{agg['retrieval_hit_rate']:.0%} |"
    )
    lines.append(
        f"| Mean topic coverage | {agg['mean_topic_coverage']:.0%} |"
    )
    lines.append(f"| Latency p50 | {agg['latency_p50_s']:.2f} s |")
    lines.append(f"| Latency p95 | {agg['latency_p95_s']:.2f} s |")
    lines.append(f"| Latency mean | {agg['latency_mean_s']:.2f} s |")
    lines.append(f"| Total tokens consumed | {agg['total_tokens']:,} |")
    lines.append(f"| Errors | {agg['errored']} |")
    lines.append("")
    lines.append("## By category")
    lines.append("")
    lines.append(
        "| Category | n | retrieval hits | hit rate | topic coverage |"
    )
    lines.append("|---|---|---|---|---|")
    for cat, stats in by_cat.items():
        lines.append(
            f"| {cat} | {stats['n']} | {stats['hits']} | "
            f"{stats['hit_rate']:.0%} | {stats['topic_coverage']:.0%} |"
        )
    lines.append("")
    lines.append("## Failure modes")
    lines.append("")
    if failures["errored"]:
        lines.append("### Errored")
        for r in failures["errored"]:
            lines.append(f"- **Q:** {r['question']}")
            lines.append(f"  - error: `{r['error']}`")
        lines.append("")
    if failures["retrieval_miss"]:
        lines.append("### Retrieval miss")
        lines.append(
            "Expected source not in top-5. Indicates either the corpus "
            "lacks the page or retrieval ranks something else higher."
        )
        for r in failures["retrieval_miss"]:
            lines.append(f"- **Q:** {r['question']}")
            lines.append(
                f"  - expected URL containing: `{r['expected_sources_contain']}`"
            )
            short_urls = [u.replace("https://posthog.com", "") for u in r["retrieved_urls"]]
            lines.append(f"  - actually retrieved: `{short_urls}`")
        lines.append("")
    if failures["low_topic_coverage"]:
        lines.append("### Low topic coverage (retrieval was a hit)")
        lines.append(
            "Expected topics missing from the answer. Could indicate "
            "weak phrasing in the answer, or expected_topics that are "
            "too specific."
        )
        for r in failures["low_topic_coverage"]:
            lines.append(f"- **Q:** {r['question']}")
            lines.append(
                f"  - missed topics: `{r['topics_missed']}` "
                f"(coverage {r['topic_coverage']:.0%})"
            )
        lines.append("")
    if not any(failures.values()):
        lines.append("_No failure modes triggered. Either the suite is too "
                     "easy or the system is working unusually well._")
        lines.append("")
    lines.append("## Per-question detail")
    lines.append("")
    for i, r in enumerate(records, start=1):
        lines.append(f"### Q{i}. {r['question']}")
        lines.append(f"- category: `{r['category']}`")
        if "error" in r:
            lines.append(f"- **error:** `{r['error']}`")
            lines.append("")
            continue
        lines.append(
            f"- retrieval: {'HIT' if r['retrieval_hit'] else 'MISS'} "
            f"(matched: `{r['sources_matched']}`)"
        )
        lines.append(
            f"- topic coverage: {r['topic_coverage']:.0%} "
            f"(hit: `{r['topics_hit']}`, missed: `{r['topics_missed']}`)"
        )
        lines.append(
            f"- latency: {r['latency_total_s']:.2f}s "
            f"(retrieve {r['latency_retrieve_s']:.2f}s, "
            f"generate {r['latency_generate_s']:.2f}s)"
        )
        lines.append(f"- tokens: {r['tokens_used']}")
        short_urls = [u.replace("https://posthog.com", "") for u in r["retrieved_urls"]]
        lines.append(f"- top-5 retrieved: `{short_urls}`")
        lines.append("")
        lines.append("**Answer:**")
        lines.append("")
        lines.append("> " + r["answer"].replace("\n", "\n> "))
        lines.append("")

    _REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    """Run the eval suite and write the report."""
    questions = json.loads(_EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
    print(f"running {len(questions)} eval questions...\n")

    records: list[dict] = []
    for i, qdata in enumerate(questions, start=1):
        print(f"[{i:2d}/{len(questions)}] {qdata['question']}")
        record = _evaluate_one(qdata)
        if "error" in record:
            print(f"      ERROR: {record['error']}")
        else:
            print(
                f"      retrieval={'HIT' if record['retrieval_hit'] else 'MISS'}  "
                f"coverage={record['topic_coverage']:.0%}  "
                f"latency={record['latency_total_s']:.2f}s"
            )
        records.append(record)

    print("\nwriting report...")
    _write_report(records)
    print(f"report at {_REPORT_PATH.relative_to(_ROOT)}")


if __name__ == "__main__":
    main()
