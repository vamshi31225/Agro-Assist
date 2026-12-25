import React from 'react';

export default function OwnerDashboard({
  user,
  onOpenMyEquipment,
  onOpenAddEquipment,
  onOpenBookings,
}) {
  return (
    <div>
      <div className="dashboard-intro">
        <h2>Welcome, {user.fullName}</h2>
        <p className="hint">Manage your farm equipment and rentals below.</p>
      </div>

      <div className="owner-grid">
        <a
          href="#owner-equipment"
          className="feature-card"
          onClick={(e) => {
            e.preventDefault();
            onOpenMyEquipment();
          }}
        >
          <div className="feature-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 4h9l1 7H3V4Z" />
              <path d="M12 7h4l3 4v3h-2" />
              <circle cx="7" cy="17" r="3.5" />
              <circle cx="17.5" cy="18" r="2.5" />
              <path d="M10.5 17H15" />
            </svg>
          </div>
          <h3 className="feature-title">My Equipment</h3>
          <p className="feature-desc">View, edit, or update availability of your listed equipment.</p>
        </a>

        <a
          href="#owner-add-equipment"
          className="feature-card"
          onClick={(e) => {
            e.preventDefault();
            onOpenAddEquipment();
          }}
        >
          <div className="feature-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="9" />
              <path d="M12 8v8" />
              <path d="M8 12h8" />
            </svg>
          </div>
          <h3 className="feature-title">Add Equipment</h3>
          <p className="feature-desc">Add a tractor, harvester, or farm tool for rent.</p>
        </a>

        <a
          href="#owner-bookings"
          className="feature-card"
          onClick={(e) => {
            e.preventDefault();
            onOpenBookings();
          }}
        >
          <div className="feature-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
              <rect width="18" height="18" x="3" y="4" rx="2" ry="2" />
              <line x1="16" x2="16" y1="2" y2="6" />
              <line x1="8" x2="8" y1="2" y2="6" />
              <line x1="3" x2="21" y1="10" y2="10" />
            </svg>
          </div>
          <h3 className="feature-title">Booking Requests</h3>
          <p className="feature-desc">Accept, reject, and manage farmer booking requests.</p>
        </a>
      </div>
    </div>
  );
}
