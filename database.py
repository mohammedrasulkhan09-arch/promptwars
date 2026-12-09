import sqlite3
from pathlib import Path
DB=Path(__file__).with_name("resq_swarm.db")

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def query(sql,args=()):
    with connect() as c: return [dict(x) for x in c.execute(sql,args).fetchall()]

def execute(sql,args=()):
    with connect() as c:
        cur=c.execute(sql,args); c.commit(); return cur.lastrowid

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS incidents(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,location TEXT,severity TEXT,
          people INTEGER,weather TEXT,lat REAL,lng REAL,status TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS inventory(
          id INTEGER PRIMARY KEY AUTOINCREMENT,item TEXT UNIQUE,quantity INTEGER,unit TEXT);
        CREATE TABLE IF NOT EXISTS vehicles(
          id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT UNIQUE,capacity INTEGER,status TEXT,lat REAL,lng REAL);
        CREATE TABLE IF NOT EXISTS road_segments(
          id INTEGER PRIMARY KEY AUTOINCREMENT,start_node TEXT,end_node TEXT,distance REAL,blocked INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS relief_orders(
          id INTEGER PRIMARY KEY AUTOINCREMENT,incident_id INTEGER,priority TEXT,summary TEXT,
          vehicle TEXT,route TEXT,status TEXT,created_at TEXT);
        """)
        if c.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]==0:
            c.executemany("""INSERT INTO incidents(name,location,severity,people,weather,lat,lng,status)
              VALUES(?,?,?,?,?,?,?,'Active')""",[
              ("Flash Flood Warning","Hussain Sagar Zone","Critical",320,"Heavy rain",17.4239,78.4738),
              ("Urban Supply Request","Secunderabad","High",180,"Light rain",17.4399,78.4983)])
        # Clearly labelled demonstration incidents distributed across India.
        if c.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] < 5:
            existing = {r[0] for r in c.execute("SELECT name FROM incidents").fetchall()}
            demos = [
              ("Demo Flood Response", "Patna", "High", 240, "Simulated heavy rainfall", 25.5941, 85.1376, "Active"),
              ("Demo Cyclone Preparedness", "Visakhapatnam", "Moderate", 150, "Simulated coastal wind alert", 17.6868, 83.2185, "Active"),
              ("Demo Heatwave Support", "Jaipur", "High", 300, "Simulated extreme heat", 26.9124, 75.7873, "Active"),
              ("Demo Landslide Support", "Gangtok", "Moderate", 90, "Simulated slope instability", 27.3389, 88.6065, "Active"),
              ("Demo Flood Relief", "Kochi", "High", 210, "Simulated monsoon flooding", 9.9312, 76.2673, "Active")
            ]
            for row in demos:
                if row[0] not in existing:
                    c.execute("INSERT INTO incidents(name,location,severity,people,weather,lat,lng,status) VALUES(?,?,?,?,?,?,?,?)", row)
        if c.execute("SELECT COUNT(*) FROM inventory").fetchone()[0]==0:
            c.executemany("INSERT INTO inventory(item,quantity,unit) VALUES(?,?,?)",[
              ("Drinking water",1600,"litres"),("Food packets",900,"packets"),
              ("First-aid kits",120,"kits"),("Emergency blankets",350,"units")])
        if c.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]==0:
            c.executemany("INSERT INTO vehicles(name,capacity,status,lat,lng) VALUES(?,?,?,?,?)",[
              ("Relief Van 01",120,"Available",17.385,78.4867),
              ("Relief Truck 02",400,"Available",17.401,78.475),
              ("Medical Van 03",60,"Available",17.420,78.490),
              ("Relief Van 04",100,"On mission",17.445,78.500)])
        if c.execute("SELECT COUNT(*) FROM road_segments").fetchone()[0]==0:
            c.executemany("INSERT INTO road_segments(start_node,end_node,distance,blocked) VALUES(?,?,?,?)",[
              ("Relief Hub","Central Junction",3.2,0),("Central Junction","Hussain Sagar Zone",4.1,1),
              ("Relief Hub","North Junction",4.0,0),("North Junction","Hussain Sagar Zone",3.8,0),
              ("North Junction","Secunderabad",2.7,0),("Central Junction","Secunderabad",3.5,0)])
