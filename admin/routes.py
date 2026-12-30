from functools import wraps
from flask import Blueprint, render_template, session, redirect, url_for, request
from database.db import get_connection

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def login_required_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "customer_id" not in session:
            return redirect(url_for("login"))
        conn = get_connection()
        try:
            row = conn.execute("SELECT is_admin FROM customers WHERE id = ?", (session["customer_id"],)).fetchone()
        finally:
            conn.close()
        if not row or not row["is_admin"]:
            return "Forbidden", 403
        return f(*args, **kwargs)
    return decorated


@admin_bp.route("/")
@login_required_admin
def dashboard():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS count FROM customers")
    total_customers = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) AS count FROM conversations")
    total_conversations = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) AS count FROM messages")
    total_messages = cursor.fetchone()["count"]

    cursor.execute("SELECT COUNT(*) AS count FROM tickets WHERE status = 'Open'")
    open_tickets = cursor.fetchone()["count"]

    cursor.execute("""
        SELECT
            t.id,
            t.order_code,
            t.subject,
            t.description,
            t.status,
            t.created_at,
            COALESCE(c.name, 'Guest') AS customer_name,
            COALESCE(c.email, 'N/A') AS customer_email
        FROM tickets t
        LEFT JOIN customers c ON t.customer_id = c.id
        ORDER BY
            CASE WHEN t.status = 'Open' THEN 0 ELSE 1 END,
            t.id DESC
    """)
    tickets = cursor.fetchall()

    cursor.execute("""
        SELECT order_code, product_name, status, delivery_info, amount
        FROM orders
        ORDER BY id ASC
    """)
    orders = cursor.fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_customers=total_customers,
        total_conversations=total_conversations,
        total_messages=total_messages,
        open_tickets=open_tickets,
        tickets=tickets,
        orders=orders,
        admin_name=session.get("customer_name", "Admin"),
    )


@admin_bp.route("/tickets/<int:ticket_id>/resolve", methods=["POST"])
@login_required_admin
def resolve_ticket(ticket_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE tickets SET status = 'Resolved' WHERE id = ?",
        (ticket_id,),
    )
    conn.commit()
    conn.close()
    return redirect(url_for("admin.dashboard"))
