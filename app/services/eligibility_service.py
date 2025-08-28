# app/services/eligibility_service.py
from typing import Tuple, Dict, List, Any, Optional
from sqlalchemy.orm import Session
import re
from app.services.label_service import map_education, map_major, map_employment_status
from app.services.region_service import get_region_name_by_id, get_region_names_by_ids
# 필요 시 기존 import 유지
# from app.models ... 등

SENTINEL = {
    "education": "49010",
    "major": "11009",
    "employment_status": "13010",
}


def _safe_int(v) -> Optional[int]:
    if v is None:
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    if isinstance(v, str):
        s = v.replace(",", "").strip()
        if s == "":
            return None
        try:
            return int(s)
        except:
            return None
    return None

def _safe_list_csv(v) -> List[str]:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    if isinstance(v, str):
        return [x.strip() for x in v.split(",") if x.strip()]
    return []

def _normalize_code(s: Any) -> str:
    """숫자만 추출하고 선행 0 제거. '0049010' -> '49010'"""
    if s is None:
        return ""
    digits = re.sub(r"\D", "", str(s))
    return digits.lstrip("0") or digits

def _split_codes_norm(v) -> List[str]:
    """CSV/리스트로 들어온 코드들을 정규화된 숫자코드 리스트로 변환"""
    raw = _safe_list_csv(v)
    out: List[str] = []
    for item in raw:
        code = _normalize_code(item)
        if code:
            out.append(code)
    return out

def _is_unrestricted(value: Any, field_key: str) -> bool:
    """
    주어진 규칙 값이 '제한 없음' 또는 '기타' 등을 의미하는지 판단.
    """
    if not value:
        return False

    # 문자열일 경우
    if isinstance(value, str):
        s = value.strip()
        if "제한없음" in s or "제한 없음" in s or "기타" in s or "무관" in s:
            return True

    # CSV/리스트일 경우
    codes = _safe_list_csv(value)
    for item in codes:
        if any(x in str(item) for x in ["제한없음", "제한 없음", "기타", "무관"]):
            return True

    # 기존 센티넬 코드 검사 (학력/전공/취업상태)
    sentinel = SENTINEL.get(field_key)
    if sentinel:
        norm_codes = _split_codes_norm(value)
        if sentinel in norm_codes:
            return True

    return False

def _is_age_unrestricted(min_age: Optional[int], max_age: Optional[int]) -> bool:
    """
    연령 규칙이 '제한 없음'인지 판단.
    - DB에서 0을 무제한 의미로 사용한 케이스까지 허용: <= 0 이면 무제한 간주
    """
    return (min_age is None or min_age <= 0) and (max_age is None or max_age <= 0)


# ✅ region을 '이름 문자열'로 통일하기 위한 헬퍼
def _as_region_name(val, db: Session | None = None) -> Optional[str]:
    if val is None:
        return None
    # 문자열: 숫자(ID)면 이름으로 변환 시도
    if isinstance(val, str):
        s = val.strip()
        if s.isdigit() and db:
            return get_region_name_by_id(db, int(s)) or s
        return s
    # 숫자 ID
    if isinstance(val, int):
        return get_region_name_by_id(db, val) if db else str(val)
    # SQLAlchemy 모델 객체일 수 있음
    for attr in ("region_name", "name", "title"):
        if hasattr(val, attr):
            v = getattr(val, attr)
            if v:
                return str(v)
    # dict 케이스
    if isinstance(val, dict):
        for k in ("region", "region_name", "name", "title"):
            v = val.get(k)
            if v:
                return str(v)
    # 마지막 수단
    return str(val)

# ✅ 지역 포함 매칭(시/도 ⊇ 구/군) 허용
def _region_match(user_region: Optional[str], expected_name: Optional[str]) -> bool:
    """
    지역 이름 포함 매칭:
    - 정확히 같거나
    - 사용자: '부산광역시 사상구', 정책: '부산광역시' → 통과
    - (방어적으로) 정책 쪽이 더 상세해도 startswith 허용
    """
    if not user_region or not expected_name:
        return False
    u = str(user_region).strip()
    e = str(expected_name).strip()
    if u == e:
        return True
    if u.startswith(e):
        return True
    if e.startswith(u):
        return True
    return False

