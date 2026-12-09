(() => {
  "use strict";

  const PLACEHOLDER = "/static/placeholder.svg";

  const featuredData = document.getElementById("featured-data");
  const featuredItems = JSON.parse(featuredData.textContent || "[]");

  const featuredSection = document.getElementById("featured-section");
  const searchSection = document.getElementById("search-section");
  const genreSection = document.getElementById("genre-section");

  const featuredGrid = document.getElementById("featured-grid");
  const recommendationGrid = document.getElementById("recommendation-grid");
  const genreGrid = document.getElementById("genre-grid");
  const matchCard = document.getElementById("match-card");
  const genreHeading = document.getElementById("genre-heading");
  const statusEl = document.getElementById("status");

  const searchForm = document.getElementById("search-form");
  const searchInput = document.getElementById("search-input");
  const genreForm = document.getElementById("genre-form");
  const genreSelect = document.getElementById("genre-select");

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (character) => {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      }[character];
    });
  }

  function posterUrl(series) {
    return series.poster ? escapeHtml(series.poster) : PLACEHOLDER;
  }

  function posterError() {
    return `onerror="this.onerror=null;this.src='${PLACEHOLDER}'"`;
  }

  function cardHtml(series) {
    const name = escapeHtml(series.name);
    const genres = Array.isArray(series.genres) ? series.genres.join(" • ") : "";
    const metaParts = [];

    if (series.year) metaParts.push(escapeHtml(series.year));
    if (genres) metaParts.push(escapeHtml(genres));

    const meta = metaParts.length
      ? `<p class="card-meta">${metaParts.join(' <span class="dot">•</span> ')}</p>`
      : "";

    const rating =
      series.rating != null
        ? `<span class="rating-badge"><span>★</span> ${Number(series.rating).toFixed(1)}</span>`
        : "";

    const description = series.summary
      ? `<p class="card-desc">${escapeHtml(series.summary)}</p>`
      : "";

    return `
      <article class="card">
        <div class="poster-wrap">
          <img
            src="${posterUrl(series)}"
            alt="Poster for ${name}"
            loading="lazy"
            ${posterError()}
          >
          ${rating}
        </div>
        <div class="card-body">
          <h3 class="card-title">${name}</h3>
          ${meta}
          ${description}
        </div>
      </article>
    `;
  }

  function matchHtml(series) {
    const name = escapeHtml(series.name);
    const genres = Array.isArray(series.genres) ? series.genres.join(" • ") : "";
    const metaParts = [];

    if (series.year) metaParts.push(escapeHtml(series.year));
    if (series.rating != null) {
      metaParts.push(`<span class="star">★</span> ${Number(series.rating).toFixed(1)}`);
    }
    if (genres) metaParts.push(escapeHtml(genres));

    const meta = metaParts.length
      ? `<p class="match-meta">${metaParts.join(" • ")}</p>`
      : "";

    const description = series.summary
      ? `<p class="match-desc">${escapeHtml(series.summary)}</p>`
      : "";

    return `
      <div class="match-poster">
        <img
          src="${posterUrl(series)}"
          alt="Poster for ${name}"
          ${posterError()}
        >
      </div>
      <div class="match-info">
        <span class="pill">Your pick</span>
        <h2>${name}</h2>
        ${meta}
        ${description}
      </div>
    `;
  }

  function renderGrid(grid, items) {
    grid.innerHTML = items.map(cardHtml).join("");
  }

  function setStatus(message, type = "") {
    statusEl.hidden = !message;
    statusEl.className = `status${type ? ` ${type}` : ""}`;
    statusEl.textContent = message;
  }

  function showOnly(section) {
    featuredSection.hidden = section !== featuredSection;
    searchSection.hidden = section !== searchSection;
    genreSection.hidden = section !== genreSection;
  }

  function scrollToSection(section) {
    section.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function getJson(url) {
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    let data = {};

    try {
      data = await response.json();
    } catch {
      // Keep the fallback message below.
    }

    if (!response.ok) {
      throw new Error(data.error || "Something went wrong. Please try again.");
    }
    return data;
  }

  // ------------------------------------------------------------ initial
  if (featuredItems.length) {
    renderGrid(featuredGrid, featuredItems);
  } else {
    featuredSection.hidden = true;
  }

  // ------------------------------------------------------------- search
  searchForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const query = searchInput.value.trim();
    if (!query) return;

    const button = searchForm.querySelector("button");
    button.disabled = true;
    button.textContent = "Searching…";
    setStatus("Finding the series and calculating similarities…", "loading");

    try {
      const data = await getJson(`/api/search?q=${encodeURIComponent(query)}`);

      matchCard.innerHTML = matchHtml(data.series);
      renderGrid(recommendationGrid, data.recommendations);
      showOnly(searchSection);
      setStatus("");
      scrollToSection(searchSection);
    } catch (error) {
      setStatus(error.message, "error");
    } finally {
      button.disabled = false;
      button.textContent = "Search";
    }
  });

  // -------------------------------------------------------------- genre
  genreForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const genre = genreSelect.value;
    if (!genre) return;

    const button = genreForm.querySelector("button");
    button.disabled = true;
    button.textContent = "Finding…";
    setStatus(`Collecting the best ${genre} series…`, "loading");

    try {
      const data = await getJson(`/api/genre?name=${encodeURIComponent(genre)}`);

      genreHeading.textContent = `Best of ${data.genre}`;
      renderGrid(genreGrid, data.recommendations);
      showOnly(genreSection);
      setStatus("");
      scrollToSection(genreSection);
    } catch (error) {
      setStatus(error.message, "error");
    } finally {
      button.disabled = false;
      button.textContent = "Recommend";
    }
  });
})();
