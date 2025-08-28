# app/services/region_service.py

from sqlalchemy.orm import Session
from app.models.region import Region

def find_region_by_parts(db: Session, region1: str, region2: str) -> Region | None: 
    """
    예) region1 = '서울특별시', region2 = '중구' → '서울특별시 중구'
    """
    full_name = f"{region1.strip()} {region2.strip()}"
    return db.query(Region).filter(
        Region.re_name == full_name, 
        Region.is_removed == "N").first()


def get_region_name_by_id(db: Session, region_id: str) -> str:
    """
    region_id로 지역명을 조회 (예: 11110 → 서울특별시 중구)
    """
    region = db.query(Region).filter(Region.region_id == region_id).first()
    return region.re_name if region else "지역 정보 없음"



def get_region_names_by_ids(db: Session, region_ids_str: str) -> str:
    ids = [rid.strip() for rid in region_ids_str.split(",") if rid.strip()]
    
    # 전국으로 간주할 기준 수치 (예: 200개 이상)
    if len(ids) >= 200:
        return "전국"
    
    names = []
    for rid in ids:
        region = db.query(Region).filter(Region.region_id == rid).first()
        if region:
            names.append(region.re_name)

    return ", ".join(names) if names else "지역 정보 없음"
