import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

const STATUS_LABELS = {
  pending: 'Pending',
  accepted: 'Accepted',
  rejected: 'Rejected',
  cancelled: 'Cancelled',
  completed: 'Completed',
};

function formatDateTime(iso) {
  if (!iso) return '-';
  return new Date(iso).toLocaleString();
}

export default function FarmerBookings({ onBack, onAlert }) {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  async function fetchBookings() {
    setLoading(true);
    try {
      const data = await apiRequest('/api/equipment/bookings/');
      setBookings(data.bookings || []);
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchBookings();
  }, []);

  async function handleCancel(booking) {
    onAlert('', 'error');
    if (!window.confirm(`Cancel booking for "${booking.equipmentName}"?`)) return;
    setBusyId(booking.id);
    try {
      await apiRequest(`/api/equipment/bookings/${booking.id}/cancel/`, {
        method: 'POST',
      });
      onAlert('Booking cancelled.', 'success');
      await fetchBookings();
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setBusyId(null);
    }
  }

  const activeBookings = bookings.filter((b) => b.status === 'pending' || b.status === 'accepted');
  const historyBookings = bookings.filter((b) => b.status !== 'pending' && b.status !== 'accepted');

  function renderBookingCard(b) {
    const canCancel =
      b.status === 'pending' ||
      (b.status === 'accepted' && new Date(b.endTime).getTime() > Date.now());

    return (
      <div key={b.id} className="card equipment-card">
        <div className="equipment-card-top">
          <div>
            <h3 className="equipment-card-title">{b.equipmentName}</h3>
            <p className="equipment-meta">Owner: {b.ownerName}</p>
            <p className="equipment-price">Estimated Cost: ₹{b.totalEstimatedCost}</p>
          </div>
          <span className={`booking-pill status-${b.status}`}>
            {STATUS_LABELS[b.status] || b.status}
          </span>
        </div>

        <div className="marketplace-details">
          <p className="marketplace-row">
            <strong>From:</strong> {formatDateTime(b.startTime)}
          </p>
          <p className="marketplace-row">
            <strong>To:</strong> {formatDateTime(b.endTime)}
          </p>
          <p className="marketplace-row">
            <strong>Duration:</strong> {b.durationHours} hrs ({b.billableHours} billable hr)
          </p>
          <p className="marketplace-row">
            <strong>Rate Snapshot:</strong> ₹{b.hourlyPriceSnapshot} / hour
          </p>
        </div>

        {canCancel && (
          <div className="equipment-actions">
            <button
              className="btn btn-danger-outline btn-sm"
              type="button"
              disabled={busyId === b.id}
              onClick={() => handleCancel(b)}
            >
              {busyId === b.id ? 'Cancelling...' : 'Cancel Booking'}
            </button>
          </div>
        )}
      </div>
    );
  }

  return (
    <div>
      <div className="page-header-row">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Nearby Equipment
        </button>
        <button className="btn btn-outline btn-sm" type="button" onClick={fetchBookings}>
          Refresh
        </button>
      </div>

      <div className="dashboard-intro">
        <h2>My Bookings</h2>
        <p className="hint">Track your active equipment requests and booking history.</p>
      </div>

      {loading ? (
        <div className="card">
          <p className="hint" style={{ margin: 0 }}>Loading your bookings...</p>
        </div>
      ) : bookings.length === 0 ? (
        <div className="card">
          <h3>No bookings yet</h3>
          <p className="hint" style={{ margin: 0 }}>
            Book available farm equipment from the Nearby Equipment page.
          </p>
        </div>
      ) : (
        <>
          <h3 style={{ marginBottom: 12 }}>Active Bookings ({activeBookings.length})</h3>
          {activeBookings.length === 0 ? (
            <div className="card">
              <p className="hint" style={{ margin: 0 }}>No active bookings right now.</p>
            </div>
          ) : (
            <div className="equipment-list" style={{ marginBottom: 24 }}>
              {activeBookings.map(renderBookingCard)}
            </div>
          )}

          <h3 style={{ marginBottom: 12 }}>Booking History ({historyBookings.length})</h3>
          {historyBookings.length === 0 ? (
            <div className="card">
              <p className="hint" style={{ margin: 0 }}>No past bookings yet.</p>
            </div>
          ) : (
            <div className="equipment-list">
              {historyBookings.map(renderBookingCard)}
            </div>
          )}
        </>
      )}
    </div>
  );
}
