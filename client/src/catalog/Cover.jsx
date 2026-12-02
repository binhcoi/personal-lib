import React from "react";
import { mediaIcons } from "../shared/Elements";
import { MEDIA_LABELS } from "./model";

export default function Cover({ item, large = false }) {
  const Icon = mediaIcons[item.kind];
  const label = MEDIA_LABELS[item.kind];
  return (
    <div
      className={`media-cover ${item.kind} palette-${item.palette} ${large ? "large-cover" : ""}`}
      role="img"
      aria-label={`${label} placeholder cover for ${item.title}`}
    >
      {item.kind === "book" && <div className="cover-spine" />}
      <div className="cover-type">
        <Icon size={13} strokeWidth={1.7} aria-hidden="true" />
        <span>{label}</span>
      </div>
      <div className="cover-title">{item.title}</div>
      <div className="cover-art" aria-hidden="true">
        <Icon className="cover-symbol" strokeWidth={1.3} />
        {item.kind === "series" && (
          <div className="episode-markers">
            <span />
            <span />
            <span />
          </div>
        )}
      </div>
      <div className="cover-credit">
        {item.creators[0] || "Independent collection"}
      </div>
      {item.kind === "series" && (
        <div className="cover-series-label">
          {item.details.seasons
            ? `${item.details.seasons} ${item.details.seasons === 1 ? "SEASON" : "SEASONS"}`
            : "SERIES COLLECTION"}
        </div>
      )}
      {item.kind === "game" && (
        <div className="cover-platform">
          {item.details.platform || "GAME LIBRARY"}
        </div>
      )}
    </div>
  );
}
