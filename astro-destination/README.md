# AstroDestination Explorer

AstroDestination Explorer is a standalone module of the **SkyWatch** project that helps users explore tourism activity in Slovenian municipalities when planning astronomy-related trips.

The application dynamically retrieves official tourism statistics in PC-Axis format, processes them, and presents the results through interactive charts. It also integrates with Location Finder through RabbitMQ, providing tourism insights in the About Destination section.

## Features

- **Monthly overnight stays:** View monthly tourism activity for a selected municipality and year.
- **Destination comparison:** Compare monthly overnight stays between two municipalities.
- **Busiest and quietest months:** Identify months with the highest and lowest overnight stays.
- **Yearly trends:** Explore tourism trends across available years, including incomplete-year indicators.
- **Municipality identification:** Identify Slovenian municipalities from geographic coordinates using GURS spatial data.
- **Asynchronous destination analysis:** Process destination requests received through RabbitMQ and publish tourism statistics for integration with Location Finder.

## Technologies

- **Backend:** Python, FastAPI, Pandas, Pyaxis, Shapely
- **Communication:** REST, RabbitMQ, Pika
- **Frontend:** HTML, CSS, JavaScript, Chart.js
- **Testing:** unittest, pytest, FastAPI TestClient

## Data Source

Tourism statistics are provided by the **Statistical Office of the Republic of Slovenia (SURS)** through the Slovenian Open Data Portal (OPSI).

- **Dataset:** [Tourist arrivals and overnight stays by municipality](https://podatki.gov.si/dataset/surs2164466s)
- **PC-Axis source:** [2164466S.PX](https://pxweb.stat.si/SiStatData/Resources/PX/Databases/Data/2164466S.PX)
- **Format:** PC-Axis (.PX)
- **License:** Creative Commons Attribution 4.0 (CC BY 4.0)

Data is retrieved automatically when the backend starts. Statistics are based on tourist overnight stays across all countries of origin. Missing months are not treated as zero.

### Geographic Data

Municipality boundaries are provided by the Surveying and Mapping Authority of the Republic of Slovenia (GURS).

- **Dataset:** Slovenian municipality boundaries
- **Format:** GeoJSON
- **Local file:** `data/OB.geojson`

Geographic coordinates are matched against municipality boundaries using Shapely. Municipality identifiers are then linked to the corresponding SURS municipality names using codes dynamically extracted from the PC-Axis dataset.

## Installation and Usage

Requires Python 3.10+ and an internet connection for the initial data download.

From the `astro-destination` directory:

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Open **http://127.0.0.1:8000/** to use the dashboard.

API documentation is available at **http://127.0.0.1:8000/docs**.



## Destination Integration

The independent Destination Worker connects AstroDestination Explorer with Location Finder through RabbitMQ.

1. Consume a destination request containing geographic coordinates and a unique request ID.
2. Identify the corresponding Slovenian municipality using local GeoJSON data.
3. Retrieve tourism statistics through the AstroDestination REST API.
4. Publish the result to RabbitMQ using the original request ID.

The integration uses the following REST endpoint:

- `GET /api/destination/{municipality_code}` – municipality information, monthly overnight stays, busiest and quietest months, and annual tourism trends.

To start the Destination Worker from the `astro-destination/` directory:

```powershell
python destination_worker.py
```

RabbitMQ and the AstroDestination API must be running.

Locations outside Slovenia are reported as unsupported without affecting the global location discovery functionality.

[View Destination Integration README](../destination-integration/README.md)


### Data Refresh

The PC-Axis dataset is downloaded, parsed and validated
when the AstroDestination API starts.

APScheduler automatically refreshes tourism data every
168 hours (7 days).

The refresh interval is configurable through the
`TOURISM_REFRESH_INTERVAL_HOURS` environment variable.

The refresh runs in the background without interrupting
access to existing tourism data. If a refresh fails,
the last valid dataset remains available in memory.

## Testing

Run the automated tests from the `astro-destination/` directory:

```bash
python -m pytest tests/ -v
```

**69 tests passed** across data retrieval, PC-Axis parsing, statistical calculations, REST API endpoints, municipality identification and RabbitMQ message processing.

External services and RabbitMQ communication are mocked where required.



## Project Structure

```text
astro-destination/
├── data/
│   └── OB.geojson                  # Municipality boundaries
├── src/
│   ├── px_fetcher.py
│   ├── px_parser.py
│   ├── tourism_service.py
│   └── municipality_resolver.py    # Coordinate-based municipality identification
├── static/
│   ├── index.html
│   ├── app.js
│   └── styles.css
├── tests/
│   ├── test_px_fetcher.py
│   ├── test_px_parser.py
│   ├── test_tourism_service.py
│   ├── test_api.py
│   ├── test_municipality_resolver.py
│   └── test_destination_worker.py
├── destination_worker.py          # RabbitMQ request consumer and result publisher
├── main.py
├── requirements.txt
└── README.md
```
