# app/services/label_service.py
from typing import Optional, List
from app.services.code_mapper import education_map, major_map, employment_status_map


def remove_leading_zeros(code: str) -> str:
    return str(int(code)) if code else code

def map_education(code: Optional[str]) -> Optional[str]:
    if not code:
        return None
    norm = remove_leading_zeros(code)
    return education_map.get(norm, norm)

def map_major(code: Optional[str]) -> Optional[str]:
    if not code:
        return None
    norm = remove_leading_zeros(code)
    return major_map.get(norm, norm)

def map_employment_status(codes: Optional[str]) -> Optional[List[str]]:
    if not codes:
        return None
    out = []
    for raw in codes.split(","):
        c = remove_leading_zeros(raw.strip())
        if not c:
            continue
        out.append(employment_status_map.get(c, c))
    return out or None
