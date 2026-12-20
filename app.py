from flask import Flask, render_template, request, jsonify
import requests
import operator

app = Flask(__name__)

OPERATIONS = {
    "add": operator.add,
    "subtract": operator.sub,
    "multiply": operator.mul,
    "divide": operator.truediv,
    "modulo": operator.mod
}

UNIT_GROUPS = {
    "length": {
        "meter": 1, "kilometer": 1000, "centimeter": 0.01,
        "millimeter": 0.001, "mile": 1609.344, "yard": 0.9144,
        "foot": 0.3048, "inch": 0.0254
    },
    "weight": {
        "kilogram": 1, "gram": 0.001, "milligram": 0.000001,
        "pound": 0.45359237, "ounce": 0.028349523125
    },
    "time": {
        "second": 1, "minute": 60, "hour": 3600, "day": 86400
    }
}

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/calculate", methods=["POST"])
def calculate():
    data = request.get_json(silent=True) or {}
    try:
        first = float(data.get("first"))
        second = float(data.get("second"))
        operation = data.get("operation")
        if operation not in OPERATIONS:
            return jsonify({"error": "Choose a valid arithmetic operation."}), 400
        if operation == "divide" and second == 0:
            return jsonify({"error": "You cannot divide by zero."}), 400
        if operation == "modulo" and second == 0:
            return jsonify({"error": "You cannot use modulo with zero."}), 400
        result = OPERATIONS[operation](first, second)
        return jsonify({"result": result})
    except (TypeError, ValueError):
        return jsonify({"error": "Please enter valid numbers."}), 400

@app.route("/convert-unit", methods=["POST"])
def convert_unit():
    data = request.get_json(silent=True) or {}
    try:
        value = float(data.get("value"))
        category = data.get("category")
        from_unit = data.get("from_unit")
        to_unit = data.get("to_unit")

        if category == "temperature":
            if from_unit == to_unit:
                result = value
            elif from_unit == "celsius" and to_unit == "fahrenheit":
                result = (value * 9 / 5) + 32
            elif from_unit == "fahrenheit" and to_unit == "celsius":
                result = (value - 32) * 5 / 9
            elif from_unit == "celsius" and to_unit == "kelvin":
                result = value + 273.15
            elif from_unit == "kelvin" and to_unit == "celsius":
                result = value - 273.15
            elif from_unit == "fahrenheit" and to_unit == "kelvin":
                result = (value - 32) * 5 / 9 + 273.15
            elif from_unit == "kelvin" and to_unit == "fahrenheit":
                result = (value - 273.15) * 9 / 5 + 32
            else:
                return jsonify({"error": "Choose valid temperature units."}), 400
        else:
            units = UNIT_GROUPS.get(category)
            if not units or from_unit not in units or to_unit not in units:
                return jsonify({"error": "Choose valid units from the same category."}), 400
            result = value * units[from_unit] / units[to_unit]

        return jsonify({"result": round(result, 8)})
    except (TypeError, ValueError):
        return jsonify({"error": "Please enter a valid number."}), 400

@app.route("/convert-currency", methods=["POST"])
def convert_currency():
    data = request.get_json(silent=True) or {}
    try:
        amount = float(data.get("amount"))
        from_currency = str(data.get("from_currency", "")).upper()
        to_currency = str(data.get("to_currency", "")).upper()

        if amount < 0:
            return jsonify({"error": "Please enter an amount of zero or more."}), 400
        if len(from_currency) != 3 or len(to_currency) != 3:
            return jsonify({"error": "Choose valid three-letter currency codes."}), 400

        url = f"https://api.frankfurter.app/latest?amount={amount}&from={from_currency}&to={to_currency}"
        response = requests.get(url, timeout=10)
        if response.status_code == 404:
            return jsonify({"error": "Currency code not found. Please check your selection."}), 400
        response.raise_for_status()
        data = response.json()
        rates = data.get("rates", {})
        if to_currency not in rates:
            return jsonify({"error": "Conversion rate is not available for these currencies."}), 400

        return jsonify({
            "result": rates[to_currency],
            "date": data.get("date", ""),
            "from_currency": from_currency,
            "to_currency": to_currency
        })
    except requests.exceptions.Timeout:
        return jsonify({"error": "Currency service timed out. Please try again."}), 504
    except requests.exceptions.RequestException:
        return jsonify({"error": "Could not reach the currency service. Check your internet connection."}), 503
    except (TypeError, ValueError):
        return jsonify({"error": "Please enter a valid amount."}), 400

if __name__ == "__main__":
    app.run(debug=True)
