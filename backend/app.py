from flask import Flask, request, jsonify, render_template, redirect, session, Response
import pickle
import pandas as pd
from database import get_db, create_table

# INIT APP
app = Flask(__name__,
            template_folder='../templates',
            static_folder='../static')

app.secret_key = "secret123"

# CREATE DB TABLE
create_table()

# LOAD MODEL
model = pickle.load(open('../model/model.pkl', 'rb'))

# =========================
# HOME → LOGIN
# =========================
@app.route('/')
def home():
    return redirect('/login')

# =========================
# LOGIN
# =========================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == '1234':
            session['user'] = 'admin'
            return redirect('/dashboard')
    return render_template('login.html')

# =========================
# DASHBOARD
# =========================
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM customers")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM customers WHERE churn='Yes'")
    churn = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(total) FROM customers WHERE churn='Yes'")
    loss = cursor.fetchone()[0] or 0

    conn.close()

    no_churn = total - churn
    churn_rate = (churn / total * 100) if total > 0 else 0

    return render_template(
        'dashboard.html',
        total=total,
        churn_rate=round(churn_rate, 2),
        churn=churn,
        no_churn=no_churn,
        loss=round(loss, 2)
    )

# =========================
# ADD CUSTOMER PAGE
# =========================
@app.route('/add')
def add_page():
    return render_template('add_customer.html')

# =========================
# CUSTOMERS PAGE
# =========================
@app.route('/customers-page')
def customers_page():
    return render_template('customers.html')

# =========================
# PREDICT (ML)
# =========================
@app.route('/predict', methods=['POST'])
def predict():
    data = request.json

    df = pd.DataFrame([{
        'tenure': float(data['tenure']),
        'MonthlyCharges': float(data['MonthlyCharges']),
        'TotalCharges': float(data['TotalCharges'])
    }])

    prob = model.predict_proba(df)[0][1]
    prediction = "Yes" if prob > 0.5 else "No"

    if prob > 0.7:
        risk = "High Risk"
    elif prob > 0.4:
        risk = "Medium Risk"
    else:
        risk = "Low Risk"

    return jsonify({
        "churn": prediction,
        "probability": round(prob * 100, 2),
        "risk": risk
    })

# =========================
# ADD CUSTOMER TO DB
# =========================
@app.route('/add-customer', methods=['POST'])
def add_customer():
    data = request.json

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO customers (tenure, monthly, total, churn) VALUES (?, ?, ?, ?)",
        (data['tenure'], data['MonthlyCharges'], data['TotalCharges'], data['churn'])
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Customer added"})

# =========================
# GET ALL CUSTOMERS
# =========================
@app.route('/customers', methods=['GET'])
def get_customers():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM customers")
    rows = cursor.fetchall()
    conn.close()

    data = []
    for r in rows:
        data.append({
            "id": r[0],
            "tenure": r[1],
            "MonthlyCharges": r[2],
            "TotalCharges": r[3],
            "churn": r[4]
        })

    return jsonify(data)

# =========================
# EXPORT CSV
# =========================
@app.route('/export')
def export():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM customers")
    rows = cursor.fetchall()

    def generate():
        yield "ID,Tenure,Monthly,Total,Churn\n"
        for r in rows:
            yield f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]}\n"

    return Response(generate(),
                    mimetype='text/csv',
                    headers={"Content-Disposition": "attachment;filename=customers.csv"})

# =========================
# UPLOAD CSV
# =========================
@app.route('/upload', methods=['POST'])
def upload():
    file = request.files.get('file')

    if not file:
        return "No file uploaded ❌"

    try:
        df = pd.read_csv(file)

        # CLEAN DATA
        df['TotalCharges'] = pd.to_numeric(df['TotalCharges'], errors='coerce')
        df = df.dropna()

        conn = get_db()
        cursor = conn.cursor()

        for _, row in df.iterrows():
            cursor.execute(
                "INSERT INTO customers (tenure, monthly, total, churn) VALUES (?, ?, ?, ?)",
                (
                    row['tenure'],
                    row['MonthlyCharges'],
                    row['TotalCharges'],
                    row['Churn']
                )
            )

        conn.commit()
        conn.close()

        return "File uploaded successfully ✅"

    except Exception as e:
        return f"Error: {str(e)} ❌"
# =========================
# CLEAR ALL DATA
# =========================
@app.route('/clear-data', methods=['DELETE'])
def clear_data():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM customers")
    conn.commit()
    conn.close()

    return jsonify({"message": "All data deleted successfully"})

# =========================
# RUN APP (IMPORTANT)
# =========================
if __name__ == '__main__':
    app.run(debug=True, port=5001)
    # =========================
# DELETE CUSTOMER
# =========================
@app.route('/delete/<int:id>', methods=['DELETE'])
def delete_customer(id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM customers WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return jsonify({"message": "Deleted successfully"})


# =========================
# EDIT CUSTOMER
# =========================
@app.route('/update/<int:id>', methods=['PUT'])
def update_customer(id):
    data = request.json

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE customers 
        SET tenure=?, monthly=?, total=?, churn=?
        WHERE id=?
    """, (data['tenure'], data['MonthlyCharges'], data['TotalCharges'], data['churn'], id))

    conn.commit()
    conn.close()

    return jsonify({"message": "Updated successfully"})
    # =========================
# AI INSIGHTS
# =========================
@app.route('/insights')
def insights():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM customers")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM customers WHERE churn='Yes'")
    churn = cursor.fetchone()[0]

    cursor.execute("SELECT AVG(monthly) FROM customers")
    avg_monthly = cursor.fetchone()[0] or 0

    conn.close()

    churn_rate = (churn / total * 100) if total > 0 else 0

    insights = []
    recommendations = []

    # 🔍 AI LOGIC
    if churn_rate > 50:
        insights.append("⚠️ High churn rate detected")
        recommendations.append("Offer discounts to retain customers")

    elif churn_rate > 25:
        insights.append("⚠️ Moderate churn rate")
        recommendations.append("Improve customer engagement")

    else:
        insights.append("✅ Low churn rate")
        recommendations.append("Maintain current strategy")

    if avg_monthly > 500:
        insights.append("💰 High revenue customers present")
        recommendations.append("Focus on premium customer retention")

    return jsonify({
        "insights": insights,
        "recommendations": recommendations
    })