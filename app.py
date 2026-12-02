import csv
import hmac
import io
import os
from datetime import datetime
from functools import wraps

from flask import (
    Flask,
    Response,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from database import (
    calculate_tax_breakdown,
    generate_receipt_hash,
    get_db,
    hash_password,
    init_db,
)

app = Flask(__name__)
app.secret_key = os.environ.get("HTH_SECRET_KEY", "hth-dev-session-secret-2026")

# Ensure database is initialized on startup
init_db()

BUDGET_ALLOCATION = [
    {"name": "Solar Streetlights", "name_kn": "ಸೌರ ಬೀದಿ ದೀಪಗಳು", "pct": 28, "color": "#0f766e"},
    {"name": "Drinking Water & Borewells", "name_kn": "ಕುಡಿಯುವ ನೀರು ಮತ್ತು ಬೋರ್‌ವೆಲ್", "pct": 25, "color": "#0284c7"},
    {"name": "Drainage & Sanitation", "name_kn": "ಚರಂಡಿ ಮತ್ತು ನೈರ್ಮಲ್ಯ", "pct": 22, "color": "#16a34a"},
    {"name": "Village Roads & Footpaths", "name_kn": "ಗ್ರಾಮೀಣ ರಸ್ತೆಗಳು", "pct": 15, "color": "#d97706"},
    {"name": "Anganwadi & School Upkeep", "name_kn": "ಅಂಗನವಾಡಿ ಮತ್ತು ಶಾಲಾ ನಿರ್ವಹಣೆ", "pct": 10, "color": "#7c3aed"},
]


def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = session.get("user")
            if not user:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required"}), 401
                return redirect(url_for("login"))
            if role and user.get("role") != role:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Unauthorized role"}), 403
                return redirect(url_for("admin_dashboard" if user.get("role") == "admin" else "resident_dashboard"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def get_ward_leaderboard(conn):
    rows = conn.execute(
        """
        SELECT
            ward,
            COUNT(*) AS total_props,
            SUM(CASE WHEN status = 'Paid' THEN 1 ELSE 0 END) AS paid_props,
            SUM(CASE WHEN status = 'Paid' THEN tax_amount ELSE 0 END) AS collected_amount,
            SUM(tax_amount) AS expected_amount
        FROM properties
        GROUP BY ward
        ORDER BY ward ASC
        """
    ).fetchall()
    leaderboard = []
    for r in rows:
        total = r["total_props"] or 1
        paid = r["paid_props"] or 0
        pct = round((paid / total) * 100)
        leaderboard.append(
            {
                "ward": r["ward"],
                "total_props": total,
                "paid_props": paid,
                "pending_props": total - paid,
                "compliance_pct": pct,
                "collected_amount": round(r["collected_amount"] or 0, 2),
                "expected_amount": round(r["expected_amount"] or 0, 2),
            }
        )
    leaderboard.sort(key=lambda x: (-x["compliance_pct"], x["ward"]))
    return leaderboard


def next_receipt_number(conn):
    year = datetime.now().year
    count = conn.execute("SELECT COUNT(*) FROM payments").fetchone()[0] + 1001
    while True:
        candidate = f"HTH-{year}-{count}"
        exists = conn.execute("SELECT 1 FROM payments WHERE receipt_no = ?", (candidate,)).fetchone()
        if not exists:
            return candidate
        count += 1


def record_payment_tx(conn, prop_row, payment_mode: str, recorded_by: str):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    receipt_no = next_receipt_number(conn)
    amount = float(prop_row["tax_amount"])
    vhash = generate_receipt_hash(receipt_no, prop_row["property_no"], amount, now_str)

    conn.execute(
        """
        INSERT INTO payments
        (receipt_no, property_id, property_no, owner_name, amount, payment_mode, paid_at, recorded_by, verification_hash, assessment_year)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            receipt_no,
            prop_row["id"],
            prop_row["property_no"],
            prop_row["owner_name"],
            amount,
            payment_mode,
            now_str,
            recorded_by,
            vhash,
            prop_row["assessment_year"],
        ),
    )

    conn.execute("UPDATE properties SET status = 'Paid' WHERE id = ?", (prop_row["id"],))

    # Allocate 25% of this collected tax directly to the top-voted project in the property's ward
    top_project = conn.execute(
        "SELECT id FROM civic_projects WHERE ward = ? ORDER BY votes DESC, id ASC LIMIT 1",
        (prop_row["ward"],),
    ).fetchone()
    if top_project:
        civic_share = round(amount * 0.25, 2)
        conn.execute(
            "UPDATE civic_projects SET funded_amount = ROUND(funded_amount + ?, 2) WHERE id = ?",
            (civic_share, top_project["id"]),
        )

    return {
        "receipt_no": receipt_no,
        "verification_hash": vhash,
        "amount": amount,
        "paid_at": now_str,
        "payment_mode": payment_mode,
    }


@app.route("/")
def index():
    conn = get_db()
    stats = conn.execute(
        """
        SELECT
            COUNT(*) AS total_properties,
            SUM(CASE WHEN status = 'Paid' THEN 1 ELSE 0 END) AS paid_count,
            SUM(CASE WHEN status != 'Paid' THEN 1 ELSE 0 END) AS unpaid_count,
            SUM(CASE WHEN status = 'Paid' THEN tax_amount ELSE 0 END) AS total_collected,
            SUM(CASE WHEN status != 'Paid' THEN tax_amount ELSE 0 END) AS total_pending
        FROM properties
        """
    ).fetchone()
    leaderboard = get_ward_leaderboard(conn)
    projects = conn.execute(
        "SELECT * FROM civic_projects ORDER BY votes DESC, ward ASC LIMIT 4"
    ).fetchall()
    sample_receipt = conn.execute(
        "SELECT receipt_no, verification_hash FROM payments ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return render_template(
        "index.html",
        stats=stats,
        leaderboard=leaderboard,
        projects=projects,
        budget_allocation=BUDGET_ALLOCATION,
        sample_receipt=sample_receipt,
        user=session.get("user"),
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("user"):
            role = session["user"].get("role")
            return redirect(url_for("admin_dashboard" if role == "admin" else "resident_dashboard"))
        return render_template("login.html", error=None, user=None)

    identifier = (request.form.get("identifier") or "").strip()
    password = request.form.get("password") or ""
    role_hint = request.form.get("role_hint") or ""

    conn = get_db()
    pw_hash = hash_password(password)
    user = conn.execute(
        """
        SELECT * FROM users
        WHERE (LOWER(username) = LOWER(?) OR LOWER(property_no) = LOWER(?) OR phone = ?)
          AND password_hash = ?
        LIMIT 1
        """,
        (identifier, identifier, identifier, pw_hash),
    ).fetchone()
    conn.close()

    if not user:
        return render_template(
            "login.html",
            error="Invalid Property Number / Username or Password. Try one of the quick demo logins below.",
            user=None,
            role_hint=role_hint,
        )

    session["user"] = {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "full_name": user["full_name"],
        "property_no": user["property_no"],
    }
    if user["role"] == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("resident_dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/resident")
@login_required(role="resident")
def resident_dashboard():
    user = session["user"]
    conn = get_db()
    prop = conn.execute(
        "SELECT * FROM properties WHERE property_no = ?", (user["property_no"],)
    ).fetchone()
    if not prop:
        conn.close()
        return "Property record not found.", 404

    payments = conn.execute(
        "SELECT * FROM payments WHERE property_no = ? ORDER BY paid_at DESC",
        (prop["property_no"],),
    ).fetchall()

    ward_projects = conn.execute(
        "SELECT * FROM civic_projects WHERE ward = ? ORDER BY votes DESC, id ASC",
        (prop["ward"],),
    ).fetchall()

    existing_vote = conn.execute(
        "SELECT project_id, voted_at FROM civic_votes WHERE property_no = ?",
        (prop["property_no"],),
    ).fetchone()

    leaderboard = get_ward_leaderboard(conn)
    breakdown = calculate_tax_breakdown(
        prop["area_sqft"],
        prop["property_type"],
        prop["assessment_year"],
        paid_early=(prop["status"] != "Overdue"),
    )
    conn.close()

    return render_template(
        "resident.html",
        user=user,
        prop=prop,
        payments=payments,
        breakdown=breakdown,
        ward_projects=ward_projects,
        existing_vote=existing_vote,
        leaderboard=leaderboard,
        budget_allocation=BUDGET_ALLOCATION,
    )


@app.route("/admin")
@login_required(role="admin")
def admin_dashboard():
    user = session["user"]
    conn = get_db()

    properties = conn.execute(
        "SELECT * FROM properties ORDER BY ward ASC, map_slot ASC, property_no ASC"
    ).fetchall()

    payments = conn.execute(
        "SELECT * FROM payments ORDER BY paid_at DESC LIMIT 30"
    ).fetchall()

    stats = conn.execute(
        """
        SELECT
            COUNT(*) AS total_properties,
            SUM(CASE WHEN status = 'Paid' THEN 1 ELSE 0 END) AS paid_count,
            SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
            SUM(CASE WHEN status = 'Overdue' THEN 1 ELSE 0 END) AS overdue_count,
            SUM(CASE WHEN status = 'Paid' THEN tax_amount ELSE 0 END) AS total_collected,
            SUM(CASE WHEN status != 'Paid' THEN tax_amount ELSE 0 END) AS total_pending
        FROM properties
        """
    ).fetchone()

    leaderboard = get_ward_leaderboard(conn)
    projects = conn.execute(
        "SELECT * FROM civic_projects ORDER BY ward ASC, votes DESC"
    ).fetchall()
    field_visits = conn.execute(
        "SELECT * FROM field_visits ORDER BY visited_at DESC LIMIT 20"
    ).fetchall()

    # Build Ward Map structure: wards 1..4 -> list of properties
    ward_map = {1: [], 2: [], 3: [], 4: []}
    unpaid_route = []
    for p in properties:
        ward_map[p["ward"]].append(dict(p))
        if p["status"] != "Paid":
            unpaid_route.append(dict(p))

    unpaid_route.sort(key=lambda x: (0 if x["status"] == "Overdue" else 1, x["ward"], x["street"]))
    conn.close()

    return render_template(
        "admin.html",
        user=user,
        properties=properties,
        payments=payments,
        stats=stats,
        leaderboard=leaderboard,
        projects=projects,
        field_visits=field_visits,
        ward_map=ward_map,
        unpaid_route=unpaid_route,
    )


@app.route("/receipt/<receipt_no>")
def view_receipt(receipt_no):
    conn = get_db()
    payment = conn.execute(
        """
        SELECT p.*, pr.ward, pr.street, pr.address, pr.property_type, pr.area_sqft, pr.phone
        FROM payments p
        JOIN properties pr ON p.property_id = pr.id
        WHERE p.receipt_no = ?
        """,
        (receipt_no,),
    ).fetchone()
    conn.close()

    if not payment:
        return "Receipt not found", 404

    user = session.get("user")
    vhash_param = (request.args.get("hash") or "").strip().upper()
    authorized = False
    if user and (user["role"] == "admin" or user.get("property_no") == payment["property_no"]):
        authorized = True
    elif vhash_param and vhash_param == payment["verification_hash"]:
        authorized = True

    if not authorized:
        return redirect(url_for("login"))

    expected_hash = generate_receipt_hash(
        payment["receipt_no"],
        payment["property_no"],
        float(payment["amount"]),
        payment["paid_at"],
    )
    is_authentic = hmac.compare_digest(expected_hash, payment["verification_hash"])

    return render_template(
        "receipt.html",
        payment=payment,
        is_authentic=is_authentic,
        user=user,
    )


@app.route("/api/lookup")
def api_lookup():
    q = (request.args.get("q") or "").strip()
    if len(q) < 2:
        return jsonify({"results": []})

    conn = get_db()
    rows = conn.execute(
        """
        SELECT property_no, owner_name, ward, street, property_type, area_sqft, tax_amount, status, due_date, assessment_year
        FROM properties
        WHERE UPPER(property_no) LIKE UPPER(?) OR LOWER(owner_name) LIKE LOWER(?)
        ORDER BY property_no ASC
        LIMIT 8
        """,
        (f"%{q}%", f"%{q}%"),
    ).fetchall()
    conn.close()
    return jsonify({"results": [dict(r) for r in rows]})


@app.route("/api/verify-receipt", methods=["POST"])
def api_verify_receipt():
    data = request.get_json(silent=True) or {}
    receipt_no = (data.get("receipt_no") or "").strip().upper()
    vhash = (data.get("verification_hash") or "").strip().upper()

    if not receipt_no or not vhash:
        return jsonify({"valid": False, "message": "Please enter both Receipt No. and Verification Hash."}), 400

    conn = get_db()
    payment = conn.execute(
        "SELECT * FROM payments WHERE UPPER(receipt_no) = ?", (receipt_no,)
    ).fetchone()
    conn.close()

    if not payment:
        return jsonify({"valid": False, "message": f"No receipt found matching '{receipt_no}'."}), 404

    expected = generate_receipt_hash(
        payment["receipt_no"],
        payment["property_no"],
        float(payment["amount"]),
        payment["paid_at"],
    )
    if not hmac.compare_digest(expected, vhash) or not hmac.compare_digest(payment["verification_hash"], vhash):
        return jsonify(
            {
                "valid": False,
                "message": "Verification Hash mismatch! This receipt signature could not be authenticated.",
            }
        ), 400

    return jsonify(
        {
            "valid": True,
            "message": "Authentic Digital Receipt verified by Gram Panchayat Cryptographic Ledger.",
            "receipt": {
                "receipt_no": payment["receipt_no"],
                "property_no": payment["property_no"],
                "owner_name": payment["owner_name"],
                "amount": payment["amount"],
                "payment_mode": payment["payment_mode"],
                "paid_at": payment["paid_at"],
                "assessment_year": payment["assessment_year"],
                "verification_hash": payment["verification_hash"],
            },
        }
    )


@app.route("/api/calculate-tax")
def api_calculate_tax():
    try:
        area = float(request.args.get("area_sqft", 1000))
    except ValueError:
        area = 1000.0
    ptype = request.args.get("property_type", "Residential")
    paid_early = request.args.get("paid_early", "true").lower() == "true"
    return jsonify(calculate_tax_breakdown(max(area, 100), ptype, paid_early=paid_early))


@app.route("/api/resident/pay", methods=["POST"])
@login_required(role="resident")
def api_resident_pay():
    user = session["user"]
    data = request.get_json(silent=True) or {}
    payment_mode = (data.get("payment_mode") or "UPI (QR)").strip()

    conn = get_db()
    prop = conn.execute(
        "SELECT * FROM properties WHERE property_no = ?", (user["property_no"],)
    ).fetchone()
    if not prop:
        conn.close()
        return jsonify({"error": "Property not found"}), 404
    if prop["status"] == "Paid":
        conn.close()
        return jsonify({"error": "Current year house tax is already marked as Paid."}), 400

    receipt = record_payment_tx(conn, prop, payment_mode, user["full_name"])
    conn.commit()
    conn.close()

    return jsonify({"success": True, "receipt": receipt})


@app.route("/api/resident/vote", methods=["POST"])
@login_required(role="resident")
def api_resident_vote():
    user = session["user"]
    data = request.get_json(silent=True) or {}
    project_id = data.get("project_id")
    if not project_id:
        return jsonify({"error": "Project ID required"}), 400

    conn = get_db()
    prop = conn.execute(
        "SELECT * FROM properties WHERE property_no = ?", (user["property_no"],)
    ).fetchone()
    if not prop or prop["status"] != "Paid":
        conn.close()
        return jsonify({"error": "Complete your house tax payment first to unlock your Ward Civic Vote!"}), 403

    already = conn.execute(
        "SELECT 1 FROM civic_votes WHERE property_no = ?", (prop["property_no"],)
    ).fetchone()
    if already:
        conn.close()
        return jsonify({"error": "You have already cast your Civic Priority Vote for 2026-27."}), 400

    project = conn.execute(
        "SELECT * FROM civic_projects WHERE id = ? AND ward = ?", (project_id, prop["ward"])
    ).fetchone()
    if not project:
        conn.close()
        return jsonify({"error": "Selected project does not belong to your ward."}), 400

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        "INSERT INTO civic_votes (property_no, project_id, voted_at) VALUES (?, ?, ?)",
        (prop["property_no"], project_id, now_str),
    )
    conn.execute("UPDATE civic_projects SET votes = votes + 1 WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": f"Vote recorded for '{project['title']}'!"})


@app.route("/api/admin/properties", methods=["POST"])
@login_required(role="admin")
def api_admin_add_property():
    data = request.get_json(silent=True) or {}
    property_no = (data.get("property_no") or "").strip().upper()
    owner_name = (data.get("owner_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    street = (data.get("street") or "").strip()
    address = (data.get("address") or "").strip()
    property_type = data.get("property_type") or "Residential"
    due_date = (data.get("due_date") or "2026-12-31").strip()
    status = data.get("status") or "Pending"

    try:
        ward = int(data.get("ward", 1))
        area_sqft = float(data.get("area_sqft", 1000))
        custom_tax = data.get("tax_amount")
        tax_amount = float(custom_tax) if custom_tax not in (None, "") else calculate_tax_breakdown(area_sqft, property_type)["total_tax"]
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric values for ward, area, or tax amount."}), 400

    if not property_no or not owner_name or not phone or not address:
        return jsonify({"error": "Property No, Owner Name, Phone, and Address are required."}), 400

    conn = get_db()
    exists = conn.execute("SELECT 1 FROM properties WHERE UPPER(property_no) = ?", (property_no,)).fetchone()
    if exists:
        conn.close()
        return jsonify({"error": f"Property '{property_no}' already exists."}), 409

    slot_count = conn.execute("SELECT COUNT(*) FROM properties WHERE ward = ?", (ward,)).fetchone()[0]
    map_slot = slot_count + 1
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO properties
        (property_no, owner_name, phone, ward, street, address, property_type, area_sqft, tax_amount, due_date, status, assessment_year, map_slot, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-27', ?, ?)
        """,
        (property_no, owner_name, phone, ward, street or f"Ward {ward} Main Rd", address, property_type, area_sqft, tax_amount, due_date, status, map_slot, now_str),
    )

    # Create resident login automatically (default PIN: 1234)
    cur.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, role, full_name, phone, property_no) VALUES (?, ?, 'resident', ?, ?, ?)",
        (property_no, hash_password("1234"), owner_name, phone, property_no),
    )
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": f"Property {property_no} added. Resident default login PIN is 1234."})


@app.route("/api/admin/properties/<int:prop_id>", methods=["PUT"])
@login_required(role="admin")
def api_admin_update_property(prop_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    prop = conn.execute("SELECT * FROM properties WHERE id = ?", (prop_id,)).fetchone()
    if not prop:
        conn.close()
        return jsonify({"error": "Property not found"}), 404

    owner_name = (data.get("owner_name") or prop["owner_name"]).strip()
    phone = (data.get("phone") or prop["phone"]).strip()
    street = (data.get("street") or prop["street"]).strip()
    address = (data.get("address") or prop["address"]).strip()
    property_type = data.get("property_type") or prop["property_type"]
    status = data.get("status") or prop["status"]
    due_date = (data.get("due_date") or prop["due_date"]).strip()

    try:
        ward = int(data.get("ward", prop["ward"]))
        area_sqft = float(data.get("area_sqft", prop["area_sqft"]))
        tax_amount = float(data.get("tax_amount", prop["tax_amount"]))
    except (TypeError, ValueError):
        conn.close()
        return jsonify({"error": "Invalid numeric values"}), 400

    conn.execute(
        """
        UPDATE properties
        SET owner_name = ?, phone = ?, ward = ?, street = ?, address = ?, property_type = ?, area_sqft = ?, tax_amount = ?, due_date = ?, status = ?
        WHERE id = ?
        """,
        (owner_name, phone, ward, street, address, property_type, area_sqft, tax_amount, due_date, status, prop_id),
    )
    conn.execute(
        "UPDATE users SET full_name = ?, phone = ? WHERE property_no = ?",
        (owner_name, phone, prop["property_no"]),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": f"Updated {prop['property_no']} successfully."})


@app.route("/api/admin/record-payment", methods=["POST"])
@login_required(role="admin")
def api_admin_record_payment():
    user = session["user"]
    data = request.get_json(silent=True) or {}
    property_no = (data.get("property_no") or "").strip().upper()
    payment_mode = (data.get("payment_mode") or "Panchayat Counter (Cash)").strip()

    conn = get_db()
    prop = conn.execute(
        "SELECT * FROM properties WHERE UPPER(property_no) = ?", (property_no,)
    ).fetchone()
    if not prop:
        conn.close()
        return jsonify({"error": f"Property '{property_no}' not found."}), 404
    if prop["status"] == "Paid":
        conn.close()
        return jsonify({"error": f"Property '{property_no}' is already Paid for {prop['assessment_year']}."}), 400

    receipt = record_payment_tx(conn, prop, payment_mode, user["full_name"])
    conn.commit()
    conn.close()

    return jsonify({"success": True, "receipt": receipt})


@app.route("/api/admin/field-visit", methods=["POST"])
@login_required(role="admin")
def api_admin_field_visit():
    user = session["user"]
    data = request.get_json(silent=True) or {}
    property_no = (data.get("property_no") or "").strip().upper()
    outcome = (data.get("outcome") or "Notice Delivered").strip()
    notes = (data.get("notes") or "").strip()

    if not property_no:
        return jsonify({"error": "Property number required"}), 400

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    conn.execute(
        "INSERT INTO field_visits (property_no, clerk_name, outcome, notes, visited_at) VALUES (?, ?, ?, ?, ?)",
        (property_no, user["full_name"], outcome, notes, now_str),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": f"Field visit logged for {property_no}."})


@app.route("/api/admin/export-csv")
@login_required(role="admin")
def api_admin_export_csv():
    conn = get_db()
    rows = conn.execute(
        """
        SELECT pr.property_no, pr.owner_name, pr.phone, pr.ward, pr.street, pr.property_type,
               pr.area_sqft, pr.tax_amount, pr.status, pr.due_date,
               COALESCE(p.receipt_no, '-') AS receipt_no,
               COALESCE(p.payment_mode, '-') AS payment_mode,
               COALESCE(p.paid_at, '-') AS paid_at
        FROM properties pr
        LEFT JOIN payments p ON pr.id = p.property_id AND p.assessment_year = pr.assessment_year
        ORDER BY pr.ward ASC, pr.property_no ASC
        """
    ).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Property No",
            "Owner Name",
            "Phone",
            "Ward",
            "Street",
            "Property Type",
            "Area (sq.ft)",
            "Tax Amount (INR)",
            "Status",
            "Due Date",
            "Receipt No",
            "Payment Mode",
            "Paid At",
        ]
    )
    for r in rows:
        writer.writerow(list(r))

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=house_tax_hub_collection_report_2026.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
