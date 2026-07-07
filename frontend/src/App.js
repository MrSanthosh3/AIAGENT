import React, { useState, useRef, useEffect, useCallback } from "react";
import "./App.css";
import ModeSelector from "./components/ModeSelector";
import OutputDisplay from "./components/OutputDisplay";

const MODES = [
  { id: "STORYBOOK MODE",      label: "Storybook"      },
  { id: "COMIC MODE",          label: "Comic"          },
  { id: "PODCAST MODE",        label: "Podcast"        },
  { id: "EXPLAINER MODE",      label: "Explainer"      },
  { id: "SOCIAL MEDIA MODE",   label: "Social Media"   },
  { id: "STORYBOARD MODE",     label: "Storyboard"     },
  { id: "PRESENTATION MODE",   label: "Presentation"   },
  { id: "ADVENTURE GAME MODE", label: "Adventure Game" },
];

const API = "http://localhost:5000";
const ACCEPTED = ["image/png", "image/jpeg", "image/jpg", "image/webp"];

// Modes that automatically generate AI images alongside text
const IMAGE_MODES = new Set([
  "STORYBOOK MODE",
  "COMIC MODE",
  "SOCIAL MEDIA MODE",
  "STORYBOARD MODE",
]);

// Modes that support TTS narration
const VOICE_MODES = new Set([
  "PODCAST MODE",
  "EXPLAINER MODE",
  "ADVENTURE GAME MODE",
  "STORYBOOK MODE",
]);

// Modes that generate video
const VIDEO_MODES = new Set([
  "STORYBOOK MODE",
  "COMIC MODE",
  "STORYBOARD MODE",
  "ADVENTURE GAME MODE",
]);

// Read a File → { file, preview } promise
function readFile(file) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = (e) => resolve({ file, preview: e.target.result, id: `${file.name}-${Date.now()}-${Math.random()}` });
    reader.readAsDataURL(file);
  });
}

