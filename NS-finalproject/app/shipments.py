# =========================================================
# shipments.py
# Flask API for Supply Chain Logistics (Cassandra)
# =========================================================

from flask import request, jsonify
from app import app
from cassandra.cluster import Cluster
import pandas as pd

# --------------------------------------------------------------
# Connect to Cassandra
# --------------------------------------------------------------
# Flask runs locally, Cassandra runs in Docker (127.0.0.1)
cluster = Cluster(['127.0.0.1'])
session = cluster.connect('supply_chain')

# --------------------------------------------------------------
# ROUTE 1: Home
# --------------------------------------------------------------
@app.route("/")
def home():
    """Default route showing API information."""
    return jsonify({
        "apiVersion": "v1.0",
        "status": 200,
        "message": "Welcome to Supply Chain Logistics API"
    })


# --------------------------------------------------------------
# ROUTE 2: Get shipments by carrier
# --------------------------------------------------------------
@app.route("/api/v1/shipments/carrier/<carrier_name>", methods=["GET"])
def get_shipments_by_carrier(carrier_name):
    """
    Retrieve shipments handled by a specific carrier.
    Example: /api/v1/shipments/carrier/V444_1
    """
    carrier_name = carrier_name.strip()  # Clean input

    query = """
        SELECT order_id, plant_code, carrier, total_cost, utilization, delay_flag
        FROM shipments
        WHERE carrier = %s
        LIMIT 30 ALLOW FILTERING;
    """
    rows = session.execute(query, [carrier_name])
    results = [dict(row._asdict()) for row in rows]
    if not results:
        # Try with leading space fallback
        rows_alt = session.execute(query, [f" {carrier_name}"])
        results = [dict(row._asdict()) for row in rows_alt]

    if not results:
        return jsonify({"message": f"No shipments found for this carrier"}), 404
    return jsonify(results), 200




# --------------------------------------------------------------
# ROUTE 3: Get shipments by plant
# --------------------------------------------------------------
@app.route("/api/v1/shipments/plant/<plant_code>", methods=["GET"])
def get_shipments_by_plant(plant_code):
    """
    Retrieve shipments originating from a specific plant.
    Example: /api/v1/shipments/plant/PLANT03
    """
    plant_code = plant_code.strip()  

    query = """
        SELECT order_id, total_cost, utilization, delay_flag
        FROM shipments
        WHERE plant_code = %s
        ALLOW FILTERING;
    """
    rows = session.execute(query, [plant_code])
    results = [dict(row._asdict()) for row in rows]

    if not results:
        # Try with leading space fallback
        rows_alt = session.execute(query, [f" {plant_code}"])
        results = [dict(row._asdict()) for row in rows_alt]

    if not results:
        return jsonify({"message": f"No shipments found for this plant"}), 404

    return jsonify(results[:30]), 200



# --------------------------------------------------------------
# ROUTE 4: Get delayed shipments
# --------------------------------------------------------------
@app.route("/api/v1/shipments/delayed", methods=["GET"])
def get_delayed_shipments():
    """
    List all delayed shipments where delay_flag=True.
    Example: /api/v1/shipments/delayed
    """
    query = """
        SELECT order_id, carrier, plant_code, delay_flag
        FROM shipments
        WHERE delay_flag = true
        ALLOW FILTERING;
    """
    rows = session.execute(query)
    results = [dict(row._asdict()) for row in rows]
    if not results:
        return jsonify({"message": "No delayed shipments found"}), 404
    return jsonify(results), 200


# --------------------------------------------------------------
# ROUTE 5: Compare VMI vs Non-VMI shipment costs
# --------------------------------------------------------------
@app.route("/api/v1/shipments/vmi-comparison", methods=["GET"])
def get_vmi_comparison():
    """
    Compare average total cost for VMI vs non-VMI customers.
    Example: /api/v1/shipments/vmi-comparison
    """
    query = """
        SELECT is_vmi, total_cost
        FROM shipments
        ALLOW FILTERING;
    """
    rows = session.execute(query)
    df = pd.DataFrame([dict(row._asdict()) for row in rows])

    if df.empty:
        return jsonify({"message": "No data available"}), 404

    result = df.groupby("is_vmi")["total_cost"].mean().to_dict()
    formatted = {
        "VMI_avg_cost": round(result.get(True, 0), 2),
        "NonVMI_avg_cost": round(result.get(False, 0), 2)
    }
    return jsonify(formatted), 200


# --------------------------------------------------------------
# ROUTE 6: Get top carriers by average efficiency
# --------------------------------------------------------------
@app.route("/api/v1/shipments/top-carriers", methods=["GET"])
def get_top_carriers():
    """
    Return top 5 carriers ranked by average efficiency score.
    Example: /api/v1/shipments/top-carriers
    """
    query = """
        SELECT carrier, efficiency_score
        FROM shipments
        ALLOW FILTERING;
    """
    rows = session.execute(query)
    df = pd.DataFrame([dict(row._asdict()) for row in rows])

    if df.empty:
        return jsonify({"message": "No data found"}), 404

    # Clean data: ensure numeric and remove invalid values
    df["efficiency_score"] = pd.to_numeric(df["efficiency_score"], errors="coerce")
    df = df.replace([float("inf"), -float("inf")], None).dropna(subset=["efficiency_score"])

    top5 = (
        df.groupby("carrier")["efficiency_score"]
        .mean()
        .sort_values(ascending=False)
        .head(5)
        .round(3)
        .to_dict()
    )

    results = [{"carrier": k, "avg_efficiency": v} for k, v in top5.items()]
    return jsonify(results), 200



# --------------------------------------------------------------
# ROUTE 7: Average cost per transport mode
# --------------------------------------------------------------
@app.route("/api/v1/shipments/mode-cost", methods=["GET"])
def get_mode_cost():
    """
    Compute average total cost per transport mode (e.g. AIR, SEA, TRUCK).
    Example: /api/v1/shipments/mode-cost
    """
    query = """
        SELECT mode_dsc, total_cost
        FROM shipments
        ALLOW FILTERING;
    """
    rows = session.execute(query)
    df = pd.DataFrame([dict(row._asdict()) for row in rows])

    if df.empty:
        return jsonify({"message": "No data found"}), 404

    results = (
        df.groupby("mode_dsc")["total_cost"]
        .mean()
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )
    return jsonify(results), 200


# --------------------------------------------------------------
# ROUTE 8: Identify high utilization plants
# --------------------------------------------------------------
@app.route("/api/v1/shipments/high-utilization", methods=["GET"])
def get_high_utilization_plants():
    """
    Identify plants with average utilization > 0.8 (80%).
    Example: /api/v1/shipments/high-utilization
    """
    query = """
        SELECT plant_code, utilization
        FROM shipments
        ALLOW FILTERING;
    """
    rows = session.execute(query)
    df = pd.DataFrame([dict(row._asdict()) for row in rows])

    if df.empty:
        return jsonify({"message": "No data found"}), 404

    summary = (
        df.groupby("plant_code")["utilization"]
        .mean()
        .reset_index()
    )
    high_util = summary[summary["utilization"] > 0.8]
    results = high_util.to_dict(orient="records")
    return jsonify(results), 200
