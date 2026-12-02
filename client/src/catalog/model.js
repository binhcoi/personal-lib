export const MEDIA_LABELS = {
  book: "Book",
  film: "Film",
  series: "Series",
  music: "Album",
  game: "Game",
};
export const STATE_LABELS = {
  planned: "On the list",
  active: "In progress",
  completed: "Completed",
};
export const DETAIL_LABELS = {
  pages: "Pages",
  isbn: "ISBN",
  publisher: "Publisher",
  language: "Language",
  runtime: "Runtime (minutes)",
  studio: "Studio",
  seasons: "Seasons",
  episodes: "Episodes",
  tracks: "Tracks",
  label: "Label",
  platform: "Platform",
  edition: "Edition",
};

export function findTitles(
  items,
  {
    query = "",
    kind = "",
    state = "",
    mode = "all",
    collection = null,
    sort = "title",
  } = {},
) {
  const words = query.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const result = items.filter((item) => {
    const haystack = [item.title, item.subtitle, ...item.creators, ...item.tags]
      .join(" ")
      .toLowerCase();
    return (
      words.every((word) => haystack.includes(word)) &&
      (!kind || item.kind === kind) &&
      (!state || item.state === state) &&
      (mode !== "favorites" || item.favorite) &&
      (mode !== "wishlist" || item.wishlist) &&
      (collection === null || item.collections.some((c) => c.id === collection))
    );
  });
  result.sort((a, b) => {
    if (sort === "newest") return b.id - a.id;
    if (sort === "year")
      return (b.year || 0) - (a.year || 0) || a.title.localeCompare(b.title);
    if (sort === "rating")
      return b.rating - a.rating || a.title.localeCompare(b.title);
    if (sort === "collection" && collection !== null) return 0;
    return a.title.localeCompare(b.title);
  });
  return result;
}

export function initials(title) {
  return title
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0])
    .join("")
    .toUpperCase();
}

export function titleDraft(item, wishlist = false) {
  return item
    ? structuredClone(item)
    : {
        title: "",
        subtitle: "",
        kind: "book",
        year: "",
        creators: [],
        tags: [],
        summary: "",
        notes: "",
        state: "planned",
        wishlist,
        favorite: false,
        rating: 0,
        palette: "amber",
        details: {},
      };
}

export function copyDraft(copy, formats) {
  return copy
    ? { ...copy }
    : {
        format: formats[0],
        location: "",
        condition: "Good",
        acquired_on: "",
        reference: "",
        note: "",
      };
}

export function itemSummary(item) {
  const details = item.details || {};
  if (item.kind === "book")
    return details.pages ? `${details.pages} pages` : "Book";
  if (item.kind === "film")
    return details.runtime ? `${details.runtime} min` : "Film";
  if (item.kind === "series")
    return details.seasons
      ? `${details.seasons} ${details.seasons === 1 ? "season" : "seasons"}`
      : "Series";
  if (item.kind === "music")
    return details.tracks ? `${details.tracks} tracks` : "Album";
  return details.platform || "Game";
}

export function collectionDraft(collection) {
  return collection
    ? { ...collection }
    : { name: "", description: "", color: "amber", title_ids: [] };
}

export function displayDate(value) {
  if (!value) return "Not recorded";
  return new Date(
    value.includes("T") ? value : `${value}T12:00:00`,
  ).toLocaleDateString("en", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function creatorsLine(item) {
  return item.creators.length
    ? item.creators.join(", ")
    : "Creator not recorded";
}
