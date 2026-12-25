import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';
import { EQUIPMENT_CATEGORIES } from './OwnerEquipmentForm';

const CATEGORY_LABELS = Object.fromEntries(
  EQUIPMENT_CATEGORIES.map((c) => [c.value, c.label])
);

export default function NearbyEquipment({
  onBack,
  onOpenProfile,
  onBookEquipment,
  onOpenMyBookings,
}) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [needsProfile, setNeedsProfile] = useState(false);

  async function loadMarketplace() {
    setLoading(true);
    setError('');
    setNeedsProfile(false);
    try {
      const data = await apiRequest('/api/equipment/marketplace/');
      setItems(data.equipment || []);
    } catch (err) {
      setError(err.message || 'Could not load nearby equipment.');
      if (err.status === 400) {
        setNeedsProfile(true);
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadMarketplace();
  }, []);

  return (
    <div>
      <div className="page-header-row">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Dashboard
        </button>
        <button className="btn btn-outline btn-sm" type="button" onClick={onOpenMyBookings}>
          My Bookings
        </button>
      </div>

      <div className="dashboard-intro">
        <h2>Nearby Equipment</h2>
        <p className="hint">
          Available farm equipment within 50 km of your registered village and mandal.
        </p>
      </div>

      {loading ? (
        <div className="card">
          <p className="hint" style={{ margin: 0 }}>
            Checking nearby available equipment...
          </p>
        </div>
      ) : error ? (
        <div className="card">
          <div className="alert error" role="alert" style={{ marginBottom: needsProfile ? 14 : 0 }}>
            {error}
          </div>
          {needsProfile && (
            <button className="btn btn-primary" type="button" onClick={onOpenProfile}>
              Update Profile
            </button>
          )}
        </div>
      ) : items.length === 0 ? (
        <div className="card">
          <h3>No nearby equipment available</h3>
          <p className="hint" style={{ margin: 0 }}>
            No available equipment was found within 50 km of your location right now.
          </p>
        </div>
      ) : (
        <div className="equipment-list">
          {items.map((item) => (
            <div key={item.id} className="card equipment-card">
              <div className="equipment-card-top">
                <div>
                  <h3 className="equipment-card-title">{item.name}</h3>
                  <p className="equipment-meta">
                    Category: {CATEGORY_LABELS[item.category] || item.category}
                  </p>
                  <p className="equipment-price">₹{item.hourlyPrice} / hour</p>
                </div>
                <span className="status-pill available">Available</span>
              </div>

              <div className="marketplace-details">
                <p className="marketplace-row">
                  <strong>Owner:</strong> {item.ownerName}
                </p>
                <p className="marketplace-row">
                  <strong>Location:</strong> {item.ownerVillage}, {item.ownerMandal}, {item.ownerDistrict}
                </p>
                <p className="marketplace-distance">
                  Approx. {item.approximateDistanceKm} km away
                </p>
                <p className="field-help">{item.distanceLabel}</p>
              </div>

              <div className="equipment-actions">
                <button
                  className="btn btn-primary btn-block"
                  type="button"
                  onClick={() => onBookEquipment(item)}
                >
                  Book Equipment
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
