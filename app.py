
from flask import Flask, render_template, request, jsonify, Response
import json
import csv
import io
import os

app = Flask(__name__)

STOCK_PRICES = {
    "AAPL": 180,
    "TSLA": 250,
    "GOOGL": 140,
    "MSFT": 330,
    "AMZN": 135
}

DATA_FILE = "portfolio.json"

def load_portfolio():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            return []
    return []

def save_portfolio(portfolio):
    with open(DATA_FILE, "w") as file:
        json.dump(portfolio, file, indent=4)

def calculate_portfolio(portfolio):
    total = 0

    for item in portfolio:
        item["price"] = STOCK_PRICES[item["stock"]]
        item["value"] = item["quantity"] * item["price"]
        total += item["value"]

    return total

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/stocks", methods=["GET"])
def get_stocks():
    return jsonify(STOCK_PRICES)

@app.route("/api/portfolio", methods=["GET"])
def get_portfolio():
    portfolio = load_portfolio()
    total = calculate_portfolio(portfolio)

    return jsonify({
        "holdings": portfolio,
        "total": total
    })

@app.route("/api/portfolio", methods=["POST"])
def add_stock():
    data = request.get_json(silent=True) or {}

    stock = str(data.get("stock", "")).upper()
    quantity = data.get("quantity")

    if stock not in STOCK_PRICES:
        return jsonify({"error": "Invalid stock selected."}), 400

    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return jsonify({"error": "Enter a positive whole-number quantity."}), 400

    portfolio = load_portfolio()

    existing = next(
        (item for item in portfolio if item["stock"] == stock),
        None
    )

    if existing:
        existing["quantity"] += quantity
    else:
        portfolio.append({
            "stock": stock,
            "quantity": quantity
        })

    save_portfolio(portfolio)
    total = calculate_portfolio(portfolio)

    return jsonify({
        "message": "Stock added successfully.",
        "holdings": portfolio,
        "total": total
    })

@app.route("/api/portfolio/<stock>", methods=["DELETE"])
def remove_stock(stock):
    portfolio = load_portfolio()
    portfolio = [
        item for item in portfolio
        if item["stock"] != stock.upper()
    ]

    save_portfolio(portfolio)

    return jsonify({"message": "Stock removed successfully."})

@app.route("/api/portfolio/clear", methods=["DELETE"])
def clear_portfolio():
    save_portfolio([])
    return jsonify({"message": "Portfolio cleared."})

@app.route("/api/export/<file_type>", methods=["GET"])
def export_portfolio(file_type):
    portfolio = load_portfolio()
    total = calculate_portfolio(portfolio)

    if file_type == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Stock", "Quantity", "Price", "Value"])

        for item in portfolio:
            writer.writerow([
                item["stock"],
                item["quantity"],
                item["price"],
                item["value"]
            ])
        writer.writerow(["TOTAL", "", "", total])

        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                "attachment; filename=portfolio.csv"
            }
        )
    elif file_type == "txt":
        lines = ["STOCK PORTFOLIO REPORT", "-" * 35]

        for item in portfolio:
            lines.append(
                f'{item["stock"]}: {item["quantity"]} x '
                f'${item["price"]} = ${item["value"]:.2f}'
            )

        lines.extend([
            "-" * 35,
            f"Total Investment: ${total:.2f}"
        ])

        return Response(
            "\n".join(lines),
            mimetype="text/plain",
            headers={
                "Content-Disposition":
                "attachment; filename=portfolio.txt"
            }
        )
    return jsonify({"error": "Unsupported export format."}), 400

if __name__ == "__main__":
    app.run(debug=True)

