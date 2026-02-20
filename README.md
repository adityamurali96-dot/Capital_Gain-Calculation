# Capital Gains Calculator

A Python web application for calculating Indian capital gains tax on property transactions. Supports the Budget 2024 tax regime changes including the dual 20%/12.5% option for pre-July 2024 property purchases.

## Features

- **Multiple Property Support**: Add and manage multiple properties in a single session
- **Automated Calculations**: Holding period, short-term/long-term classification, indexed costs
- **Budget 2024 Compliant**: Handles both pre and post July 23, 2024 purchase rules
  - Pre-July 2024: Choice of 20% with indexation OR 12.5% without indexation
  - Post-July 2024: 12.5% without indexation only
- **Dynamic Improvements**: Add multiple cost-of-improvement entries per property
- **CII Reference Table**: Built-in Cost Inflation Index table (FY 2001-02 to 2025-26)
- **PDF Reports**: Generate consolidated PDF reports for all properties
- **CII Update Script**: Automated script to fetch latest CII values from CBDT
- **Railway Deployable**: Ready for deployment on Railway platform

## Local Setup

```bash
# Clone the repository
git clone https://github.com/adityamurali96-dot/Capital_Gain-Calculation.git
cd Capital_Gain-Calculation

# Create virtual environment (optional)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

The app will be available at `http://localhost:5000`.

## Deployment on Railway

1. Connect your GitHub repository to Railway
2. Railway will auto-detect the Python app and use the `Procfile` / `nixpacks.toml`
3. Set the `SECRET_KEY` environment variable in Railway settings
4. Railway will automatically deploy on every push

## Updating CII Data

Run the update script to fetch the latest CII values:

```bash
python update_cii.py
```

This scrapes the latest CII table from ClearTax and updates `cii_data.py`. Schedule it annually (CBDT typically notifies new CII in June/July each year).

## Project Structure

```
├── app.py              # Flask application and routes
├── calculator.py       # Capital gains calculation engine
├── cii_data.py         # CII table data and helpers
├── pdf_report.py       # PDF report generation (ReportLab)
├── update_cii.py       # CII data update script
├── templates/
│   ├── base.html       # Base layout template
│   └── index.html      # Main calculator page
├── static/
│   └── style.css       # Custom styles
├── requirements.txt    # Python dependencies
├── Procfile            # Railway/Heroku deployment
└── nixpacks.toml       # Railway build config
```

## Tech Stack

- **Flask** - Web framework
- **Bootstrap 5** - Frontend UI
- **ReportLab** - PDF generation
- **Gunicorn** - Production WSGI server
- **BeautifulSoup4** - CII data scraping
