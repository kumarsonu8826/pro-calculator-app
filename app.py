from flask import Flask, render_template, request, redirect, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import math
import os

app = Flask(__name__)
app.secret_key = "super_secret_key"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///calculator.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- DATABASE MODELS ---------------- #

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default="user")

class History(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    expression = db.Column(db.String(200))
    result = db.Column(db.String(200))

# ---------------- ROUTES ---------------- #

@app.route("/")
def home():
    return redirect("/login")

# ---------------- REGISTER ---------------- #

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        existing_user = User.query.filter_by(
            username=request.form["username"]
        ).first()

        if existing_user:
            return "Username already exists"

        hashed_password = generate_password_hash(request.form["password"])

        user = User(
            username=request.form["username"],
            password=hashed_password,
            role="user"
        )

        db.session.add(user)
        db.session.commit()

        return redirect("/login")

    return render_template("register.html")

# ---------------- LOGIN ---------------- #

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        user = User.query.filter_by(
            username=request.form["username"]
        ).first()

        if user and check_password_hash(user.password, request.form["password"]):
            session["user_id"] = user.id
            session["role"] = user.role
            return redirect("/dashboard")

        return "Invalid Credentials"

    return render_template("login.html")

# ---------------- DASHBOARD ---------------- #

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    history = History.query.filter_by(
        user_id=session["user_id"]
    ).all()

    return render_template("dashboard.html", history=history)

# ---------------- CALCULATE ---------------- #

@app.route("/calculate", methods=["POST"])
def calculate():

    if "user_id" not in session:
        return jsonify({"result": "Login Required"})

    data = request.get_json()
    expression = data["expression"]

    allowed_functions = {
        "sqrt": math.sqrt,
        "sin": lambda x: math.sin(math.radians(x)),
        "cos": lambda x: math.cos(math.radians(x)),
        "tan": lambda x: math.tan(math.radians(x)),
        "log": math.log,
        "pi": math.pi,
        "e": math.e,
        "pow": pow
    }

    try:
        result = eval(expression, {"__builtins__": None}, allowed_functions)

        history = History(
            user_id=session["user_id"],
            expression=expression,
            result=str(result)
        )

        db.session.add(history)
        db.session.commit()

        return jsonify({"result": result})

    except Exception as e:
        print("ERROR:", e)
        return jsonify({"result": "Error"})

# ---------------- ADMIN PANEL ---------------- #

@app.route("/admin")
def admin():

    if session.get("role") != "admin":
        return "Access Denied"

    users = User.query.all()
    history = History.query.all()

    return render_template("admin.html", users=users, history=history)

# ---------------- DELETE USER ---------------- #

@app.route("/delete_user/<int:id>")
def delete_user(id):

    if session.get("role") != "admin":
        return "Access Denied"

    user = User.query.get(id)

    if user:
        History.query.filter_by(user_id=id).delete()
        db.session.delete(user)
        db.session.commit()

    return redirect("/admin")

# ---------------- DELETE HISTORY ---------------- #

@app.route("/delete_history/<int:id>")
def delete_history(id):

    if session.get("role") != "admin":
        return "Access Denied"

    history = History.query.get(id)

    if history:
        db.session.delete(history)
        db.session.commit()

    return redirect("/admin")

# ---------------- LOGOUT ---------------- #

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------------- MAIN ---------------- #

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

        # Auto create admin account
        if not User.query.filter_by(username="admin").first():
            admin_user = User(
                username="admin",
                password=generate_password_hash("admin123"),
                role="admin"
            )
            db.session.add(admin_user)
            db.session.commit()

    app.run(debug=True)