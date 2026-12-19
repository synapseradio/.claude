"""The run book's tree: each file's path relative to the run book, derived from names alone.

`command-line.md` section 1.6 states the tree. A unit sits at `units/[unit]/`,
inside the directory of the unit its `parent` names, at any depth; a researcher
at `questions/[researcher]/`; a handoff note at `handoffs/[session].md`.
"""

import re
from collections.abc import Sequence

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
PLAN_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")

STATE = "state.json"
LOCK = ".state.lock"
PLAN = "plan.md"
DOCUMENTS = "plan-documents"
READINESS_NAME = "readiness.md"
READINESS = f"{DOCUMENTS}/{READINESS_NAME}"
LOGS = "logs"
LOG_NAME = "coordinator-log.md"
LOG = f"{LOGS}/{LOG_NAME}"
UNITS = "units"
QUESTIONS = "questions"
HANDOFFS = "handoffs"
TOP_DIRECTORIES = (DOCUMENTS, UNITS, QUESTIONS, HANDOFFS, LOGS)


def unit_dir(chain: Sequence[str]) -> str:
    """The directory of the last unit of `chain`, whose entries run from the top-level unit down."""
    return "/".join(f"{UNITS}/{name}" for name in chain)


def unit_file(chain: Sequence[str]) -> str:
    return f"{unit_dir(chain)}/unit.md"


def notes_file(chain: Sequence[str]) -> str:
    return f"{unit_dir(chain)}/notes.md"


def context_file(chain: Sequence[str], name: str) -> str:
    return f"{unit_dir(chain)}/context/{name}"


def unit_log_file(chain: Sequence[str], name: str) -> str:
    return f"{unit_dir(chain)}/logs/{name}"


def document_file(name: str) -> str:
    return f"{DOCUMENTS}/{name}"


def log_file(name: str) -> str:
    return f"{LOGS}/{name}"


def question_dir(researcher: str) -> str:
    return f"{QUESTIONS}/{researcher}"


def question_file(researcher: str) -> str:
    return f"{question_dir(researcher)}/question.md"


def answer_file(researcher: str) -> str:
    return f"{question_dir(researcher)}/answer.md"


def handoff_file(session: str) -> str:
    return f"{HANDOFFS}/{session}.md"
