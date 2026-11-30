"""Evaluate single-turn questions against the bundled restaurant PDFs."""

import argparse
import asyncio
import json
import os
import re
import unicodedata
from pathlib import Path

CASES = Path(__file__).resolve().parents[1] / "eval" / "cases.json"
TOP_K = 4


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"(?<=\w)['’](?=\w)", "", text)
    return " ".join(re.findall(r"\w+", text))


def missing_evidence(evidence, docs):
    passages = [(doc.metadata["source"], normalize(doc.page_content)) for doc in docs]
    return [
        (source, phrase)
        for source, phrases in evidence.items()
        for phrase in phrases
        if not any(
            source == actual_source and f" {normalize(phrase)} " in f" {passage} "
            for actual_source, passage in passages
        )
    ]


def answer_matches(case, answer):
    # shortcut: patterns check facts and refusal signals; review logged answers for meaning.
    answer = normalize(answer)
    return all(re.search(pattern, answer) for pattern in case["required"]) and not any(
        re.search(pattern, answer) for pattern in case.get("forbidden", [])
    )


async def evaluate(cases, retriever, chat=None):
    hits = grounded = answer_passes = 0
    for case in cases:
        docs = retriever.invoke(case["question"])
        evidence = case["evidence"]
        missing = missing_evidence(evidence, docs)
        status = "N/A"
        if evidence:
            grounded += 1
            hits += not missing
            status = "MISS" if missing else "HIT"

        print(f"\n[{status}] {case['id']} / {case['question']}")
        print("  Expected answer:", case["expected_answer"])
        print(
            "  Retrieved:",
            ", ".join(
                f"{doc.metadata['source']} p{doc.metadata['page'] + 1}" for doc in docs
            ),
        )
        for source, phrase in missing:
            print(f"  Missing from {source}: {phrase}")

        if chat is not None:
            prompt = chat.prompt.format(
                chat_history="No previous conversation.",
                context="\n\n".join(doc.page_content for doc in docs),
                question=case["question"],
            )
            tokens = [
                chunk.content
                async for chunk in chat.llm.astream(prompt)
                if chunk.content
            ]
            answer = "".join(tokens)
            passed = answer_matches(case, answer)
            answer_passes += passed
            print(f"  Answer {'PASS' if passed else 'FAIL'}: {answer}")

    print(
        f"\nRetrieval hit rate (top {TOP_K}): {hits}/{grounded} ({hits / grounded:.1%})"
    )
    print(f"Cases without expected PDF evidence: {len(cases) - grounded}")
    if chat is not None:
        print(
            f"End-to-end answer pass rate (automated): "
            f"{answer_passes}/{len(cases)} ({answer_passes / len(cases):.1%})"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--generate", action="store_true", help="Also call OpenRouter (paid)."
    )
    args = parser.parse_args()
    cases = json.loads(CASES.read_text(encoding="utf-8"))

    from dotenv import load_dotenv

    load_dotenv()
    if args.generate and os.getenv("OPENROUTER_API_KEY", "").strip():
        import main as chat

        asyncio.run(evaluate(cases, chat.retriever, chat))
        return

    if not os.getenv("OPENROUTER_API_KEY", "").strip():
        print(
            "Generation skipped because OPENROUTER_API_KEY is missing. Running retrieval only."
        )
    else:
        print("Running retrieval only. Use --generate to also score answers (paid).")

    from ingest import build_index

    index = build_index()
    if index is None:
        parser.exit(1, "No PDF chunks found. Run this script from backend/.\n")
    asyncio.run(evaluate(cases, index.as_retriever(search_kwargs={"k": TOP_K})))


if __name__ == "__main__":
    main()
