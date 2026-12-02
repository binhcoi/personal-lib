import assert from "node:assert/strict";
import test from "node:test";
import { findTitles, itemSummary, titleDraft, creatorsLine } from "./model.js";

const items = [
  {
    id: 1,
    title: "Demo Orchard",
    subtitle: "A story",
    kind: "book",
    creators: ["Demo A"],
    tags: ["fiction"],
    year: 2020,
    favorite: true,
    wishlist: false,
    state: "active",
    rating: 0,
    collections: [{ id: 5 }],
    details: { pages: 200 },
  },
  {
    id: 2,
    title: "Demo Horizon",
    subtitle: "A film",
    kind: "film",
    creators: ["Demo B"],
    tags: ["adventure"],
    year: 2024,
    favorite: false,
    wishlist: true,
    state: "planned",
    rating: 4,
    collections: [],
    details: { runtime: 90 },
  },
];

test("catalog search includes creators and tags", () => {
  assert.deepEqual(
    findTitles(items, { query: "orchard fiction" }).map((i) => i.id),
    [1],
  );
  assert.equal(findTitles(items, { query: "orchard adventure" }).length, 0);
});
test("filters compose across collection, state and media type", () => {
  assert.equal(findTitles(items, { collection: 5, kind: "film" }).length, 0);
  assert.equal(findTitles(items, { collection: 5, state: "active" }).length, 1);
});
test("wishlist and favourites use independent flags", () => {
  assert.deepEqual(
    findTitles(items, { mode: "wishlist" }).map((i) => i.id),
    [2],
  );
  assert.deepEqual(
    findTitles(items, { mode: "favorites" }).map((i) => i.id),
    [1],
  );
});
test("sorting uses numeric years and leaves the catalog unchanged", () => {
  assert.deepEqual(
    findTitles(items, { sort: "year" }).map((i) => i.id),
    [2, 1],
  );
  assert.equal(items[0].id, 1);
});
test("media summaries use medium-specific units", () => {
  assert.equal(itemSummary(items[0]), "200 pages");
  assert.equal(itemSummary(items[1]), "90 min");
  assert.equal(
    itemSummary({ kind: "series", details: { seasons: 2 } }),
    "2 seasons",
  );
});
test("drafts do not modify the loaded metadata", () => {
  const draft = titleDraft(items[0]);
  draft.details.pages = 100;
  assert.equal(items[0].details.pages, 200);
});
test("new wishlist drafts preserve intent", () => {
  assert.equal(titleDraft(null, true).wishlist, true);
  assert.equal(creatorsLine({ creators: [] }), "Creator not recorded");
});
