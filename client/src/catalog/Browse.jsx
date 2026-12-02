import React, { useMemo, useState } from "react";
import {
  Bookmark,
  FolderOpen,
  Grid2X2,
  Heart,
  List,
  Plus,
  SlidersHorizontal,
  Star,
} from "lucide-react";
import { Action, Blank, SearchInput, mediaIcons } from "../shared/Elements";
import Cover from "./Cover";
import {
  creatorsLine,
  findTitles,
  itemSummary,
  MEDIA_LABELS,
  STATE_LABELS,
} from "./model";

export default function Browse({
  data,
  mode = "all",
  collection,
  mutate,
  busy,
  newTitle,
  editCollection,
}) {
  const [query, setQuery] = useState("");
  const [kind, setKind] = useState("");
  const [state, setState] = useState("");
  const [sort, setSort] = useState("title");
  const [layout, setLayout] = useState("grid");
  const results = useMemo(
    () =>
      findTitles(data.titles, {
        query,
        kind,
        state,
        sort,
        mode,
        collection: collection?.id ?? null,
      }),
    [data.titles, query, kind, state, sort, mode, collection?.id],
  );
  const heading =
    collection?.name ||
    (mode === "favorites"
      ? "The ones you love"
      : mode === "wishlist"
        ? "On your wishlist"
        : "Your own little universe.");
  const context = collection
    ? "HAND-PICKED COLLECTION"
    : mode === "favorites"
      ? "FAVOURITES"
      : mode === "wishlist"
        ? "SOMETHING TO LOOK FORWARD TO"
        : "BOOKS. FILMS. MUSIC. AND EVERYTHING BETWEEN.";
  return (
    <>
      <div className="catalog-heading">
        <div>
          <p className="lib-kicker">{context}</p>
          <h1>{heading}</h1>
          <p>
            {collection?.description ||
              (mode === "wishlist"
                ? "Keep a place for the discoveries you want to bring home."
                : "A shelf for every story, sound, and world worth keeping.")}
          </p>
        </div>
        <div className="catalog-heading-actions">
          {collection && (
            <Action
              icon={FolderOpen}
              onClick={() => editCollection(collection)}
            >
              Edit collection
            </Action>
          )}
          <Action
            tone="accent"
            icon={Plus}
            onClick={() => newTitle(mode === "wishlist")}
          >
            Add title
          </Action>
        </div>
      </div>
      <div className="media-type-nav" aria-label="Filter by media type">
        <button onClick={() => setKind("")} className={!kind ? "selected" : ""}>
          Everything <span>{data.titles.length}</span>
        </button>
        {Object.entries(data.kinds).map(([key, label]) => {
          const Icon = mediaIcons[key];
          return (
            <button
              className={kind === key ? "selected" : ""}
              key={key}
              onClick={() => setKind(key)}
            >
              <Icon size={16} />
              {label}
              <span>{data.statistics.by_kind[key]}</span>
            </button>
          );
        })}
      </div>
      <div className="catalog-tools">
        <SearchInput value={query} setValue={setQuery} />
        <div className="catalog-sorters">
          <label>
            <span className="visually-hidden">Filter status</span>
            <select value={state} onChange={(e) => setState(e.target.value)}>
              <option value="">All statuses</option>
              {Object.entries(STATE_LABELS).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="visually-hidden">Sort catalog</span>
            <select value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="title">Title A-Z</option>
              <option value="newest">Recently added</option>
              <option value="year">Release year</option>
              <option value="rating">Your rating</option>
            </select>
          </label>
          <div
            className="layout-switch"
            role="group"
            aria-label="Catalog layout"
          >
            <button
              aria-label="Cover grid"
              aria-pressed={layout === "grid"}
              onClick={() => setLayout("grid")}
            >
              <Grid2X2 size={17} />
            </button>
            <button
              aria-label="Compact list"
              aria-pressed={layout === "list"}
              onClick={() => setLayout("list")}
            >
              <List size={17} />
            </button>
          </div>
        </div>
      </div>
      <div className="catalog-result-line" aria-live="polite">
        <span>
          {results.length} {results.length === 1 ? "title" : "titles"}
          {query && ` matching “${query}”`}
        </span>
        {(query || kind || state) && (
          <button
            onClick={() => {
              setQuery("");
              setKind("");
              setState("");
            }}
          >
            Clear filters
          </button>
        )}
      </div>
      {results.length ? (
        layout === "grid" ? (
          <div className="media-grid">
            {results.map((item) => (
              <article className="media-tile" key={item.id}>
                <div className="tile-art">
                  <a
                    href={`#/title/${item.id}`}
                    className="cover-link"
                    tabIndex={-1}
                    aria-hidden="true"
                  >
                    <Cover item={item} />
                  </a>
                  <button
                    className={`tile-favorite ${item.favorite ? "is-favorite" : ""}`}
                    aria-label={`${item.favorite ? "Remove" : "Add"} ${item.title} ${item.favorite ? "from" : "to"} favourites`}
                    aria-pressed={item.favorite}
                    disabled={busy}
                    onClick={() =>
                      mutate(
                        `/titles/${item.id}/flags`,
                        "POST",
                        { name: "favorite", value: !item.favorite },
                        item.favorite
                          ? "Removed from favourites."
                          : "Added to favourites.",
                      )
                    }
                  >
                    <Heart
                      size={15}
                      fill={item.favorite ? "currentColor" : "none"}
                    />
                  </button>
                  {item.wishlist && (
                    <span className="wish-ribbon">
                      <Bookmark size={12} />
                      Wishlist
                    </span>
                  )}
                </div>
                <div className="media-tile-copy">
                  <p className="media-tile-kind">
                    {MEDIA_LABELS[item.kind]}
                    <span>{item.year || "Undated"}</span>
                  </p>
                  <h2>
                    <a href={`#/title/${item.id}`}>{item.title}</a>
                  </h2>
                  <p className="media-creator">{creatorsLine(item)}</p>
                  <div className="media-tile-bottom">
                    <span className={`state-chip ${item.state}`}>
                      {STATE_LABELS[item.state]}
                    </span>
                    {item.rating > 0 && (
                      <span className="tile-rating">
                        <Star size={11} fill="currentColor" />
                        {item.rating}
                      </span>
                    )}
                  </div>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="catalog-list">
            <div className="catalog-list-head">
              <span>Title</span>
              <span>Media</span>
              <span>Status</span>
              <span>Copies</span>
            </div>
            {results.map((item) => {
              const Icon = mediaIcons[item.kind];
              return (
                <a
                  className="catalog-list-row"
                  href={`#/title/${item.id}`}
                  key={item.id}
                >
                  <div>
                    <Icon size={21} />
                    <span>
                      <strong>{item.title}</strong>
                      <small>{creatorsLine(item)}</small>
                    </span>
                  </div>
                  <span>
                    {MEDIA_LABELS[item.kind]} · {item.year || "Undated"}
                  </span>
                  <span className={`state-chip ${item.state}`}>
                    {STATE_LABELS[item.state]}
                  </span>
                  <span>{item.copies.length || "None"}</span>
                </a>
              );
            })}
          </div>
        )
      ) : (
        <Blank
          heading={
            data.titles.length
              ? "No titles on this shelf"
              : "Make room for your favourites"
          }
          action={
            <Action icon={Plus} onClick={() => newTitle(false)}>
              Add a title
            </Action>
          }
        >
          {data.titles.length
            ? "Try another search or filter, or add a title to this collection."
            : "Start with a book, film, series, album, or game."}
        </Blank>
      )}
    </>
  );
}
