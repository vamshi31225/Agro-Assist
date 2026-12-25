import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

function formatPrice(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return '-';
  return `₹${num.toLocaleString('en-IN', { maximumFractionDigits: 2 })} / quintal`;
}

function MandiIcon() {
  return (
    <svg
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M6 4h11" />
      <path d="M6 9h11" />
      <path d="m6 14 7 7" />
      <path d="M6 14h4a4 4 0 0 0 0-8" />
    </svg>
  );
}

export default function MandiPricesPage({ onBack, onOpenProfile }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [needsProfile, setNeedsProfile] = useState(false);

  async function loadPrices() {
    setLoading(true);
    setError('');
    setNeedsProfile(false);
    try {
      const result = await apiRequest('/api/mandi/prices/');
      setData(result);
    } catch (err) {
      setError(err.message || 'Could not load mandi prices right now. Please try again.');
      if (err.status === 400) {
        setNeedsProfile(true);
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPrices();
  }, []);

  const location = data?.location || {};
  const locationParts = [location.village, location.district, location.state].filter(Boolean);
  const crops = data?.crops || [];
  const isCached = Boolean(data?.cached);
  const isStaleFallback = Boolean(data?.staleFallback);

  return (
    <div>
      <div className="page-header-row">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Dashboard
        </button>
      </div>

      {loading ? (
        <div className="card">
          <p className="hint" style={{ margin: 0 }}>
            Loading latest mandi prices for your saved district and state...
          </p>
        </div>
      ) : error ? (
        <div className="card">
          <div className="alert error" role="alert" style={{ marginBottom: 14 }}>
            {error}
          </div>
          <div className="equipment-actions">
            {needsProfile ? (
              <button className="btn btn-primary" type="button" onClick={onOpenProfile}>
                Update Profile
              </button>
            ) : (
              <button className="btn btn-primary" type="button" onClick={loadPrices}>
                Try Again
              </button>
            )}
          </div>
        </div>
      ) : (
        <>
          <div className="card mandi-header-card">
            <div className="mandi-title-row">
              <div className="mandi-icon-badge">
                <MandiIcon />
              </div>
              <div>
                <h2 style={{ margin: 0 }}>Live Mandi Prices</h2>
                <p className="hint" style={{ margin: '4px 0 0' }}>
                  Saved location: <strong>{locationParts.join(', ')}</strong>
                </p>
              </div>
            </div>

            <div className="mandi-meta-row">
              <span className="role-badge" style={{ margin: 0 }}>
                1 quintal = 100 kg
              </span>
              {data?.latestPriceDate && (
                <span className="mandi-status-pill date">
                  Market Date: {data.latestPriceDate}
                </span>
              )}
              <span className={`mandi-status-pill ${isStaleFallback ? 'stale' : isCached ? 'cached' : 'fresh'}`}>
                {isStaleFallback
                  ? 'Saved Fallback Data'
                  : isCached
                    ? 'Cached Data'
                    : 'Freshly Fetched'}
              </span>
            </div>

            {data?.source && (
              <p className="mandi-source-text">
                Source: {data.source}
              </p>
            )}
          </div>

          {(isStaleFallback || data?.notice) && (
            <div className="notice" role="status">
              {data.notice ||
                `Showing previously saved mandi prices from ${data.latestPriceDate || 'an earlier date'}.`}
            </div>
          )}

          {crops.length === 0 ? (
            <div className="card">
              <h3 style={{ marginTop: 0 }}>No Crops Configured</h3>
              <p className="hint" style={{ marginBottom: 0 }}>
                Crops have not yet been added by the administrator. Please check back later.
              </p>
            </div>
          ) : (
            <>
              {!data?.hasData && data?.message && (
                <div className="notice" role="status">
                  {data.message}
                </div>
              )}

              <div className="mandi-crop-list">
                {crops.map((crop) => (
                  <div key={crop.cropId} className="card mandi-crop-card">
                    <div className="mandi-crop-header">
                      <h3 className="mandi-crop-name">{crop.cropName}</h3>
                      <span className={`status-pill ${crop.available ? 'available' : 'unavailable'}`}>
                        {crop.available ? 'Available' : 'Unavailable'}
                      </span>
                    </div>

                    {!crop.available || !crop.records?.length ? (
                      <p className="hint" style={{ margin: 0 }}>
                        {crop.message || 'Price currently unavailable for this crop.'}
                      </p>
                    ) : (
                      <div className="mandi-records-grid">
                        {crop.records.map((rec, idx) => (
                          <div
                            key={`${rec.market}-${rec.commodity}-${rec.variety}-${rec.grade}-${rec.priceDate}-${idx}`}
                            className="mandi-record-card"
                          >
                            <div className="mandi-record-top">
                              <div>
                                <div className="mandi-market-name">{rec.market}</div>
                                <div className="mandi-commodity-meta">
                                  {rec.commodity}
                                  {rec.variety ? ` • ${rec.variety}` : ''}
                                  {rec.grade ? ` • ${rec.grade}` : ''}
                                </div>
                              </div>
                            </div>

                            <div className="mandi-modal-box">
                              <span className="mandi-modal-label">Modal Price (1 quintal = 100 kg)</span>
                              <div className="mandi-modal-price">{formatPrice(rec.modalPrice)}</div>
                            </div>

                            <div className="mandi-minmax-grid">
                              <div className="mandi-price-item">
                                <span className="mandi-price-label">Minimum</span>
                                <strong>{formatPrice(rec.minPrice)}</strong>
                              </div>
                              <div className="mandi-price-item">
                                <span className="mandi-price-label">Maximum</span>
                                <strong>{formatPrice(rec.maxPrice)}</strong>
                              </div>
                            </div>

                            <div className="mandi-record-footer">
                              <span>Price Date: <strong>{rec.priceDate}</strong></span>
                              <span>{rec.cached ? 'Cached' : 'Fresh'}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
