import React, { useRef, useState } from "react";
import { api } from "../services/api";

export default function DocumentManager({ documents, onChanged }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  async function upload(file) {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Please select a PDF file.");
      return;
    }
    setError("");
    setUploading(true);
    setProgress(0);
    try {
      await api.uploadDocument(file, setProgress);
      await onChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
      setProgress(0);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  async function remove(document) {
    if (
      !window.confirm(
        `Delete “${document.filename}” and all its indexed chunks?`,
      )
    )
      return;
    try {
      await api.deleteDocument(document.document_id);
      await onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="panel documents-panel">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Knowledge base</p>
          <h2>Documents</h2>
        </div>
        <button
          className="secondary-button"
          onClick={() => inputRef.current?.click()}
          disabled={uploading}
        >
          Browse PDF
        </button>
      </div>

      <div
        className={`dropzone ${dragging ? "dragging" : ""}`}
        onDragEnter={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragOver={(event) => event.preventDefault()}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          upload(event.dataTransfer.files[0]);
        }}
        onClick={() => !uploading && inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === " ")
            inputRef.current?.click();
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          hidden
          onChange={(event) => upload(event.target.files[0])}
        />
        <span className="upload-icon" aria-hidden="true">
          ↑
        </span>
        <strong>
          {uploading
            ? `Indexing PDF… ${progress}%`
            : "Drop a PDF here or browse"}
        </strong>
        <small>Maximum 15 MB · PDF only</small>
        {uploading && (
          <div className="progress-track">
            <span style={{ width: `${progress}%` }} />
          </div>
        )}
      </div>

      {error && (
        <div className="alert error" role="alert">
          {error}
        </div>
      )}

      {documents.length === 0 ? (
        <div className="empty-state">
          <h3>No documents yet</h3>
          <p>Upload a PDF to begin building your searchable knowledge base.</p>
        </div>
      ) : (
        <div className="document-list">
          {documents.map((document) => (
            <article className="document-row" key={document.document_id}>
              <div className="document-icon">PDF</div>
              <div className="document-info">
                <strong>{document.filename}</strong>
                <span>
                  {document.total_pages || "—"} pages ·{" "}
                  {document.indexed_chunk_count} chunks
                </span>
              </div>
              <span className="status-badge">
                <i />
                Indexed
              </span>
              <button
                className="icon-button danger"
                aria-label={`Delete ${document.filename}`}
                onClick={() => remove(document)}
              >
                Delete
              </button>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
