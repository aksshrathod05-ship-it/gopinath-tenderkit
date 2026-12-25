"""Pure data transformations; no network calls or private databases."""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from datetime import date, datetime
from decimal import Decimal
from typing import Iterable, Mapping, Any
from urllib.parse import urlparse

_AMOUNT_RE = re.compile(r"(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>crores?|cr\.?|lakhs?|lacs?|lac\.?|lakh\.?|l\b|thousands?|k\b)?", re.I)
_UNKNOWN = {"", "-", "na", "n/a", "not available", "undisclosed", "not disclosed", "not mentioned", "refer document"}
_DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d %b %Y", "%d %B %Y")
_SCALE = {"crore": 10_000_000, "lakh": 100_000, "thousand": 1000}

def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()

def parse_amount(value: Any) -> int | None:
    """Convert a single INR amount to whole rupees. Unknown or ambiguous values raise no guess.

    Accept examples: ₹1,25,000; INR 2.5 lakh; Rs. 1.2 crore; JSON numbers.
    Ranges, negative amounts, non-INR currency and fractional rupees are rejected.
    """
    s = _text(value).casefold()
    if s in _UNKNOWN:
        return None
    s = re.sub(r"^(?:₹|inr\b|rs\.?\s*|rupees?\b)\s*", "", s, flags=re.I)
    s = re.sub(r"\s*(?:inr|rupees?)\s*$", "", s).strip()
    if "," in s:
        leading = re.match(r"[\d,]+", s)
        if not leading or not (re.fullmatch(r"\d{1,3}(?:,\d{3})+", leading.group()) or
                              re.fullmatch(r"\d{1,2}(?:,\d{2})*,\d{3}", leading.group())):
            raise ValueError(f"Invalid INR digit grouping: {value!r}")
        s = s.replace(",", "")
    m = _AMOUNT_RE.fullmatch(s)
    if not m:
        raise ValueError(f"Invalid or ambiguous INR amount: {value!r}")
    n = Decimal(m.group("value"))
    unit = (m.group("unit") or "").rstrip(".").casefold()
    if unit in {"cr", "crore", "crores"}: n *= _SCALE["crore"]
    elif unit in {"l", "lac", "lacs", "lakh", "lakhs"}: n *= _SCALE["lakh"]
    elif unit in {"k", "thousand", "thousands"}: n *= _SCALE["thousand"]
    if n != n.to_integral_value():
        raise ValueError(f"Fractional rupee amount: {value!r}")
    return int(n)

def parse_date(value: Any) -> date | None:
    """Parse ISO or common Indian day-first dates. Unknown dates stay unknown."""
    if isinstance(value, datetime): return value.date()
    if isinstance(value, date): return value
    s = _text(value)
    if s.casefold() in _UNKNOWN: return None
    for fmt in _DATE_FORMATS:
        try: return datetime.strptime(s, fmt).date()
        except ValueError: continue
    raise ValueError(f"Unrecognized deadline (use YYYY-MM-DD): {value!r}")

def _clean_url(value: Any) -> str:
    s = _text(value)
    if not s:
        raise ValueError("source_url is required")
    p = urlparse(s)
    if any(c.isspace() for c in s) or p.scheme not in ("https", "http") or not p.hostname or p.username or p.password:
        raise ValueError("source_url must be a public-style http(s) URL without credentials")
    return s

@dataclass(frozen=True, slots=True)
class Tender:
    tender_id: str
    title: str
    source_url: str
    issuer: str
    work_district: str
    issuer_district: str
    amount_inr: int | None
    deadline: date | None

    def as_json(self) -> dict[str, Any]:
        result = asdict(self)
        result["deadline"] = self.deadline.isoformat() if self.deadline else None
        return result

def normalize(record: Mapping[str, Any]) -> Tender:
    """Convert a notice in the portable input schema into a canonical record.

    Work district is never inferred from the issuer district. Blank fields remain blank.
    """
    tender_id = _text(record.get("tender_id"))
    title = _text(record.get("title"))
    if not tender_id or not title:
        raise ValueError("tender_id and title are required")
    return Tender(tender_id, title, _clean_url(record.get("source_url")),
                  _text(record.get("issuer")), _text(record.get("work_district")),
                  _text(record.get("issuer_district")),
                  parse_amount(record.get("amount_inr", record.get("amount"))),
                  parse_date(record.get("deadline")))

def filter_tenders(records: Iterable[Tender], *, district: str | None = None,
                   min_amount: int | None = None, max_amount: int | None = None,
                   active_on: date | None = None, include_unknown: bool = False) -> list[Tender]:
    """Filter by work location, inclusive budget bounds and deadline day.

    Missing budget/deadline is excluded when filtering on that field unless include_unknown
    is explicitly set. A deadline date is treated as inclusive; this does not assure a tender
    remains open at a specific time of day.
    """
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        raise ValueError("min_amount cannot exceed max_amount")
    output = []
    seen: dict[tuple[str, str], Tender] = {}
    for t in records:
        key = (urlparse(t.source_url).hostname or "", t.tender_id.casefold())
        if key in seen:
            if seen[key] != t:
                raise ValueError(f"Conflicting duplicate: {t.tender_id}; reconcile source records")
            continue
        seen[key] = t
        if district is not None and t.work_district.casefold() != district.strip().casefold(): continue
        if min_amount is not None or max_amount is not None:
            if t.amount_inr is None:
                if not include_unknown: continue
            else:
                if min_amount is not None and t.amount_inr < min_amount: continue
                if max_amount is not None and t.amount_inr > max_amount: continue
        if active_on is not None:
            if t.deadline is None:
                if not include_unknown: continue
            elif t.deadline < active_on: continue
        output.append(t)
    return output
