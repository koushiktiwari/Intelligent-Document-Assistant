import React, { useEffect, useState } from "react";
import Chat from "./Chat";
import DocumentManager from "./components/DocumentManager";
import ErrorBoundary from "./components/ErrorBoundary";
import { api } from "./services/api";
import "./styles.css";

function App() {
  const [view, setView] = useState("dashboard");
  const [documents, setDocuments] = useState([]);
  const [stats, setStats] = useState({
    total_documents: 0,
    total_chunks: 0,
    recent_documents: [],
  });
  const [evaluation, setEvaluation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [dark, setDark] = useState(
    () => localStorage.getItem("theme") === "dark",
  );

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      const [documentData, statsData] = await Promise.all([
        api.listDocuments(),
        api.getStats(),
      ]);
      setDocuments(documentData.documents || []);
      setStats(statsData);
      try {
        const response = await fetch(
          `${import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"}/evaluation/report`,
        );
        if (response.ok) setEvaluation(await response.json());
      } catch {
        setEvaluation(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button
          className="brand"
          onClick={() => setView("dashboard")}
          aria-label="Open dashboard"
        >
          <span className="brand-mark">ID</span>
          <span>
            Intelligent
            <br />
            Document Assistant
          </span>
        </button>
        <nav aria-label="Main navigation">
          <button
            className={view === "dashboard" ? "active" : ""}
            onClick={() => setView("dashboard")}
          >
            ⌂ <span>Dashboard</span>
          </button>
          <button
            className={view === "documents" ? "active" : ""}
            onClick={() => setView("documents")}
          >
            ▧ <span>Documents</span>
          </button>
          <button
            className={view === "chat" ? "active" : ""}
            onClick={() => setView("chat")}
          >
            ◫ <span>AI Chat</span>
          </button>
          <button
            className={view === "evaluation" ? "active" : ""}
            onClick={() => setView("evaluation")}
          >
            ⌁ <span>Evaluation</span>
          </button>
        </nav>
        <button
          className="theme-toggle"
          onClick={() => setDark((current) => !current)}
        >
          {dark ? "☀ Light mode" : "☾ Dark mode"}
        </button>
      </aside>

      <div className="workspace">
        <header className="topbar">
          <div>
            <strong>
              {view === "chat"
                ? "AI Chat"
                : view.charAt(0).toUpperCase() + view.slice(1)}
            </strong>
          </div>
          <span className="health">
            <i /> Local RAG
          </span>
        </header>

        {error && (
          <div className="alert error global-alert" role="alert">
            {error}
          </div>
        )}

        {view === "dashboard" && (
          <main className="dashboard">
            <div className="welcome">
              <p className="eyebrow">Overview</p>
              <h1>Good to see you</h1>
              <p>
                Manage documents and continue asking questions from your
                knowledge base.
              </p>
            </div>
            <div className="metric-grid">
              <article className="metric-card">
                <span>Documents</span>
                <strong>{loading ? "—" : stats.total_documents}</strong>
                <small>Indexed PDFs</small>
              </article>
              <article className="metric-card">
                <span>Indexed chunks</span>
                <strong>{loading ? "—" : stats.total_chunks}</strong>
                <small>Searchable passages</small>
              </article>
              <article className="metric-card">
                <span>Retrieval</span>
                <strong>
                  {evaluation ? `${evaluation.fixed_k ?? 5}@K` : "Ready"}
                </strong>
                <small>
                  {evaluation ? "Latest evaluation" : "Run evaluation"}
                </small>
              </article>
            </div>

            <div className="dashboard-grid">
              <section className="panel recent-panel">
                <div className="section-heading">
                  <div>
                    <p className="eyebrow">Library</p>
                    <h2>Recent documents</h2>
                  </div>
                  <button
                    className="text-button"
                    onClick={() => setView("documents")}
                  >
                    View all
                  </button>
                </div>
                {stats.recent_documents?.length ? (
                  stats.recent_documents.map((document) => (
                    <article className="recent-row" key={document.document_id}>
                      <div className="document-icon">PDF</div>
                      <div>
                        <strong>{document.filename}</strong>
                        <span>{document.indexed_chunk_count} chunks</span>
                      </div>
                      <span className="status-badge">
                        <i />
                        Indexed
                      </span>
                    </article>
                  ))
                ) : (
                  <div className="empty-state compact">
                    <p>No documents indexed yet.</p>
                  </div>
                )}
              </section>

              <section className="panel quick-panel">
                <p className="eyebrow">Quick access</p>
                <h2>Ask your documents</h2>
                <p>Use grounded retrieval and verified source citations.</p>
                <button
                  className="primary-button"
                  onClick={() => setView("chat")}
                >
                  Open AI chat →
                </button>
              </section>
            </div>
          </main>
        )}

        {view === "documents" && (
          <main className="page-container">
            <DocumentManager documents={documents} onChanged={refresh} />
          </main>
        )}
        <ErrorBoundary>
          <div hidden={view !== "chat"}>
            <Chat documents={documents} />
          </div>
        </ErrorBoundary>
        {view === "evaluation" && (
          <main className="page-container">
            <section className="panel evaluation-panel">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">Retrieval quality</p>
                  <h2>Evaluation summary</h2>
                </div>
              </div>
              {evaluation ? (
                <>
                  <div className="metric-grid evaluation-metrics">
                    <article className="metric-card">
                      <span>Precision@{evaluation.fixed_k}</span>
                      <strong>
                        {(evaluation.aggregate.precision_at_k * 100).toFixed(1)}
                        %
                      </strong>
                    </article>
                    <article className="metric-card">
                      <span>Recall@{evaluation.fixed_k}</span>
                      <strong>
                        {(evaluation.aggregate.recall_at_k * 100).toFixed(1)}%
                      </strong>
                    </article>
                    <article className="metric-card">
                      <span>F1@{evaluation.fixed_k}</span>
                      <strong>
                        {(evaluation.aggregate.f1_at_k * 100).toFixed(1)}%
                      </strong>
                    </article>
                    <article className="metric-card">
                      <span>MRR</span>
                      <strong>
                        {(evaluation.aggregate.reciprocal_rank * 100).toFixed(
                          1,
                        )}
                        %
                      </strong>
                    </article>
                    <article className="metric-card">
                      <span>Latency</span>
                      <strong>
                        {evaluation.aggregate.latency_ms.toFixed(1)} ms
                      </strong>
                    </article>
                    {evaluation.unanswerable_questions > 0 && (
                      <article className="metric-card">
                        <span>Abstention</span>
                        <strong>
                          {(
                            (evaluation.aggregate.abstention_accuracy || 0) *
                            100
                          ).toFixed(1)}
                          %
                        </strong>
                      </article>
                    )}
                  </div>
                  <h3>Question results</h3>
                  {evaluation.questions?.map((item, index) => (
                    <article className="evaluation-row" key={index}>
                      <strong>{item.question}</strong>
                      <span>
                        Precision {item.precision_at_k.toFixed(2)} · Recall{" "}
                        {item.recall_at_k.toFixed(2)} ·{" "}
                        {item.latency_ms.toFixed(1)} ms
                      </span>
                    </article>
                  ))}
                </>
              ) : (
                <div className="empty-state">
                  <h3>No evaluation report yet</h3>
                  <p>
                    Run <code>python -m evaluation.evaluate_retrieval</code>,
                    then refresh this page.
                  </p>
                </div>
              )}
            </section>
          </main>
        )}
      </div>
    </div>
  );
}

export default App;
