import React, { useEffect, useState } from "react";
import { Clock3, FolderOpen, MapPin, Pencil, Plus, Trash2 } from "lucide-react";
import { request } from "../shared/transport";
import {
  Action,
  Blank,
  Busy,
  Confirmation,
  Problem,
  SearchInput,
  mediaIcons,
} from "../shared/Elements";
import Cover from "./Cover";
import { displayDate, MEDIA_LABELS } from "./model";

export function CollectionIndex({ data, edit, mutate, busy }) {
  const [removing, setRemoving] = useState(null);
  return (
    <>
      <div className="catalog-heading">
        <div>
          <p className="lib-kicker">A PLACE FOR EVERYTHING YOU LOVE</p>
          <h1>Your collections</h1>
          <p>
            Put your own connections between books, screens, sounds, and games.
          </p>
        </div>
        <Action icon={Plus} tone="accent" onClick={() => edit({})}>
          New collection
        </Action>
      </div>
      {data.collections.length ? (
        <div className="collections-grid">
          {data.collections.map((collection) => {
            const items = collection.title_ids
              .map((id) => data.titles.find((i) => i.id === id))
              .filter(Boolean);
            return (
              <article className="collection-card" key={collection.id}>
                <a
                  href={`#/collection/${collection.id}`}
                  className={`collection-preview palette-${collection.color}`}
                  aria-label={`Open ${collection.name}`}
                >
                  <div>
                    {items.slice(0, 3).map((item) => (
                      <Cover item={item} key={item.id} />
                    ))}
                    {!items.length && <FolderOpen size={44} strokeWidth={1} />}
                  </div>
                </a>
                <div className="collection-card-copy">
                  <a href={`#/collection/${collection.id}`}>
                    <h2>{collection.name}</h2>
                  </a>
                  <p>
                    {collection.description ||
                      "A collection from your library."}
                  </p>
                  <div>
                    <span>
                      {collection.size}{" "}
                      {collection.size === 1 ? "title" : "titles"}
                    </span>
                    <Action
                      icon={Pencil}
                      tone="quiet icon"
                      aria-label={`Edit ${collection.name}`}
                      onClick={() => edit(collection)}
                    />
                    <Action
                      icon={Trash2}
                      tone="quiet icon"
                      aria-label={`Delete ${collection.name}`}
                      onClick={() => setRemoving(collection)}
                    />
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <Blank
          icon={FolderOpen}
          heading="Give your discoveries a home"
          action={
            <Action icon={Plus} onClick={() => edit({})}>
              Create collection
            </Action>
          }
        >
          Group titles however you like. One title can belong to several
          collections.
        </Blank>
      )}
      {removing && (
        <Confirmation
          heading="Remove this collection?"
          busy={busy}
          close={() => setRemoving(null)}
          confirm={async () => {
            if (
              await mutate(
                `/collections/${removing.id}`,
                "DELETE",
                {},
                "Collection removed.",
              )
            )
              setRemoving(null);
          }}
        >
          “{removing.name}” will be removed. All of its titles and owned copies
          stay in the library.
        </Confirmation>
      )}
    </>
  );
}

export function CopyShelves({ data }) {
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("");
  const copies = data.titles.flatMap((title) =>
    title.copies.map((copy) => ({ ...copy, title, kind: title.kind })),
  );
  const locations = [
    ...new Set(copies.map((copy) => copy.location || "Unassigned")),
  ].sort();
  const filtered = copies.filter(
    (copy) =>
      (!location || (copy.location || "Unassigned") === location) &&
      `${copy.title.title} ${copy.location} ${copy.format}`
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  return (
    <>
      <div className="catalog-heading">
        <div>
          <p className="lib-kicker">THE PHYSICAL AND DIGITAL SHELVES</p>
          <h1>What you own</h1>
          <p>{copies.length} copies, each with a place of its own.</p>
        </div>
      </div>
      <div className="catalog-tools">
        <SearchInput
          value={query}
          setValue={setQuery}
          placeholder="Find a title, format, or location…"
          label="Search owned copies"
        />
        <label>
          <span className="visually-hidden">Copy location</span>
          <select
            value={location}
            onChange={(e) => setLocation(e.target.value)}
          >
            <option value="">All locations</option>
            {locations.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </label>
      </div>
      {filtered.length ? (
        <div className="copy-shelves-table">
          <table>
            <thead>
              <tr>
                <th>Title</th>
                <th>Format</th>
                <th>Location</th>
                <th>Condition</th>
                <th>Acquired</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((copy) => {
                const Icon = mediaIcons[copy.kind];
                return (
                  <tr key={copy.id}>
                    <td>
                      <a href={`#/title/${copy.title_id}`}>
                        <Icon size={16} />
                        <span>{copy.title.title}</span>
                      </a>
                    </td>
                    <td>{copy.format}</td>
                    <td>{copy.location || "Unassigned"}</td>
                    <td>{copy.condition}</td>
                    <td>{displayDate(copy.acquired_on)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ) : (
        <Blank icon={MapPin} heading="No copies here">
          Add copies from a title's detail page, or try another location.
        </Blank>
      )}
    </>
  );
}

export function Activity({ revision }) {
  const [events, setEvents] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    request("/activity")
      .then((rows) => {
        if (active) setEvents(rows);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [revision]);
  return (
    <>
      <div className="catalog-heading">
        <div>
          <p className="lib-kicker">THE LIFE OF YOUR LIBRARY</p>
          <h1>Recently on your shelves</h1>
          <p>A record of additions, edits, copy changes, and status updates.</p>
        </div>
      </div>
      <Problem message={error} />
      {events === null && !error ? (
        <Busy text="Loading recent activity…" />
      ) : events?.length ? (
        <ol className="activity-feed">
          {events.map((event) => (
            <li key={event.id}>
              <span className="activity-symbol">
                <Clock3 size={17} />
              </span>
              <div>
                {event.title_id ? (
                  <a href={`#/title/${event.title_id}`}>{event.title}</a>
                ) : (
                  <strong>{event.title}</strong>
                )}
                <p>{event.description}</p>
              </div>
              <time dateTime={event.recorded_at}>
                {new Date(event.recorded_at).toLocaleString("en", {
                  day: "numeric",
                  month: "short",
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </time>
            </li>
          ))}
        </ol>
      ) : (
        <Blank icon={Clock3} heading="A fresh page">
          Your catalog changes appear here as you use the library.
        </Blank>
      )}
    </>
  );
}
