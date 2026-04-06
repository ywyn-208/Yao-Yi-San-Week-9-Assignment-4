"""
Orchestrates sequential CrewAI crews with retries, checkpointing, and resume.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from crews import build_crews

load_dotenv()

logger = logging.getLogger("pipeline")


def run_pipeline(
    crews: list[Any],
    checkpoint_path: str | Path = "checkpoint.json",
    initial_input: dict[str, str] | None = None,
    max_retries: int = 3,
) -> dict[str, str]:
    """
    Run crews in order. After each successful stage, persist all completed stages
    to `checkpoint.json`. Stages already present in the file are skipped so a
    re-run can resume without redoing finished work.

    Retry policy: up to `max_retries` attempts per stage, with exponential backoff
    (1s, 2s, 4s, ...) between attempts.
    """
    path = Path(checkpoint_path)
    state: dict[str, str] = {}
    if path.exists():
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
        logger.info("Loaded checkpoint from %s (%d stages)", path, len(state))

    default_topic = os.getenv(
        "PIPELINE_TOPIC",
        "Orchestration and multi-agent AI pipelines",
    )
    current_input: dict[str, str] = (
        dict(initial_input)
        if initial_input is not None
        else {"topic": default_topic}
    )

    for i, crew in enumerate(crews):
        stage = f"stage_{i}"

        if stage in state:
            logger.info('status=skipped stage=%s msg="already completed"', stage)
            current_input = {"previous_result": state[stage]}
            continue

        logger.info('status=started stage=%s', stage)
        last_error: Exception | None = None

        for attempt in range(max_retries):
            try:
                result = crew.kickoff(inputs=current_input)
                out = str(result)
                state[stage] = out
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(state, f, indent=2, ensure_ascii=False)
                logger.info('status=completed stage=%s', stage)
                current_input = {"previous_result": out}
                break
            except Exception as e:
                last_error = e
                logger.warning(
                    'status=failed stage=%s attempt=%s/%s error=%s',
                    stage,
                    attempt + 1,
                    max_retries,
                    e,
                )
                if attempt < max_retries - 1:
                    delay = 2**attempt
                    logger.info("retrying stage %s in %s second(s)", stage, delay)
                    time.sleep(delay)
        else:
            logger.error('status=failed stage=%s msg="exhausted retries"', stage)
            raise RuntimeError(f"{stage} failed after {max_retries} retries") from last_error

    return state


def _configure_logging(log_file: Path | None) -> None:
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    for h in list(root.handlers):
        root.removeHandler(h)
    root.addHandler(logging.StreamHandler())
    root.handlers[0].setFormatter(fmt)
    if log_file is not None:
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(fmt)
        root.addHandler(fh)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    out_log = Path("output.txt")
    _configure_logging(out_log)
    logging.getLogger().info("Logging to %s and console", out_log.resolve())

    crews_list = build_crews()
    final_state = run_pipeline(crews_list)
    logging.getLogger().info("Pipeline finished; %d stage(s) in checkpoint.", len(final_state))
