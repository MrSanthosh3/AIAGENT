import React, { useState } from "react";

function renderInline(text) {
  return text.split(/(\*\*[^*]+\*\*)/g).map((p, i) =>
    /^\*\*[^*]+\*\*$/.test(p) ? <strong key={i}>{p.slice(2, -2)}</strong> : p
  );
}

const SECTION_MAP = {
  "🟢": "section-simple",    "🔢": "section-steps",
  "🌍": "section-examples",  "💡": "section-insights",
  "📖": "section-story",     "📄": "section-story",
  "📝": "section-story",     "👥": "section-chars",
  "🎬": "section-scene",     "🎥": "section-scene",
  "💥": "section-comic",     "🖼️": "section-comic",
  "🧠": "section-explainer", "📱": "section-social",
  "🪝": "section-social",    "🎯": "section-social",
  "#️⃣": "section-social",   "🎙️": "section-podcast",
  "📊": "section-slides",    "🖥️": "section-slides",
  "🎮": "section-game",      "⚔️": "section-game",
  "🔀": "section-choice",    "🧙": "section-game",
};

function getSectionClass(line) {
  for (const [emoji, cls] of Object.entries(SECTION_MAP)) {
    if (line.includes(emoji)) return cls;
  }
  return null;
}

function ImageCard({ imgData, index }) {
  const [loaded,   setLoaded]   = useState(false);
  const [err,      setErr]      = useState(false);
  const [expanded, setExpanded] = useState(false);

  const { prompt: promptText = "", url, source, loading: isLoading } = imgData || {};

  return (
    <div className="image-card">
      <div className="image-card-header">
        <span className="image-card-num">Visual {index + 1}</span>
        <span className="image-card-source">
          {isLoading ? "Generating..." : source === "flux" ? "FLUX.1 AI" : "Image"}
        </span>
      </div>

      <p className="image-card-prompt" onClick={() => setExpanded(v => !v)}>
        {expanded ? promptText : promptText.slice(0, 100) + (promptText.length > 100 ? "..." : "")}
      </p>

      <div className="image-card-img-wrap">
        {/* Show shimmer while loading */}
        {(isLoading || (!loaded && url && !err)) && (
          <div className="image-skeleton"><div className="skeleton-shimmer" /></div>
        )}

        {/* Show image once url is available */}
        {url && !err && (
          <img
            src={url}
            alt={`Visual ${index + 1}`}
            className="image-card-img"
            style={{ display: loaded ? "block" : "none" }}
            onLoad={() => setLoaded(true)}
            onError={() => setErr(true)}
          />
        )}

        {/* Show placeholder only if not loading and no url */}
        {!isLoading && !url && !err && (
          <div className="image-card-placeholder">
            <span><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#444" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg></span>
            <p>Image generation failed</p>
          </div>
        )}

        {err && (
          <div className="image-card-placeholder">
            <span><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#444" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg></span>
            <p>Image failed to load</p>
          </div>
        )}
      </div>
    </div>
  );
}

