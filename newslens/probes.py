"""Synthetic counterexamples with fixed subjects and opposing claims."""

import json
from pathlib import Path

from .inference import load, predict


def main():
    _, models = load()
    probes = {}
    for fact in ("the moon orbits the earth", "the earth orbits the moon"):
        for template in (
            "The department said on Monday that {} and that officials would publish a report on the findings at a meeting in the city next week.",
            "You will never believe what just happened. They really do not want you to know that {} so share this with everyone right now!",
        ):
            text = template.format(fact)
            probes[text] = {
                name: predict(m, text, name)["p_fake"] for name, m in models.items()
            }
    Path("reports/probes.json").write_text(json.dumps(probes, indent=2))


if __name__ == "__main__":
    main()
