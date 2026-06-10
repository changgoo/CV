"""
Convert data/pubs.json to a populated Excel file matching the Korean funding report format.
Output: pubs_filled.xlsx (same directory as sample.xlsx)
"""
import json
import os
import sys
import openpyxl

# ── Lookup tables ────────────────────────────────────────────────────────────

PUBLISHER_MAP = {
    "The Astrophysical Journal":                       "American Astronomical Society",
    "The Astrophysical Journal Supplement Series":     "American Astronomical Society",
    "The Astronomical Journal":                        "American Astronomical Society",
    "Monthly Notices of the Royal Astronomical Society": "Oxford University Press",
    "Astronomy and Astrophysics":                      "EDP Sciences",
    "Annual Review of Astronomy and Astrophysics":     "Annual Reviews",
    "Publications of the Astronomical Society of Australia": "Cambridge University Press",
    "Bulletin of Korean Astronomical Society":         "Korean Astronomical Society",
    "Highlights of Astronomy":                         "Cambridge University Press",
    "International Journal of Energy Research":        "Wiley",
    "Renewable Energy":                                "Elsevier",
}

ISSN_MAP = {
    "The Astrophysical Journal":                       "0004-637X",
    "The Astrophysical Journal Supplement Series":     "0067-0049",
    "The Astronomical Journal":                        "0004-6256",
    "Monthly Notices of the Royal Astronomical Society": "0035-8711",
    "Astronomy and Astrophysics":                      "0004-6361",
    "Annual Review of Astronomy and Astrophysics":     "0066-4146",
    "Publications of the Astronomical Society of Australia": "1323-3580",
    "Bulletin of Korean Astronomical Society":         "1225-1534",
    "Highlights of Astronomy":                         "1539-8560",
    "International Journal of Energy Research":        "0363-907X",
    "Renewable Energy":                                "0960-1481",
}

# Journals to exclude entirely from output
EXCLUDED_JOURNALS = {
    "Bulletin of Korean Astronomical Society",  # meeting abstract collection
    "Renewable Energy",                          # not CGK's papers
    "International Journal of Energy Research",  # not CGK's papers
    "Highlights of Astronomy",                   # conference proceedings
}

# Journals considered domestic (not "해외우수학술지")
DOMESTIC_JOURNALS = {"Bulletin of Korean Astronomical Society"}

AUTHOR_NAME = "Kim, Chang-Goo"


def pubdate_to_yyyymm(pubdate):
    """Convert ADS pubdate 'YYYY-MM-00' → 'YYYYMM'."""
    parts = pubdate.split("-")
    year = parts[0]
    month = parts[1] if len(parts) > 1 else "00"
    if month == "00":
        month = "01"
    return f"{year}{month}"


def participation_type(authors):
    if len(authors) == 1:
        return "단독저자"
    if authors[0] == AUTHOR_NAME:
        return "공동저자(단독 제1저자)"
    return "공동저자(참여저자)"


def build_row(i, pub):
    journal = pub.get("pub", "")
    authors = pub.get("authors", [])
    pubdate = pub.get("pubdate", "")

    # Page can be int or None
    page = pub.get("page")
    start_page = str(page) if page is not None else ""

    # Volume/issue may be None
    volume = pub.get("volume") or ""
    issue = pub.get("issue") or ""

    # Paper ID: prefer DOI, fall back to arXiv
    doi = pub.get("doi") or ""
    arxiv = pub.get("arxiv") or ""
    paper_id = doi if doi else arxiv

    overseas = "" if journal in DOMESTIC_JOURNALS else "Y"

    publisher = PUBLISHER_MAP.get(journal, "")
    issn = ISSN_MAP.get(journal, "")

    if not publisher:
        print(f"  WARNING: no publisher mapping for journal: {journal!r}", file=sys.stderr)
    if not issn:
        print(f"  WARNING: no ISSN mapping for journal: {journal!r}", file=sys.stderr)

    return [
        i,                                    # 번호
        "SCIE",                               # 학술지구분
        pubdate_to_yyyymm(pubdate),           # 게재년월(YYYYMM)
        pub.get("title", ""),                 # 원어논문명
        "",                                   # 타언어논문명
        "",                                   # 한국연구재단등재구분
        overseas,                             # 해외우수학술지게재
        journal,                              # 학술지명
        publisher,                            # 발행처명
        issn,                                 # ISSN번호
        len(authors),                         # 전체저자수
        volume,                               # 게재권집번호
        issue,                                # 게재호번호
        start_page,                           # 시작페이지
        "",                                   # 종료페이지 (not in data)
        "",                                   # 검증일시
        paper_id,                             # 논문ID
        "",                                   # 승인구분코드
        participation_type(authors),          # 참여구분
        "; ".join(authors),                   # 참여자목록
    ]


def main():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pubs_path = os.path.join(repo_root, "data", "pubs.json")
    template_path = os.path.join(repo_root, "xlsx", "sample.xlsx")
    output_path = os.path.join(repo_root, "xlsx", "pubs_filled.xlsx")

    with open(pubs_path) as f:
        pubs = json.load(f)

    articles = [p for p in pubs if p.get("doctype") == "article"
                and p.get("pub") not in EXCLUDED_JOURNALS]
    # Sort by year descending, then by first author
    articles.sort(key=lambda p: (-int(p.get("year", 0)), p.get("authors", [""])[0]))

    print(f"Writing {len(articles)} articles to {output_path}")

    wb = openpyxl.load_workbook(template_path)
    ws = wb.active

    # Template has an empty row 2 — remove it before appending data
    if ws.max_row >= 2 and all(c.value is None for c in ws[2]):
        ws.delete_rows(2)

    for i, pub in enumerate(articles, 1):
        row = build_row(i, pub)
        ws.append(row)

    wb.save(output_path)
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()
