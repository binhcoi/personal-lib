import React, { useState } from "react";
import { Check, Heart, Save, Star } from "lucide-react";
import { Action, InputField, Modal, Problem } from "../shared/Elements";
import Cover from "./Cover";
import { DETAIL_LABELS, STATE_LABELS, titleDraft } from "./model";

export default function EditTitle({
  item,
  wishlist,
  data,
  close,
  mutate,
  busy,
  saved,
}) {
  const [draft, setDraft] = useState(() => titleDraft(item, wishlist));
  const [creators, setCreators] = useState(item?.creators.join(", ") || "");
  const [tags, setTags] = useState(item?.tags.join(", ") || "");
  const [collectionIds, setCollectionIds] = useState(
    item?.collections.map((c) => c.id) || [],
  );
  const [error, setError] = useState("");
  const [dirty, setDirty] = useState(false);
  function change(key, value) {
    setDraft((previous) => ({ ...previous, [key]: value }));
    setDirty(true);
  }
  function changeKind(kind) {
    const allowed = data.fields[kind];
    const details = Object.fromEntries(
      Object.entries(draft.details).filter(([key]) => key in allowed),
    );
    setDraft((previous) => ({ ...previous, kind, details }));
    setDirty(true);
  }
  function leave() {
    if (
      !busy &&
      (!dirty || window.confirm("Discard your unsaved title changes?"))
    )
      close();
  }
  async function submit(event) {
    event.preventDefault();
    setError("");
    const result = await mutate(
      item ? `/titles/${item.id}` : "/titles",
      item ? "PUT" : "POST",
      {
        ...draft,
        creators: creators
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        tags: tags
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        collection_ids: collectionIds,
      },
      item ? "Title updated." : "Added to your library.",
      setError,
    );
    if (result) saved(result);
  }
  const preview = {
    ...draft,
    title: draft.title || "Your next discovery",
    creators: creators ? [creators.split(",")[0]] : ["Your collection"],
  };
  return (
    <Modal
      heading={item ? "Edit title" : "Add something worth keeping"}
      close={leave}
      large
    >
      <form onSubmit={submit}>
        <div className="title-editor-layout">
          <div className="title-editor-preview">
            <Cover item={preview} large />
            <p>Local placeholder artwork</p>
            <fieldset className="lib-palette">
              <legend>Cover palette</legend>
              <div>
                {data.palettes.map((palette) => (
                  <label
                    className={`palette-swatch palette-${palette}`}
                    key={palette}
                  >
                    <input
                      type="radio"
                      name="palette"
                      checked={draft.palette === palette}
                      onChange={() => change("palette", palette)}
                    />
                    <span className="visually-hidden">{palette}</span>
                  </label>
                ))}
              </div>
            </fieldset>
            <label className="lib-check">
              <input
                type="checkbox"
                checked={draft.favorite}
                onChange={(e) => change("favorite", e.target.checked)}
              />
              <Heart size={15} />
              Save as a favourite
            </label>
            <label className="lib-check">
              <input
                type="checkbox"
                checked={draft.wishlist}
                onChange={(e) => change("wishlist", e.target.checked)}
              />
              On my wishlist
            </label>
          </div>
          <div className="title-editor-fields">
            <Problem message={error} />
            <div className="lib-form-two">
              <InputField label="Media type">
                <select
                  value={draft.kind}
                  onChange={(e) => changeKind(e.target.value)}
                >
                  {Object.entries(data.kinds).map(([key, value]) => (
                    <option key={key} value={key}>
                      {value}
                    </option>
                  ))}
                </select>
              </InputField>
              <InputField label="Year">
                <input
                  type="number"
                  min="1"
                  max="2200"
                  value={draft.year ?? ""}
                  onChange={(e) => change("year", e.target.value)}
                  placeholder="Optional"
                />
              </InputField>
            </div>
            <InputField label="Title">
              <input
                autoFocus
                required
                maxLength={200}
                value={draft.title}
                onChange={(e) => change("title", e.target.value)}
                placeholder="Title of the book, film, series, or game…"
              />
            </InputField>
            <InputField label="Subtitle">
              <input
                maxLength={250}
                value={draft.subtitle}
                onChange={(e) => change("subtitle", e.target.value)}
              />
            </InputField>
            <InputField label="Creators" note="Separate names with commas.">
              <input
                maxLength={1200}
                value={creators}
                onChange={(e) => {
                  setCreators(e.target.value);
                  setDirty(true);
                }}
                placeholder="Author, director, studio, or developer"
              />
            </InputField>
            <div className="lib-form-two">
              <InputField label="Status">
                <select
                  value={draft.state}
                  onChange={(e) => change("state", e.target.value)}
                >
                  {Object.entries(STATE_LABELS).map(([key, value]) => (
                    <option key={key} value={key}>
                      {value}
                    </option>
                  ))}
                </select>
              </InputField>
              <InputField label="Your rating">
                <select
                  value={draft.rating}
                  onChange={(e) => change("rating", Number(e.target.value))}
                >
                  <option value={0}>Not rated</option>
                  {[1, 2, 3, 4, 5].map((value) => (
                    <option key={value} value={value}>
                      {value} {value === 1 ? "star" : "stars"}
                    </option>
                  ))}
                </select>
              </InputField>
            </div>
            <InputField label="Tags" note="Separate tags with commas.">
              <input
                maxLength={2000}
                value={tags}
                onChange={(e) => {
                  setTags(e.target.value);
                  setDirty(true);
                }}
                placeholder="fiction, favourites, weekend"
              />
            </InputField>
            <div className="metadata-editor">
              <h3>Media details</h3>
              <div className="lib-form-two">
                {Object.entries(data.fields[draft.kind]).map(([key, type]) => (
                  <InputField key={key} label={DETAIL_LABELS[key]}>
                    <input
                      type={type === "number" ? "number" : "text"}
                      min={type === "number" ? 1 : undefined}
                      max={type === "number" ? 100000 : undefined}
                      maxLength={type === "text" ? 150 : undefined}
                      value={draft.details[key] ?? ""}
                      onChange={(e) =>
                        change("details", {
                          ...draft.details,
                          [key]: e.target.value,
                        })
                      }
                    />
                  </InputField>
                ))}
              </div>
            </div>
            <InputField label="Summary">
              <textarea
                maxLength={5000}
                rows={3}
                value={draft.summary}
                onChange={(e) => change("summary", e.target.value)}
              />
            </InputField>
            <InputField label="Your notes">
              <textarea
                maxLength={10000}
                rows={3}
                value={draft.notes}
                onChange={(e) => change("notes", e.target.value)}
              />
            </InputField>
            {data.collections.length > 0 && (
              <fieldset className="collection-choice">
                <legend>Collections</legend>
                {data.collections.map((collection) => (
                  <label className="lib-check" key={collection.id}>
                    <input
                      type="checkbox"
                      checked={collectionIds.includes(collection.id)}
                      onChange={(e) => {
                        setCollectionIds((previous) =>
                          e.target.checked
                            ? [...previous, collection.id]
                            : previous.filter((id) => id !== collection.id),
                        );
                        setDirty(true);
                      }}
                    />
                    <span
                      className={`collection-color palette-${collection.color}`}
                    />
                    {collection.name}
                  </label>
                ))}
              </fieldset>
            )}
          </div>
        </div>
        <div className="lib-modal-foot">
          <Action onClick={leave} disabled={busy}>
            Cancel
          </Action>
          <Action type="submit" tone="accent" icon={Save} disabled={busy}>
            {busy ? "Saving…" : "Save title"}
          </Action>
        </div>
      </form>
    </Modal>
  );
}
