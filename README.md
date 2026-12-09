# SeriesFlix — Series Recommendation System

A small Flask web app that recommends TV series with **TF-IDF** and **cosine similarity**.
It uses a local CSV dataset of real series from [TVmaze](https://www.tvmaze.com), so no API
key or paid service is needed.

## Features

- Search for a series by name (exact, partial or typo-tolerant match).
- Get 5 similar series using TF-IDF + cosine similarity.
- Pick a genre and get its 5 highest-rated series.
- See poster, genre, rating, release year and description when available.
- Dark, Netflix-inspired responsive design.
- Missing values, duplicate rows and invalid numbers are handled while loading the CSV.

## Project structure

```
Series/
├── app.py                  # Flask routes
├── recommender.py          # Data cleaning + TF-IDF/cosine model
├── build_dataset.py        # (Optional) rebuild the CSV from TVmaze
├── requirements.txt
├── dataset/
│   └── tv_series.csv       # Real series data (already included)
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   ├── script.js
│   └── placeholder.svg
└── README.md
```

## Installation

Requires Python 3.10 or newer.

**Windows (PowerShell):**

```powershell
cd C:\Users\aswin\Desktop\Series
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
cd Series
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the app

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

The dataset CSV is already included, so `build_dataset.py` is **not** required to run the app.

## Rebuild the dataset (optional)

`build_dataset.py` downloads real show data from the free TVmaze API and writes
`dataset/tv_series.csv`. It needs internet access and takes a few minutes
because it scans the full TVmaze show catalog.

```bash
python build_dataset.py
```

It keeps shows that have a poster, genres, a description, a rating of at least 7.0,
a popularity score of at least 85 and a release year of 1990 or later. It also removes
duplicates by ID and by title. No dataset values are invented.

Poster URLs point to the TVmaze image CDN, so an internet connection is needed to see
posters. A local placeholder is shown when an image is missing or fails to load.

## How it works

1. `recommender.py` loads the CSV with pandas, cleans text, converts year/rating to numbers,
   removes duplicate IDs/titles and fills missing values.
2. TF-IDF turns each show's **genres + description** into numeric vectors
   (the genre vector gets extra weight).
3. Cosine similarity compares the selected show's vector with every other show; the five
   highest scores (excluding the show itself) are returned.
4. Genre recommendations return the highest-rated shows that contain the selected genre.
5. `app.py` exposes the Flask page and two JSON endpoints.

### API endpoints

| Endpoint | Example | Purpose |
| --- | --- | --- |
| `GET /api/search?q=...` | `/api/search?q=dark` | Matched series + 5 recommendations |
| `GET /api/genre?name=...` | `/api/genre?name=Drama` | 5 top-rated series in a genre |

## Troubleshooting

- **`ModuleNotFoundError`** — activate the virtual environment, then run
  `pip install -r requirements.txt`.
- **`Dataset not found`** — run `python build_dataset.py`.
- **No posters** — check your internet connection; the poster files are hosted by TVmaze.
- **Port 5000 already in use** — run `flask --app app run --port 5001`.
- **TVmaze rate limit while rebuilding** — wait a minute and run the script again.