def load_user_profile(db: Session, user_id: int) -> Dict[str, Any]:
    """기존에 있던 함수라면 여기에 숫자 캐스팅만 보강."""
    from app.models.users import User
    u = db.query(User).filter(User.user_id == user_id).first()
    if not u:
        return {}
    profile = {
        "birth_date": u.birth_date,
        "region": (
            get_region_name_by_id(db, getattr(u, "region_id", None))
            if getattr(u, "region_id", None) is not None
            else _as_region_name(getattr(u, "region", None), db)
        ),
        # ✅ 모델 필드명에 맞게 교정
        "income": _safe_int(getattr(u, "income_level", None)),   # String 컬럼이라 숫자만 추출, "무관"이면 None
        "education": getattr(u, "education_level", None),
        "major": getattr(u, "major_field", None),
        "employment_status": getattr(u, "employment_status", None),
        "specialization": getattr(u, "special_field", None),
    }
    return profile

def normalize_inline_profile(db: Session, p: Dict[str, Any]) -> Dict[str, Any]:
    """인라인 프로필이 들어온 경우 숫자형 필드 캐스팅."""
    out = dict(p or {})
    out["income"] = _safe_int(out.get("income"))
    # ✅ 인라인 region도 이름 문자열로 가급적 정규화
    if "region" in out:
        out["region"] = _as_region_name(out.get("region"), db)
    return out

