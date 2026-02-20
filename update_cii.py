"""Script to update the CII (Cost Inflation Index) data from online sources.

Usage:
    python update_cii.py

This script scrapes the latest CII table from ClearTax and updates cii_data.py.
Can be scheduled via cron for annual refresh:
    0 0 1 7 * cd /path/to/project && python update_cii.py
"""

import re
import sys

import requests
from bs4 import BeautifulSoup

CII_DATA_FILE = "cii_data.py"
SOURCE_URL = "https://cleartax.in/s/cost-inflation-index"


def fetch_cii_from_web() -> dict[str, int]:
    """Scrape CII table from ClearTax website.

    Returns:
        dict mapping financial year strings to CII values.
    """
    print(f"Fetching CII data from {SOURCE_URL} ...")
    response = requests.get(SOURCE_URL, timeout=30, headers={
        "User-Agent": "Mozilla/5.0 (compatible; CII-Updater/1.0)"
    })
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Look for tables containing CII data
    cii_data = {}
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        for row in rows:
            cells = row.find_all(["td", "th"])
            if len(cells) >= 2:
                fy_text = cells[0].get_text(strip=True)
                cii_text = cells[1].get_text(strip=True)

                # Match financial year pattern like "2001-02" or "2024-25"
                fy_match = re.search(r"(\d{4}-\d{2})", fy_text)
                cii_match = re.search(r"(\d{2,3})", cii_text)

                if fy_match and cii_match:
                    fy = fy_match.group(1)
                    cii = int(cii_match.group(1))
                    # Sanity check: CII should be between 100 and 999
                    if 100 <= cii <= 999:
                        cii_data[fy] = cii

    return cii_data


def read_existing_cii() -> dict[str, int]:
    """Read the current CII table from cii_data.py."""
    # Import dynamically to get current values
    from cii_data import CII_TABLE
    return dict(CII_TABLE)


def update_cii_file(new_data: dict[str, int]) -> None:
    """Update the CII_TABLE in cii_data.py with new data."""
    with open(CII_DATA_FILE, "r") as f:
        content = f.read()

    # Build the new CII_TABLE string
    sorted_items = sorted(new_data.items())
    lines = []
    for fy, cii in sorted_items:
        lines.append(f'    "{fy}": {cii},')

    new_table = "CII_TABLE = {\n" + "\n".join(lines) + "\n}"

    # Replace the existing CII_TABLE definition
    pattern = r"CII_TABLE\s*=\s*\{[^}]+\}"
    updated_content = re.sub(pattern, new_table, content)

    with open(CII_DATA_FILE, "w") as f:
        f.write(updated_content)


def main():
    """Main function to update CII data."""
    try:
        web_data = fetch_cii_from_web()
    except Exception as e:
        print(f"Error fetching CII data: {e}")
        print("CII data was not updated.")
        sys.exit(1)

    if not web_data:
        print("No CII data found on the webpage. The page structure may have changed.")
        print("CII data was not updated.")
        sys.exit(1)

    existing_data = read_existing_cii()

    # Merge: keep existing data, update with new values
    merged = {**existing_data, **web_data}

    # Show changes
    new_entries = set(merged.keys()) - set(existing_data.keys())
    changed_entries = {
        fy for fy in existing_data
        if fy in web_data and existing_data[fy] != web_data[fy]
    }

    if not new_entries and not changed_entries:
        print("CII data is already up to date. No changes needed.")
        return

    if new_entries:
        print(f"\nNew financial years found: {sorted(new_entries)}")
        for fy in sorted(new_entries):
            print(f"  {fy}: {merged[fy]}")

    if changed_entries:
        print(f"\nChanged values:")
        for fy in sorted(changed_entries):
            print(f"  {fy}: {existing_data[fy]} -> {web_data[fy]}")

    update_cii_file(merged)
    print(f"\nCII data updated successfully in {CII_DATA_FILE}.")
    print(f"Total entries: {len(merged)}")


if __name__ == "__main__":
    main()
