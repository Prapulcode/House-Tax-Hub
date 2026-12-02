import hashlib
import hmac
import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "house_tax_hub.db")
RECEIPT_SECRET = os.environ.get("HTH_RECEIPT_SECRET", "house-tax-hub-panchayat-2026-secret")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(f"hth_salt_{password}".encode("utf-8")).hexdigest()


def generate_receipt_hash(receipt_no: str, property_no: str, amount: float, paid_at: str) -> str:
    payload = f"{receipt_no}|{property_no}|{amount:.2f}|{paid_at}"
    digest = hmac.new(RECEIPT_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return digest[:16].upper()


def calculate_tax_breakdown(area_sqft: float, property_type: str, assessment_year: str = "2026-27", paid_early: bool = True):
    rates = {
        "Residential": 2.5,
        "Commercial": 5.5,
        "Mixed": 4.0,
        "Homestead": 1.8,
    }
    base_rate = rates.get(property_type, 2.5)
    base_tax = round(area_sqft * base_rate, 2)
    streetlight_cess = round(base_tax * 0.08, 2)
    water_sanitation_cess = round(base_tax * 0.07, 2)
    early_rebate = round(base_tax * 0.05, 2) if paid_early else 0.0
    total_tax = round(base_tax + streetlight_cess + water_sanitation_cess - early_rebate, 2)
    return {
        "assessment_year": assessment_year,
        "area_sqft": area_sqft,
        "property_type": property_type,
        "base_rate": base_rate,
        "base_tax": base_tax,
        "streetlight_cess": streetlight_cess,
        "water_sanitation_cess": water_sanitation_cess,
        "early_rebate": early_rebate,
        "total_tax": total_tax,
    }


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'resident')),
            full_name TEXT NOT NULL,
            phone TEXT,
            property_no TEXT
        );

        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_no TEXT UNIQUE NOT NULL,
            owner_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            ward INTEGER NOT NULL CHECK(ward BETWEEN 1 AND 4),
            street TEXT NOT NULL,
            address TEXT NOT NULL,
            property_type TEXT NOT NULL CHECK(property_type IN ('Residential', 'Commercial', 'Mixed', 'Homestead')),
            area_sqft REAL NOT NULL,
            tax_amount REAL NOT NULL,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Paid', 'Pending', 'Overdue')),
            assessment_year TEXT NOT NULL DEFAULT '2026-27',
            map_slot INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receipt_no TEXT UNIQUE NOT NULL,
            property_id INTEGER NOT NULL,
            property_no TEXT NOT NULL,
            owner_name TEXT NOT NULL,
            amount REAL NOT NULL,
            payment_mode TEXT NOT NULL,
            paid_at TEXT NOT NULL,
            recorded_by TEXT NOT NULL,
            verification_hash TEXT NOT NULL,
            assessment_year TEXT NOT NULL DEFAULT '2026-27',
            FOREIGN KEY(property_id) REFERENCES properties(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS civic_projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ward INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            estimated_cost REAL NOT NULL,
            funded_amount REAL NOT NULL DEFAULT 0,
            votes INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'Proposed'
        );

        CREATE TABLE IF NOT EXISTS civic_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_no TEXT NOT NULL,
            project_id INTEGER NOT NULL,
            voted_at TEXT NOT NULL,
            UNIQUE(property_no),
            FOREIGN KEY(project_id) REFERENCES civic_projects(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS field_visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_no TEXT NOT NULL,
            clerk_name TEXT NOT NULL,
            outcome TEXT NOT NULL,
            notes TEXT,
            visited_at TEXT NOT NULL
        );
        """
    )

    existing_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_users == 0:
        seed_data(conn)

    conn.commit()
    conn.close()


def seed_data(conn):
    cur = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Admin & Resident Users
    users = [
        ("admin", hash_password("admin123"), "admin", "Ramesh Kulkarni (Panchayat PDO)", "9845011223", None),
        ("GP-W1-101", hash_password("1234"), "resident", "Lakshmi Narayana", "9845123401", "GP-W1-101"),
        ("GP-W2-202", hash_password("1234"), "resident", "Mahesh Gowda", "9845123406", "GP-W2-202"),
        ("GP-W3-301", hash_password("1234"), "resident", "Kavitha Hegde", "9845123409", "GP-W3-301"),
    ]
    cur.executemany(
        "INSERT INTO users (username, password_hash, role, full_name, phone, property_no) VALUES (?, ?, ?, ?, ?, ?)",
        users,
    )

    # 16 Properties across 4 Wards (4 plots per ward for the Ward GIS Map)
    sample_properties = [
        ("GP-W1-101", "Lakshmi Narayana", "9845123401", 1, "Temple Road", "No. 12, Temple Road, Ward 1", "Residential", 1200, "Pending", "2026-12-31", 1),
        ("GP-W1-102", "Suresh Babu", "9845123402", 1, "Temple Road", "No. 18, Temple Road, Ward 1", "Commercial", 950, "Paid", "2026-12-31", 2),
        ("GP-W1-103", "Anitha Devi", "9845123403", 1, "School Cross", "No. 4, School Cross, Ward 1", "Residential", 1050, "Paid", "2026-12-31", 3),
        ("GP-W1-104", "Basavaraj Patil", "9845123404", 1, "School Cross", "No. 9, School Cross, Ward 1", "Overdue_placeholder", 1400, "Overdue", "2026-10-15", 4),

        ("GP-W2-201", "Meenakshi Rao", "9845123405", 2, "Market Street", "No. 21, Market Street, Ward 2", "Commercial", 1100, "Paid", "2026-12-31", 1),
        ("GP-W2-202", "Mahesh Gowda", "9845123406", 2, "Market Street", "No. 25, Market Street, Ward 2", "Mixed", 1300, "Paid", "2026-12-31", 2),
        ("GP-W2-203", "Shankarappa K", "9845123407", 2, "Borewell Lane", "No. 7, Borewell Lane, Ward 2", "Homestead", 850, "Paid", "2026-12-31", 3),
        ("GP-W2-204", "Geetha Kumari", "9845123408", 2, "Borewell Lane", "No. 14, Borewell Lane, Ward 2", "Residential", 1150, "Pending", "2026-12-31", 4),

        ("GP-W3-301", "Kavitha Hegde", "9845123409", 3, "Lake View Road", "No. 3, Lake View Road, Ward 3", "Residential", 1500, "Overdue", "2026-09-30", 1),
        ("GP-W3-302", "Nagaraj Shetty", "9845123410", 3, "Lake View Road", "No. 11, Lake View Road, Ward 3", "Commercial", 1600, "Paid", "2026-12-31", 2),
        ("GP-W3-303", "Padma Bhat", "9845123411", 3, "Panchayat Circle", "No. 2, Panchayat Circle, Ward 3", "Residential", 900, "Pending", "2026-12-31", 3),
        ("GP-W3-304", "Venkatesh Murthy", "9845123412", 3, "Panchayat Circle", "No. 8, Panchayat Circle, Ward 3", "Mixed", 1250, "Overdue", "2026-10-01", 4),

        ("GP-W4-401", "Farida Begum", "9845123413", 4, "Station Road", "No. 16, Station Road, Ward 4", "Residential", 1000, "Paid", "2026-12-31", 1),
        ("GP-W4-402", "Ravi Kumar", "9845123414", 4, "Station Road", "No. 22, Station Road, Ward 4", "Homestead", 780, "Paid", "2026-12-31", 2),
        ("GP-W4-403", "Manjula S", "9845123415", 4, "Anganwadi Lane", "No. 5, Anganwadi Lane, Ward 4", "Residential", 1100, "Pending", "2026-12-31", 3),
        ("GP-W4-404", "Prakash Reddy", "9845123416", 4, "Anganwadi Lane", "No. 19, Anganwadi Lane, Ward 4", "Commercial", 1350, "Paid", "2026-12-31", 4),
    ]

    for idx, prop in enumerate(sample_properties):
        pno, owner, phone, ward, street, addr, ptype, area, status, due_date, slot = prop
        if ptype == "Overdue_placeholder":
            ptype = "Mixed"
        breakdown = calculate_tax_breakdown(area, ptype, paid_early=(status != "Overdue"))
        cur.execute(
            """
            INSERT INTO properties
            (property_no, owner_name, phone, ward, street, address, property_type, area_sqft, tax_amount, due_date, status, assessment_year, map_slot, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-27', ?, ?)
            """,
            (pno, owner, phone, ward, street, addr, ptype, area, breakdown["total_tax"], due_date, status, slot, now_str),
        )
        prop_id = cur.lastrowid

        # Create resident user account for every property if not already created
        cur.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role, full_name, phone, property_no) VALUES (?, ?, 'resident', ?, ?, ?)",
            (pno, hash_password("1234"), owner, phone, pno),
        )

        # Seed payment records for Paid properties + historical 2025-26 payments
        if status == "Paid":
            receipt_no = f"HTH-2026-{1001 + idx}"
            paid_at = f"2026-11-{(idx % 20) + 5:02d} 11:15:00"
            vhash = generate_receipt_hash(receipt_no, pno, breakdown["total_tax"], paid_at)
            cur.execute(
                """
                INSERT INTO payments (receipt_no, property_id, property_no, owner_name, amount, payment_mode, paid_at, recorded_by, verification_hash, assessment_year)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-27')
                """,
                (receipt_no, prop_id, pno, owner, breakdown["total_tax"], "UPI (QR)" if idx % 2 == 0 else "Panchayat Counter", paid_at, "Resident Portal" if idx % 2 == 0 else "Ramesh Kulkarni", vhash),
            )
        else:
            # Seed a previous year receipt so residents can view past payment history
            prev_amount = round(breakdown["total_tax"] * 0.92, 2)
            receipt_no = f"HTH-2025-{2001 + idx}"
            paid_at = f"2025-11-{(idx % 18) + 3:02d} 10:30:00"
            vhash = generate_receipt_hash(receipt_no, pno, prev_amount, paid_at)
            cur.execute(
                """
                INSERT INTO payments (receipt_no, property_id, property_no, owner_name, amount, payment_mode, paid_at, recorded_by, verification_hash, assessment_year)
                VALUES (?, ?, ?, ?, ?, 'Panchayat Counter', ?, 'Ramesh Kulkarni', ?, '2025-26')
                """,
                (receipt_no, prop_id, pno, owner, prev_amount, paid_at, vhash),
            )

    # Civic Participatory Budget Projects
    civic_projects = [
        (1, "Solar LED Streetlights on Temple Road", "Streetlights", 18000, 11200, 14, "In Progress"),
        (1, "School Cross Rainwater Drainage Upgrade", "Drainage", 25000, 8400, 9, "Proposed"),
        (2, "Ward 2 Community RO Drinking Water Kiosk", "Drinking Water", 22000, 18500, 21, "Funded"),
        (2, "Market Street Covered Waste Segregation Bins", "Sanitation", 12000, 7200, 11, "Proposed"),
        (3, "Lake View Road Solar High-Mast Lamp", "Streetlights", 16000, 9800, 13, "In Progress"),
        (3, "Panchayat Circle Anganwadi Roof Repair", "Education", 20000, 6100, 16, "Proposed"),
        (4, "Station Road Footpath & Culvert Repair", "Infrastructure", 24000, 14600, 12, "In Progress"),
        (4, "Anganwadi Lane Mosquito Fogging & Drain Mesh", "Sanitation", 10000, 7500, 8, "Funded"),
    ]
    cur.executemany(
        "INSERT INTO civic_projects (ward, title, category, estimated_cost, funded_amount, votes, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
        civic_projects,
    )

    # Sample votes from already-paid residents
    cur.execute("INSERT INTO civic_votes (property_no, project_id, voted_at) VALUES ('GP-W2-202', 3, '2026-11-12 14:20:00')")
    cur.execute("INSERT INTO civic_votes (property_no, project_id, voted_at) VALUES ('GP-W1-102', 1, '2026-11-10 09:45:00')")

    # Sample field visits
    cur.executemany(
        "INSERT INTO field_visits (property_no, clerk_name, outcome, notes, visited_at) VALUES (?, ?, ?, ?, ?)",
        [
            ("GP-W1-104", "Ramesh Kulkarni", "Notice Delivered", "Handed demand slip to family member; promised payment this week.", "2026-11-28 11:00:00"),
            ("GP-W3-301", "Ramesh Kulkarni", "Owner Away", "House locked during morning round; WhatsApp reminder queued.", "2026-11-29 15:30:00"),
        ],
    )
