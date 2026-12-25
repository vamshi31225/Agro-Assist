import React from 'react';

export default function Header({ user, onHome, onProfile, onLogout }) {
  return (
    <header className="app-header">
      <div className="header-inner">
        <a
          href="#dashboard"
          className="brand"
          onClick={(e) => {
            if (!user) return;
            e.preventDefault();
            onHome();
          }}
        >
          <div className="brand-logo" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z" />
              <path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12" />
            </svg>
          </div>
          <div>
            <h1>Agro Assist</h1>
            <p className="tagline">Simple farming &amp; equipment help</p>
          </div>
        </a>

        {user && (
          <nav className="header-actions" aria-label="Account menu">
            <span className="header-user">{user.fullName}</span>
            <button className="btn btn-header" type="button" onClick={onProfile}>
              Profile
            </button>
            <button className="btn btn-header" type="button" onClick={onLogout}>
              Logout
            </button>
          </nav>
        )}
      </div>
    </header>
  );
}
