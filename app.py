import os
from flask import Flask, render_template, request, redirect, url_for, flash
from db_functions import (
    connect_to_db,
    get_basic_info,
    get_additonal_tables,
    get_categories,
    get_suppliers,
    add_new_manual_id,
    get_all_products,
    get_product_history,
    place_reorder,
    get_pending_reorders,
    mark_reorder_as_received
)

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-this")


def get_cursor():
    """Opens a fresh db connection + dict cursor for each request."""
    db = connect_to_db()
    cursor = db.cursor(dictionary=True)
    return db, cursor


# --------------------------------------------------------------------
@app.route("/")
def home():
    return redirect(url_for("dashboard"))


# ---------------- BASIC INFORMATION PAGE -----------------------------
@app.route("/dashboard")
def dashboard():
    db, cursor = get_cursor()
    try:
        basic_info = get_basic_info(cursor)
        tables = get_additonal_tables(cursor)
    finally:
        cursor.close()
        db.close()
    return render_template("dashboard.html", basic_info=basic_info, tables=tables)


# ---------------- OPERATIONAL TASKS MENU ------------------------------
@app.route("/operational")
def operational():
    return render_template("operational.html")


# ---------------- ADD NEW PRODUCT -------------------------------------
@app.route("/operational/add-product", methods=["GET", "POST"])
def add_product():
    db, cursor = get_cursor()
    try:
        categories = get_categories(cursor)
        suppliers = get_suppliers(cursor)

        if request.method == "POST":
            product_name = request.form.get("product_name", "").strip()
            product_category = request.form.get("product_category")
            product_price = request.form.get("product_price", type=float)
            product_stock = request.form.get("product_stock", type=int)
            product_level = request.form.get("product_level", type=int)
            supplier_id = request.form.get("supplier_id", type=int)

            if not product_name:
                flash("Please enter the product name.", "error")
            else:
                try:
                    add_new_manual_id(
                        cursor, db,
                        product_name, product_category,
                        product_price, product_stock,
                        product_level, supplier_id
                    )
                    flash(f"Product {product_name} added successfully", "success")
                    return redirect(url_for("add_product"))
                except Exception as e:
                    flash(f"Error adding the product: {e}", "error")
    finally:
        cursor.close()
        db.close()

    return render_template("add_product.html", categories=categories, suppliers=suppliers)


# ---------------- PRODUCT HISTORY -------------------------------------
@app.route("/operational/product-history", methods=["GET"])
def product_history():
    db, cursor = get_cursor()
    try:
        products = get_all_products(cursor)
        selected_product_id = request.args.get("product_id", type=int)

        history_data = None
        if selected_product_id:
            history_data = get_product_history(cursor, selected_product_id)
    finally:
        cursor.close()
        db.close()

    return render_template(
        "product_history.html",
        products=products,
        selected_product_id=selected_product_id,
        history_data=history_data
    )


# ---------------- PLACE REORDER ---------------------------------------
@app.route("/operational/place-reorder", methods=["GET", "POST"])
def place_reorder_route():
    db, cursor = get_cursor()
    try:
        products = get_all_products(cursor)

        if request.method == "POST":
            product_id = request.form.get("product_id", type=int)
            reorder_qty = request.form.get("reorder_qty", type=int)

            if not product_id:
                flash("Please select a product.", "error")
            elif not reorder_qty or reorder_qty <= 0:
                flash("Reorder quantity must be greater than 0.", "error")
            else:
                try:
                    place_reorder(cursor, db, product_id, reorder_qty)
                    product_name = next(
                        (p["product_name"] for p in products if p["product_id"] == product_id),
                        ""
                    )
                    flash(f"Order placed for {product_name} with quantity {reorder_qty}", "success")
                    return redirect(url_for("place_reorder_route"))
                except Exception as e:
                    flash(f"Error placing reorder: {e}", "error")
    finally:
        cursor.close()
        db.close()

    return render_template("place_reorder.html", products=products)


# ---------------- RECEIVE REORDER -------------------------------------
@app.route("/operational/receive-reorder", methods=["GET", "POST"])
def receive_reorder():
    db, cursor = get_cursor()
    try:
        if request.method == "POST":
            reorder_id = request.form.get("reorder_id", type=int)
            try:
                mark_reorder_as_received(cursor, db, reorder_id)
                flash(f"Reorder ID {reorder_id} marked as received", "success")
            except Exception as e:
                flash(f"Error: {e}", "error")
            return redirect(url_for("receive_reorder"))

        pending_reorders = get_pending_reorders(cursor)
    finally:
        cursor.close()
        db.close()

    return render_template("receive_reorder.html", pending_reorders=pending_reorders)


if __name__ == "__main__":
    app.run(debug=True)
