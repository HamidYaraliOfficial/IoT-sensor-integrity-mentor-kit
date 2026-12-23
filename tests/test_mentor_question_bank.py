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

    normalized_rubric = rubric.translate(_DIGITS)
    assert "100 امتیاز پایه" in normalized_rubric
    assert "40 امتیاز تشویقی" in normalized_rubric
    assert "جایگزین بارم‌بندی رسمی" in rubric



def _coverage_ids(specification: str) -> set[int]:
    """Expand explicit question numbers and inclusive ranges."""
    text = specification.translate(_DIGITS)
    covered: set[int] = set()
    for match in re.finditer(r"(\d+)\s*[–-]\s*(\d+)", text):
        start, end = int(match.group(1)), int(match.group(2))
        assert end >= start, f"descending question range: {match.group(0)}"
        covered.update(range(start, end + 1))
    remainder = re.sub(r"\d+\s*[–-]\s*\d+", " ", text)
    covered.update(int(value) for value in re.findall(r"\d+", remainder))
    return covered


def test_every_question_is_assigned_to_at_least_one_module() -> None:
    text = _BANK.read_text(encoding="utf-8")
    map_start = text.index("## نقشه پوشش پرسش‌ها")
    map_end = text.index("## تمرین‌های محاسباتی", map_start)
    coverage = text[map_start:map_end]
    rows = [
        line for line in coverage.splitlines()
        if re.match(r"^\|\s*[۰-۹0-9]+\s*[—-]", line)
    ]

    mapped: set[int] = set()
    for row in rows:
        cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
        assert len(cells) >= 3, f"malformed module coverage row: {row}"
        mapped.update(_coverage_ids(cells[1]))

    expected = set(range(1, 85))
    assert mapped == expected, (
        f"question coverage mismatch; missing={sorted(expected - mapped)}, "
        f"unknown={sorted(mapped - expected)}"
    )


def test_curriculum_and_mentor_checklist_reference_the_canonical_question_bank() -> None:
    curriculum = (_ROOT / "docs" / "curriculum_fa.md").read_text(encoding="utf-8")
    checklist = (_ROOT / "docs" / "mentor_delivery_checklist_fa.md").read_text(
        encoding="utf-8"
    )

    assert curriculum.count("### ماژول ") == 19
    assert "MENTOR_QUESTION_BANK_FA.md" in curriculum
    assert "MENTOR_QUESTION_BANK_FA.md" in checklist
    assert "Rubric داخلی تصحیح پاسخ" in checklist
