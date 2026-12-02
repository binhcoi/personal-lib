import React from "react";
import { mediaIcons } from "../shared/Elements";

export default function Cover({ item, large = false }) {
  const Icon = mediaIcons[item.kind];
  return (
    <div
      className={`media-cover ${item.kind} palette-${item.palette} ${large ? "large-cover" : ""}`}
      role="img"
      aria-label={`Illustrated placeholder cover for ${item.title}`}
    >
      <div className="cover-spine" />
      <div className="cover-art" aria-hidden="true">
        <span className="art-orbit" />
        <span className="art-circle" />
        <span className="art-line first" />
        <span className="art-line second" />
        <span className="art-line third" />
        <span className="art-block" />
      </div>
      <div className="cover-type">
        <Icon size={12} strokeWidth={1.5} />
        <span>
          {item.kind === "music"
            ? "DEMO RECORDS"
            : item.kind === "game"
              ? "DEMO EDITION"
              : "DEMO COLLECTION"}
        </span>
      </div>
      <div className="cover-title">{item.title}</div>
      <div className="cover-credit">
        {item.creators[0] || "Independent collection"}
      </div>
      {item.kind === "series" && (
        <div className="cover-series-label">THE COMPLETE COLLECTION</div>
      )}
      {item.kind === "game" && (
        <div className="cover-platform">
          {item.details.platform || "GAME LIBRARY"}
        </div>
      )}
      {item.kind === "music" && (
        <span className="record-edge" aria-hidden="true" />
      )}
    </div>
  );
}
