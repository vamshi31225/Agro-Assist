import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

const CATEGORIES = [
  { key: 'schemes', label: 'Schemes', desc: 'Government agriculture schemes' },
  { key: 'loans', label: 'Loans', desc: 'Crop & farm loan support' },
  { key: 'subsidies', label: 'Subsidies', desc: 'Equipment & input subsidies' },
];

function CategoryIcon({ categoryKey }) {
  if (categoryKey === 'schemes') {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M3 21h18" />
        <path d="M5 21V9" />
        <path d="M9 21V9" />
        <path d="M15 21V9" />
        <path d="M19 21V9" />
        <path d="M2 9h20L12 3 2 9Z" />
      </svg>
    );
  }
  if (categoryKey === 'loans') {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M6 4h11" />
        <path d="M6 9h11" />
        <path d="m6 14 7 7" />
        <path d="M6 14h4a4 4 0 0 0 0-8" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 2v20" />
      <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
    </svg>
  );
}

export default function GovSupportPage({ onBack, onAlert }) {
  const [category, setCategory] = useState('schemes');
  const [search, setSearch] = useState('');
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedEntry, setSelectedEntry] = useState(null);

  async function fetchEntries(cat, query) {
    setLoading(true);
    try {
      const params = new URLSearchParams({ category: cat });
      if (query.trim()) params.set('search', query.trim());
      const data = await apiRequest(`/api/gov-support/?${params.toString()}`);
      setEntries(data.entries || []);
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchEntries(category, search);
  }, [category]);

  function handleSearchSubmit(e) {
    e.preventDefault();
    fetchEntries(category, search);
  }

  if (selectedEntry) {
    const applyUrl = selectedEntry.officialApplicationUrl || selectedEntry.officialSourceUrl;
    return (
      <div className="card">
        <div className="module-topbar">
          <button
            className="btn btn-outline btn-sm"
            type="button"
            onClick={() => setSelectedEntry(null)}
          >
            &larr; Back to {CATEGORIES.find((c) => c.key === category)?.label || 'List'}
          </button>
        </div>

        <h2>{selectedEntry.name}</h2>
        <p className="hint">{selectedEntry.shortDescription}</p>

        <div className="gov-detail-sections">
          <div className="gov-detail-block">
            <h3>1. Name</h3>
            <p>{selectedEntry.name}</p>
          </div>

          <div className="gov-detail-block">
            <h3>2. Eligibility</h3>
            <p>{selectedEntry.eligibility}</p>
          </div>

          <div className="gov-detail-block">
            <h3>3. How to Apply</h3>
            <p>{selectedEntry.howToApply}</p>
            {applyUrl && (
              <a
                href={applyUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-primary btn-sm"
                style={{ marginTop: 10 }}
              >
                Open Official Website
              </a>
            )}
          </div>

          <div className="gov-detail-block">
            <h3>4. Required Documents</h3>
            <ul className="gov-doc-list">
              {(selectedEntry.requiredDocuments || []).map((doc, idx) => (
                <li key={idx}>{doc}</li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header-row">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Dashboard
        </button>
      </div>

      <div className="dashboard-intro">
        <h2>Government Schemes, Loans &amp; Subsidies</h2>
        <p className="hint">Choose a section below to view verified government support.</p>
      </div>

      {/* Three Clear Category Buttons */}
      <div className="gov-cat-grid" role="tablist" aria-label="Government Support Categories">
        {CATEGORIES.map((cat) => {
          const active = category === cat.key;
          return (
            <button
              key={cat.key}
              type="button"
              role="tab"
              aria-selected={active}
              className={`gov-cat-btn ${active ? 'active' : ''}`}
              onClick={() => {
                setCategory(cat.key);
                setSelectedEntry(null);
              }}
            >
              <span className="gov-cat-icon" aria-hidden="true">
                <CategoryIcon categoryKey={cat.key} />
              </span>
              <span className="gov-cat-label">{cat.label}</span>
            </button>
          );
        })}
      </div>

      {/* Simple Search within Category */}
      <form className="gov-search-bar" onSubmit={handleSearchSubmit}>
        <input
          type="text"
          placeholder={`Search ${CATEGORIES.find((c) => c.key === category)?.label.toLowerCase()} by name...`}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button className="btn btn-primary btn-sm" type="submit">
          Search
        </button>
      </form>

      {loading ? (
        <div className="card">
          <p className="hint" style={{ margin: 0 }}>Loading entries...</p>
        </div>
      ) : entries.length === 0 ? (
        <div className="card">
          <h3>No entries available</h3>
          <p className="hint" style={{ margin: 0 }}>
            No active {category} found right now.
          </p>
        </div>
      ) : (
        <div className="equipment-list">
          {entries.map((entry) => (
            <div key={entry.id} className="card equipment-card">
              <div>
                <h3 className="equipment-card-title">{entry.name}</h3>
                <p className="equipment-meta">{entry.shortDescription}</p>
              </div>
              <div className="equipment-actions">
                <button
                  className="btn btn-primary btn-sm"
                  type="button"
                  onClick={() => setSelectedEntry(entry)}
                >
                  View Details
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
