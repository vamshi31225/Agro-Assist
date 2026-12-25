import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

export const EQUIPMENT_CATEGORIES = [
  { value: 'tractor', label: 'Tractor' },
  { value: 'harvester', label: 'Harvester' },
  { value: 'plough', label: 'Plough' },
  { value: 'seeder', label: 'Seeder' },
  { value: 'sprayer', label: 'Sprayer' },
  { value: 'rotavator', label: 'Rotavator' },
  { value: 'thresher', label: 'Thresher' },
  { value: 'other', label: 'Other' },
];

export default function OwnerEquipmentForm({ equipmentId = null, onBack, onSaved, onAlert }) {
  const isEdit = Boolean(equipmentId);

  const [name, setName] = useState('');
  const [category, setCategory] = useState('tractor');
  const [hourlyPrice, setHourlyPrice] = useState('');
  const [availabilityStatus, setAvailabilityStatus] = useState('available');
  const [loadingInitial, setLoadingInitial] = useState(isEdit);
  const [submitting, setSubmitting] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  useEffect(() => {
    if (!isEdit) return;
    let active = true;
    (async () => {
      setLoadingInitial(true);
      try {
        const data = await apiRequest(`/api/equipment/${equipmentId}/`);
        if (!active) return;
        const eq = data.equipment;
        setName(eq.name || '');
        setCategory(eq.category || 'tractor');
        setHourlyPrice(eq.hourlyPrice || '');
        setAvailabilityStatus(eq.availabilityStatus || 'available');
      } catch (err) {
        if (active) onAlert(err.message, 'error');
      } finally {
        if (active) setLoadingInitial(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [equipmentId, isEdit]);

  async function handleSubmit(e) {
    e.preventDefault();
    onAlert('', 'error');
    const errs = {};

    if (name.trim().length < 2) {
      errs.name = 'Please enter a valid equipment name (at least 2 characters).';
    }
    const numPrice = Number(hourlyPrice);
    if (!hourlyPrice || Number.isNaN(numPrice) || numPrice <= 0) {
      errs.hourlyPrice = 'Hourly rental price must be greater than 0.';
    }

    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const payload = {
        name: name.trim(),
        category,
        hourlyPrice: String(hourlyPrice).trim(),
      };
      if (isEdit) {
        payload.availabilityStatus = availabilityStatus;
        await apiRequest(`/api/equipment/${equipmentId}/`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
        onSaved('Equipment updated successfully.');
      } else {
        await apiRequest('/api/equipment/', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        onSaved('Equipment added successfully.');
      }
    } catch (err) {
      if (err.fieldErrors) setFieldErrors(err.fieldErrors);
      onAlert(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card auth-card" style={{ margin: '0 auto' }}>
      <div className="module-topbar">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back
        </button>
      </div>

      <h2>{isEdit ? 'Edit Equipment' : 'Add Equipment'}</h2>
      <p className="hint">
        {isEdit
          ? 'Update your equipment details and availability.'
          : 'Enter your equipment details and hourly rent.'}
      </p>

      {loadingInitial ? (
        <p className="hint">Loading equipment details...</p>
      ) : (
        <form className="form" onSubmit={handleSubmit} noValidate>
          <div className={`field ${fieldErrors.name ? 'has-error' : ''}`}>
            <label htmlFor="eqName">Equipment Name</label>
            <input
              id="eqName"
              type="text"
              placeholder="Example: Mahindra 575 Tractor"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
            {fieldErrors.name && <p className="field-error">{fieldErrors.name}</p>}
          </div>

          <div className={`field ${fieldErrors.category ? 'has-error' : ''}`}>
            <label htmlFor="eqCategory">Equipment Category</label>
            <select
              id="eqCategory"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              {EQUIPMENT_CATEGORIES.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {cat.label}
                </option>
              ))}
            </select>
            {fieldErrors.category && <p className="field-error">{fieldErrors.category}</p>}
          </div>

          <div className={`field ${fieldErrors.hourlyPrice ? 'has-error' : ''}`}>
            <label htmlFor="eqPrice">Rental Price per Hour (₹)</label>
            <input
              id="eqPrice"
              type="number"
              min="1"
              step="0.01"
              placeholder="Example: 650"
              value={hourlyPrice}
              onChange={(e) => setHourlyPrice(e.target.value)}
            />
            {fieldErrors.hourlyPrice && <p className="field-error">{fieldErrors.hourlyPrice}</p>}
          </div>

          {isEdit && (
            <div className={`field ${fieldErrors.availabilityStatus ? 'has-error' : ''}`}>
              <label htmlFor="eqStatus">Availability Status</label>
              <select
                id="eqStatus"
                value={availabilityStatus}
                onChange={(e) => setAvailabilityStatus(e.target.value)}
              >
                <option value="available">Available</option>
                <option value="unavailable">Unavailable</option>
              </select>
              {fieldErrors.availabilityStatus && (
                <p className="field-error">{fieldErrors.availabilityStatus}</p>
              )}
            </div>
          )}

          <button className="btn btn-primary btn-block" type="submit" disabled={submitting}>
            {submitting && <span className="btn-spinner" aria-hidden="true" />}
            <span className="btn-text">
              {submitting ? 'Saving...' : isEdit ? 'Save Changes' : 'Add Equipment'}
            </span>
          </button>
        </form>
      )}
    </div>
  );
}
