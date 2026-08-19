from flask import Flask, render_template, request, redirect, url_for, session
import csv
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "hrs_secret_key_2026"


# ---------------- DATABASE ----------------

def get_db():
    conn = sqlite3.connect("users.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_table():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


create_table()


# ---------------- HOME ----------------

@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("index.html")


# ---------------- SIGN UP ----------------

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "Passwords do not match!"

        hashed_password = generate_password_hash(password)

        try:
            conn = get_db()

            conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )

            conn.commit()
            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            return "Email already registered!"

    return render_template("signup.html")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("home"))

        return "Invalid email or password!"

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ---------------- HOSPITALS ----------------

@app.route("/hospitals")
def hospitals():

    if "user_id" not in session:
        return redirect(url_for("login"))

    selected_city = request.args.get("city", "")
    selected_need = request.args.get("need", "")

    hospitals = []

    with open("hospital_data.csv", newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        for row in reader:

            city_match = (
                selected_city == ""
                or row["taluka"].strip().lower()
                == selected_city.strip().lower()
            )

            need_match = (
                selected_need == ""
                or row["need"].strip().lower()
                == selected_need.strip().lower()
            )

            if city_match and need_match:
                hospitals.append(row)

    hospitals.sort(
        key=lambda x: float(x["rating"]) if x["rating"].strip() else 0,
        reverse=True
    )

    return render_template(
        "hospitals.html",
        hospitals=hospitals,
        selected_city=selected_city,
        selected_need=selected_need
    )


# ---------------- RUN ----------------

if __name__ == "__main__":
    app.run(debug=True)