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

export default function OwnerBookings({ onBack, onAlert }) {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  async function fetchBookings() {
    setLoading(true);
    try {
      const data = await apiRequest('/api/equipment/owner/bookings/');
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

  async function handleAction(booking, action, successMsg) {
    onAlert('', 'error');
    setBusyId(booking.id);
    try {
      await apiRequest(`/api/equipment/owner/bookings/${booking.id}/${action}/`, {
        method: 'POST',
      });
      onAlert(successMsg, 'success');
      await fetchBookings();
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setBusyId(null);
    }
  }

  const pendingBookings = bookings.filter((b) => b.status === 'pending');
  const acceptedBookings = bookings.filter((b) => b.status === 'accepted');
  const historyBookings = bookings.filter(
    (b) => b.status !== 'pending' && b.status !== 'accepted'
  );

  function renderBookingCard(b) {
    const loc = b.farmerLocation || {};
    const locText = [loc.village, loc.mandal, loc.district, loc.state]
      .filter(Boolean)
      .join(', ');
    const isBusy = busyId === b.id;

    return (
      <div key={b.id} className="card equipment-card">
        <div className="equipment-card-top">
          <div>
            <h3 className="equipment-card-title">{b.equipmentName}</h3>
            <p className="equipment-meta">Farmer: {b.farmerName}</p>
            <p className="equipment-price">Estimated Cost: ₹{b.totalEstimatedCost}</p>
          </div>
          <span className={`booking-pill status-${b.status}`}>
            {STATUS_LABELS[b.status] || b.status}
          </span>
        </div>

        <div className="marketplace-details">
          <p className="marketplace-row">
            <strong>Farmer Location:</strong> {locText || 'Not provided'}
          </p>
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

        {b.status === 'pending' && (
          <div className="equipment-actions">
            <button
              className="btn btn-primary btn-sm"
              type="button"
              disabled={isBusy}
              onClick={() => handleAction(b, 'accept', 'Booking accepted.')}
            >
              Accept
            </button>
            <button
              className="btn btn-danger-outline btn-sm"
              type="button"
              disabled={isBusy}
              onClick={() => handleAction(b, 'reject', 'Booking rejected.')}
            >
              Reject
            </button>
          </div>
        )}

        {b.status === 'accepted' && (
          <div className="equipment-actions">
            <button
              className="btn btn-outline btn-sm"
              type="button"
              disabled={isBusy}
              onClick={() => handleAction(b, 'complete', 'Booking marked as completed.')}
            >
              Mark Completed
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
          &larr; Back to Dashboard
        </button>
        <button className="btn btn-outline btn-sm" type="button" onClick={fetchBookings}>
          Refresh
        </button>
      </div>

      <div className="dashboard-intro">
        <h2>Booking Requests</h2>
        <p className="hint">Review farmer booking requests for your equipment.</p>
      </div>

      {loading ? (
        <div className="card">
          <p className="hint" style={{ margin: 0 }}>Loading booking requests...</p>
        </div>
      ) : bookings.length === 0 ? (
        <div className="card">
          <h3>No booking requests yet</h3>
          <p className="hint" style={{ margin: 0 }}>
            When farmers book your equipment, their requests will appear here.
          </p>
        </div>
      ) : (
        <>
          <h3 style={{ marginBottom: 12 }}>Pending Requests ({pendingBookings.length})</h3>
          {pendingBookings.length === 0 ? (
            <div className="card" style={{ marginBottom: 20 }}>
              <p className="hint" style={{ margin: 0 }}>No pending requests right now.</p>
            </div>
          ) : (
            <div className="equipment-list" style={{ marginBottom: 24 }}>
              {pendingBookings.map(renderBookingCard)}
            </div>
          )}

          <h3 style={{ marginBottom: 12 }}>Accepted Bookings ({acceptedBookings.length})</h3>
          {acceptedBookings.length === 0 ? (
            <div className="card" style={{ marginBottom: 20 }}>
              <p className="hint" style={{ margin: 0 }}>No accepted bookings right now.</p>
            </div>
          ) : (
            <div className="equipment-list" style={{ marginBottom: 24 }}>
              {acceptedBookings.map(renderBookingCard)}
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
