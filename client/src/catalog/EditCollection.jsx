import React, { useState } from "react";
import {
  Action,
  InputField,
  Modal,
  Problem,
  SearchInput,
  mediaIcons,
} from "../shared/Elements";
import { collectionDraft, creatorsLine, MEDIA_LABELS } from "./model";

export default function EditCollection({
  collection,
  data,
  mutate,
  busy,
  close,
  saved,
}) {
  const [draft, setDraft] = useState(() => collectionDraft(collection));
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const choices = data.titles.filter((item) =>
    `${item.title} ${item.creators.join(" ")}`
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  async function submit(event) {
    event.preventDefault();
    setError("");
    const result = await mutate(
      collection ? `/collections/${collection.id}` : "/collections",
      collection ? "PUT" : "POST",
      draft,
      "Collection saved.",
      setError,
    );
    if (result) saved(result);
  }
  return (
    <Modal
      heading={
        collection ? "Edit collection" : "A new place for your discoveries"
      }
      close={() => !busy && close()}
      large
    >
      <form onSubmit={submit}>
        <div className="lib-modal-body">
          <Problem message={error} />
          <div className="lib-form-two">
            <InputField label="Collection name">
              <input
                autoFocus
                required
                maxLength={100}
                value={draft.name}
                onChange={(e) =>
                  setDraft((previous) => ({
                    ...previous,
                    name: e.target.value,
                  }))
                }
                placeholder="e.g. Rainy-day favourites"
              />
            </InputField>
            <InputField label="Colour">
              <select
                value={draft.color}
                onChange={(e) =>
                  setDraft((previous) => ({
                    ...previous,
                    color: e.target.value,
                  }))
                }
              >
                {data.palettes.map((palette) => (
                  <option key={palette}>{palette}</option>
                ))}
              </select>
            </InputField>
          </div>
          <InputField label="Description">
            <textarea
              maxLength={1500}
              rows={2}
              value={draft.description}
              onChange={(e) =>
                setDraft((previous) => ({
                  ...previous,
                  description: e.target.value,
                }))
              }
            />
          </InputField>
          <div className="collection-pick-heading">
            <h3>Choose your titles</h3>
            <span>{draft.title_ids.length} selected</span>
          </div>
          <SearchInput
            value={query}
            setValue={setQuery}
            label="Find titles for collection"
            placeholder="Find a title to include…"
          />
          <div className="collection-title-picker">
            {choices.length ? (
              choices.map((item) => {
                const Icon = mediaIcons[item.kind];
                return (
                  <label className="collection-pick-row" key={item.id}>
                    <input
                      type="checkbox"
                      checked={draft.title_ids.includes(item.id)}
                      onChange={(e) =>
                        setDraft((previous) => ({
                          ...previous,
                          title_ids: e.target.checked
                            ? [...previous.title_ids, item.id]
                            : previous.title_ids.filter((id) => id !== item.id),
                        }))
                      }
                    />
                    <Icon size={18} />
                    <span>
                      <strong>{item.title}</strong>
                      <small>{creatorsLine(item)}</small>
                    </span>
                    <span>{MEDIA_LABELS[item.kind]}</span>
                  </label>
                );
              })
            ) : (
              <p className="lib-muted">No titles match that search.</p>
            )}
          </div>
        </div>
        <div className="lib-modal-foot">
          <Action disabled={busy} onClick={close}>
            Cancel
          </Action>
          <Action type="submit" disabled={busy} tone="accent">
            {busy ? "Saving…" : "Save collection"}
          </Action>
        </div>
      </form>
    </Modal>
  );
}