function parseContent(text, images) {
  const lines = text.split("\n");
  const out   = [];
  let key     = 0;
  let section = null;
  let imgIdx  = 0;

  for (const line of lines) {
    const t = line.trim();
    if (!t) { out.push(<div key={key++} className="spacer" />); continue; }

    if (t.startsWith("IMAGE_PROMPT:")) {
      const imgData = images[imgIdx] || { prompt: t.slice("IMAGE_PROMPT:".length).trim(), url: null, source: null, loading: false };
      out.push(<ImageCard key={key++} imgData={imgData} index={imgIdx} />);
      imgIdx++;
      continue;
    }

    if (/^#\s/.test(t)) {
      out.push(<h1 key={key++} className="out-title">{renderInline(t.replace(/^#\s/, ""))}</h1>);
      continue;
    }

    if (/^##\s/.test(t)) {
      const content = t.replace(/^##\s/, "");
      const cls     = getSectionClass(content);
      section       = cls;
      out.push(
        <div key={key++} className={`section-heading ${cls || ""}`}>
          <h2>{renderInline(content)}</h2>
        </div>
      );
      continue;
    }

    if (/^###\s/.test(t)) {
      out.push(<h3 key={key++} className="out-h3">{renderInline(t.replace(/^###\s/, ""))}</h3>);
      continue;
    }

    if (/^Step\s\d+:/i.test(t)) {
      const m = t.match(/^(Step\s\d+:)\s*(.*)/i);
      const [title, ...body] = m[2].split("—");
      out.push(
        <div key={key++} className="step-card">
          <span className="step-label">{m[1]}</span>
          {title && <span className="step-title">{renderInline(title.trim())}</span>}
          {body.length > 0 && <p className="step-body">{renderInline(body.join("—").trim())}</p>}
        </div>
      );
      continue;
    }

    if (/^Example\s\d+:/i.test(t)) {
      const m = t.match(/^(Example\s\d+:)\s*(.*)/i);
      const [title, ...body] = m[2].split("—");
      out.push(
        <div key={key++} className="example-card">
          <span className="example-label">{m[1]}</span>
          {title && <span className="example-title">{renderInline(title.trim())}</span>}
          {body.length > 0 && <p className="example-body">{renderInline(body.join("—").trim())}</p>}
        </div>
      );
      continue;
    }

    if (/^(Narration|Scene Description|Camera Shot|Panel Description|Dialogue|Visual Description|Speaker Notes|Bullet Points):/i.test(t)) {
      const ci = t.indexOf(":");
      out.push(
        <div key={key++} className="field-row">
          <span className="field-label">{t.slice(0, ci)}:</span>
          <span className="field-value">{renderInline(t.slice(ci + 1).trim())}</span>
        </div>
      );
      continue;
    }

    if (/^[-•*]\s/.test(t)) {
      out.push(
        <div key={key++} className={`bullet-item ${section || ""}`}>
          <span className="bullet-dot">◆</span>
          <span>{renderInline(t.replace(/^[-•*]\s/, ""))}</span>
        </div>
      );
      continue;
    }

    if (/^\d+\.\s/.test(t)) {
      out.push(<div key={key++} className="numbered-item"><span>{renderInline(t)}</span></div>);
      continue;
    }

    if (/^\*\*(.+)\*\*$/.test(t)) {
      out.push(<p key={key++} className="out-bold">{t.replace(/\*\*/g, "")}</p>);
      continue;
    }

    out.push(<p key={key++} className="out-p">{renderInline(t)}</p>);
  }

  return out;
}

export default function OutputDisplay({ content, mode, images = [], doneCount = 0, audioUrl = "", audioLoading = false, audioError = "", videoUrl = "", videoLoading = false, videoError = "" }) {
  return (
    <div className="output-container">
      <div className="output-header">
        <div className="output-header-left">
          <span className="output-mode-tag">{mode}</span>
          {images.length > 0 && (
            <span className="image-count-badge">
              {doneCount}/{images.length} images
            </span>
          )}
        </div>
        <button className="copy-btn" onClick={() => navigator.clipboard.writeText(content)}>
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{marginRight:'4px',verticalAlign:'middle'}}><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/></svg>
          Copy
        </button>
      </div>
      <div className="output-body">{parseContent(content, images)}</div>

      {(audioLoading || audioUrl || audioError) && (
        <div className="audio-player-wrap">
          <div className="audio-player-header">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="audio-player-icon">
              <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
              <path d="M15.54 8.46a5 5 0 010 7.07"/>
              <path d="M19.07 4.93a10 10 0 010 14.14"/>
            </svg>
            <span className="audio-player-label">AI Narration</span>
            {audioLoading && !audioUrl && (
              <span className="audio-generating-badge">
                <span className="spinner audio-spinner" />
                Generating audio…
              </span>
            )}
          </div>

          {audioLoading && !audioUrl && !audioError && (
            <div className="audio-skeleton"><div className="audio-skeleton-shimmer" /></div>
          )}

          {audioUrl && (
            <audio
              className="audio-element"
              controls
              preload="metadata"
              src={audioUrl}
            />
          )}

          {audioError && !audioUrl && (
            <div className="audio-error">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{flexShrink:0}}>
                <circle cx="12" cy="12" r="10"/>
                <line x1="12" y1="8" x2="12" y2="12"/>
                <line x1="12" y1="16" x2="12.01" y2="16"/>
              </svg>
              {audioError}
            </div>
          )}
        </div>
      )}

      {(videoLoading || videoUrl || videoError) && (
        <div className="video-player-wrap">
          <div className="video-player-header">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="video-player-icon">
              <polygon points="23 7 16 12 23 17 23 7"/>
              <rect x="1" y="5" width="15" height="14" rx="2"/>
            </svg>
            <span className="video-player-label">AI Video</span>
            {videoLoading && !videoUrl && (
              <span className="video-generating-badge">
                <span className="spinner video-spinner" />
                Generating video…
              </span>
            )}
          </div>

          {videoLoading && !videoUrl && !videoError && (
            <div className="video-skeleton"><div className="video-skeleton-shimmer" /></div>
          )}

          {videoUrl && (
            <video
              key={videoUrl}
              className="video-element"
              controls
              preload="metadata"
              src={videoUrl}
            />
          )}

          {videoError && !videoUrl && (
            <div className="video-error">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{flexShrink:0}}>
                <circle cx="12" cy="12" r="10"/>
                <line x1="12" y1="8" x2="12" y2="12"/>
                <line x1="12" y1="16" x2="12.01" y2="16"/>
              </svg>
              {videoError}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
