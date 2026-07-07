import React, { useRef, useState } from "react";

export default function ImageUploader({ preview, onSelect, onClear }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  const handleFile = (file) => {
    if (!file || !file.type.startsWith("image/")) return;
    const reader = new FileReader();
    reader.onload = (e) => onSelect(file, e.target.result);
    reader.readAsDataURL(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files[0];
    handleFile(file);
  };

  return (
    <div className="image-uploader">
      {preview ? (
        <div className="image-preview-box">
          <img src={preview} alt="Uploaded" className="image-preview" />
          <button className="clear-image-btn" onClick={onClear}>✕ Remove</button>
        </div>
      ) : (
        <div
          className={`drop-zone ${dragging ? "dragging" : ""}`}
          onClick={() => inputRef.current.click()}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
        >
          <span className="drop-icon">🖼️</span>
          <p className="drop-text">Drop an image here or <span className="drop-link">click to upload</span></p>
          <p className="drop-hint">PNG, JPG, WEBP supported</p>
        </div>
      )}
      <input
        ref={inputRef}
        type="file"
        accept="image/*"
        style={{ display: "none" }}
        onChange={(e) => handleFile(e.target.files[0])}
      />
    </div>
  );
}
