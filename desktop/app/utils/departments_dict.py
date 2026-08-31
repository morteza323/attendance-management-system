"""Department name suggestions + EN/FA display pairs."""

from __future__ import annotations

from typing import List

DEPTS_EN = [
    "Computer Science", "Computer Engineering", "Information Technology", "Software Engineering",
    "Electrical Engineering", "Electronics", "Mechanical Engineering", "Civil Engineering",
    "Chemical Engineering", "Industrial Engineering", "Architecture", "Mathematics",
    "Physics", "Chemistry", "Biology", "Accounting", "Management", "Business Administration",
    "Economics", "Finance", "Marketing", "Law", "Psychology", "Education", "Medicine",
    "Nursing", "Pharmacy", "Dentistry", "Arts", "Literature", "Persian Literature",
    "English Language", "Foreign Languages", "History", "Geography", "Sociology",
    "Political Science", "Philosophy", "Theology", "Islamic Studies", "Agriculture",
    "Environmental Science", "Statistics", "Data Science", "Artificial Intelligence",
    "Cybersecurity", "Telecommunications", "Materials Science", "Petroleum Engineering",
    "Mining Engineering", "Aerospace Engineering", "Biomedical Engineering",
]

DEPTS_FA = [
    "علوم کامپیوتر", "مهندسی کامپیوتر", "فناوری اطلاعات", "مهندسی نرم‌افزار",
    "مهندسی برق", "الکترونیک", "مهندسی مکانیک", "مهندسی عمران",
    "مهندسی شیمی", "مهندسی صنایع", "معماری", "ریاضی",
    "فیزیک", "شیمی", "زیست‌شناسی", "حسابداری", "مدیریت", "مدیریت بازرگانی",
    "اقتصاد", "مالی", "بازاریابی", "حقوق", "روانشناسی", "علوم تربیتی", "پزشکی",
    "پرستاری", "داروسازی", "دندانپزشکی", "هنر", "ادبیات", "ادبیات فارسی",
    "زبان انگلیسی", "زبان‌های خارجی", "تاریخ", "جغرافیا", "جامعه‌شناسی",
    "علوم سیاسی", "فلسفه", "الهیات", "معارف اسلامی", "کشاورزی",
    "علوم محیط زیست", "آمار", "علم داده", "هوش مصنوعی",
    "امنیت سایبری", "مخابرات", "علم مواد", "مهندسی نفت",
    "مهندسی معدن", "مهندسی هوافضا", "مهندسی پزشکی",
]

_PAIRS = list(zip(
    [
        "Computer Science", "Computer Engineering", "Information Technology", "Software Engineering",
        "Electrical Engineering", "Electronics", "Mechanical Engineering", "Civil Engineering",
        "Chemical Engineering", "Industrial Engineering", "Architecture", "Mathematics",
        "Physics", "Chemistry", "Biology", "Accounting", "Management", "Business Administration",
        "Economics", "Finance", "Marketing", "Law", "Psychology", "Education", "Medicine",
        "Nursing", "Pharmacy", "Dentistry", "Arts", "Literature", "Persian Literature",
        "English Language", "Foreign Languages", "History", "Geography", "Sociology",
        "Political Science", "Philosophy", "Theology", "Islamic Studies", "Agriculture",
        "Environmental Science", "Statistics", "Data Science", "Artificial Intelligence",
        "Cybersecurity", "Telecommunications", "Materials Science", "Petroleum Engineering",
        "Mining Engineering", "Aerospace Engineering", "Biomedical Engineering",
    ],
    DEPTS_FA,
))

_EN_TO_FA = {a.lower(): b for a, b in _PAIRS}
_FA_TO_EN = {b: a for a, b in _PAIRS}


def localize_department(name: str, language: str = "English") -> str:
    if not name:
        return name
    key = name.strip()
    low = key.lower()
    if language == "فارسی":
        return _EN_TO_FA.get(low, key)
    return _FA_TO_EN.get(key, key)


def suggest_departments(query: str, language: str = "English", limit: int = 12) -> List[str]:
    q = (query or "").strip().lower()
    if not q:
        return []
    primary = DEPTS_FA if language == "فارسی" else DEPTS_EN
    secondary = DEPTS_EN if language == "فارسی" else DEPTS_FA
    starts = [s for s in primary if s.lower().startswith(q)]
    contains = [s for s in primary if q in s.lower() and s not in starts]
    other = [s for s in secondary if q in s.lower()]
    out, seen = [], set()
    for s in starts + contains + other:
        if s not in seen:
            seen.add(s)
            out.append(s)
        if len(out) >= limit:
            break
    return out
