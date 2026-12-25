import React, { useMemo, useState } from 'react';
import { apiRequest } from '../api/client';

function formatLocalDateTime(value) {
  if (!value) return '-';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return '-';
  return d.toLocaleString();
}

export default function FarmerBookingForm({ equipment, onBack, onSuccess, onAlert }) {
  const [startTime, setStartTime] = useState('');
  const [endTime, setEndTime] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  const summary = useMemo(() => {
    if (!startTime || !endTime) return null;
    const start = new Date(startTime);
    const end = new Date(endTime);
    if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) return null;
    const diffMs = end.getTime() - start.getTime();
    if (diffMs <= 0) return { invalid: true, message: 'End time must be after start time.' };

    const totalMinutes = Math.round(diffMs / 60000);
    const hoursPart = Math.floor(totalMinutes / 60);
    const minsPart = totalMinutes % 60;
    const durationText =
      minsPart > 0 ? `${hoursPart} hr ${minsPart} min` : `${hoursPart} hr`;

    const billableHours = Math.ceil(diffMs / 3600000);
    const hourlyPrice = Number(equipment.hourlyPrice || 0);
    const totalCost = (billableHours * hourlyPrice).toFixed(2);

    return {
      invalid: false,
      durationText,
      billableHours,
      totalCost,
    };
  }, [startTime, endTime, equipment.hourlyPrice]);

  async function handleSubmit(e) {
    e.preventDefault();
    onAlert('', 'error');
    const errs = {};
    if (!startTime) errs.startTime = 'Please select a start date and time.';
    if (!endTime) errs.endTime = 'Please select an end date and time.';
    if (summary?.invalid) errs.endTime = summary.message;

    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    try {
      const data = await apiRequest('/api/equipment/bookings/', {
        method: 'POST',
        body: JSON.stringify({
          equipmentId: equipment.id,
          startTime: new Date(startTime).toISOString(),
          endTime: new Date(endTime).toISOString(),
        }),
      });
      onSuccess(data.booking, 'Booking request sent! Waiting for owner approval.');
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
          &larr; Back to Nearby Equipment
        </button>
      </div>

      <h2>Book Equipment</h2>
      <p className="hint">
        Select when you need <strong>{equipment.name}</strong> from {equipment.ownerName}.
      </p>

      <form className="form" onSubmit={handleSubmit} noValidate>
        <div className="field-grid">
          <div className={`field ${fieldErrors.startTime ? 'has-error' : ''}`}>
            <label htmlFor="bookingStart">Start Date &amp; Time</label>
            <input
              id="bookingStart"
              type="datetime-local"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
            />
            {fieldErrors.startTime && <p className="field-error">{fieldErrors.startTime}</p>}
          </div>

          <div className={`field ${fieldErrors.endTime ? 'has-error' : ''}`}>
            <label htmlFor="bookingEnd">End Date &amp; Time</label>
            <input
              id="bookingEnd"
              type="datetime-local"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
            />
            {fieldErrors.endTime && <p className="field-error">{fieldErrors.endTime}</p>}
          </div>
        </div>

        <div className="sub-card">
          <h3>Booking Summary</h3>
          <div className="summary-grid">
            <div><strong>Equipment:</strong> {equipment.name}</div>
            <div><strong>Owner:</strong> {equipment.ownerName}</div>
            <div><strong>Rate:</strong> ₹{equipment.hourlyPrice} / hour</div>
            <div><strong>Start:</strong> {formatLocalDateTime(startTime)}</div>
            <div><strong>End:</strong> {formatLocalDateTime(endTime)}</div>
            {summary && !summary.invalid && (
              <>
                <div><strong>Actual Duration:</strong> {summary.durationText}</div>
                <div><strong>Billable Hours:</strong> {summary.billableHours} hr(s)</div>
                <div className="summary-total">
                  <strong>Estimated Total Cost:</strong> ₹{summary.totalCost}
                </div>
              </>
            )}
          </div>
        </div>

        <button
          className="btn btn-primary btn-block"
          type="submit"
          disabled={submitting || summary?.invalid}
        >
          {submitting && <span className="btn-spinner" aria-hidden="true" />}
          <span className="btn-text">{submitting ? 'Sending Request...' : 'Confirm Booking Request'}</span>
        </button>
      </form>
    </div>
  );
}
