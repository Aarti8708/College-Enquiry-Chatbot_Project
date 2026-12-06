
import os
import json
import pickle
import random
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash

# ---------------- APP CONFIGURATION ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

app.secret_key = os.environ.get("SECRET_KEY", "svsu-chatbot-local-secret-key")

MODEL_FILE = os.path.join(BASE_DIR, "chatbot_model.pkl")
INTENTS_FILE = os.path.join(BASE_DIR, "intents.json")
FEEDBACK_FILE = os.path.join(BASE_DIR, "feedback.json")
ENQUIRIES_FILE = os.path.join(BASE_DIR, "enquiries.json")

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "SVSU@123")


# ---------------- FILE FUNCTIONS ----------------

def read_json(filename):
    try:
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def write_json(filename, data):
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


# ---------------- LOAD ML MODEL ----------------

model = None

try:
    with open(MODEL_FILE, "rb") as file:
        model = pickle.load(file)
    print("Machine Learning model loaded successfully!")
except Exception as error:
    print("Model loading error:", error)
    print("Please run: python train_model.py")


# ---------------- UNIVERSITY INFORMATION ----------------

UNIVERSITY = {
    "name": "Shri Vishwakarma Skill University",
    "short_name": "SVSU",
    "location": "Village Dudhola, Palwal, Haryana",
    "website": "https://svsu.ac.in",
    "admission": "https://admission.svsu.ac.in",
    "phone": "1800 1800 147",
    "email": "info@svsu.ac.in"
}


# Official semester fee data: SVSU Academic Session 2026-27
# Fees below are total per semester.

COURSES = {
    "MCA": {
        "duration": "2 years (4 semesters)",
        "fee": "₹30,000 per semester",
        "overview": "Master of Computer Applications is a postgraduate programme focused on computer applications and IT."
    },

    "B.Tech": {
        "duration": "4 years (8 semesters)",
        "fee": "₹51,700 per semester",
        "overview": "Bachelor of Technology is an undergraduate engineering programme."
    },

    "MBA": {
        "duration": "2 years (4 semesters)",
        "fee": "₹38,575 per semester for MBA General",
        "overview": "Master of Business Administration is a postgraduate programme focused on business and management."
    },

    "BBA": {
        "duration": "6 or 8 semesters, depending on programme option",
        "fee": "₹22,250 per semester",
        "overview": "Bachelor of Business Administration is an undergraduate programme focused on business and management."
    },

    "BCA": {
        "duration": "6 or 8 semesters, depending on programme option",
        "fee": "₹40,000 per semester",
        "overview": "Bachelor of Computer Applications is an undergraduate programme focused on computer applications. SVSU lists AI & ML and Data Science options."
    }
}


# ---------------- COURSE DETECTION ----------------

def detect_course(message):
    text = message.lower()
    text = text.replace(".", " ").replace("-", " ")
    text = " ".join(text.split())

    aliases = [
        ("B.Tech", [
            "b tech", "btech", "bachelor of technology"
        ]),
        ("MCA", [
            "mca", "master of computer applications"
        ]),
        ("MBA", [
            "mba", "master of business administration"
        ]),
        ("BBA", [
            "bba", "bachelor of business administration"
        ]),
        ("BCA", [
            "bca", "bachelor of computer applications"
        ])
    ]

    for course, words in aliases:
        for word in words:
            if word in text:
                return course

    return None


# ---------------- COURSE RESPONSE ----------------

def course_response(message):
    text = message.lower()
    course = detect_course(message)

    if not course:
        return None

    details = COURSES[course]

    asks_fee = any(word in text for word in [
        "fee", "fees", "cost", "price", "scholarship"
    ])

    asks_duration = any(word in text for word in [
        "duration", "year", "years", "semester", "long"
    ])

    asks_eligibility = any(word in text for word in [
        "eligibility", "eligible", "qualification",
        "qualify", "marks", "admission requirement"
    ])

    asks_overview = any(word in text for word in [
        "about", "overview", "details", "information",
        "tell me", "explain", "what is"
    ])

    # If user asks for more than one detail,
    # provide all useful course information.
    if (
        asks_fee and asks_duration
        or asks_overview
        or not (asks_fee or asks_duration or asks_eligibility)
    ):
        answer = (
            f"Course: {course}\n\n"
            f"About: {details['overview']}\n\n"
            f"Duration: {details['duration']}\n\n"
            f"Semester Fee: {details['fee']}\n\n"
            "Note: This fee is from the SVSU 2026-27 fee notification. "
            "One-time charges may be additional."
        )

        if course == "MBA":
            answer += (
                "\nMBA Working Professionals has a different fee structure."
            )

        return answer

    if asks_fee:
        answer = (
            f"{course} semester fee: {details['fee']}.\n"
            "This is based on the SVSU 2026-27 fee notification. "
            "One-time charges may be additional."
        )

        if course == "MBA":
            answer += (
                "\nMBA Working Professionals has a different fee structure."
            )

        return answer

    if asks_duration:
        return f"{course} duration: {details['duration']}."

    if asks_eligibility:
        return (
            f"Eligibility for {course} depends on the specific programme "
            "and admission rules. Please tell me the programme specialization "
            "if you need its exact eligibility."
        )

    return None


