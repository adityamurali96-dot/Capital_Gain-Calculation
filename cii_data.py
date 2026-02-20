"""Cost Inflation Index (CII) data and helper functions.

CII is notified annually by CBDT (Central Board of Direct Taxes).
Base year: FY 2001-02 = 100.
"""

import datetime

# CII table: Financial Year string -> CII value
# Source: CBDT notifications under Section 48 of the Income Tax Act, 1961
CII_TABLE = {
    "2001-02": 100,
    "2002-03": 105,
    "2003-04": 109,
    "2004-05": 113,
    "2005-06": 117,
    "2006-07": 122,
    "2007-08": 129,
    "2008-09": 137,
    "2009-10": 148,
    "2010-11": 167,
    "2011-12": 184,
    "2012-13": 200,
    "2013-14": 220,
    "2014-15": 240,
    "2015-16": 254,
    "2016-17": 264,
    "2017-18": 272,
    "2018-19": 280,
    "2019-20": 289,
    "2020-21": 301,
    "2021-22": 317,
    "2022-23": 331,
    "2023-24": 348,
    "2024-25": 363,
    "2025-26": 376,
}


def get_financial_year(d: datetime.date) -> str:
    """Convert a date to its financial year string.

    Indian financial year runs April 1 to March 31.
    Example: 2024-05-15 -> "2024-25", 2025-02-10 -> "2024-25"
    """
    if d.month >= 4:
        return f"{d.year}-{str(d.year + 1)[-2:]}"
    else:
        return f"{d.year - 1}-{str(d.year)[-2:]}"


def get_cii(financial_year: str) -> int | None:
    """Look up the CII value for a given financial year string."""
    return CII_TABLE.get(financial_year)


def get_all_cii() -> dict[str, int]:
    """Return the full CII table as an ordered dict."""
    return dict(sorted(CII_TABLE.items()))
