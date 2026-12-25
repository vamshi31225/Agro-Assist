import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';
import { EQUIPMENT_CATEGORIES } from './OwnerEquipmentForm';

const CATEGORY_LABELS = Object.fromEntries(
  EQUIPMENT_CATEGORIES.map((c) => [c.value, c.label])
);

export default function OwnerEquipmentList({ onBack, onAdd, onEdit, onAlert }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  async function fetchEquipment() {
    setLoading(true);
    try {
      const data = await apiRequest('/api/equipment/owner/');
      setItems(data.equipment || []);
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchEquipment();
  }, []);

  async function handleToggleAvailability(item) {
    onAlert('', 'error');
    const nextStatus = item.availabilityStatus === 'available' ? 'unavailable' : 'available';
    setBusyId(item.id);
    try {
      await apiRequest(`/api/equipment/${item.id}/`, {
        method: 'PATCH',
        body: JSON.stringify({ availabilityStatus: nextStatus }),
      });
      onAlert(
        `${item.name} is now ${nextStatus === 'available' ? 'Available' : 'Unavailable'}.`,
        'success'
      );
      await fetchEquipment();
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setBusyId(null);
    }
  }

  async function handleDelete(item) {
    onAlert('', 'error');
    const confirmed = window.confirm(`Are you sure you want to delete "${item.name}"?`);
    if (!confirmed) return;

    setBusyId(item.id);
    try {
      await apiRequest(`/api/equipment/${item.id}/`, { method: 'DELETE' });
      onAlert('Equipment deleted successfully.', 'success');
      await fetchEquipment();
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      <div className="page-header-row">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Dashboard
        </button>
        <button className="btn btn-primary btn-sm" type="button" onClick={onAdd}>
          + Add Equipment
        </button>
      </div>

      <div className="dashboard-intro">
        <h2>My Equipment</h2>
        <p className="hint">View and manage your listed farm equipment.</p>
      </div>

      {loading ? (
        <div className="card">
          <p className="hint" style={{ margin: 0 }}>Loading your equipment...</p>
        </div>
      ) : items.length === 0 ? (
        <div className="card">
          <h3>No equipment added yet</h3>
          <p className="hint">Add your first tractor, harvester, or farm tool to get started.</p>
          <button className="btn btn-primary" type="button" onClick={onAdd}>
            Add Equipment
          </button>
        </div>
      ) : (
        <div className="equipment-list">
          {items.map((item) => {
            const isAvailable = item.availabilityStatus === 'available';
            const isBusy = busyId === item.id;
            return (
              <div key={item.id} className="card equipment-card">
                <div className="equipment-card-top">
                  <div>
                    <h3 className="equipment-card-title">{item.name}</h3>
                    <p className="equipment-meta">
                      Category: {CATEGORY_LABELS[item.category] || item.category}
                    </p>
                    <p className="equipment-price">₹{item.hourlyPrice} / hour</p>
                  </div>
                  <span className={`status-pill ${isAvailable ? 'available' : 'unavailable'}`}>
                    {isAvailable ? 'Available' : 'Unavailable'}
                  </span>
                </div>

                <div className="equipment-actions">
                  <button
                    className="btn btn-outline btn-sm"
                    type="button"
                    disabled={isBusy}
                    onClick={() => onEdit(item.id)}
                  >
                    Edit
                  </button>
                  <button
                    className="btn btn-outline btn-sm"
                    type="button"
                    disabled={isBusy}
                    onClick={() => handleToggleAvailability(item)}
                  >
                    {isAvailable ? 'Mark Unavailable' : 'Mark Available'}
                  </button>
                  <button
                    className="btn btn-danger-outline btn-sm"
                    type="button"
                    disabled={isBusy}
                    onClick={() => handleDelete(item)}
                  >
                    Delete
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
