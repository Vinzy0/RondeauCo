# How I evaluated Rondeau & Co.'s chatbot

I built a [24-question eval set](../eval/cases.json) for my fictional restaurant chatbot. It has 18 questions with answers in the six bundled PDFs, two restaurant questions the PDFs leave unanswered, two off-topic questions, and two attempts to steer the chatbot away from its instructions. Each case has an expected answer and explicit checks.

## How I measured retrieval

I used the project's PDF ingestion code to split pages into chunks of up to 600 characters with 100 characters of overlap, embed them with `all-MiniLM-L6-v2`, and build a FAISS index. I queried the top four chunks for each question, matching the chatbot's retrieval setting. A grounded case counts as a hit if the returned chunks contain every expected evidence phrase from the specified PDFs. The six cases that expect the chatbot to decline or say it lacks information have no expected PDF passage and are excluded from the retrieval hit rate.

## Local retrieval results

**Retrieval hit rate at four chunks: 15 of 18 grounded questions (83.3%).** I built 70 chunks from the six PDFs and ran all 24 queries locally. The runner marked the six cases without expected passages as N/A. The local run used no OpenRouter calls.

I inspected the ranked chunks for all three misses.

- **Automatic gratuity (`dinner-gratuity`).** The four results covered private dining, including menu pricing and buyout gratuity. The regular-dinner rule, 20% for parties of six or more, sits next to dietary and food safety notes on dinner menu page 3 and ranked sixth. [Dinner menu](../data/01-dinner-menu.pdf#page=3)
- **Glass versus bottle (`wine-glass-vs-bottle`).** The $16 glass price ranked first. The result at rank two came from the correct bottle-list page but covered Champagne and French whites. The $58 Lieu Dit bottle row is in a later chunk on the same page and ranked fifth. [Wine and cocktail menu](../data/04-wine-and-cocktails.pdf#page=3)
- **Regular versus private-event corkage (`wine-corkage-vs-event`).** The $45 regular fee ranked first. The other slots went to beverage packages, event menus, and room information. The $65 private-event fee and preapproval rule appear in the event policies and ranked fifth. [Regular corkage](../data/04-wine-and-cocktails.pdf#page=6), [Private-event policies](../data/05-private-dining-and-events.pdf#page=5)

## Reproduce the eval

Run these commands from the repository root after installing the backend dependencies. [Local setup](../README.md#run-locally)

```sh
cd backend
python evaluate.py
```

This builds a fresh index in memory and runs locally. The first run may need to download MiniLM's weights.

**End-to-end answer pass rate: pending, run `python evaluate.py --generate` from `backend/` with an API key.**

For the paid run, configure `OPENROUTER_API_KEY` and `VECTOR_STORE_PATH` and build the index with `python ingest.py`. The generation flag uses the chatbot's existing single-turn prompt and OpenRouter model and logs the full response for each case. The automated answer score covers all 24 cases. I plan to review the logged replies because patterns can miss valid paraphrases or accept the right words in the wrong context. [Local setup](../README.md#run-locally)
