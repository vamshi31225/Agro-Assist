import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

const EMPTY_FORM = {
  name: '',
  category: 'schemes',
  shortDescription: '',
  eligibility: '',
  howToApply: '',
  requiredDocumentsText: '',
  officialSourceUrl: '',
  officialApplicationUrl: '',
  lastVerifiedDate: new Date().toISOString().slice(0, 10),
  isActive: true,
};

export default function AdminGovSupport({ onBack, onAlert }) {
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [search, setSearch] = useState('');

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  async function fetchEntries(cat = categoryFilter, query = search) {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (cat) params.set('category', cat);
      if (query.trim()) params.set('search', query.trim());
      const qs = params.toString() ? `?${params.toString()}` : '';
      const data = await apiRequest(`/api/gov-support/admin/${qs}`);
      setEntries(data.entries || []);
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchEntries(categoryFilter, search);
  }, [categoryFilter]);

  function openAddForm() {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFieldErrors({});
    setShowForm(true);
  }

  function openEditForm(entry) {
    setEditingId(entry.id);
    setForm({
      name: entry.name || '',
      category: entry.category || 'schemes',
      shortDescription: entry.shortDescription || '',
      eligibility: entry.eligibility || '',
      howToApply: entry.howToApply || '',
      requiredDocumentsText: (entry.requiredDocuments || []).join('\n'),
      officialSourceUrl: entry.officialSourceUrl || '',
      officialApplicationUrl: entry.officialApplicationUrl || '',
      lastVerifiedDate: entry.lastVerifiedDate || '',
      isActive: Boolean(entry.isActive),
    });
    setFieldErrors({});
    setShowForm(true);
  }

  async function handleSave(e) {
    e.preventDefault();
    onAlert('', 'error');
    setFieldErrors({});

    const requiredDocuments = form.requiredDocumentsText
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean);

    const payload = {
      name: form.name,
      category: form.category,
      shortDescription: form.shortDescription,
      eligibility: form.eligibility,
      howToApply: form.howToApply,
      requiredDocuments,
      officialSourceUrl: form.officialSourceUrl,
      officialApplicationUrl: form.officialApplicationUrl,
      lastVerifiedDate: form.lastVerifiedDate,
      isActive: form.isActive,
    };

    setSaving(true);
    try {
      if (editingId) {
        await apiRequest(`/api/gov-support/admin/${editingId}/`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
        onAlert('Entry updated successfully.', 'success');
      } else {
        await apiRequest('/api/gov-support/admin/', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        onAlert('Entry added successfully.', 'success');
      }
      setShowForm(false);
      setEditingId(null);
      await fetchEntries();
    } catch (err) {
      if (err.fieldErrors) setFieldErrors(err.fieldErrors);
      onAlert(err.message, 'error');
    } finally {
      setSaving(false);
    }
  }

  async function handleToggleActive(entry) {
    onAlert('', 'error');
    try {
      await apiRequest(`/api/gov-support/admin/${entry.id}/`, {
        method: 'PATCH',
        body: JSON.stringify({ isActive: !entry.isActive }),
      });
      onAlert(
        `${entry.name} marked ${!entry.isActive ? 'Active' : 'Inactive'}.`,
        'success'
      );
      await fetchEntries();
    } catch (err) {
      onAlert(err.message, 'error');
    }
  }

  async function handleDelete(entry) {
    onAlert('', 'error');
    if (!window.confirm(`Delete "${entry.name}"?`)) return;
    try {
      await apiRequest(`/api/gov-support/admin/${entry.id}/`, { method: 'DELETE' });
      onAlert('Entry deleted.', 'success');
      await fetchEntries();
    } catch (err) {
      onAlert(err.message, 'error');
    }
  }

  return (
    <div>
      <div className="page-header-row">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Profile
        </button>
        {!showForm && (
          <button className="btn btn-primary btn-sm" type="button" onClick={openAddForm}>
            + Add New Entry
          </button>
        )}
      </div>

      <div className="dashboard-intro">
        <h2>Manage Government Support</h2>
        <p className="hint">Add and verify official Schemes, Loans, and Subsidies for farmers.</p>
      </div>

      {showForm ? (
        <div className="card">
          <h3>{editingId ? 'Edit Entry' : 'Add New Entry'}</h3>
          <form className="form" onSubmit={handleSave} noValidate>
            <div className="field-grid">
              <div className={`field ${fieldErrors.name ? 'has-error' : ''}`}>
                <label htmlFor="govName">Name</label>
                <input
                  id="govName"
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                />
                {fieldErrors.name && <p className="field-error">{fieldErrors.name}</p>}
              </div>
              <div className={`field ${fieldErrors.category ? 'has-error' : ''}`}>
                <label htmlFor="govCategory">Category</label>
                <select
                  id="govCategory"
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value })}
                >
                  <option value="schemes">Schemes</option>
                  <option value="loans">Loans</option>
                  <option value="subsidies">Subsidies</option>
                </select>
                {fieldErrors.category && <p className="field-error">{fieldErrors.category}</p>}
              </div>
            </div>

            <div className={`field ${fieldErrors.shortDescription ? 'has-error' : ''}`}>
              <label htmlFor="govDesc">Short Description (2–3 lines)</label>
              <textarea
                id="govDesc"
                rows="2"
                value={form.shortDescription}
                onChange={(e) => setForm({ ...form, shortDescription: e.target.value })}
              />
              {fieldErrors.shortDescription && (
                <p className="field-error">{fieldErrors.shortDescription}</p>
              )}
            </div>

            <div className={`field ${fieldErrors.eligibility ? 'has-error' : ''}`}>
              <label htmlFor="govElig">Eligibility</label>
              <textarea
                id="govElig"
                rows="3"
                value={form.eligibility}
                onChange={(e) => setForm({ ...form, eligibility: e.target.value })}
              />
              {fieldErrors.eligibility && <p className="field-error">{fieldErrors.eligibility}</p>}
            </div>

            <div className={`field ${fieldErrors.howToApply ? 'has-error' : ''}`}>
              <label htmlFor="govApply">How to Apply</label>
              <textarea
                id="govApply"
                rows="3"
                value={form.howToApply}
                onChange={(e) => setForm({ ...form, howToApply: e.target.value })}
              />
              {fieldErrors.howToApply && <p className="field-error">{fieldErrors.howToApply}</p>}
            </div>

            <div className={`field ${fieldErrors.requiredDocuments ? 'has-error' : ''}`}>
              <label htmlFor="govDocs">Required Documents (one per line)</label>
              <textarea
                id="govDocs"
                rows="3"
                placeholder={'Aadhaar card\nBank passbook\nLand records'}
                value={form.requiredDocumentsText}
                onChange={(e) => setForm({ ...form, requiredDocumentsText: e.target.value })}
              />
              {fieldErrors.requiredDocuments && (
                <p className="field-error">{fieldErrors.requiredDocuments}</p>
              )}
            </div>

            <div className="field-grid">
              <div className={`field ${fieldErrors.officialSourceUrl ? 'has-error' : ''}`}>
                <label htmlFor="govSrcUrl">Official Source URL</label>
                <input
                  id="govSrcUrl"
                  type="text"
                  placeholder="https://www.myscheme.gov.in/..."
                  value={form.officialSourceUrl}
                  onChange={(e) => setForm({ ...form, officialSourceUrl: e.target.value })}
                />
                {fieldErrors.officialSourceUrl && (
                  <p className="field-error">{fieldErrors.officialSourceUrl}</p>
                )}
              </div>
              <div className={`field ${fieldErrors.officialApplicationUrl ? 'has-error' : ''}`}>
                <label htmlFor="govAppUrl">Official Application URL (optional)</label>
                <input
                  id="govAppUrl"
                  type="text"
                  placeholder="https://..."
                  value={form.officialApplicationUrl}
                  onChange={(e) => setForm({ ...form, officialApplicationUrl: e.target.value })}
                />
                {fieldErrors.officialApplicationUrl && (
                  <p className="field-error">{fieldErrors.officialApplicationUrl}</p>
                )}
              </div>
            </div>

            <div className="field-grid">
              <div className={`field ${fieldErrors.lastVerifiedDate ? 'has-error' : ''}`}>
                <label htmlFor="govVerified">Last Verified Date</label>
                <input
                  id="govVerified"
                  type="date"
                  value={form.lastVerifiedDate}
                  onChange={(e) => setForm({ ...form, lastVerifiedDate: e.target.value })}
                />
                {fieldErrors.lastVerifiedDate && (
                  <p className="field-error">{fieldErrors.lastVerifiedDate}</p>
                )}
              </div>
              <div className="field">
                <label htmlFor="govActive">Status</label>
                <select
                  id="govActive"
                  value={form.isActive ? 'active' : 'inactive'}
                  onChange={(e) => setForm({ ...form, isActive: e.target.value === 'active' })}
                >
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                </select>
              </div>
            </div>

            <div className="equipment-actions">
              <button className="btn btn-primary" type="submit" disabled={saving}>
                {saving ? 'Saving...' : editingId ? 'Save Changes' : 'Add Entry'}
              </button>
              <button
                className="btn btn-outline"
                type="button"
                onClick={() => setShowForm(false)}
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      ) : (
        <>
          <form
            className="gov-search-bar"
            onSubmit={(e) => {
              e.preventDefault();
              fetchEntries(categoryFilter, search);
            }}
          >
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              style={{ maxWidth: 160 }}
            >
              <option value="">All Categories</option>
              <option value="schemes">Schemes</option>
              <option value="loans">Loans</option>
              <option value="subsidies">Subsidies</option>
            </select>
            <input
              type="text"
              placeholder="Search by name..."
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
              <h3>No entries yet</h3>
              <p className="hint" style={{ margin: 0 }}>
                Click &ldquo;+ Add New Entry&rdquo; to add verified schemes, loans, or subsidies.
              </p>
            </div>
          ) : (
            <div className="equipment-list">
              {entries.map((entry) => (
                <div key={entry.id} className="card equipment-card">
                  <div className="equipment-card-top">
                    <div>
                      <h3 className="equipment-card-title">{entry.name}</h3>
                      <p className="equipment-meta">
                        Category: {entry.category} | Verified: {entry.lastVerifiedDate}
                      </p>
                      <p className="equipment-meta">{entry.shortDescription}</p>
                    </div>
                    <span className={`status-pill ${entry.isActive ? 'available' : 'unavailable'}`}>
                      {entry.isActive ? 'Active' : 'Inactive'}
                    </span>
                  </div>

                  <div className="equipment-actions">
                    <button
                      className="btn btn-outline btn-sm"
                      type="button"
                      onClick={() => openEditForm(entry)}
                    >
                      Edit
                    </button>
                    <button
                      className="btn btn-outline btn-sm"
                      type="button"
                      onClick={() => handleToggleActive(entry)}
                    >
                      {entry.isActive ? 'Mark Inactive' : 'Mark Active'}
                    </button>
                    <button
                      className="btn btn-danger-outline btn-sm"
                      type="button"
                      onClick={() => handleDelete(entry)}
                    >
                      Delete
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
