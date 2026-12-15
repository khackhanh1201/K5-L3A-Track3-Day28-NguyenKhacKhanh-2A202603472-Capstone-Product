"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

import re

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TRUSTED_SOURCE = "policy_db"


def _in_effect(p: dict, day: str) -> bool:
    """Có hiệu lực cần HAI mốc: valid_from <= day <= valid_to (valid_to None = chưa hết)."""
    vf, vt = p.get("valid_from"), p.get("valid_to")
    return isinstance(vf, str) and vf <= day and (vt is None or day <= vt)


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    if not isinstance(day, str) or not _ISO.match(day):
        return {"policy_id": None, "abstain": True, "reason": "ngày giao không đúng dạng ISO"}
    valid = [p for p in policies if p.get("source") == TRUSTED_SOURCE and _in_effect(p, day)]
    if not valid:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    best = max(valid, key=lambda p: p["valid_from"])   # nhiều điều khoản cùng hiệu lực: lấy bản mới nhất
    return {**best, "abstain": False}