# ---------------- GENERAL RESPONSE ----------------

def get_general_response(message):
    text = message.lower()

    if any(word in text for word in [
        "address", "location", "where is", "university location"
    ]):
        return f"SVSU is located at {UNIVERSITY['location']}."

    if "website" in text:
        return f"SVSU official website: {UNIVERSITY['website']}"

    if any(word in text for word in [
        "phone", "contact", "helpline", "email"
    ]):
        return (
            f"SVSU Helpline: {UNIVERSITY['phone']}\n"
            f"Email: {UNIVERSITY['email']}"
        )

    if any(word in text for word in [
        "admission link", "apply online", "apply for admission"
    ]):
        return f"Apply for admission here: {UNIVERSITY['admission']}"

    if any(word in text for word in [
        "courses", "course list", "programmes", "programs"
    ]):
        return (
            "SVSU offers various undergraduate, postgraduate and diploma "
            "programmes.\n\n"
            "Some programmes include MCA, B.Tech, MBA, BBA, BCA, "
            "B.Voc, M.Voc and Diploma courses.\n\n"
            "You can ask me about any course by its name."
        )

    return None


# ---------------- ML CHATBOT RESPONSE ----------------

def get_ml_response(message):
    if model is None:
        return (
            "I could not understand your question. "
            "Please try asking in a different way."
        )

    try:
        prediction = model.predict([message])[0]

        with open(INTENTS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        for intent in data["intents"]:
            if intent["tag"] == prediction:
                return random.choice(intent["responses"])

        return "Sorry, I could not understand your question."

    except Exception as error:
        print("Chatbot response error:", error)
        return "Sorry, something went wrong. Please try again."


# ---------------- MAIN RESPONSE FUNCTION ----------------

def get_response(message):
    text = message.lower().strip()

    if not text:
        return "Please enter your question."

    # Course information gets first priority.
    answer = course_response(text)

    if answer:
        return answer

    # General university information.
    answer = get_general_response(text)

    if answer:
        return answer

    # Use ML for remaining questions.
    return get_ml_response(message)


# ---------------- STUDENT HOME PAGE ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- CHAT API ----------------

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()

    if not message:
        return jsonify({"response": "Please enter a question."}), 400

    response = get_response(message)

    enquiries = read_json(ENQUIRIES_FILE)

    enquiries.append({
        "question": message,
        "answer": response,
        "date": datetime.now().strftime("%d-%m-%Y"),
        "time": datetime.now().strftime("%I:%M %p")
    })

    write_json(ENQUIRIES_FILE, enquiries)

    return jsonify({"response": response})


# ---------------- FEEDBACK API ----------------

@app.route("/feedback", methods=["POST"])
def feedback():
    data = request.get_json(silent=True) or {}

    rating = str(data.get("rating", "")).strip()
    comment = str(data.get("comment", "")).strip()

    if not rating:
        return jsonify({"message": "Please select a rating."}), 400

    feedback_data = read_json(FEEDBACK_FILE)

    feedback_data.append({
        "rating": rating,
        "comment": comment,
        "date": datetime.now().strftime("%d-%m-%Y %I:%M %p")
    })

    write_json(FEEDBACK_FILE, feedback_data)

    return jsonify({
        "message": "Thank you! Your feedback has been submitted."
    })


# ---------------- ADMIN LOGIN ----------------

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))

        flash("Invalid username or password.")

    return render_template("admin_login.html")


# ---------------- ADMIN DASHBOARD ----------------

@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin_logged_in"):
        return redirect(url_for("admin_login"))

    enquiries = read_json(ENQUIRIES_FILE)
    feedback_data = read_json(FEEDBACK_FILE)

    return render_template(
        "admin_dashboard.html",
        enquiries=enquiries,
        feedback=feedback_data,
        total_enquiries=len(enquiries),
        total_feedback=len(feedback_data)
    )


# ---------------- ADMIN LOGOUT ----------------

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("admin_login"))


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":
    print("SVSU College Enquiry Chatbot is starting...")
    app.run(debug=True)
