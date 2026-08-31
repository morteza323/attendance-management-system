"""Academic term codes — human + machine friendly."""

from __future__ import annotations

from datetime import datetime
from typing import Tuple


def gregorian_to_approx_jalali_year(dt: datetime | None = None) -> int:
    dt = dt or datetime.now()
    gy, gm = dt.year, dt.month
    if gm < 3 or (gm == 3 and dt.day < 21):
        return gy - 622
    return gy - 621


def semester_info(dt: datetime | None = None) -> tuple[int, str, str]:
    """Return (sem_no, en_tag, fa_hint)."""
    dt = dt or datetime.now()
    m = dt.month
    if m in (9, 10, 11, 12):
        return 1, "Fall", "Mehr"
    if m in (1, 2, 3, 4, 5):
        return 2, "Spring", "Bahman"
    return 3, "Summer", "Summer"


def default_term_code(dt: datetime | None = None) -> str:
    """
    Compact code: JJJSS  e.g. 40502  (Jalali year mod 1000 + semester 01/02/03)
    Also usable alongside display title.
    """
    dt = dt or datetime.now()
    jy = gregorian_to_approx_jalali_year(dt)
    ss, _, _ = semester_info(dt)
    return f"{jy % 1000:03d}{ss:02d}"


def default_term_title(dt: datetime | None = None) -> str:
    """Readable title: 1405-Spring-2026 or similar."""
    dt = dt or datetime.now()
    jy = gregorian_to_approx_jalali_year(dt)
    ss, en, _ = semester_info(dt)
    return f"{jy}-{en}-{dt.year}"


def term_code_label(code: str) -> str:
    code = (code or "").strip()
    if len(code) >= 5 and code[:5].isdigit():
        yyy, ss = int(code[:3]), code[3:5]
        year = 1000 + yyy if yyy < 600 else yyy
        sem = {"01": "Fall", "02": "Spring", "03": "Summer"}.get(ss, ss)
        return f"{year}-{sem}"
    return code


def parse_term_code(code: str) -> Tuple[str, str]:
    code = (code or "").strip()
    return term_code_label(code), code
