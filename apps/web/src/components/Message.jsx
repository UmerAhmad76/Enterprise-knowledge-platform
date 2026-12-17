import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { fetchChunk, friendlyError } from "../api/client.js";
import FeedbackBar from './FeedbackBar.jsx';

// Ek message: user ka sawal ya assistant ka jawab, citations, meta pills, aur feedback
export default function Message({ msg }) {
  if (msg.role === 'user') {
    return (
      <div className="msg user">
        <div className="bubble-user">{msg.text}</div>
      </div>
    );
  }

  if (msg.error) {
    return (
      <div className="msg bot">
        <div className="bot-card">
          <p className="answer">{msg.error}</p>
        </div>
      </div>
    );
  }

  const { data } = msg;
  const hasInvalidCitations = data.invalid_citation_numbers?.length > 0;

  return (
    <div className="msg bot">
      <div className="bot-card">
        <p className="answer">{data.answer}</p>

        {data.citations?.length > 0 && (
          <div className="cites">
            {data.citations.map((c) => (
              <Citation key={c.number} citation={c} demo={data.demo} />
            ))}
          </div>
        )}

        <div className="meta">
          {data.demo && <span className="pill demo">Demo mode</span>}
          {hasInvalidCitations && (
            <span className="pill warn">Some citations could not be verified</span>
          )}
          {data.model_name && <span className="pill">Model: {data.model_name}</span>}
          {data.prompt_version && <span className="pill">Prompt: {data.prompt_version}</span>}
        </div>

        {data.query_id && <FeedbackBar queryId={data.query_id} />}
      </div>
    </div>
  );
}
function Citation({ citation, demo }) {
  const { token, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const [source, setSource] = useState(null);
  const [error, setError] = useState('');
  async function inspect() {
    if (open) {
      setOpen(false);
      setSource(null);
      return;
    }
    setOpen(true);
    setError('');
    if (demo) {
      setError('Preview citation; no indexed document is connected.');
      return;
    }
    try {
      setSource(await fetchChunk(token, citation.chunk_id));
    } catch (err) {
      if (err.status === 401) signOut();
      else setError(err.status === 404 ? 'This source is no longer available to you.' : friendlyError(err));
    }
  }
  return (
    <div className="citation-item">
      <button className="cite" type="button" onClick={inspect} aria-expanded={open}>
        <b>{citation.number}</b>{citation.title}
      </button>
      {open && <div className="citation-detail" role="status">
        {error || (source ? source.text : 'Loading source…')}
      </div>}
    </div>
  );
}
