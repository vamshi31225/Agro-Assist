import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

function WeatherIcon({ icon, size = 36 }) {
  const props = {
    width: size,
    height: size,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: '1.9',
    strokeLinecap: 'round',
    strokeLinejoin: 'round',
    'aria-hidden': 'true',
  };

  if (icon === 'sun') {
    return (
      <svg {...props}>
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2" />
        <path d="M12 20v2" />
        <path d="m4.93 4.93 1.41 1.41" />
        <path d="m17.66 17.66 1.41 1.41" />
        <path d="M2 12h2" />
        <path d="M20 12h2" />
        <path d="m6.34 17.66-1.41 1.41" />
        <path d="m19.07 4.93-1.41 1.41" />
      </svg>
    );
  }

  if (icon === 'partly_cloudy') {
    return (
      <svg {...props}>
        <path d="M12 2v2" />
        <path d="m4.93 4.93 1.41 1.41" />
        <path d="M20 12h2" />
        <path d="m17.66 6.34 1.41-1.41" />
        <path d="M16 12a4 4 0 0 0-7.46-2" />
        <path d="M17.5 19H7a4 4 0 0 1-.5-7.97 5 5 0 0 1 9.6-1.33A3.5 3.5 0 1 1 17.5 19Z" />
      </svg>
    );
  }

  if (icon === 'rain') {
    return (
      <svg {...props}>
        <path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242" />
        <path d="M8 19v2" />
        <path d="M12 19v2" />
        <path d="M16 19v2" />
      </svg>
    );
  }

  if (icon === 'thunder') {
    return (
      <svg {...props}>
        <path d="M6 16.326A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 .5 8.973" />
        <path d="m13 12-3 5h4l-3 5" />
      </svg>
    );
  }

  return (
    <svg {...props}>
      <path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z" />
    </svg>
  );
}

export default function WeatherPage({ onBack, onOpenProfile }) {
  const [weather, setWeather] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [needsProfile, setNeedsProfile] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(0);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      setError('');
      setNeedsProfile(false);
      try {
        const data = await apiRequest('/api/weather/');
        if (active) {
          setWeather(data);
          setSelectedIndex(0);
        }
      } catch (err) {
        if (active) {
          setError(err.message || 'Could not load weather forecast.');
          if (err.status === 400) {
            setNeedsProfile(true);
          }
        }
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const forecast = weather?.forecast || [];
  const selectedDay = forecast[selectedIndex] || null;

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
            Loading weather forecast for your saved village...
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
      ) : (
        <>
          {/* 1. Saved Location Header */}
          <div className="dashboard-intro">
            <h2>Weather for {weather.location.display}</h2>
            <p className="hint" style={{ marginBottom: 0 }}>{weather.gridNote}</p>
          </div>

          {/* 2. Today's Weather */}
          <div className="card weather-today-card">
            <div className="weather-today-main">
              <div className="weather-icon-badge">
                <WeatherIcon icon={weather.today.icon} size={44} />
              </div>
              <div>
                <span className="role-badge" style={{ marginBottom: 6 }}>Today&apos;s Weather</span>
                <div className="weather-temp-big">{weather.today.currentTempC}°C</div>
                <div className="weather-cond-text">{weather.today.condition}</div>
              </div>
            </div>

            <div className="weather-metrics-grid">
              <div className="weather-metric">
                <span className="weather-metric-label">Min / Max</span>
                <strong>{weather.today.minTempC}°C / {weather.today.maxTempC}°C</strong>
              </div>
              <div className="weather-metric">
                <span className="weather-metric-label">Rain Chance</span>
                <strong>{weather.today.rainProbability ?? 0}%</strong>
              </div>
              <div className="weather-metric">
                <span className="weather-metric-label">Humidity</span>
                <strong>{weather.today.humidity}%</strong>
              </div>
              <div className="weather-metric">
                <span className="weather-metric-label">Wind Speed</span>
                <strong>{weather.today.windSpeedKmh} km/h</strong>
              </div>
            </div>
          </div>

          {/* 3. Upcoming 7-Day Forecast & Date Selection */}
          <div className="card">
            <h3>7-Day Weather Forecast</h3>
            <p className="hint">Tap any day below to view its forecast details.</p>

            <div className="weather-days-grid">
              {forecast.map((day, idx) => {
                const isSelected = idx === selectedIndex;
                return (
                  <button
                    key={day.date}
                    type="button"
                    className={`weather-day-btn ${isSelected ? 'active' : ''}`}
                    onClick={() => setSelectedIndex(idx)}
                  >
                    <span className="weather-day-name">{day.dayName}</span>
                    <span className="weather-day-date">{day.date}</span>
                    <span className="weather-day-icon">
                      <WeatherIcon icon={day.icon} size={28} />
                    </span>
                    <span className="weather-day-cond">{day.condition}</span>
                    <span className="weather-day-temps">
                      {day.minTempC}° / {day.maxTempC}°C
                    </span>
                    <span className="weather-day-rain">Rain: {day.rainProbability ?? 0}%</span>
                  </button>
                );
              })}
            </div>

            {selectedDay && (
              <div className="sub-card" style={{ marginTop: 18, marginBottom: 0 }}>
                <div className="weather-selected-header">
                  <div className="weather-icon-badge" style={{ width: 48, height: 48 }}>
                    <WeatherIcon icon={selectedDay.icon} size={28} />
                  </div>
                  <div>
                    <h3 style={{ margin: 0 }}>
                      {selectedDay.dayName} ({selectedDay.date})
                    </h3>
                    <p className="hint" style={{ margin: 0 }}>{selectedDay.condition}</p>
                  </div>
                </div>

                <div className="weather-metrics-grid" style={{ marginTop: 14 }}>
                  <div className="weather-metric">
                    <span className="weather-metric-label">Minimum Temp</span>
                    <strong>{selectedDay.minTempC}°C</strong>
                  </div>
                  <div className="weather-metric">
                    <span className="weather-metric-label">Maximum Temp</span>
                    <strong>{selectedDay.maxTempC}°C</strong>
                  </div>
                  <div className="weather-metric">
                    <span className="weather-metric-label">Rain Probability</span>
                    <strong>{selectedDay.rainProbability ?? 0}%</strong>
                  </div>
                  <div className="weather-metric">
                    <span className="weather-metric-label">Rainfall</span>
                    <strong>
                      {selectedDay.rainfallMm !== null && selectedDay.rainfallMm !== undefined
                        ? `${selectedDay.rainfallMm} mm`
                        : '0 mm'}
                    </strong>
                  </div>
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
