# GOPINATH TenderKit

A small, dependency-free Python toolkit for developers who work with Indian
procurement notice exports. It converts common rupee/lakh/crore amounts and
day-first deadlines to a consistent representation, filters by **work district**
rather than issuing office, and preserves the original source URL.

It is a separate, generic open-source utility. The private GOPINATH application,
its records, contacts, credentials, and backend are not included. This project
ships only synthetic examples; it does not scrape websites or certify live data.

## Quick start

Python 3.10 or later. From the repository root:

```sh
python -m tenderkit examples/synthetic_tenders.csv --district Kheda --min "1 lakh" --max "3 crore" --active-on 2027-01-01
```

The fictional street-light notice is returned because its work district is
Kheda even though the issuing office is in Ahmedabad. An undisclosed budget and
a passed deadline remain excluded by default.

For installed CLI usage: `python -m pip install .`, then use `tenderkit` in
place of `python -m tenderkit`. The toolkit is not yet published on PyPI.

## Portable input schema

A CSV header or JSON array of objects with these fields:

| Field | Required | Example |
|---|---|---|
| tender_id | Yes | DEMO-001 |
| title | Yes | Street light maintenance |
| source_url | Yes | https://example.org/tenders/demo-001 |
| issuer | No | Example agency |
| work_district | No | Kheda |
| issuer_district | No | Ahmedabad |
| amount or amount_inr | No | ₹1,25,000 / 2.5 lakh / 12000000 |
| deadline | No | 2027-01-15 or 15/01/2027 |

Output is JSON with rupee amounts as integers and deadlines as ISO dates.
Blank and undisclosed values stay null; invalid or ambiguous values produce an
error. Duplicate source-host/tender-ID pairs are deduplicated only when equal;
conflicting records require reconciliation. `--include-unknown` allows unknown
budget/deadline entries when filtering. `--output filtered.json` writes the
result to a separate file.

## Use from Python

```python
from tenderkit import normalize, filter_tenders

notice = normalize({
    "tender_id": "DEMO-001",
    "title": "Street light maintenance",
    "source_url": "https://example.org/tenders/demo-001",
    "work_district": "Kheda",
    "issuer_district": "Ahmedabad",
    "amount": "1.25 lakh",
    "deadline": "15/01/2027",
})
matches = filter_tenders([notice], district="Kheda", min_amount=100000)
print(matches[0].as_json())
```

## Design boundaries

- Works with local exports you have permission to process. No accounts, secrets,
  network requests, government-site scraping or live data required.
- The work district is not guessed from the issuing office.
- A date-only deadline is inclusive. A tender may close earlier that day or have
  amendments; always check the official portal before acting.
- Only a single INR amount is accepted, not ranges or other currencies.
- This is an early version; portal-specific adapters and richer date/time zones
  could be contributed once lawful source schemas are available.
- No actual adoption or government affiliation is claimed.

## Tests

```sh
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
