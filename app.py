from flask import Flask, render_template, request, jsonify
from database import init_db, query, execute
from swarm import coordinate_response
from datetime import datetime, timezone, timedelta
import requests

app = Flask(__name__)
init_db()

@app.get("/")
def home():
    return render_template("index.html")


INDIA_BOUNDS = {"south": 6.0, "north": 37.5, "west": 68.0, "east": 97.5}
GDACS_URL = "https://www.gdacs.org/gdacsapi/api/Events/geteventlist/SEARCH"

def in_india(lat, lon):
    return INDIA_BOUNDS["south"] <= lat <= INDIA_BOUNDS["north"] and INDIA_BOUNDS["west"] <= lon <= INDIA_BOUNDS["east"]

def extract_point(feature):
    try:
        coords = feature.get("geometry", {}).get("coordinates")
        if coords and len(coords) >= 2:
            return float(coords[1]), float(coords[0])
    except (TypeError, ValueError):
        pass
    props = feature.get("properties", {})
    for key in ("latitude", "lat", "Latitude"):
        if props.get(key) is not None:
            for lonkey in ("longitude", "lon", "lng", "Longitude"):
                if props.get(lonkey) is not None:
                    try: return float(props[key]), float(props[lonkey])
                    except (TypeError, ValueError): pass
    return None, None

@app.get("/api/national-hazards")
def national_hazards():
    """Fetch recent GDACS events, then retain events whose points fall in India."""
    since = (datetime.now(timezone.utc) - timedelta(days=30)).date().isoformat()
    today = datetime.now(timezone.utc).date().isoformat()
    params = {"eventlist": "EQ;TC;FL;VO;WF", "fromdate": since, "todate": today,
              "alertlevel": "red;orange;green", "pagesize": 100}
    try:
        response = requests.get(GDACS_URL, params=params, timeout=18,
                                headers={"User-Agent": "RESQ-SWARM-Hackathon/1.0"})
        response.raise_for_status()
        payload = response.json()
        features = payload.get("features", []) if isinstance(payload, dict) else []
        events = []
        for f in features:
            lat, lon = extract_point(f)
            if lat is None or not in_india(lat, lon):
                continue
            props = f.get("properties", {})
            country_name = str(props.get("country") or "").strip().lower()
            if country_name and country_name not in {"india", "in"}:
                continue
            events.append({
                "id": str(props.get("eventid", props.get("id", f.get("id", "gdacs-event")))),
                "title": props.get("name") or props.get("eventname") or props.get("htmldescription") or "GDACS hazard event",
                "type": props.get("eventtype") or props.get("type") or "Hazard",
                "alert": str(props.get("alertlevel") or props.get("alert") or "Information").title(),
                "country": props.get("country") or "India region",
                "date": props.get("fromdate") or props.get("todate") or props.get("datetime") or "",
                "lat": lat, "lng": lon, "source": "GDACS", "simulated": False
            })
        return jsonify(events=events, source="GDACS", fetched_at=datetime.now(timezone.utc).isoformat(),
                       status="live" if events else "connected_no_india_events",
                       note="GDACS global event feed filtered to the India geographic bounding box.")
    except (requests.RequestException, ValueError, TypeError) as exc:
        return jsonify(events=[], source="GDACS", fetched_at=datetime.now(timezone.utc).isoformat(),
                       status="unavailable", error=str(exc),
                       note="Live hazard feed unavailable; demo incidents remain visible."), 200

@app.get("/api/weather")
def current_weather():
    try:
        lat=float(request.args.get("lat", "17.385")); lon=float(request.args.get("lng", "78.4867"))
        if not in_india(lat, lon): return jsonify(error="Coordinates must be within India."), 400
        r=requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude":lat,"longitude":lon,"current":"temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
            "timezone":"auto"}, timeout=15)
        r.raise_for_status(); data=r.json()
        return jsonify(source="Open-Meteo", fetched_at=datetime.now(timezone.utc).isoformat(),
                       location={"lat":lat,"lng":lon}, current=data.get("current",{}), units=data.get("current_units",{}))
    except (ValueError, requests.RequestException) as exc:
        return jsonify(error=str(exc)), 502

