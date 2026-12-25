import React, { useState } from 'react';
import { apiRequest } from '../api/client';

function UserIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2" />
      <circle cx="12" cy="7" r="4" />
    </svg>
  );
}

function LockIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect width="18" height="11" x="3" y="11" rx="2" ry="2" />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" />
    </svg>
  );
}

function PhoneIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect width="14" height="20" x="5" y="2" rx="2" ry="2" />
      <path d="M12 18h.01" />
    </svg>
  );
}

function PinIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z" />
      <circle cx="12" cy="10" r="3" />
    </svg>
  );
}

function MapIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21" />
      <line x1="9" x2="9" y1="3" y2="18" />
      <line x1="15" x2="15" y1="6" y2="21" />
    </svg>
  );
}

export default function AuthPage({ onAuthSuccess, onAlert }) {
  const [mode, setMode] = useState('login');
  const [loading, setLoading] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  // Login state
  const [loginUsername, setLoginUsername] = useState('');
  const [loginPassword, setLoginPassword] = useState('');
  const [showLoginPwd, setShowLoginPwd] = useState(false);

  // Registration state
  const [role, setRole] = useState('farmer');
  const [fullName, setFullName] = useState('');
  const [mobileNumber, setMobileNumber] = useState('');
  const [village, setVillage] = useState('');
  const [mandal, setMandal] = useState('');
  const [district, setDistrict] = useState('');
  const [stateName, setStateName] = useState('');
  const [useMobileAsPassword, setUseMobileAsPassword] = useState(false);
  const [regPassword, setRegPassword] = useState('');
  const [regConfirmPassword, setRegConfirmPassword] = useState('');
  const [showRegPwd, setShowRegPwd] = useState(false);
  const [showRegConfirmPwd, setShowRegConfirmPwd] = useState(false);

  function switchMode(nextMode) {
    setMode(nextMode);
    setFieldErrors({});
    onAlert('', 'error');
  }

  async function handleLogin(e) {
    e.preventDefault();
    onAlert('', 'error');
    const errs = {};
    if (!loginUsername.trim()) errs.loginUsername = 'Please enter your registered full name.';
    if (!loginPassword) errs.loginPassword = 'Please enter your password.';
    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }

    setFieldErrors({});
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          username: loginUsername.trim(),
          password: loginPassword,
        }),
      });
      onAuthSuccess(data.user, '');
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e) {
    e.preventDefault();
    onAlert('', 'error');
    const errs = {};

    if (!useMobileAsPassword) {
      if (regPassword.length < 6) {
        errs.password = 'Password must be at least 6 characters.';
      } else if (regPassword !== regConfirmPassword) {
        errs.confirmPassword = 'Passwords do not match.';
      }
    }

    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }

    setFieldErrors({});
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          role,
          fullName,
          mobileNumber,
          village,
          mandal,
          district,
          state: stateName,
          useMobileAsPassword,
          password: regPassword,
        }),
      });
      onAuthSuccess(data.user, 'Account created successfully! Welcome to Agro Assist.');
    } catch (err) {
      if (err.fieldErrors) setFieldErrors(err.fieldErrors);
      onAlert(err.message, 'error');
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="auth-wrapper">
      <div className="card auth-card">
        <div className="auth-brand-strip">
          <div className="auth-emblem" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z" />
              <path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12" />
            </svg>
          </div>
          <span className="auth-brand-name">Agro Assist</span>
        </div>

        {mode === 'login' ? (
          <form className="form" onSubmit={handleLogin} noValidate>
            <div className="auth-heading">
              <h2>Welcome Back</h2>
              <p className="hint">Sign in to your Agro Assist account. For Farmers, Equipment Owners, and Staff.</p>
            </div>

            <div className={`field ${fieldErrors.loginUsername ? 'has-error' : ''}`}>
              <label htmlFor="loginUsername">Username (Full Name)</label>
              <div className="input-wrap">
                <span className="input-icon" aria-hidden="true"><UserIcon /></span>
                <input
                  id="loginUsername"
                  type="text"
                  autoComplete="username"
                  placeholder="Enter your registered name"
                  value={loginUsername}
                  onChange={(e) => setLoginUsername(e.target.value)}
                />
              </div>
              {fieldErrors.loginUsername && <p className="field-error">{fieldErrors.loginUsername}</p>}
            </div>

            <div className={`field ${fieldErrors.loginPassword ? 'has-error' : ''}`}>
              <label htmlFor="loginPassword">Password</label>
              <div className="input-wrap has-toggle">
                <span className="input-icon" aria-hidden="true"><LockIcon /></span>
                <input
                  id="loginPassword"
                  type={showLoginPwd ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  value={loginPassword}
                  onChange={(e) => setLoginPassword(e.target.value)}
                />
                <button
                  type="button"
                  className="pwd-toggle"
                  onClick={() => setShowLoginPwd((v) => !v)}
                  aria-label={showLoginPwd ? 'Hide password' : 'Show password'}
                  aria-pressed={showLoginPwd}
                >
                  {showLoginPwd ? 'Hide' : 'Show'}
                </button>
              </div>
              <p className="field-help">Used your mobile number? Enter your 10-digit mobile number.</p>
              {fieldErrors.loginPassword && <p className="field-error">{fieldErrors.loginPassword}</p>}
            </div>

            <button className="btn btn-primary btn-block" type="submit" disabled={loading}>
              {loading && <span className="btn-spinner" aria-hidden="true" />}
              <span className="btn-text">{loading ? 'Logging in...' : 'Login'}</span>
            </button>

            <p className="auth-switch">
              New to Agro Assist?{' '}
              <a
                href="#register"
                className="text-link"
                onClick={(e) => {
                  e.preventDefault();
                  switchMode('register');
                }}
              >
                Create your account
              </a>
            </p>
          </form>
        ) : (
          <form className="form" onSubmit={handleRegister} noValidate>
            <div className="auth-heading">
              <h2>Create Your Account</h2>
              <p className="hint">Fill in your details below to register. No OTP needed.</p>
            </div>

            <div className="field">
              <label>Account Type</label>
              <div className="role-picker">
                <label className="role-option">
                  <input
                    type="radio"
                    name="role"
                    value="farmer"
                    checked={role === 'farmer'}
                    onChange={() => setRole('farmer')}
                  />
                  <span>Farmer</span>
                </label>
                <label className="role-option">
                  <input
                    type="radio"
                    name="role"
                    value="equipment_owner"
                    checked={role === 'equipment_owner'}
                    onChange={() => setRole('equipment_owner')}
                  />
                  <span>Equipment Owner</span>
                </label>
              </div>
            </div>

            <div className="field-grid">
              <div className={`field ${fieldErrors.fullName ? 'has-error' : ''}`}>
                <label htmlFor="regFullName">Farmer's Full Name</label>
                <div className="input-wrap">
                  <span className="input-icon" aria-hidden="true"><UserIcon /></span>
                  <input
                    id="regFullName"
                    type="text"
                    placeholder="Example: Ramesh Kumar"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                  />
                </div>
                <p className="field-help">Use this name to login.</p>
                {fieldErrors.fullName && <p className="field-error">{fieldErrors.fullName}</p>}
              </div>

              <div className={`field ${fieldErrors.mobileNumber ? 'has-error' : ''}`}>
                <label htmlFor="regMobile">Mobile Number</label>
                <div className="input-wrap">
                  <span className="input-icon" aria-hidden="true"><PhoneIcon /></span>
                  <input
                    id="regMobile"
                    type="tel"
                    inputMode="numeric"
                    placeholder="10-digit mobile number"
                    value={mobileNumber}
                    onChange={(e) => setMobileNumber(e.target.value)}
                  />
                </div>
                <p className="field-help">Example: 9876543210</p>
                {fieldErrors.mobileNumber && <p className="field-error">{fieldErrors.mobileNumber}</p>}
              </div>
            </div>

            <div className="field-grid">
              <div className={`field ${fieldErrors.village ? 'has-error' : ''}`}>
                <label htmlFor="regVillage">Village</label>
                <div className="input-wrap">
                  <span className="input-icon" aria-hidden="true"><PinIcon /></span>
                  <input
                    id="regVillage"
                    type="text"
                    placeholder="Enter your village"
                    value={village}
                    onChange={(e) => setVillage(e.target.value)}
                  />
                </div>
                {fieldErrors.village && <p className="field-error">{fieldErrors.village}</p>}
              </div>

              <div className={`field ${fieldErrors.mandal ? 'has-error' : ''}`}>
                <label htmlFor="regMandal">Mandal</label>
                <div className="input-wrap">
                  <span className="input-icon" aria-hidden="true"><PinIcon /></span>
                  <input
                    id="regMandal"
                    type="text"
                    placeholder="Enter your mandal"
                    value={mandal}
                    onChange={(e) => setMandal(e.target.value)}
                  />
                </div>
                {fieldErrors.mandal && <p className="field-error">{fieldErrors.mandal}</p>}
              </div>
            </div>

            <div className="field-grid">
              <div className={`field ${fieldErrors.district ? 'has-error' : ''}`}>
                <label htmlFor="regDistrict">District</label>
                <div className="input-wrap">
                  <span className="input-icon" aria-hidden="true"><MapIcon /></span>
                  <input
                    id="regDistrict"
                    type="text"
                    placeholder="Enter your district"
                    value={district}
                    onChange={(e) => setDistrict(e.target.value)}
                  />
                </div>
                {fieldErrors.district && <p className="field-error">{fieldErrors.district}</p>}
              </div>

              <div className={`field ${fieldErrors.state ? 'has-error' : ''}`}>
                <label htmlFor="regState">State</label>
                <div className="input-wrap">
                  <span className="input-icon" aria-hidden="true"><MapIcon /></span>
                  <input
                    id="regState"
                    type="text"
                    placeholder="Enter your state"
                    value={stateName}
                    onChange={(e) => setStateName(e.target.value)}
                  />
                </div>
                {fieldErrors.state && <p className="field-error">{fieldErrors.state}</p>}
              </div>
            </div>

            <div className="field checkbox-field">
              <label className="checkbox-label" htmlFor="useMobileAsPassword">
                <input
                  id="useMobileAsPassword"
                  type="checkbox"
                  checked={useMobileAsPassword}
                  onChange={(e) => {
                    setUseMobileAsPassword(e.target.checked);
                    setFieldErrors({});
                  }}
                />
                <span>Set my mobile number as my initial password.</span>
              </label>
              <p className="field-help">Easy to remember. You can change your password after login.</p>
            </div>

            {!useMobileAsPassword && (
              <div className="field-grid">
                <div className={`field ${fieldErrors.password ? 'has-error' : ''}`}>
                  <label htmlFor="regPassword">Password</label>
                  <div className="input-wrap has-toggle">
                    <span className="input-icon" aria-hidden="true"><LockIcon /></span>
                    <input
                      id="regPassword"
                      type={showRegPwd ? 'text' : 'password'}
                      autoComplete="new-password"
                      placeholder="At least 6 characters"
                      value={regPassword}
                      onChange={(e) => setRegPassword(e.target.value)}
                    />
                    <button
                      type="button"
                      className="pwd-toggle"
                      onClick={() => setShowRegPwd((v) => !v)}
                      aria-label={showRegPwd ? 'Hide password' : 'Show password'}
                      aria-pressed={showRegPwd}
                    >
                      {showRegPwd ? 'Hide' : 'Show'}
                    </button>
                  </div>
                  {fieldErrors.password && <p className="field-error">{fieldErrors.password}</p>}
                </div>

                <div className={`field ${fieldErrors.confirmPassword ? 'has-error' : ''}`}>
                  <label htmlFor="regConfirmPassword">Confirm Password</label>
                  <div className="input-wrap has-toggle">
                    <span className="input-icon" aria-hidden="true"><LockIcon /></span>
                    <input
                      id="regConfirmPassword"
                      type={showRegConfirmPwd ? 'text' : 'password'}
                      autoComplete="new-password"
                      placeholder="Type password again"
                      value={regConfirmPassword}
                      onChange={(e) => setRegConfirmPassword(e.target.value)}
                    />
                    <button
                      type="button"
                      className="pwd-toggle"
                      onClick={() => setShowRegConfirmPwd((v) => !v)}
                      aria-label={showRegConfirmPwd ? 'Hide password' : 'Show password'}
                      aria-pressed={showRegConfirmPwd}
                    >
                      {showRegConfirmPwd ? 'Hide' : 'Show'}
                    </button>
                  </div>
                  {fieldErrors.confirmPassword && (
                    <p className="field-error">{fieldErrors.confirmPassword}</p>
                  )}
                </div>
              </div>
            )}

            <button className="btn btn-primary btn-block" type="submit" disabled={loading}>
              {loading && <span className="btn-spinner" aria-hidden="true" />}
              <span className="btn-text">{loading ? 'Creating account...' : 'Register'}</span>
            </button>

            <p className="auth-switch">
              Already have an account?{' '}
              <a
                href="#login"
                className="text-link"
                onClick={(e) => {
                  e.preventDefault();
                  switchMode('login');
                }}
              >
                Login here
              </a>
            </p>
          </form>
        )}
      </div>
    </section>
  );
}
