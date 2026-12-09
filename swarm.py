from routing import shortest_safe_path

def coordinate_response(incident, inventory, vehicles, blocked_roads):
    # Agent 1: weather and hazard assessment
    w=str(incident.get("weather","")).lower()
    weather_risk="High" if any(k in w for k in ["heavy","storm","cyclone","flood"]) else "Moderate"
    weather={"agent":"Weather Intelligence","risk":weather_risk,
             "finding":f"{incident.get('weather')} reported for {incident['location']}.",
             "action":"Flag exposed/low-lying roads for verification."}

    # Agent 2: supply-demand estimation
    people=int(incident["people"])
    stock={x["item"]:int(x["quantity"]) for x in inventory}
    needs={"Drinking water":people*3,"Food packets":people,
           "First-aid kits":max(1,(people+49)//50)}
    shortages={k:max(0,v-stock.get(k,0)) for k,v in needs.items() if stock.get(k,0)<v}
    supply={"agent":"Supply Intelligence","requirements":needs,"shortages":shortages,
            "status":"Shortage" if shortages else "Sufficient",
            "finding":"Calculated relief demand and compared it with current inventory."}

    # Agent 3: vehicle assignment
    available=sorted([v for v in vehicles if v["status"]=="Available"],
                     key=lambda x:int(x["capacity"]))
    remaining=people; chosen=[]
    for v in available:
        chosen.append(v); remaining-=int(v["capacity"])
        if remaining<=0: break
    vehicle_ok=remaining<=0
    fleet={"agent":"Fleet Coordination","assigned":[v["name"] for v in chosen],
           "capacity":sum(int(v["capacity"]) for v in chosen),
           "status":"Assigned" if vehicle_ok else "Insufficient capacity",
           "finding":f"{len(chosen)} available vehicle(s) selected."}

    # Agent 4: route planning using graph and blocked roads
    destination=incident["location"]
    route=shortest_safe_path("Relief Hub",destination,blocked_roads)
    route.update({"agent":"Route Intelligence",
                  "finding":"Shortest available path calculated while excluding marked blocked road segments."})

    # Agent 5: relief order preparation
    priority={"Critical":1,"High":2,"Moderate":3,"Low":4}.get(incident["severity"],3)
    relief={"agent":"Relief Coordination","priority":f"P{priority}",
            "finding":"Prepared a proposed relief order for operator review."}

    # Coordinator combines all agent outputs
    warnings=[]
    if weather_risk=="High": warnings.append("High weather risk: verify conditions.")
    if shortages: warnings.append("Inventory shortage: replenish before full allocation.")
    if not vehicle_ok: warnings.append("Not enough available vehicle capacity.")
    if not route["found"]: warnings.append("No safe path in the demo road network.")
    return {
      "priority":f"P{priority}",
      "summary":f"{incident['severity']} incident at {destination}; support requested for {people} people.",
      "weather":weather,"supply":supply,"fleet":fleet,"route":route,"relief":relief,
      "assignment":{"vehicle":", ".join(fleet["assigned"]) if vehicle_ok else None},
      "agents":[weather,supply,fleet,route,relief],
      "warnings":warnings,
      "decision":"Proposed delivery plan ready for human approval." if not warnings else "Plan generated with warnings; resolve or acknowledge before dispatch.",
      "human_approval_required":True
    }
