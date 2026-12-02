import React, { useState } from "react";
import {
  ArrowLeft,
  Bookmark,
  CalendarDays,
  Heart,
  MapPin,
  Package,
  Pencil,
  Plus,
  Star,
  Trash2,
} from "lucide-react";
import {
  Action,
  Confirmation,
  InputField,
  Modal,
  Problem,
  mediaIcons,
} from "../shared/Elements";
import Cover from "./Cover";
import {
  copyDraft,
  creatorsLine,
  DETAIL_LABELS,
  displayDate,
  itemSummary,
  MEDIA_LABELS,
  STATE_LABELS,
} from "./model";

function CopyEditor({ title, copy, data, mutate, busy, close }) {
  const [draft, setDraft] = useState(() =>
    copyDraft(copy, data.formats[title.kind]),
  );
  const [error, setError] = useState("");
  function change(key, value) {
    setDraft((previous) => ({ ...previous, [key]: value }));
  }
  async function submit(event) {
    event.preventDefault();
    setError("");
    if (
      await mutate(
        `/titles/${title.id}/copies${copy ? `/${copy.id}` : ""}`,
        copy ? "PUT" : "POST",
        draft,
        copy ? "Copy updated." : "Copy added.",
        setError,
      )
    )
      close();
  }
  return (
    <Modal
      heading={copy ? "Edit owned copy" : "Add an owned copy"}
      close={() => !busy && close()}
    >
      <form onSubmit={submit}>
        <div className="lib-modal-body">
          <p className="copy-title-context">{title.title}</p>
          <div className="lib-form-two">
            <InputField label="Format">
              <select
                value={draft.format}
                onChange={(e) => change("format", e.target.value)}
              >
                {data.formats[title.kind].map((format) => (
                  <option key={format}>{format}</option>
                ))}
              </select>
            </InputField>
            <InputField label="Condition">
              <select
                value={draft.condition}
                onChange={(e) => change("condition", e.target.value)}
              >
                {data.conditions.map((condition) => (
                  <option key={condition}>{condition}</option>
                ))}
              </select>
            </InputField>
          </div>
          <InputField label="Location">
            <input
              autoFocus
              maxLength={150}
              value={draft.location}
              onChange={(e) => change("location", e.target.value)}
              placeholder="e.g. Shelf A or Digital library"
            />
          </InputField>
          <InputField label="Acquired date (optional)">
            <input
              type="date"
              value={draft.acquired_on || ""}
              onChange={(e) => change("acquired_on", e.target.value)}
            />
          </InputField>
          <InputField
            label="Local reference (optional)"
            note="A file path or personal identifier. References are stored as text and are not opened automatically."
          >
            <input
              maxLength={1000}
              value={draft.reference}
              onChange={(e) => change("reference", e.target.value)}
              placeholder="e.g. media/fictional-film.mp4"
            />
          </InputField>
          <InputField label="Copy note">
            <textarea
              maxLength={2000}
              rows={3}
              value={draft.note}
              onChange={(e) => change("note", e.target.value)}
            />
          </InputField>
          <Problem message={error} />
        </div>
        <div className="lib-modal-foot">
          <Action disabled={busy} onClick={close}>
            Cancel
          </Action>
          <Action type="submit" disabled={busy} tone="accent">
            {busy ? "Saving…" : "Save copy"}
          </Action>
        </div>
      </form>
    </Modal>
  );
}

