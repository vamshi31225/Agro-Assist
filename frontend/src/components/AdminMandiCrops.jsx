import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

export default function AdminMandiCrops({ onBack, onAlert }) {
  const [crops, setCrops] = useState([]);
  const [loading, setLoading] = useState(true);

  const [newCropName, setNewCropName] = useState('');
  const [adding, setAdding] = useState(false);
  const [addError, setAddError] = useState('');

  const [editingId, setEditingId] = useState(null);
  const [editingName, setEditingName] = useState('');
  const [savingId, setSavingId] = useState(null);
  const [editError, setEditError] = useState('');

  async function fetchCrops() {
    setLoading(true);
    try {
      const data = await apiRequest('/api/mandi/admin/crops/');
      setCrops(data.crops || []);
    } catch (err) {
      onAlert(err.message || 'Could not load crops.', 'error');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCrops();
  }, []);

  async function handleAddCrop(e) {
    e.preventDefault();
    onAlert('', 'error');
    setAddError('');
    const trimmed = newCropName.trim();
    if (!trimmed) {
      setAddError('Please enter a crop name.');
      return;
    }

    setAdding(true);
    try {
      await apiRequest('/api/mandi/admin/crops/', {
        method: 'POST',
        body: JSON.stringify({ name: trimmed, isActive: true }),
      });
      setNewCropName('');
      onAlert('Crop added successfully.', 'success');
      await fetchCrops();
    } catch (err) {
      const msg = err.fieldErrors?.name || err.message || 'Could not add crop.';
      setAddError(msg);
      onAlert(msg, 'error');
    } finally {
      setAdding(false);
    }
  }

  function startEdit(crop) {
    setEditingId(crop.id);
    setEditingName(crop.name);
    setEditError('');
  }

  function cancelEdit() {
    setEditingId(null);
    setEditingName('');
    setEditError('');
  }

  async function handleSaveEdit(cropId) {
    onAlert('', 'error');
    setEditError('');
    const trimmed = editingName.trim();
    if (!trimmed) {
      setEditError('Please enter a crop name.');
      return;
    }

    setSavingId(cropId);
    try {
      await apiRequest(`/api/mandi/admin/crops/${cropId}/`, {
        method: 'PATCH',
        body: JSON.stringify({ name: trimmed }),
      });
      cancelEdit();
      onAlert('Crop updated successfully.', 'success');
      await fetchCrops();
    } catch (err) {
      const msg = err.fieldErrors?.name || err.message || 'Could not update crop.';
      setEditError(msg);
      onAlert(msg, 'error');
    } finally {
      setSavingId(null);
    }
  }

  async function handleToggleActive(crop) {
    onAlert('', 'error');
    setSavingId(crop.id);
    try {
      await apiRequest(`/api/mandi/admin/crops/${crop.id}/`, {
        method: 'PATCH',
        body: JSON.stringify({ isActive: !crop.isActive }),
      });
      onAlert(
        crop.isActive ? `${crop.name} deactivated.` : `${crop.name} activated.`,
        'success'
      );
      await fetchCrops();
    } catch (err) {
      onAlert(err.message || 'Could not update crop status.', 'error');
    } finally {
      setSavingId(null);
    }
  }

  async function handleDelete(crop) {
    const confirmed = window.confirm(`Are you sure you want to delete "${crop.name}"?`);
    if (!confirmed) return;

    onAlert('', 'error');
    setSavingId(crop.id);
    try {
      await apiRequest(`/api/mandi/admin/crops/${crop.id}/`, {
        method: 'DELETE',
      });
      onAlert(`${crop.name} deleted.`, 'success');
      await fetchCrops();
    } catch (err) {
      onAlert(err.message || 'Could not delete crop.', 'error');
    } finally {
      setSavingId(null);
    }
  }

  return (
    <div>
      <div className="page-header-row">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Profile
        </button>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Manage Mandi Crops</h2>
        <p className="hint">
          Add, edit, activate, deactivate, or delete the crops displayed to farmers on Live Mandi Prices.
        </p>

        <form className="mandi-add-form" onSubmit={handleAddCrop} noValidate>
          <div className={`field ${addError ? 'has-error' : ''}`} style={{ flex: 1, marginBottom: 0 }}>
            <label htmlFor="newMandiCropName">Crop Name</label>
            <input
              id="newMandiCropName"
              type="text"
              placeholder="Enter crop name (e.g. Paddy, Cotton, Tomato)"
              value={newCropName}
              onChange={(e) => setNewCropName(e.target.value)}
            />
            {addError && <p className="field-error">{addError}</p>}
          </div>
          <button className="btn btn-primary" type="submit" disabled={adding}>
            {adding ? 'Adding...' : 'Add Crop'}
          </button>
        </form>
      </div>

      <div className="card">
        <div className="users-header">
          <h3 style={{ margin: 0 }}>Configured Crops ({crops.length})</h3>
          <button
            className="btn btn-outline btn-sm"
            type="button"
            onClick={fetchCrops}
            disabled={loading}
          >
            {loading ? 'Refreshing...' : 'Refresh'}
          </button>
        </div>

        {loading ? (
          <p className="hint" style={{ margin: 0 }}>Loading crops...</p>
        ) : crops.length === 0 ? (
          <p className="hint" style={{ margin: 0 }}>
            No crops have been added yet. Use the form above to add crops.
          </p>
        ) : (
          <div className="mandi-admin-list">
            {crops.map((crop) => {
              const isEditing = editingId === crop.id;
              const isBusy = savingId === crop.id;

              return (
                <div key={crop.id} className="mandi-admin-item">
                  {isEditing ? (
                    <div className="mandi-edit-row">
                      <div className={`field ${editError ? 'has-error' : ''}`} style={{ flex: 1, marginBottom: 0 }}>
                        <input
                          type="text"
                          aria-label="Edit crop name"
                          value={editingName}
                          onChange={(e) => setEditingName(e.target.value)}
                        />
                        {editError && <p className="field-error">{editError}</p>}
                      </div>
                      <div className="equipment-actions">
                        <button
                          className="btn btn-primary btn-sm"
                          type="button"
                          onClick={() => handleSaveEdit(crop.id)}
                          disabled={isBusy}
                        >
                          {isBusy ? 'Saving...' : 'Save'}
                        </button>
                        <button
                          className="btn btn-outline btn-sm"
                          type="button"
                          onClick={cancelEdit}
                          disabled={isBusy}
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="mandi-admin-row">
                      <div>
                        <strong className="mandi-admin-name">{crop.name}</strong>
                        <span
                          className={`status-pill ${crop.isActive ? 'available' : 'unavailable'}`}
                          style={{ marginLeft: 10 }}
                        >
                          {crop.isActive ? 'Active' : 'Inactive'}
                        </span>
                      </div>
                      <div className="equipment-actions">
                        <button
                          className="btn btn-outline btn-sm"
                          type="button"
                          onClick={() => startEdit(crop)}
                          disabled={isBusy}
                        >
                          Edit
                        </button>
                        <button
                          className="btn btn-outline btn-sm"
                          type="button"
                          onClick={() => handleToggleActive(crop)}
                          disabled={isBusy}
                        >
                          {crop.isActive ? 'Deactivate' : 'Activate'}
                        </button>
                        <button
                          className="btn btn-danger-outline btn-sm"
                          type="button"
                          onClick={() => handleDelete(crop)}
                          disabled={isBusy}
                        >
                          Delete
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
