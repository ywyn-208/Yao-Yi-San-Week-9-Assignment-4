# Mini-Assignment 04: Orchestration (CrewAI)

## Rubric alignment

| Requirement | Where it is implemented |
|-------------|-------------------------|
| **≥2 crews in sequence**, distinct stages | `crews.py`: research → analysis |
| **Each crew: ≥1 agent, ≥1 task** | Each crew has one `Agent` and one `Task` |
| **Output N → crew N+1 via `kickoff(inputs={...})`** | Stage 0: `inputs={"topic": ...}`; stage 1: `inputs={"previous_result": ...}` from the prior crew’s string output (`pipeline.py`) |
| **Orchestrator**: sequence, data passing, **logging** | `run_pipeline()` in `pipeline.py`; logs `status=started`, `status=completed`, `status=failed` (per attempt), and `status=skipped` on resume |
| **Retries** (e.g. 3) with delay | Up to 3 attempts per stage, exponential backoff `1s, 2s, 4s` between attempts |
| **Checkpoint JSON** after each completed stage | `checkpoint.json` updated after each stage succeeds |
| **Resume**: skip stages already in checkpoint | If `stage_k` exists in JSON, it is skipped and its saved value feeds the next stage |
| **`.env` + python-dotenv**, no key in repo | `load_dotenv()` in `crews.py` / `pipeline.py`; `.env` gitignored |

## Pipeline stages

1. **Research crew (`stage_0`)** — One agent (`Researcher`) runs one task: gather bullet-point findings for `{topic}` from `crew.kickoff(inputs=...)`.
2. **Analysis crew (`stage_1`)** — One agent (`Analyst`) runs one task: analyze `{previous_result}` (the string output from stage 0).

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set `DEEPSEEK_API_KEY`. Do **not** commit `.env`.

## Run

```bash
python pipeline.py
```

Logs go to the console and to **`output.txt`**. **`checkpoint.json`** is written after each successful stage.

## Resume after failure

1. Fix the underlying issue (network, quota, etc.).
2. Run `python pipeline.py` again. Completed stages are **skipped**; execution continues from the first missing stage.

**Full reset:** delete `checkpoint.json` (and optionally delete `output.txt`) and run again.

**Test resume (as in the assignment tips):** delete only the `"stage_1"` entry from `checkpoint.json` (or delete the whole file after a successful `stage_0` run), then re-run — `stage_0` should be skipped and `stage_1` should run using the saved `stage_0` text.

## Challenges encountered and how we solved them

- **Input chaining:** CrewAI tasks use `{topic}` and `{previous_result}` in descriptions; the orchestrator passes matching keys in `kickoff(inputs=...)` so the second stage receives the first crew’s output as string input.
- **Transient API errors:** Wrapped `kickoff` in a retry loop with `try`/`except` and sleep between attempts.
- **Windows console encoding:** Optional UTF-8 reconfiguration for `stdout`/`stderr` in `pipeline.py` to reduce `cp950`/emoji issues on some terminals.
- **Checkpoint vs. fresh run:** An example `checkpoint.json` from an earlier run caused both stages to be skipped until the file was cleared or edited; document that a full run needs an empty or partial checkpoint as intended.

## Deliverables

| File | Purpose |
|------|---------|
| `pipeline.py` | Orchestrator: sequence, retries, checkpoint, resume |
| `crews.py` | Agents, tasks, crews |
| `checkpoint.json` | Example checkpoint from a successful run |
| `output.txt` | Full run log (end-to-end) |
| `README.md` | This file |
| `prompt-log.md` | **Your** full, unedited AI chat history — export from Cursor (or paste the conversation), not a summary; **no API keys** |
| `requirements.txt` | Dependencies |
