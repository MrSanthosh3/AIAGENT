import React from "react";

export default function ModeSelector({ modes, selected, onSelect }) {
  return (
    <div className="mode-selector">
      {modes.map((m) => (
        <button
          key={m.id}
          className={`mode-btn ${selected === m.id ? "active" : ""}`}
          onClick={() => onSelect(m.id)}
        >
          {m.label}
        </button>
      ))}
    </div>
  );
}
