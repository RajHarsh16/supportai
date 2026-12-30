from nlp_engine.analyzer import analyze_message
from ai_engine.responder import generate_support_reply
from flask import (
    Flask, render_template, request,
    jsonify, session, redirect, url_for
)

from database.db import get_connection, initialize_database
from admin.routes import admin_bp

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from functools import wraps
import os
import secrets



# Initialize Flask
app = Flask(__name__)
app.register_blueprint(admin_bp)

# Secret key for session management
app.secret_key = os.environ.get("SUPPORTAI_SECRET_KEY") or secrets.token_hex(32)

# Initialize database
initialize_database()


# =====================================
# LOGIN REQUIRED DECORATOR
# =====================================

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "customer_id" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# =====================================
# CUSTOMER REGISTRATION
# =====================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:

            return render_template(
                "register.html",
                error="Please enter valid details. Password must be at least 8 characters."
            )

        password_hash = generate_password_hash(password)

        conn = get_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                INSERT INTO customers (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, password_hash))

            conn.commit()

            return redirect(url_for("login"))

        except Exception:

            conn.rollback()

            return render_template(
                "register.html",
                error="This email may already be registered."
            )

        finally:

            conn.close()

    return render_template("register.html")


# =====================================
# CUSTOMER LOGIN
# =====================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_connection()
        cursor = conn.cursor()

        try:

            cursor.execute(
                "SELECT * FROM customers WHERE email = ?",
                (email,)
            )

            customer = cursor.fetchone()

            if customer and check_password_hash(
                customer["password"], password
            ):

                session.clear()

                session["customer_id"] = customer["id"]
                session["customer_name"] = customer["name"]

                return redirect(url_for("home"))

            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        finally:

            conn.close()

    return render_template("login.html")


# =====================================
# CUSTOMER LOGOUT
# =====================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# =====================================
# HOME PAGE
# =====================================

@app.route("/")
@login_required
def home():

    return render_template(
        "index.html",
        customer_name=session.get("customer_name")
    )


# =====================================
# CHAT API
# =====================================

@app.route("/chat", methods=["POST"])
@login_required
def chat():

    data = request.get_json(silent=True) or {}

    user_message = data.get("message", "").strip()

    if not user_message:

        return jsonify({
            "reply": "Please enter a message."
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:

        customer_id = session["customer_id"]

        # Check existing customer conversation

        conversation_id = session.get("conversation_id")

        if conversation_id:

            cursor.execute("""
                SELECT id FROM conversations
                WHERE id = ? AND customer_id = ?
            """, (conversation_id, customer_id))

            if not cursor.fetchone():
                conversation_id = None

        # Create new conversation

        if not conversation_id:

            cursor.execute("""
                INSERT INTO conversations
                (customer_id, title)
                VALUES (?, ?)
            """, (customer_id, user_message[:50]))

            conversation_id = cursor.lastrowid

            session["conversation_id"] = conversation_id

        # Save customer message

        cursor.execute("""
            INSERT INTO messages
            (conversation_id, sender, message)
            VALUES (?, ?, ?)
        """, (
            conversation_id,
            "user",
            user_message
        ))

        # Fetch recent messages for conversation context
        cursor.execute("""
            SELECT sender, message
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT 10
        """, (conversation_id,))
        recent_rows = cursor.fetchall()
        history = [
            {"sender": row["sender"], "message": row["message"]}
            for row in reversed(recent_rows)
        ]

        conn.commit()

        # Run NLP analysis and generate support reply
        nlp_result = analyze_message(user_message)
        reply = generate_support_reply(
            user_message=user_message,
            nlp_result=nlp_result,
            history=history,
            customer_name=session.get("customer_name"),
            customer_id=session.get("customer_id"),
            conversation_id=conversation_id,
        )

        if not reply or not str(reply).strip():
            reply = "I'm here to help—could you please rephrase your question?"

        # Save chatbot response

        cursor.execute("""
            INSERT INTO messages
            (conversation_id, sender, message)
            VALUES (?, ?, ?)
        """, (
            conversation_id,
            "bot",
            reply
        ))

        conn.commit()

        return jsonify({
            "reply": reply
        })

    except Exception:

        conn.rollback()

        app.logger.exception("Chat processing failed")

        return jsonify({
            "reply": "Something went wrong. Please try again."
        }), 500

    finally:

        conn.close()


# =====================================
# RUN APPLICATION
# =====================================

# =====================================
# CONVERSATION MANAGEMENT API
# =====================================

@app.route("/api/conversations", methods=["GET"])
@login_required
def list_conversations():
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id, title
            FROM conversations
            WHERE customer_id = ?
            ORDER BY id DESC
        """, (session["customer_id"],))
        rows = cursor.fetchall()
        conversations = [
            {"id": row["id"], "title": row["title"] or f"Chat #{row['id']}"}
            for row in rows
        ]
        return jsonify({
            "conversations": conversations,
            "active_conversation_id": session.get("conversation_id")
        })
    finally:
        conn.close()


@app.route("/api/conversations/new", methods=["POST"])
@login_required
def start_new_conversation():
    session.pop("conversation_id", None)
    return jsonify({
        "status": "ok",
        "message": "Ready for a new conversation."
    })


@app.route("/api/conversations/<int:conversation_id>/messages", methods=["GET"])
@login_required
def get_conversation_messages(conversation_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id FROM conversations
            WHERE id = ? AND customer_id = ?
        """, (conversation_id, session["customer_id"]))
        if not cursor.fetchone():
            return jsonify({"error": "Conversation not found."}), 404

        session["conversation_id"] = conversation_id

        cursor.execute("""
            SELECT sender, message
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (conversation_id,))
        rows = cursor.fetchall()
        return jsonify({
            "conversation_id": conversation_id,
            "messages": [
                {"sender": row["sender"], "message": row["message"]}
                for row in rows
            ]
        })
    finally:
        conn.close()


@app.route("/api/conversations/<int:conversation_id>", methods=["DELETE"])
@login_required
def delete_conversation(conversation_id):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT id FROM conversations
            WHERE id = ? AND customer_id = ?
        """, (conversation_id, session["customer_id"]))
        if not cursor.fetchone():
            return jsonify({"error": "Conversation not found."}), 404

        cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        cursor.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        conn.commit()

        if session.get("conversation_id") == conversation_id:
            session.pop("conversation_id", None)

        return jsonify({"status": "deleted", "id": conversation_id})
    except Exception:
        conn.rollback()
        app.logger.exception("Failed to delete conversation")
        return jsonify({"error": "Could not delete conversation."}), 500
    finally:
        conn.close()


if __name__ == "__main__":

    app.run(
        debug=True,
        port=5001
    )