export default function App() {
  const [prompt,      setPrompt]      = useState("");
  const [mode,        setMode]        = useState(MODES[0].id);
  const [result,      setResult]      = useState("");
  const [images,      setImages]      = useState([]); // AI-generated output images
  const [audioUrl,    setAudioUrl]    = useState(""); // TTS audio data URL
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioError,  setAudioError]  = useState("");
  const [videoUrl,    setVideoUrl]    = useState("");
  const [videoLoading, setVideoLoading] = useState(false);
  const [videoError,  setVideoError]  = useState("");
  const [loading,     setLoading]     = useState(false);
  const [loadingMsg,  setLoadingMsg]  = useState("");
  const [error,       setError]       = useState("");
  // Multi-attachment state: [{ id, file, preview }]
  const [attachments, setAttachments] = useState([]);
  const [dragOver,    setDragOver]    = useState(false);

  // ── Voice recording state ──────────────────────────────────────────────────
  const [micState,    setMicState]    = useState("idle"); // idle | recording | transcribing
  const [micError,    setMicError]    = useState("");
  const mediaRecorderRef = useRef(null);
  const audioChunksRef   = useRef([]);
  const recordTimerRef   = useRef(null);

  const textareaRef  = useRef(null);
  const fileInputRef = useRef(null);
  const wrapperRef   = useRef(null);
  const imagesRef    = useRef([]);

  // Keep imagesRef in sync so the async video block can read final image URLs
  useEffect(() => { imagesRef.current = images; }, [images]);

  // Derived: use image API if any attachment present
  const useImage = attachments.length > 0;
  // Backend only accepts one image — use the first attachment
  const imageFile = attachments[0]?.file || null;

  // ── Auto-resize textarea ──────────────────────────────────────────────────
  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, 200) + "px";
  }, [prompt]);

  // ── Add attachments (dedup by name+size) ─────────────────────────────────
  const addFiles = useCallback(async (fileList) => {
    const valid = Array.from(fileList).filter(f => ACCEPTED.includes(f.type));
    if (!valid.length) return;
    const read = await Promise.all(valid.map(readFile));
    setAttachments(prev => {
      const existingKeys = new Set(prev.map(a => `${a.file.name}-${a.file.size}`));
      const fresh = read.filter(a => !existingKeys.has(`${a.file.name}-${a.file.size}`));
      return [...prev, ...fresh];
    });
  }, []);

  const removeAttachment = (id) => setAttachments(prev => prev.filter(a => a.id !== id));
  const clearAttachments = () => setAttachments([]);

  // ── File picker ───────────────────────────────────────────────────────────
  const handleFileInput = (e) => {
    if (e.target.files?.length) addFiles(e.target.files);
    e.target.value = "";
  };

  // ── Drag & Drop ───────────────────────────────────────────────────────────
  const handleDragOver  = (e) => { e.preventDefault(); setDragOver(true);  };
  const handleDragLeave = (e) => {
    // Only clear when leaving the wrapper entirely
    if (!wrapperRef.current?.contains(e.relatedTarget)) setDragOver(false);
  };
  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files?.length) addFiles(e.dataTransfer.files);
  };

  // ── Voice recording ───────────────────────────────────────────────────────────
  const stopRecording = useCallback(() => {
    clearTimeout(recordTimerRef.current);
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
  }, []);

  const handleMicClick = useCallback(async () => {
    setMicError("");

    // ─ Stop if already recording ─
    if (micState === "recording") {
      stopRecording();
      return;
    }

    // ─ Request mic permission ─
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setMicError("Microphone access denied. Please allow microphone permission.");
      return;
    }

    // ─ Start recording ─
    audioChunksRef.current = [];
    const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : MediaRecorder.isTypeSupported("audio/webm")
      ? "audio/webm"
      : "audio/ogg";

    const recorder = new MediaRecorder(stream, { mimeType });
    mediaRecorderRef.current = recorder;

    recorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) audioChunksRef.current.push(e.data);
    };

    recorder.onstop = async () => {
      // Stop all mic tracks
      stream.getTracks().forEach(t => t.stop());
      setMicState("transcribing");

      const blob = new Blob(audioChunksRef.current, { type: mimeType });
      if (blob.size < 1000) {
        setMicError("Recording was too short. Please speak clearly and try again.");
        setMicState("idle");
        return;
      }

      const fd = new FormData();
      fd.append("audio", blob, "recording.webm");

      try {
        const res = await fetch(`${API}/transcribe`, { method: "POST", body: fd });
        const data = await res.json();
        if (!res.ok || data.error) {
          setMicError(data.error || "Transcription failed. Please try again.");
        } else {
          setPrompt(prev => (prev ? prev + " " : "") + data.text);
        }
      } catch {
        setMicError("Could not reach backend. Make sure Flask is running.");
      } finally {
        setMicState("idle");
      }
    };

    recorder.start(250); // collect chunks every 250ms
    setMicState("recording");

    // Auto-stop after 60 seconds
    recordTimerRef.current = setTimeout(() => stopRecording(), 60000);
  }, [micState, stopRecording]);

  // ── Paste from clipboard ──────────────────────────────────────────────────
  const handlePaste = useCallback((e) => {
    const items = Array.from(e.clipboardData?.items || []);
    const imageItems = items.filter(item => ACCEPTED.includes(item.type));
    if (!imageItems.length) return;
    e.preventDefault();
    const files = imageItems.map(item => item.getAsFile()).filter(Boolean);
    if (files.length) addFiles(files);
  }, [addFiles]);

  // ── AI image fetcher (unchanged) ─────────────────────────────────────────
  const fetchOneImage = async (p, index) => {
    try {
      const r = await fetch(`${API}/image`, {
        method:  "POST",
        headers: { "Content-Type": "application/json" },
        body:    JSON.stringify({ prompt: p }),
      });
      const data = await r.json();
      setImages(prev => {
        const next = [...prev];
        next[index] = { prompt: p, url: data.url || null, source: data.source || null, loading: false };
        return next;
      });
    } catch {
      setImages(prev => {
        const next = [...prev];
        next[index] = { prompt: p, url: null, source: null, loading: false };
        return next;
      });
    }
  };

  // ── Generate ──────────────────────────────────────────────────────────────
  const handleGenerate = async () => {
    if (!prompt.trim()) return;
    setLoading(true);
    setError("");
    setResult("");
    setImages([]);
    setAudioUrl("");
    setAudioLoading(false);
    setAudioError("");
    setVideoUrl("");
    setVideoLoading(false);
    setVideoError("");
    setLoadingMsg("Generating content...");

    try {
      let res;
      if (useImage) {
        const fd = new FormData();
        fd.append("prompt", prompt);
        fd.append("mode",   mode);
        if (imageFile) fd.append("image", imageFile);
        res = await fetch(`${API}/generate-with-image`, { method: "POST", body: fd });
      } else {
        res = await fetch(`${API}/generate`, {
          method:  "POST",
          headers: { "Content-Type": "application/json" },
          body:    JSON.stringify({ prompt, mode }),
        });
      }

      if (!res.ok) {
        const e = await res.json().catch(() => ({}));
        throw new Error(e.error || `Server error ${res.status}`);
      }

      const data = await res.json();
      if (data.error) throw new Error(data.error);

      const resultText = data.result || "";
      setResult(resultText);

      const prompts = data.prompts || [];
      if (IMAGE_MODES.has(mode) && prompts.length > 0) {
        setImages(prompts.map(p => ({ prompt: p, url: null, source: null, loading: true })));
        setLoadingMsg("Generating AI images...");
        await Promise.all(prompts.map((p, i) => fetchOneImage(p, i)));
      }

      // TTS: non-blocking, only for voice modes
      if (VOICE_MODES.has(mode) && resultText) {
        const currentMode = mode; // capture before any async state change
        setAudioLoading(true);
        fetch(`${API}/tts`, {
          method:  "POST",
          headers: { "Content-Type": "application/json" },
          body:    JSON.stringify({ text: resultText, mode: currentMode }),
        })
          .then(r => r.json())
          .then(d => {
            if (d.audio_url) {
              // Local Kokoro: file URL served by Flask
              setAudioUrl(`${API}${d.audio_url}`);
            } else if (d.audio) {
              // Legacy: base64 data URL
              setAudioUrl(d.audio);
            } else {
              setAudioError(d.error || "Audio generation failed");
            }
          })
          .catch(err => {
            setAudioError("Audio generation failed: " + (err.message || "network error"));
          })
          .finally(() => setAudioLoading(false));
      }

      // Video: wait for all images to finish, then stitch into MP4
      if (VIDEO_MODES.has(mode) && IMAGE_MODES.has(mode) && (data.prompts || []).length > 0) {
        const currentMode = mode;
        const expectedCount = (data.prompts || []).length;
        setVideoLoading(true);

        const waitForImages = (expected, maxWait = 60000) =>
          new Promise(resolve => {
            const start = Date.now();
            const check = () => {
              const urls = imagesRef.current.map(img => img.url).filter(Boolean);
              if (urls.length >= expected || Date.now() - start > maxWait) resolve(urls);
              else setTimeout(check, 500);
            };
            check();
          });

        waitForImages(expectedCount).then(validUrls => {
          if (!validUrls.length) {
            setVideoError("No images available to generate video");
            setVideoLoading(false);
            return;
          }
          fetch(`${API}/video`, {
            method:  "POST",
            headers: { "Content-Type": "application/json" },
            body:    JSON.stringify({ images: validUrls, mode: currentMode }),
          })
            .then(r => r.json())
            .then(d => {
              if (d.video_url) setVideoUrl(`${API}${d.video_url}`);
              else setVideoError(d.error || "Video generation failed");
            })
            .catch(err => setVideoError("Video generation failed: " + (err.message || "network error")))
            .finally(() => setVideoLoading(false));
        });
      }
    } catch (err) {
      setError(
        err.message === "Failed to fetch"
          ? "Cannot reach backend. Make sure Flask is running on http://localhost:5000"
          : err.message || "Something went wrong."
      );
    } finally {
      setLoading(false);
      setLoadingMsg("");
      setPrompt("");
      clearAttachments();
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleGenerate();
    }
  };

  const canSend = (prompt.trim() || attachments.length > 0) && !loading && micState === "idle";
  const doneCount = images.filter(i => i.url).length;

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-logo">
          <span className="logo-icon">✦</span>
          <h1>Gemini Verse</h1>
        </div>
      </header>

      <main className="app-main">
        <ModeSelector modes={MODES} selected={mode} onSelect={setMode} />

        {error && <div className="error-box"><span className="error-icon">⚠</span>{error}</div>}
        {micError && <div className="error-box mic-error"><span className="error-icon">⚠</span>{micError}</div>}

        {result && (
          <OutputDisplay
            content={result}
            mode={mode}
            images={images}
            doneCount={doneCount}
            audioUrl={audioUrl}
            audioLoading={audioLoading}
            audioError={audioError}
            videoUrl={videoUrl}
            videoLoading={videoLoading}
            videoError={videoError}
          />
        )}
      </main>

      {/* ── Fixed bottom chat input ── */}
      <div
        ref={wrapperRef}
        className={`chat-input-wrapper${dragOver ? " drag-over" : ""}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        {/* Drag overlay hint */}
        {dragOver && (
          <div className="drag-overlay">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#10a37f" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <rect x="3" y="3" width="18" height="18" rx="2"/>
              <circle cx="8.5" cy="8.5" r="1.5"/>
              <polyline points="21 15 16 10 5 21"/>
            </svg>
            <span>Drop image to attach</span>
          </div>
        )}

        {/* Attachment strip */}
        {attachments.length > 0 && (
          <div className="attachment-strip">
            {attachments.map(att => (
              <div key={att.id} className="attachment-thumb-wrap">
                <img src={att.preview} alt="attachment" className="attachment-thumb" />
                <button
                  className="attachment-remove"
                  onClick={() => removeAttachment(att.id)}
                  title="Remove"
                >
                  <svg width="10" height="10" viewBox="0 0 12 12" fill="none">
                    <path d="M1 1l10 10M11 1L1 11" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
                  </svg>
                </button>
                {attachments.indexOf(att) === 0 && attachments.length > 1 && (
                  <span className="attachment-primary-badge">main</span>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Input bar */}
        <div className="chat-input-bar">
          {/* + Attach button */}
          <button
            className="chat-icon-btn attach-btn"
            onClick={() => fileInputRef.current.click()}
            title="Attach image (PNG, JPG, WEBP)"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <line x1="12" y1="5" x2="12" y2="19"/>
              <line x1="5" y1="12" x2="19" y2="12"/>
            </svg>
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="image/png,image/jpeg,image/jpg,image/webp"
            multiple
            style={{ display: "none" }}
            onChange={handleFileInput}
          />

          {/* Textarea — paste handler lives here */}
          <textarea
            ref={textareaRef}
            className="chat-textarea"
            placeholder={attachments.length ? "Add a message or just send the image…" : "Message Gemini Verse…"}
            value={prompt}
            onChange={e => setPrompt(e.target.value)}
            onKeyDown={handleKeyDown}
            onPaste={handlePaste}
            rows={1}
          />

          {/* Mic button */}
          <button
            className={`chat-icon-btn mic-btn${micState === "recording" ? " mic-recording" : ""}${micState === "transcribing" ? " mic-transcribing" : ""}`}
            onClick={handleMicClick}
            disabled={micState === "transcribing" || loading}
            title={micState === "recording" ? "Stop recording" : micState === "transcribing" ? "Transcribing…" : "Voice input"}
          >
            {micState === "transcribing" ? (
              <span className="spinner" />
            ) : micState === "recording" ? (
              <>
                <span className="mic-rec-dot" />
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="9" y="2" width="6" height="11" rx="3"/>
                  <path d="M5 10a7 7 0 0014 0"/>
                  <line x1="12" y1="19" x2="12" y2="22"/>
                  <line x1="9" y1="22" x2="15" y2="22"/>
                </svg>
              </>
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="9" y="2" width="6" height="11" rx="3"/>
                <path d="M5 10a7 7 0 0014 0"/>
                <line x1="12" y1="19" x2="12" y2="22"/>
                <line x1="9" y1="22" x2="15" y2="22"/>
              </svg>
            )}
          </button>

          {/* Send button */}
          <button
            className={`chat-send-btn${canSend ? " active" : ""}`}
            onClick={handleGenerate}
            disabled={!canSend}
            title="Send"
          >
            {loading ? (
              <span className="spinner" />
            ) : (
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <line x1="12" y1="19" x2="12" y2="5"/>
                <polyline points="5 12 12 5 19 12"/>
              </svg>
            )}
          </button>
        </div>

        {/* Loading status */}
        {loading && loadingMsg && (
          <div className="loading-status">
            <span className="loading-dot"/><span className="loading-dot"/><span className="loading-dot"/>
            <span className="loading-text">{loadingMsg}</span>
          </div>
        )}
      </div>
    </div>
  );
}
