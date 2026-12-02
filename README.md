# House Tax Hub – Digital Revenue Collection Platform

Web application built for the **Community Project using Innovation and Design Thinking (25CPD37)** synopsis.

## Tech Stack
- **Backend:** Python, Flask
- **Database:** SQLite (`house_tax_hub.db`, auto-seeded on startup)
- **Frontend:** HTML, CSS, Vanilla JavaScript

## Core Features
- **Resident Portal:** Login by property number, view property/tax details, itemized tax formula breakdown, pay house tax online, and download/print official receipts.
- **Panchayat Administrator Portal:** Add/update property records, record counter/UPI/cheque payments, track overall collections and pending dues, and export CSV collection reports.

## Innovative / Uncommon Features Included
1. **Participatory Civic Budget & "Where Every ₹100 Goes" Ledger:** Every tax payment allocates 25% directly to local ward public works, and paid residents unlock a **Ward Priority Vote** to choose which project gets funded next.
2. **Interactive Ward GIS Parcel Map & Compliance Leaderboard:** Admins can inspect color-coded house plots (`Paid`, `Pending`, `Overdue`) across Wards 1–4; residents see a gamified Ward Compliance Leaderboard.
3. **Tamper-Proof Cryptographic Receipt Authenticator:** Every receipt carries an HMAC-SHA256 verification hash and QR-style verification seal, verifiable publicly on the home page.
4. **Bilingual (English / ಕನ್ನಡ) + Voice Tax Mitra + Smart Defaulter Route Planner:** Web Speech API audio summary for elderly/low-literacy residents, plus an overdue-prioritized door-to-door route planner with one-click bilingual demand notices and field visit logging.

## Running Locally
```powershell
cd C:\Users\hi\.gemini\antigravity\scratch\house-tax-hub
.\.venv\Scripts\python app.py
```
Open `http://127.0.0.1:5000` in your browser.

## Demo Accounts
- **Admin:** `admin` / `admin123`
- **Resident (Pending):** `GP-W1-101` / `1234`
- **Resident (Overdue):** `GP-W3-301` / `1234`
- **Resident (Paid):** `GP-W2-202` / `1234`
