import React from 'react';

export const DASHBOARD_MODULES = {
  equipment: {
    key: 'equipment',
    title: 'Equipment Management',
    description: 'Find, rent and manage farm equipment.',
    details: 'Browse available tractors, harvesters, and farm tools in your area.',
  },
  'government-support': {
    key: 'government-support',
    title: 'Government Schemes, Loans & Subsidies',
    description: 'Explore government schemes, loans and subsidies.',
    details: 'View central and state agriculture support programs, crop loans, and subsidy details.',
  },
  'weather-forecast': {
    key: 'weather-forecast',
    title: 'Weather Forecast',
    description: "Check today's weather and the upcoming seven-day forecast.",
    details: 'View local temperature, rain chances, and seven-day farming weather updates.',
  },
  'mandi-prices': {
    key: 'mandi-prices',
    title: 'Live Mandi Prices',
    description: 'View crop prices in nearby markets.',
    details: 'Compare daily crop rates across nearby agricultural markets.',
  },
};

function CardIcon({ moduleKey }) {
  if (moduleKey === 'equipment') {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M3 4h9l1 7H3V4Z" />
        <path d="M12 7h4l3 4v3h-2" />
        <circle cx="7" cy="17" r="3.5" />
        <circle cx="17.5" cy="18" r="2.5" />
        <path d="M10.5 17H15" />
      </svg>
    );
  }
  if (moduleKey === 'government-support') {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M3 21h18" />
        <path d="M5 21V9" />
        <path d="M9 21V9" />
        <path d="M15 21V9" />
        <path d="M19 21V9" />
        <path d="M2 9h20L12 3 2 9Z" />
      </svg>
    );
  }
  if (moduleKey === 'weather-forecast') {
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 2v2" />
        <path d="m4.93 4.93 1.41 1.41" />
        <path d="M20 12h2" />
        <path d="m17.66 6.34 1.41-1.41" />
        <path d="M16 12a4 4 0 0 0-7.46-2" />
        <path d="M17.5 19H7a4 4 0 0 1-.5-7.97 5 5 0 0 1 9.6-1.33A3.5 3.5 0 1 1 17.5 19Z" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
      <path d="M6 4h11" />
      <path d="M6 9h11" />
      <path d="m6 14 7 7" />
      <path d="M6 14h4a4 4 0 0 0 0-8" />
    </svg>
  );
}

export default function DashboardHome({ user, onOpenModule }) {
  const cards = Object.values(DASHBOARD_MODULES);

  return (
    <div>
      <div className="dashboard-intro">
        <h2>Welcome, {user.fullName}</h2>
        <p className="hint">Choose a service below to get started.</p>
      </div>

      <div className="feature-grid">
        {cards.map((card) => (
          <a
            key={card.key}
            href={`#${card.key}`}
            className="feature-card"
            onClick={(e) => {
              e.preventDefault();
              onOpenModule(card.key);
            }}
          >
            <div className="feature-icon" aria-hidden="true">
              <CardIcon moduleKey={card.key} />
            </div>
            <h3 className="feature-title">{card.title}</h3>
            <p className="feature-desc">{card.description}</p>
            {card.key === 'equipment' && (
              <span className="entry-pill">Nearby Equipment</span>
            )}
          </a>
        ))}
      </div>
    </div>
  );
}