@app.get("/api/dashboard")
def dashboard():
    return jsonify({
        "incidents": query("SELECT * FROM incidents ORDER BY created_at DESC"),
        "inventory": query("SELECT * FROM inventory ORDER BY item"),
        "vehicles": query("SELECT * FROM vehicles ORDER BY id"),
        "orders": query("SELECT * FROM relief_orders ORDER BY created_at DESC LIMIT 20"),
        "stats": {
            "active_incidents": query("SELECT COUNT(*) AS n FROM incidents WHERE status != 'Resolved'")[0]["n"],
            "available_vehicles": query("SELECT COUNT(*) AS n FROM vehicles WHERE status = 'Available'")[0]["n"],
            "open_orders": query("SELECT COUNT(*) AS n FROM relief_orders WHERE status != 'Delivered'")[0]["n"],
            "inventory_items": query("SELECT COUNT(*) AS n FROM inventory")[0]["n"]
        }
    })

@app.post("/api/incidents")
def create_incident():
    d = request.get_json(force=True)
    required = ["name", "location", "severity", "people"]
    if any(not str(d.get(k, "")).strip() for k in required):
        return jsonify(error="Please complete all required incident fields."), 400
    if int(d["people"]) < 1:
        return jsonify(error="Affected population must be at least 1."), 400
    execute("""INSERT INTO incidents(name,location,severity,people,weather,lat,lng,status)
        VALUES(?,?,?,?,?,?,?,'Active')""",
        (d["name"],d["location"],d["severity"],int(d["people"]),
         d.get("weather","Unknown"),float(d.get("lat",17.385)),float(d.get("lng",78.4867))))
    return jsonify(ok=True)

@app.post("/api/inventory")
def update_inventory():
    d=request.get_json(force=True)
    if not d.get("item") or int(d.get("quantity",-1)) < 0:
        return jsonify(error="Enter an item and a non-negative quantity."),400
    execute("UPDATE inventory SET quantity=? WHERE item=?",(int(d["quantity"]),d["item"]))
    return jsonify(ok=True)

@app.post("/api/vehicles")
def update_vehicle():
    d=request.get_json(force=True)
    execute("UPDATE vehicles SET status=?, lat=?, lng=? WHERE id=?",
            (d["status"],float(d["lat"]),float(d["lng"]),int(d["id"])))
    return jsonify(ok=True)

@app.post("/api/coordinate")
def coordinate():
    d=request.get_json(force=True)
    incident=query("SELECT * FROM incidents WHERE id=?",(int(d["incident_id"]),))
    if not incident: return jsonify(error="Incident not found."),404
    inv=query("SELECT * FROM inventory")
    fleet=query("SELECT * FROM vehicles")
    blocked=query("SELECT * FROM road_segments WHERE blocked=1")
    result=coordinate_response(incident[0],inv,fleet,blocked)
    order_id=execute("""INSERT INTO relief_orders(incident_id,priority,summary,vehicle,route,status,created_at)
        VALUES(?,?,?,?,?,'Awaiting approval',?)""",
        (incident[0]["id"],result["priority"],result["summary"],
         result["assignment"]["vehicle"] or "Unassigned",
         " → ".join(result["route"]["nodes"]),datetime.now(timezone.utc).isoformat()))
    result["order_id"]=order_id
    return jsonify(result)

@app.post("/api/orders/<int:order_id>/status")
def order_status(order_id):
    d=request.get_json(force=True)
    allowed={"Approved","Dispatched","Delivered","Cancelled"}
    if d.get("status") not in allowed: return jsonify(error="Invalid status."),400
    execute("UPDATE relief_orders SET status=? WHERE id=?",(d["status"],order_id))
    if d["status"]=="Dispatched":
        order=query("SELECT vehicle FROM relief_orders WHERE id=?",(order_id,))
        if order and order[0]["vehicle"]!="Unassigned":
            execute("UPDATE vehicles SET status='On mission' WHERE name=?",(order[0]["vehicle"],))
    return jsonify(ok=True)

@app.get("/api/health")
def health():
    return jsonify(status="ok", service="RESQ-SWARM", mode="simulation")

if __name__=="__main__":
    app.run(host="127.0.0.1",port=5000,debug=True)