export default function TitlePage({
  item,
  data,
  mutate,
  busy,
  edit,
  navigate,
}) {
  const [copyEditor, setCopyEditor] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [removeCopy, setRemoveCopy] = useState(null);
  const [activeTab, setActiveTab] = useState("overview");
  const Icon = mediaIcons[item.kind];
  async function rate(rating) {
    await mutate(
      `/titles/${item.id}`,
      "PUT",
      { ...item, rating: item.rating === rating ? 0 : rating },
      "Rating saved.",
    );
  }
  return (
    <>
      <div className="title-page-top">
        <a href="#/library" className="lib-back">
          <ArrowLeft size={16} />
          Your library
        </a>
        <div className="title-page-actions">
          <Action icon={Pencil} onClick={() => edit(item)}>
            Edit details
          </Action>
          <Action
            icon={Trash2}
            tone="quiet"
            aria-label="Remove title"
            onClick={() => setDeleting(true)}
          />
        </div>
      </div>
      <section className="title-feature">
        <div className="title-cover-display">
          <Cover item={item} large />
        </div>
        <div className="title-feature-copy">
          <p className="lib-kicker">
            <Icon size={14} />
            {MEDIA_LABELS[item.kind]}
            <span>·</span>
            {item.year || "Year not recorded"}
          </p>
          <h1>{item.title}</h1>
          {item.subtitle && <p className="title-subtitle">{item.subtitle}</p>}
          <p className="title-creators">{creatorsLine(item)}</p>
          <div className="title-key-facts">
            <span>{itemSummary(item)}</span>
            <span>
              {item.copies.length}{" "}
              {item.copies.length === 1 ? "owned copy" : "owned copies"}
            </span>
            {item.wishlist && (
              <span>
                <Bookmark size={13} />
                Wishlist
              </span>
            )}
          </div>
          <div className="title-summary-preview">{item.summary}</div>
          <div className="title-status-controls">
            <InputField label="In your library">
              <select
                value={item.state}
                disabled={busy}
                onChange={(e) =>
                  mutate(
                    `/titles/${item.id}/state`,
                    "POST",
                    { state: e.target.value },
                    "Status updated.",
                  )
                }
              >
                {Object.entries(STATE_LABELS).map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </InputField>
            <div className="rating-control">
              <span>Your rating</span>
              <div role="group" aria-label="Your rating">
                {[1, 2, 3, 4, 5].map((value) => (
                  <button
                    key={value}
                    disabled={busy}
                    aria-label={`Rate ${value} ${value === 1 ? "star" : "stars"}`}
                    aria-pressed={item.rating === value}
                    onClick={() => rate(value)}
                  >
                    <Star
                      size={22}
                      fill={value <= item.rating ? "currentColor" : "none"}
                    />
                  </button>
                ))}
              </div>
            </div>
          </div>
          <div className="title-feature-buttons">
            <Action
              icon={Heart}
              disabled={busy}
              aria-pressed={item.favorite}
              onClick={() =>
                mutate(
                  `/titles/${item.id}/flags`,
                  "POST",
                  { name: "favorite", value: !item.favorite },
                  "Favourites updated.",
                )
              }
            >
              {item.favorite ? "A favourite" : "Add to favourites"}
            </Action>
            <Action
              icon={Bookmark}
              disabled={busy}
              aria-pressed={item.wishlist}
              onClick={() =>
                mutate(
                  `/titles/${item.id}/flags`,
                  "POST",
                  { name: "wishlist", value: !item.wishlist },
                  "Wishlist updated.",
                )
              }
            >
              {item.wishlist ? "On wishlist" : "Add to wishlist"}
            </Action>
          </div>
        </div>
      </section>
      <div
        className="title-content-tabs"
        role="tablist"
        aria-label="Title information"
      >
        {[
          { key: "overview", label: "Overview" },
          { key: "copies", label: `Owned copies (${item.copies.length})` },
          { key: "notes", label: "Your notes" },
        ].map((tab) => (
          <button
            type="button"
            key={tab.key}
            role="tab"
            id={`title-tab-${tab.key}`}
            aria-controls={`title-panel-${tab.key}`}
            aria-selected={activeTab === tab.key}
            className={activeTab === tab.key ? "active" : ""}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>
      {activeTab === "overview" && (
        <div
          className="title-overview"
          id="title-panel-overview"
          role="tabpanel"
          aria-labelledby="title-tab-overview"
        >
          <section>
            <h2>About this title</h2>
            <p className="long-description">
              {item.summary || "No summary recorded."}
            </p>
            {item.tags.length > 0 && (
              <div className="lib-tags">
                {item.tags.map((tag) => (
                  <span key={tag}>{tag}</span>
                ))}
              </div>
            )}
            <h3>On your shelves</h3>
            {item.collections.length ? (
              <div className="title-collections">
                {item.collections.map((collection) => (
                  <a href={`#/collection/${collection.id}`} key={collection.id}>
                    <span
                      className={`collection-color palette-${collection.color}`}
                    />
                    {collection.name}
                  </a>
                ))}
              </div>
            ) : (
              <p className="lib-muted">This title is not in a collection.</p>
            )}
          </section>
          <aside className="metadata-panel">
            <h2>Details</h2>
            <dl>
              <div>
                <dt>Media type</dt>
                <dd>{MEDIA_LABELS[item.kind]}</dd>
              </div>
              <div>
                <dt>Year</dt>
                <dd>{item.year || "Not recorded"}</dd>
              </div>
              {Object.entries(item.details).map(([key, value]) => (
                <div key={key}>
                  <dt>{DETAIL_LABELS[key]}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
              <div>
                <dt>Added</dt>
                <dd>{displayDate(item.added_at)}</dd>
              </div>
            </dl>
          </aside>
        </div>
      )}
      {activeTab === "copies" && (
        <section
          className="owned-copies"
          id="title-panel-copies"
          role="tabpanel"
          aria-labelledby="title-tab-copies"
        >
          <div className="lib-section-heading">
            <div>
              <h2>The copies you own</h2>
              <p>Keep formats, locations, and copy-specific notes together.</p>
            </div>
            <Action icon={Plus} tone="accent" onClick={() => setCopyEditor({})}>
              Add copy
            </Action>
          </div>
          {item.copies.length ? (
            <div className="copy-grid">
              {item.copies.map((copy) => (
                <article className="copy-card" key={copy.id}>
                  <div className="copy-card-head">
                    <Package size={20} />
                    <h3>{copy.format}</h3>
                    <span>{copy.condition}</span>
                  </div>
                  <p>
                    <MapPin size={15} />
                    {copy.location || "Location not assigned"}
                  </p>
                  <p>
                    <CalendarDays size={15} />
                    {copy.acquired_on
                      ? `Acquired ${displayDate(copy.acquired_on)}`
                      : "Acquisition date not recorded"}
                  </p>
                  {copy.reference && (
                    <code className="copy-reference">{copy.reference}</code>
                  )}
                  {copy.note && <p className="copy-note">{copy.note}</p>}
                  <div className="copy-actions">
                    <Action
                      icon={Pencil}
                      tone="quiet"
                      onClick={() => setCopyEditor(copy)}
                    >
                      Edit copy
                    </Action>
                    <Action
                      icon={Trash2}
                      tone="quiet"
                      aria-label={`Remove ${copy.format} copy`}
                      onClick={() => setRemoveCopy(copy)}
                    />
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="no-copies">
              <Package size={28} />
              <p>
                No copies recorded. Add a physical format or a digital
                reference.
              </p>
              <Action icon={Plus} onClick={() => setCopyEditor({})}>
                Add your first copy
              </Action>
            </div>
          )}
        </section>
      )}
      {activeTab === "notes" && (
        <section
          className="title-notes"
          id="title-panel-notes"
          role="tabpanel"
          aria-labelledby="title-tab-notes"
        >
          <div className="lib-section-heading">
            <h2>Your notes</h2>
            <Action icon={Pencil} onClick={() => edit(item)}>
              Edit notes
            </Action>
          </div>
          <p>{item.notes || "No notes recorded for this title."}</p>
        </section>
      )}
      {copyEditor && (
        <CopyEditor
          title={item}
          copy={copyEditor.id ? copyEditor : null}
          data={data}
          mutate={mutate}
          busy={busy}
          close={() => setCopyEditor(null)}
        />
      )}
      {deleting && (
        <Confirmation
          heading="Remove this title?"
          busy={busy}
          close={() => setDeleting(false)}
          confirm={async () => {
            if (
              await mutate(`/titles/${item.id}`, "DELETE", {}, "Title removed.")
            )
              navigate("/library");
          }}
        >
          Remove “{item.title}” and its {item.copies.length} owned copies? It
          will also leave its collections.
        </Confirmation>
      )}
      {removeCopy && (
        <Confirmation
          heading="Remove this copy?"
          busy={busy}
          close={() => setRemoveCopy(null)}
          confirm={async () => {
            if (
              await mutate(
                `/copies/${removeCopy.id}`,
                "DELETE",
                {},
                "Copy removed.",
              )
            )
              setRemoveCopy(null);
          }}
        >
          Remove the {removeCopy.format} copy? The title and its other copies
          stay in your library.
        </Confirmation>
      )}
    </>
  );
}
