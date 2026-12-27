const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(
      data.detail || data.message || "The request could not be completed.",
    );
  }
  return data;
}

export const api = {
  getStats: () => request("/documents/stats"),
  listDocuments: () => request("/documents"),
  uploadDocument: (file, onProgress) => {
    const form = new FormData();
    form.append("file", file);

    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${API_URL}/upload`);
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      };
      xhr.onreadystatechange = () => {
        if (xhr.readyState !== XMLHttpRequest.DONE) return;
        try {
          const data = JSON.parse(xhr.responseText || "{}");
          if (xhr.status >= 200 && xhr.status < 300) resolve(data);
          else reject(new Error(data.detail || "Upload failed."));
        } catch {
          reject(new Error("Upload failed."));
        }
      };
      xhr.onerror = () =>
        reject(new Error("Upload failed because the server is unavailable."));
      xhr.send(form);
    });
  },
  deleteDocument: (documentId) =>
    request(`/documents/${encodeURIComponent(documentId)}`, {
      method: "DELETE",
    }),
  retrieveContext: (
    question,
    topK = 5,
    maxDistance = 0.8,
    documentId = null,
  ) =>
    request("/retrieve-context", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        top_k: topK,
        max_distance: maxDistance,
        document_id: documentId,
      }),
    }),
};