def check_eligibility(db: Session, policy_id: str, profile: Dict[str, Any]) -> Tuple[bool, List[str], Dict[str, bool]]:
    """
    반환: (eligible(bool), reasons(list), fields(dict[str,bool]))
      fields 키 예시: age, region, income, education, major, employment, special_field
    """
    from app.models.eligibility import Eligibility
    rule = db.query(Eligibility).filter(Eligibility.policy_id == policy_id).first()

    # 규칙이 없으면 전부 pass 처리(혹은 전체 eligible 처리)
    if not rule:
        return True, [], {
            "age": True, "region": True, "income": True,
            "education": True, "major": True, "employment": True, "special_field": True,
        }

    fields = {
        "age": True,
        "region": True,
        "income": True,
        "education": True,
        "major": True,
        "employment": True,
        "special_field": True,
    }
    reasons: List[str] = []

    # ----- Age -----
    # router에서 birth_date로 계산해 넣어줌
    age_val = _safe_int(profile.get("age"))
    min_age = _safe_int(getattr(rule, "min_age", None))
    max_age = _safe_int(getattr(rule, "max_age", None))

    if age_val is not None and age_val <= 0:
        # ✅ 사용자 나이가 0세 이하라면 무조건 통과
        fields["age"] = True
    elif _is_age_unrestricted(min_age, max_age):
        # ✅ 규칙이 무제한(제한없음/0 처리)이라면 무조건 통과
        fields["age"] = True
    elif age_val is not None:
        if min_age is not None and age_val < min_age:
            fields["age"] = False
            reasons.append(f"연령 요건 불충족 (정책: {min_age}세 이상 / 본인: {age_val}세)")
        if max_age is not None and age_val > max_age:
            fields["age"] = False
            reasons.append(f"연령 요건 불충족 (정책: {max_age}세 이하 / 본인: {age_val}세)")
    # age가 None이면 판단 보류 → True로 두되 reasons는 추가 안함(규칙 없음/데이터 없음)

    # ----- Region -----
    # rule.region_id 는 CSV 저장일 수 있음, 프론트는 이름으로 보여주므로 ID→이름 매칭은 router에서 했음
    # 여기선 사용자의 'region'이 문자열(예: "서울특별시")이나 ID/객체일 수 있으니 문자열로 가독성 있게 표기
    user_region = _as_region_name(profile.get("region"), db)  # ✅ 이름 문자열로 정규화
    raw_region_rule = getattr(rule, "region_id", None)

    def _has_national(value) -> bool:
        if not value:
            return False
        if isinstance(value, str):
            return "전국" in value
        for item in _safe_list_csv(value):
            if "전국" in str(item):
                return True
        return False

    def _region_expected_text(db, raw_rule) -> str:
        if _has_national(raw_rule):
            return "전국"
        names = get_region_names_by_ids(db, raw_rule) if raw_rule else None
        if isinstance(names, list):
            names = [n for n in names if n]
            return ", ".join(names) if names else "-"
        return str(names or "-")

    if _has_national(raw_region_rule):
        fields["region"] = True
    else:
        # ✅ 정책 region_id(들)를 '이름 리스트'로 변환해서 비교
        names_val = get_region_names_by_ids(db, raw_region_rule) if raw_region_rule else None
        if isinstance(names_val, list):
            expected_names = [str(x).strip() for x in names_val if str(x).strip()]
        else:
            expected_names = [x.strip() for x in str(names_val or "").split(",") if x.strip()]

        if expected_names:
            # ✅ 포함 매칭 사용 (시/도 ⊇ 구/군)
            ok = any(_region_match(user_region, e) for e in expected_names) if user_region else False
            fields["region"] = ok
            if not ok:
                expected_text = ", ".join(expected_names)
                reasons.append(
                    f"거주지역 요건 불충족 (정책 거주지: {expected_text} / 본인 거주지: {user_region or '값 없음'})"
                )
        else:
            # 정책에 지역 제한 정보가 없으면 통과로 간주
            fields["region"] = True

    # ----- Income (소득) -----
    income = _safe_int(profile.get("income"))
    min_income = _safe_int(getattr(rule, "min_income", None))
    max_income = _safe_int(getattr(rule, "max_income", None))
    income_rule = getattr(rule, "income", None)

    if _is_unrestricted(income_rule, "income"):
        fields["income"] = True  # 무조건 통과
    else:
        if income is not None:
            if min_income is not None and income < min_income:
                fields["income"] = False
                reasons.append(f"소득 요건 불충족 (정책: {min_income} 이상 / 본인: {income})")
            if max_income is not None and income > max_income:
                fields["income"] = False
                reasons.append(f"소득 요건 불충족 (정책: {max_income} 이하 / 본인: {income})")

    # ----- Education -----
    edu_rule = getattr(rule, "education", None)
    if edu_rule and not _is_unrestricted(edu_rule, "education"):
        allowed = _safe_list_csv(edu_rule)
        user_val = str(profile.get("education") or "").strip()
        if allowed:
            if user_val and user_val not in set(allowed):
                fields["education"] = False
                reasons.append(
                    f"학력 요건 불충족 (정책: {map_education(','.join(allowed))} / 본인: {map_education(user_val) or (user_val or '값 없음')})"
                )
        else:
            if user_val != str(edu_rule).strip():
                fields["education"] = False
                reasons.append(
                    f"학력 요건 불충족 (정책: {map_education(str(edu_rule).strip())} / 본인: {map_education(user_val) or (user_val or '값 없음')})"
                )

    # ----- Major -----
    major_rule = getattr(rule, "major", None)
    if major_rule and not _is_unrestricted(major_rule, "major"):
        allowed = _safe_list_csv(major_rule)
        user_val = str(profile.get("major") or "").strip()
        if allowed:
            if user_val and user_val not in set(allowed):
                fields["major"] = False
                reasons.append(
                    f"전공 요건 불충족 (정책: {map_major(','.join(allowed))} / 본인: {map_major(user_val) or (user_val or '값 없음')})"
                )
        else:
            if user_val != str(major_rule).strip():
                fields["major"] = False
                reasons.append(
                    f"전공 요건 불충족 (정책: {map_major(str(major_rule).strip())} / 본인: {map_major(user_val) or (user_val or '값 없음')})"
                )

    # ----- Employment -----
    emp_rule_raw = getattr(rule, "employment_status", None)
    if emp_rule_raw and not _is_unrestricted(emp_rule_raw, "employment_status"):
        emp_rule = _safe_list_csv(emp_rule_raw)
        user_emp = str(profile.get("employment_status") or "").strip()
        if emp_rule and user_emp and user_emp not in set(emp_rule):
            fields["employment"] = False
            reasons.append(
                f"취업상태 요건 불충족 (정책: {', '.join(map_employment_status(','.join(emp_rule)) or emp_rule)} / 본인: {', '.join(map_employment_status(user_emp) or [user_emp or '값 없음'])})"
            )

    # ----- Specialization -----
    spec_rule = getattr(rule, "specialization", None)
    if spec_rule and not _is_unrestricted(spec_rule, "specialization"):
        allowed = _safe_list_csv(spec_rule)
        user_val = str(profile.get("specialization") or "").strip()
        if allowed:
            if user_val and user_val not in set(allowed):
                fields["special_field"] = False
                reasons.append(
                    f"특화분야 요건 불충족 (정책: {', '.join(allowed)} / 본인: {user_val or '값 없음'})"
                )
        else:
            if user_val != str(spec_rule).strip():
                fields["special_field"] = False
                reasons.append(
                    f"특화분야 요건 불충족 (정책: {str(spec_rule).strip()} / 본인: {user_val or '값 없음'})"
                )

    ok = all(fields.values())
    return ok, reasons, fields
