"""Flask application for Capital Gains Calculator."""

import os
import datetime
import json
from io import BytesIO

from flask import Flask, render_template, request, redirect, url_for, session, send_file, jsonify

from calculator import calculate_capital_gains
from cii_data import get_all_cii
from pdf_report import generate_pdf

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "capital-gains-calc-dev-key")


def parse_date(date_str: str) -> datetime.date | None:
    """Parse a date string from HTML date input (YYYY-MM-DD)."""
    if not date_str:
        return None
    try:
        return datetime.date.fromisoformat(date_str)
    except ValueError:
        return None


def serialize_results(results: dict) -> dict:
    """Convert results dict to JSON-serializable format for session storage."""
    serialized = {}
    for key, value in results.items():
        if isinstance(value, datetime.date):
            serialized[key] = value.isoformat()
        elif isinstance(value, list):
            serialized[key] = []
            for item in value:
                if isinstance(item, dict):
                    s_item = {}
                    for k, v in item.items():
                        s_item[k] = v.isoformat() if isinstance(v, datetime.date) else v
                    serialized[key].append(s_item)
                else:
                    serialized[key].append(item)
        else:
            serialized[key] = value
    return serialized


def deserialize_results(data: dict) -> dict:
    """Convert session-stored data back to proper types."""
    date_keys = ["purchase_date", "sale_date"]
    for key in date_keys:
        if key in data and isinstance(data[key], str):
            data[key] = datetime.date.fromisoformat(data[key])

    if "improvements" in data:
        for imp in data["improvements"]:
            if "date" in imp and isinstance(imp["date"], str):
                imp["date"] = datetime.date.fromisoformat(imp["date"])

    if "indexed_improvements" in data:
        for imp in data["indexed_improvements"]:
            if "date" in imp and isinstance(imp["date"], str):
                imp["date"] = datetime.date.fromisoformat(imp["date"])

    return data


@app.route("/")
def index():
    """Render main page with property list and input form."""
    properties = session.get("properties", [])
    # Deserialize dates for display
    display_properties = [deserialize_results(dict(p)) for p in properties]
    cii_table = get_all_cii()
    return render_template("index.html", properties=display_properties, cii_table=cii_table)


@app.route("/add-property", methods=["POST"])
def add_property():
    """Process form submission, calculate gains, and add to session."""
    property_name = request.form.get("property_name", "").strip()
    purchase_date = parse_date(request.form.get("purchase_date", ""))
    purchase_cost = request.form.get("purchase_cost", "")
    sale_date = parse_date(request.form.get("sale_date", ""))
    sale_consideration = request.form.get("sale_consideration", "")

    # Validate required fields
    errors = []
    if not property_name:
        errors.append("Property name is required.")
    if not purchase_date:
        errors.append("Valid purchase date is required.")
    if not sale_date:
        errors.append("Valid sale date is required.")

    try:
        purchase_cost = float(purchase_cost)
        if purchase_cost < 0:
            errors.append("Purchase cost must be positive.")
    except (ValueError, TypeError):
        errors.append("Valid purchase cost is required.")

    try:
        sale_consideration = float(sale_consideration)
        if sale_consideration < 0:
            errors.append("Sale consideration must be positive.")
    except (ValueError, TypeError):
        errors.append("Valid sale consideration is required.")

    if purchase_date and sale_date and sale_date <= purchase_date:
        errors.append("Sale date must be after purchase date.")

    # Parse improvements
    improvements = []
    imp_dates = request.form.getlist("imp_date[]")
    imp_costs = request.form.getlist("imp_cost[]")
    imp_descriptions = request.form.getlist("imp_description[]")

    for i in range(len(imp_dates)):
        imp_date = parse_date(imp_dates[i]) if i < len(imp_dates) else None
        imp_desc = imp_descriptions[i].strip() if i < len(imp_descriptions) else ""
        try:
            imp_cost = float(imp_costs[i]) if i < len(imp_costs) else 0
        except (ValueError, TypeError):
            imp_cost = 0

        if imp_date and imp_cost > 0:
            improvements.append({
                "date": imp_date,
                "cost": imp_cost,
                "description": imp_desc or f"Improvement {i + 1}",
            })

    if errors:
        properties = session.get("properties", [])
        display_properties = [deserialize_results(dict(p)) for p in properties]
        cii_table = get_all_cii()
        return render_template("index.html", properties=display_properties,
                               cii_table=cii_table, errors=errors)

    # Build property data and calculate
    property_data = {
        "property_name": property_name,
        "purchase_date": purchase_date,
        "purchase_cost": purchase_cost,
        "sale_date": sale_date,
        "sale_consideration": sale_consideration,
        "improvements": improvements,
    }

    results = calculate_capital_gains(property_data)
    serialized = serialize_results(results)

    # Add to session
    properties = session.get("properties", [])
    properties.append(serialized)
    session["properties"] = properties

    return redirect(url_for("index"))


@app.route("/remove-property/<int:idx>", methods=["POST"])
def remove_property(idx):
    """Remove a property from the session list."""
    properties = session.get("properties", [])
    if 0 <= idx < len(properties):
        properties.pop(idx)
        session["properties"] = properties
    return redirect(url_for("index"))


@app.route("/clear", methods=["POST"])
def clear():
    """Clear all properties from session."""
    session.pop("properties", None)
    return redirect(url_for("index"))


@app.route("/generate-pdf", methods=["POST"])
def generate_pdf_route():
    """Generate and download a consolidated PDF report."""
    properties = session.get("properties", [])
    if not properties:
        return redirect(url_for("index"))

    display_properties = [deserialize_results(dict(p)) for p in properties]
    pdf_buffer = generate_pdf(display_properties)

    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"capital_gains_report_{datetime.date.today().isoformat()}.pdf",
    )


@app.route("/cii-table")
def cii_table():
    """Return CII data as JSON."""
    return jsonify(get_all_cii())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
