"""Coverage and answer-presence checks for the mentor question bank."""
from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_BANK = _ROOT / "docs" / "MENTOR_QUESTION_BANK_FA.md"
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def _number(value: str) -> int:
    return int(value.translate(_DIGITS))


def test_mentor_question_bank_has_contiguous_unique_numbering() -> None:
    text = _BANK.read_text(encoding="utf-8")
    question_markers = list(
        re.finditer(r"^\*\*پرسش\s*([۰-۹0-9]+)\s*[:：]", text, re.MULTILINE)
    )
    exercise_markers = list(
        re.finditer(r"^###\s*تمرین\s+([۰-۹0-9]+)\s*[—-]", text, re.MULTILINE)
    )
    markers = sorted(
        [
            (_number(match.group(1)), match.start(), match.end())
            for match in question_markers + exercise_markers
        ],
        key=lambda item: item[1],
    )
    numbers = [item[0] for item in markers]

    assert numbers == list(range(1, 85))


def test_every_question_and_worked_exercise_has_an_explanatory_answer() -> None:
    text = _BANK.read_text(encoding="utf-8")
    marker_pattern = re.compile(
        r"^(?:\*\*پرسش\s*[۰-۹0-9]+\s*[:：]|###\s*تمرین\s+[۰-۹0-9]+\s*[—-])",
        re.MULTILINE,
    )
    markers = list(marker_pattern.finditer(text))
    assert len(markers) == 84

    for index, marker in enumerate(markers):
        end = markers[index + 1].start() if index + 1 < len(markers) else text.find("</div>", marker.end())
        if end < 0:
            end = len(text)
        block = text[marker.end():end]
        assert re.search(r"پاسخ", block), f"question at character {marker.start()} has no answer"


def test_question_bank_maps_all_curriculum_modules_and_has_scoring_rubric() -> None:
    text = _BANK.read_text(encoding="utf-8")
    map_start = text.index("## نقشه پوشش پرسش‌ها")
    map_end = text.index("</div>", map_start)
    coverage = text[map_start:map_end]
    module_rows = re.findall(r"^\|\s*([۰-۹0-9]+)\s*[—-]", coverage, re.MULTILINE)
    assert sorted(_number(value) for value in module_rows) == list(range(19))

    rubric_start = text.index("## Rubric تصحیح پاسخ‌ها")
    rubric_end = text.index("## نقشه پوشش پرسش‌ها", rubric_start)
    rubric = text[rubric_start:rubric_end]
    for dimension in ("درستی فنی", "استدلال", "کاربرد در پروژه", "محدودیت و شواهد"):
        assert dimension in rubric

    assert "۱۰۰ امتیاز پایه" in rubric
    assert "۴۰ امتیاز تشویقی" in rubric
    assert "جایگزین بارم‌بندی رسمی" in rubric
