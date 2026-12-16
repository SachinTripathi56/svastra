"""Quick check that symptom detection works with the configured model, without opening the app.

    uv --directory backend run python -m clario.check_model
    uv --directory backend run python -m clario.check_model "मुझे तीन दिन से बुखार और सिर दर्द है"

Reads the same settings as the app (the .env file, then the terminal). Prints the backend, each note,
the symptoms found with their HPO codes, and the time taken.
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path

from .app import load_dotenv
from .config import ExtractOpts, Settings
from .extract import extract
from .knowledge import Ontology
from .llm import make_llm

SAMPLES = [
    "Woke up with a pounding pain behind my eyes and felt dizzy all morning. My lower back was aching too.",
    "मुझे तीन दिन से बुखार है, सिर में बहुत दर्द है और घुटनों में भी दर्द रहता है।",
]


async def main(notes: list[str]) -> int:
    load_dotenv(Path(os.environ.get("CLARIO_ENV_FILE") or Path(__file__).resolve().parents[2] / ".env"))
    s = Settings.from_env()
    print(f"backend: {s.llm_backend}  model: {s.llm_model}  url: {s.llm_base_url}")
    if s.offline:
        print("CLARIO_OFFLINE=1: these are fixture answers, not the model. Set CLARIO_OFFLINE=0 in .env.")
    onto = Ontology.load()
    llm = make_llm(s)
    ok = True
    for i, text in enumerate(notes, 1):
        t0 = time.perf_counter()
        try:
            ents, _ = await extract(llm, f"check-{i}", text, onto, ExtractOpts.from_settings(s))
        except Exception as e:  # noqa: BLE001 - report any connection or model error plainly
            print(f"\n[{i}] {text}\n    FAILED: {type(e).__name__}: {e}")
            ok = False
            continue
        print(f"\n[{i}] {text}\n    {time.perf_counter() - t0:.1f} s")
        for e in ents:
            print(f"    - {e.hpo_label or e.canonical}  {e.hpo_id or ''}  (\"{e.quote}\")")
        if not ents:
            print("    (no symptoms found)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:] or SAMPLES)))
