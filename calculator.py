"""Capital gains calculation engine for Indian property transactions.

Handles both pre and post Budget 2024 (July 23, 2024) tax regimes:
- Pre July 23, 2024 purchases: Choice of 20% with indexation OR 12.5% without
- Post July 23, 2024 purchases: 12.5% without indexation only
"""

import datetime
import math
from cii_data import get_cii, get_financial_year

# Budget 2024 cutoff date
BUDGET_2024_CUTOFF = datetime.date(2024, 7, 23)

# Tax rates
LTCG_RATE_WITH_INDEXATION = 0.20
LTCG_RATE_WITHOUT_INDEXATION = 0.125


def calculate_holding_months(purchase_date: datetime.date, sale_date: datetime.date) -> int:
    """Calculate holding period in months."""
    months = (sale_date.year - purchase_date.year) * 12 + (sale_date.month - purchase_date.month)
    if sale_date.day < purchase_date.day:
        months -= 1
    return months


def calculate_capital_gains(property_data: dict) -> dict:
    """Calculate capital gains for a single property.

    Args:
        property_data: dict with keys:
            - property_name: str
            - purchase_date: datetime.date
            - purchase_cost: float
            - sale_date: datetime.date
            - sale_consideration: float
            - improvements: list of dicts with keys: date, cost, description

    Returns:
        dict with all calculation results and intermediate values.
    """
    purchase_date = property_data["purchase_date"]
    purchase_cost = property_data["purchase_cost"]
    sale_date = property_data["sale_date"]
    sale_consideration = property_data["sale_consideration"]
    improvements = property_data.get("improvements", [])

    # Holding period
    holding_months = calculate_holding_months(purchase_date, sale_date)
    is_long_term = holding_months >= 24
    asset_type = "Long-Term" if is_long_term else "Short-Term"

    # Financial years
    purchase_fy = get_financial_year(purchase_date)
    sale_fy = get_financial_year(sale_date)
    cii_purchase = get_cii(purchase_fy)
    cii_sale = get_cii(sale_fy)

    # Total improvement costs (unindexed)
    total_improvement_cost = sum(imp["cost"] for imp in improvements)

    # Gain WITHOUT indexation
    gain_without_indexation = sale_consideration - (purchase_cost + total_improvement_cost)

    # Indexation calculations (only meaningful for LTCG)
    indexed_acquisition_cost = None
    indexed_improvements = []
    total_indexed_improvement_cost = None
    gain_with_indexation = None
    indexation_available = False

    # Determine if indexation is available
    # Post Budget 2024: only for properties purchased before July 23, 2024
    # and only for individuals/HUFs (we assume individual for this calculator)
    if is_long_term and cii_purchase and cii_sale:
        if purchase_date < BUDGET_2024_CUTOFF:
            indexation_available = True

            # Indexed cost of acquisition
            indexed_acquisition_cost = round(purchase_cost * cii_sale / cii_purchase, 2)

            # Indexed cost of each improvement
            for imp in improvements:
                imp_fy = get_financial_year(imp["date"])
                cii_imp = get_cii(imp_fy)
                if cii_imp:
                    indexed_cost = round(imp["cost"] * cii_sale / cii_imp, 2)
                else:
                    indexed_cost = imp["cost"]  # Fallback if CII not found
                indexed_improvements.append({
                    "description": imp["description"],
                    "date": imp["date"],
                    "original_cost": imp["cost"],
                    "financial_year": imp_fy,
                    "cii": cii_imp,
                    "indexed_cost": indexed_cost,
                })

            total_indexed_improvement_cost = sum(i["indexed_cost"] for i in indexed_improvements)
            gain_with_indexation = sale_consideration - (indexed_acquisition_cost + total_indexed_improvement_cost)

    # Tax calculations
    tax_with_indexation = None
    tax_without_indexation = None
    recommended_option = None
    tax_note = ""

    if is_long_term:
        if indexation_available:
            # Pre-July 2024 purchase: both options available
            tax_with_indexation = round(max(0, gain_with_indexation) * LTCG_RATE_WITH_INDEXATION, 2)
            tax_without_indexation = round(max(0, gain_without_indexation) * LTCG_RATE_WITHOUT_INDEXATION, 2)

            if tax_with_indexation <= tax_without_indexation:
                recommended_option = "with_indexation"
                tax_note = (
                    f"20% with indexation (Rs. {tax_with_indexation:,.2f}) is lower than "
                    f"12.5% without indexation (Rs. {tax_without_indexation:,.2f}). "
                    f"Indexation benefit is recommended."
                )
            else:
                recommended_option = "without_indexation"
                tax_note = (
                    f"12.5% without indexation (Rs. {tax_without_indexation:,.2f}) is lower than "
                    f"20% with indexation (Rs. {tax_with_indexation:,.2f}). "
                    f"New regime (without indexation) is recommended."
                )
        else:
            # Post-July 2024 purchase: only 12.5% without indexation
            tax_without_indexation = round(max(0, gain_without_indexation) * LTCG_RATE_WITHOUT_INDEXATION, 2)
            recommended_option = "without_indexation"
            if purchase_date >= BUDGET_2024_CUTOFF:
                tax_note = (
                    "Property purchased on/after July 23, 2024. "
                    "Indexation benefit is not available. "
                    "LTCG taxed at 12.5% without indexation."
                )
            else:
                tax_note = (
                    "CII data not available for the relevant financial years. "
                    "LTCG taxed at 12.5% without indexation."
                )
    else:
        tax_note = (
            "Short-term capital gain. Taxed at your applicable income tax slab rate. "
            "Add this gain to your total income for the assessment year."
        )

    return {
        "property_name": property_data["property_name"],
        "purchase_date": purchase_date,
        "purchase_cost": purchase_cost,
        "sale_date": sale_date,
        "sale_consideration": sale_consideration,
        "improvements": improvements,
        "holding_months": holding_months,
        "is_long_term": is_long_term,
        "asset_type": asset_type,
        "purchase_fy": purchase_fy,
        "sale_fy": sale_fy,
        "cii_purchase": cii_purchase,
        "cii_sale": cii_sale,
        "total_improvement_cost": total_improvement_cost,
        "gain_without_indexation": gain_without_indexation,
        "indexation_available": indexation_available,
        "indexed_acquisition_cost": indexed_acquisition_cost,
        "indexed_improvements": indexed_improvements,
        "total_indexed_improvement_cost": total_indexed_improvement_cost,
        "gain_with_indexation": gain_with_indexation,
        "tax_with_indexation": tax_with_indexation,
        "tax_without_indexation": tax_without_indexation,
        "recommended_option": recommended_option,
        "tax_note": tax_note,
    }
