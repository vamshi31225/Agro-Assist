import React from 'react';
import { DASHBOARD_MODULES } from './DashboardHome';

export default function ModulePlaceholder({ moduleKey, onBack }) {
  const mod = DASHBOARD_MODULES[moduleKey];
  if (!mod) return null;

  return (
    <div className="card">
      <div className="module-topbar">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Dashboard
        </button>
      </div>
      <h2>{mod.title}</h2>
      <p className="hint">{mod.description}</p>
      <div className="module-body">{mod.details}</div>
    </div>
  );
}
