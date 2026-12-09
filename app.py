"""SeriesFlix - a small Flask series recommendation app."""

from flask import Flask, jsonify, render_template, request

from recommender import SeriesRecommender

app = Flask(__name__)

try:
    recommender = SeriesRecommender()
except FileNotFoundError as error:
    raise SystemExit(f"\n{error}\n") from error


@app.get("/")
def home():
    return render_template(
        "index.html",
        genres=recommender.genres,
        featured=recommender.top_rated(6),
    )


@app.get("/api/search")
def search_series():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "Please type a series name."}), 400

    match = recommender.search(query)
    if match is None:
        return jsonify(
            {"error": f'No series found for "{query}". Try another title.'}
        ), 404

    index, series = match
    return jsonify(
        {
            "series": series,
            "recommendations": recommender.recommend(index, limit=5),
        }
    )


@app.get("/api/genre")
def recommend_by_genre():
    genre = request.args.get("name", "").strip()
    if not genre:
        return jsonify({"error": "Please choose a genre."}), 400

    result = recommender.recommend_by_genre(genre, limit=5)
    if result is None:
        return jsonify({"error": f'Unknown genre "{genre}".'}), 404

    canonical, recommendations = result
    return jsonify({"genre": canonical, "recommendations": recommendations})


if __name__ == "__main__":
    app.run(debug=True)
