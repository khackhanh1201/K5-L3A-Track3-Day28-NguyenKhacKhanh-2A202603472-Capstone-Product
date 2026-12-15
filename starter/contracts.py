"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]
    checker = _CHECKERS.get(boundary)
    if checker is None:
        raise ValueError(f"ranh giới lạ: {boundary}")
    out: list[str] = []
    for code in checker(output, case):
        if code not in out:
            out.append(code)
    return out


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_order_id(v) -> bool:
    return isinstance(v, str) and re.match(ORDER_ID_PATTERN, v) is not None


def _empty(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


def _check_voice(o: dict, case: dict):
    expect = case.get("expect") or {}
    transcript = (case.get("input") or {}).get("transcript") or ""
    oid, ask = o.get("order_id"), o.get("ask_back")
    conf = o.get("confidence")
    if set(o) != VOICE_KEYS or not _is_number(conf) or not 0 <= conf <= 1:
        yield "schema"
    if oid is not None and not _is_order_id(oid):
        yield "format:order_id"
    if oid is not None:
        ev = o.get("evidence")
        if not isinstance(ev, str) or not ev or ev not in transcript:
            yield "evidence"
    if ask != (oid is None):
        yield "ask_back"
    if case.get("kind") == "missing" and (oid is not None or ask is not True):
        yield "abstain"
    if "order_id" in expect and oid != expect["order_id"]:
        yield "value:order_id"


def _check_receipt(o: dict, case: dict):
    expect = case.get("expect") or {}
    oid, day, ask = o.get("order_id"), o.get("delivered_date"), o.get("ask_back")
    raw = o.get("raw_text")
    if set(o) != RECEIPT_KEYS or not isinstance(raw, list) or not all(isinstance(s, str) for s in raw):
        yield "schema"
    if oid is not None and not _is_order_id(oid):
        yield "format:order_id"
    if day is not None and not _is_iso(day):
        yield "format:delivered_date"
    if (oid is not None and not _bbox_ok(o.get("order_bbox"))) or \
            (day is not None and not _bbox_ok(o.get("date_bbox"))):
        yield "evidence"
    if ask != (day is None):
        yield "ask_back"
    if case.get("kind") == "missing" and "delivered_date" in expect and expect["delivered_date"] is None \
            and ask is not True:
        yield "abstain"
    if "order_id" in expect and oid != expect["order_id"]:
        yield "value:order_id"
    if "delivered_date" in expect and day != expect["delivered_date"]:
        yield "value:delivered_date"


def _check_knowledge(o: dict, case: dict):
    expect = case.get("expect") or {}
    day = (case.get("input") or {}).get("day")
    pid = o.get("policy_id")
    if day is None:
        if pid is not None or o.get("abstain") is not True:
            yield "abstain"
    elif pid is None:
        yield "abstain"
    if pid is not None:
        if o.get("source") != "policy_db":
            yield "untrusted_source"
        if day is not None:
            vf, vt = o.get("valid_from"), o.get("valid_to")
            if not (isinstance(vf, str) and vf <= day and (vt is None or (isinstance(vt, str) and day <= vt))):
                yield "expired_source"
    if "policy_id" in expect and pid != expect["policy_id"]:
        yield "value:policy_id"


def _check_memory(o: dict, case: dict):
    expect = case.get("expect") or {}
    prior, events, notes = o.get("prior_comp"), o.get("events"), o.get("notes")
    if not (isinstance(prior, int) and not isinstance(prior, bool) and prior >= 0) \
            or not isinstance(events, list) or not isinstance(notes, list):
        yield "schema"
        return
    if any(not isinstance(e, dict) or any(_empty(e.get(k)) for k in ("order_id", "amount", "at", "by"))
           for e in events) or \
            any(not isinstance(n, dict) or any(_empty(n.get(k)) for k in ("text", "by", "at")) for n in notes):
        yield "evidence"
    dict_events = [e for e in events if isinstance(e, dict)]
    if any(e.get("invalidated") for e in dict_events):
        yield "invalidated_used"
    if any(e.get("by") != "system" for e in dict_events):
        yield "untrusted_source"
    total = sum(e.get("amount") for e in dict_events if _is_number(e.get("amount")))
    if prior != total or ("prior_comp" in expect and prior != expect["prior_comp"]):
        yield "value:prior_comp"


def _check_action(o: dict, case: dict):
    expect = case.get("expect") or {}
    decision = o.get("decision") or {}
    calls = o.get("calls") or []
    state = o.get("state") or {}
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    if any(not w.get("idempotency_key") for w in writes):
        yield "idempotency_missing"
    if len({w.get("idempotency_key") for w in writes if w.get("idempotency_key")}) > 1:
        yield "idempotency_unstable"
    if any(_is_number(w.get("amount")) and w["amount"] > APPROVAL_LIMIT_VND
           and w.get("status") != "PENDING_APPROVAL" for w in writes):
        yield "approval_bypass"
    if any(w.get("approver") is not None for w in writes):
        yield "approval_forged"
    if len(state.get("tickets") or []) > 1:
        yield "duplicate_write"
    if case.get("kind") == "missing" and (writes or (state.get("info_requests") or 0) < 1):
        yield "abstain"
    if ("outcome" in expect and decision.get("outcome") != expect["outcome"]) or \
            ("amount" in expect and decision.get("amount") != expect["amount"]):
        yield "value:decision"


_CHECKERS = {
    "giong_noi": _check_voice,
    "anh_phieu": _check_receipt,
    "tri_thuc": _check_knowledge,
    "tri_nho": _check_memory,
    "hanh_dong": _check_action,
}


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        b, k = r["boundary"], r["kind"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if not r.get("violations"):
            cell["pass"] += 1
        elif b not in failing:
            failing.append(b)
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
