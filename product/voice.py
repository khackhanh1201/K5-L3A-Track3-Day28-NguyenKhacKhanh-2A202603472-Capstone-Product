"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số", "không"}   # từ đệm hay gặp: "à", "thì", "không"...
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN_PREFIX = "đê hát"
_TOKEN = re.compile(r"[^\s,.!?…]+|[,.!?…]")
_ORDER_DIGITS = 3


def _spoken_candidates(transcript: str):
    """Mỗi lần khách đọc "đê hát ..." đủ 3 chữ số → (vị trí, mã, đoạn bằng chứng)."""
    low = transcript.lower()          # chữ thường tiếng Việt giữ nguyên độ dài chuỗi
    start = 0
    while True:
        pos = low.find(_SPOKEN_PREFIX, start)
        if pos < 0:
            return
        start = pos + len(_SPOKEN_PREFIX)
        digits: list[str] = []
        end = start
        for m in _TOKEN.finditer(low, start):
            tok = m.group(0)
            # Kiểm chữ số TRƯỚC từ đệm: "không" vừa là từ phủ định vừa là số 0.
            if tok in WORD2DIGIT:
                digits.append(WORD2DIGIT[tok])
                end = m.end()
                if len(digits) == _ORDER_DIGITS:
                    break
            elif tok in FILLERS:
                continue
            else:
                break                    # hết mã: dấu câu hoặc từ khác
        # Đọc dở (thiếu chữ số) thì không tự điền: bỏ qua, để hỏi lại.
        if len(digits) == _ORDER_DIGITS:
            yield pos, "DH-" + "".join(digits), transcript[pos:end]


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md).

    Khách có thể nói nhầm rồi tự sửa trong cùng câu: mã nói SAU CÙNG là mã thật.
    """
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    if not isinstance(transcript, str) or not transcript:
        return out
    candidates = [(m.start(), f"DH-{m.group(2)}", m.group(0), 0.95) for m in _WRITTEN.finditer(transcript)]
    candidates += [(pos, oid, ev, 0.8) for pos, oid, ev in _spoken_candidates(transcript)]
    if candidates:
        _, oid, ev, conf = max(candidates, key=lambda c: c[0])
        out.update(order_id=oid, confidence=conf, evidence=ev, ask_back=False)
    return out
