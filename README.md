# RESQ-SWARM PRO — Hackathon Prototype

## Run on Windows
Open this folder in VS Code. In the terminal:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

If `python` is not recognised but `py` works, run `py app.py`.

Open http://127.0.0.1:5000

## Included functionality
- Flask web application and persistent SQLite database
- Create emergency incidents
- Track demo supplies and update stock
- View a demo fleet and vehicle availability
- Five specialised decision agents coordinated by a central orchestrator
- Estimate water, food and first-aid requirements from affected population
- Assign vehicles based on carrying capacity
- Dijkstra shortest-path route planning on a sample road graph, excluding blocked edges
- Generate and persist relief orders
- Update order lifecycle: awaiting approval, approved, dispatched, delivered or cancelled
- Dashboard statistics and illustrative Leaflet map

## Demo walkthrough
1. Open the dashboard and review seeded incidents.
2. Add an incident using one of the sample route destination names: `Hussain Sagar Zone` or `Secunderabad`.
3. Select an incident and run the agent swarm.
4. Inspect agent findings, shortages, fleet assignment, warnings and proposed route.
5. Review the created relief order and update its status.

## Important limitations and safety
This is a controlled hackathon simulation. The weather, fleet, inventory, incident positions and road graph are seeded/demo data. The map uses illustrative coordinates. It is not connected to emergency services, verified live weather, real GPS or a live road-closure authority. Never use it to direct real-world emergency response. Human authorisation is required before dispatch.

## Suggested integrations if time permits
- Weather provider API with key stored in an environment variable
- GPS telemetry or a simulator that periodically updates vehicle coordinates
- OSRM or another routing engine with verified road closure overlays
- SMS/email notification provider
- Gemini API for natural-language explanation of structured agent outputs; deterministic safety and dispatch rules should remain in application code


## All-India data upgrade
- National map is centred on India and includes the 28 states and 8 union territories geographically.
- GDACS event API is queried for recent earthquakes, tropical cyclones, floods, volcanoes and wildfires, then filtered to India's geographic bounding box. GDACS is a global event source, not India's sole official alert authority.
- Open-Meteo current weather endpoint is available for a selected India coordinate at `/api/weather?lat=19.0760&lng=72.8777`.
- NDMA SACHET is linked as the official India alert verification portal. Its RSS/CAP interface should be integrated only after its feed endpoint/schema and access terms are verified.
- Additional clearly labelled simulated incidents are seeded across Patna, Visakhapatnam, Jaipur, Gangtok and Kochi for an all-India demo.
- The GDACS and Open-Meteo requests require internet access while the Flask app is running. If a live provider is unavailable, the dashboard retains its simulation data and reports feed status.

## Data-source notes
- GDACS API quick start: https://www.gdacs.org/gdacsapi/swagger/index.html
- NDMA SACHET official alerts: https://sachet.ndma.gov.in/
- Open-Meteo weather API docs: https://open-meteo.com/en/docs
- GDACS and Open-Meteo data should be credited in accordance with their respective terms.
