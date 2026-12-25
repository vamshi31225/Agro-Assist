import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api/client';

const ROLE_LABELS = {
  farmer: 'Farmer',
  equipment_owner: 'Equipment Owner',
  staff: 'Staff',
  admin: 'Admin',
};

export default function ProfileView({
  user,
  onUserUpdate,
  onBack,
  onAlert,
  onOpenAdminGovSupport,
  onOpenAdminMandiCrops,
}) {
  const isAdminOrStaff = user.role === 'admin' || user.role === 'staff';
  const isAdmin = user.role === 'admin';

  const [users, setUsers] = useState([]);
  const [loadingUsers, setLoadingUsers] = useState(false);

  // Profile update state
  const [village, setVillage] = useState(user.village || '');
  const [mandal, setMandal] = useState(user.mandal || '');
  const [district, setDistrict] = useState(user.district || '');
  const [stateName, setStateName] = useState(user.state || '');
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileErrors, setProfileErrors] = useState({});

  // Change password state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [changingPwd, setChangingPwd] = useState(false);

  // Admin create user state
  const [newName, setNewName] = useState('');
  const [newMobile, setNewMobile] = useState('');
  const [newVillage, setNewVillage] = useState('');
  const [newDistrict, setNewDistrict] = useState('');
  const [newRole, setNewRole] = useState('staff');
  const [newUserPwd, setNewUserPwd] = useState('');
  const [creatingUser, setCreatingUser] = useState(false);

  async function fetchUsers() {
    if (!isAdminOrStaff) return;
    setLoadingUsers(true);
    try {
      const data = await apiRequest('/api/admin/users');
      setUsers(data.users || []);
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setLoadingUsers(false);
    }
  }

  useEffect(() => {
    setVillage(user.village || '');
    setMandal(user.mandal || '');
    setDistrict(user.district || '');
    setStateName(user.state || '');
  }, [user]);

  useEffect(() => {
    fetchUsers();
  }, [user.role]);

  async function handleProfileUpdate(e) {
    e.preventDefault();
    onAlert('', 'error');
    setProfileErrors({});
    setSavingProfile(true);
    try {
      const data = await apiRequest('/api/auth/me', {
        method: 'PATCH',
        body: JSON.stringify({
          village,
          mandal,
          district,
          state: stateName,
        }),
      });
      onUserUpdate(data.user);
      onAlert('Profile updated successfully.', 'success');
    } catch (err) {
      if (err.fieldErrors) setProfileErrors(err.fieldErrors);
      onAlert(err.message, 'error');
    } finally {
      setSavingProfile(false);
    }
  }

  async function handleChangePassword(e) {
    e.preventDefault();
    onAlert('', 'error');
    if (newPassword !== confirmNewPassword) {
      onAlert('New password and confirm password do not match.', 'error');
      return;
    }

    setChangingPwd(true);
    try {
      const data = await apiRequest('/api/auth/change-password', {
        method: 'POST',
        body: JSON.stringify({ currentPassword, newPassword }),
      });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
      onUserUpdate(data.user);
      onAlert('Password changed successfully.', 'success');
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setChangingPwd(false);
    }
  }

  async function handleAdminCreate(e) {
    e.preventDefault();
    onAlert('', 'error');
    setCreatingUser(true);
    try {
      await apiRequest('/api/admin/users', {
        method: 'POST',
        body: JSON.stringify({
          fullName: newName,
          mobileNumber: newMobile,
          village: newVillage,
          district: newDistrict,
          role: newRole,
          password: newUserPwd,
        }),
      });
      setNewName('');
      setNewMobile('');
      setNewVillage('');
      setNewDistrict('');
      setNewUserPwd('');
      onAlert('New user account added.', 'success');
      await fetchUsers();
    } catch (err) {
      onAlert(err.message, 'error');
    } finally {
      setCreatingUser(false);
    }
  }

  return (
    <div>
      <div className="module-topbar">
        <button className="btn btn-outline btn-sm" type="button" onClick={onBack}>
          &larr; Back to Dashboard
        </button>
      </div>

      <div className="card">
        <span className="role-badge">{ROLE_LABELS[user.role] || user.role}</span>
        <h2>{user.fullName}</h2>
        <p className="hint">
          Mobile: {user.mobileNumber} | Village: {user.village || 'Not added yet'} | Mandal: {user.mandal || 'Not added yet'} | District: {user.district || 'Not added yet'} | State: {user.state || 'Not added yet'}
        </p>
      </div>

      <div className="card">
        <h2>Update Profile</h2>
        <p className="hint">View or update your village, mandal, district, and state.</p>
        <form className="form" onSubmit={handleProfileUpdate} noValidate>
          <div className="field-grid">
            <div className={`field ${profileErrors.village ? 'has-error' : ''}`}>
              <label htmlFor="profVillage">Village</label>
              <input
                id="profVillage"
                type="text"
                placeholder="Enter your village"
                value={village}
                onChange={(e) => setVillage(e.target.value)}
              />
              {profileErrors.village && <p className="field-error">{profileErrors.village}</p>}
            </div>
            <div className={`field ${profileErrors.mandal ? 'has-error' : ''}`}>
              <label htmlFor="profMandal">Mandal</label>
              <input
                id="profMandal"
                type="text"
                placeholder="Enter your mandal"
                value={mandal}
                onChange={(e) => setMandal(e.target.value)}
              />
              {profileErrors.mandal && <p className="field-error">{profileErrors.mandal}</p>}
            </div>
          </div>
          <div className="field-grid">
            <div className={`field ${profileErrors.district ? 'has-error' : ''}`}>
              <label htmlFor="profDistrict">District</label>
              <input
                id="profDistrict"
                type="text"
                placeholder="Enter your district"
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
              />
              {profileErrors.district && <p className="field-error">{profileErrors.district}</p>}
            </div>
            <div className={`field ${profileErrors.state ? 'has-error' : ''}`}>
              <label htmlFor="profState">State</label>
              <input
                id="profState"
                type="text"
                placeholder="Enter your state"
                value={stateName}
                onChange={(e) => setStateName(e.target.value)}
              />
              {profileErrors.state && <p className="field-error">{profileErrors.state}</p>}
            </div>
          </div>
          <button className="btn btn-primary btn-block" type="submit" disabled={savingProfile}>
            {savingProfile && <span className="btn-spinner" aria-hidden="true" />}
            <span className="btn-text">{savingProfile ? 'Saving...' : 'Save Profile'}</span>
          </button>
        </form>
      </div>

      {isAdminOrStaff && (
        <div className="card">
          <div className="page-header-row" style={{ marginBottom: 8 }}>
            <div>
              <h2>Staff &amp; Admin Panel</h2>
              <p className="hint" style={{ marginBottom: 0 }}>
                Protected view for Admin and Staff only.
              </p>
            </div>
            {isAdmin && (
              <div className="equipment-actions">
                <button
                  className="btn btn-primary btn-sm"
                  type="button"
                  onClick={onOpenAdminGovSupport}
                >
                  Manage Government Support
                </button>
                <button
                  className="btn btn-outline btn-sm"
                  type="button"
                  onClick={onOpenAdminMandiCrops}
                >
                  Manage Mandi Crops
                </button>
              </div>
            )}
          </div>

          {isAdmin && (
            <div className="sub-card">
              <h3>Add New Staff or User</h3>
              <form className="form" onSubmit={handleAdminCreate} noValidate>
                <div className="field-grid">
                  <div className="field">
                    <label htmlFor="adminNewName">Full Name</label>
                    <input
                      id="adminNewName"
                      type="text"
                      placeholder="Full name"
                      value={newName}
                      onChange={(e) => setNewName(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="adminNewMobile">Mobile Number</label>
                    <input
                      id="adminNewMobile"
                      type="tel"
                      inputMode="numeric"
                      placeholder="10-digit mobile number"
                      value={newMobile}
                      onChange={(e) => setNewMobile(e.target.value)}
                    />
                  </div>
                </div>
                <div className="field-grid">
                  <div className="field">
                    <label htmlFor="adminNewVillage">Village</label>
                    <input
                      id="adminNewVillage"
                      type="text"
                      placeholder="Village"
                      value={newVillage}
                      onChange={(e) => setNewVillage(e.target.value)}
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="adminNewDistrict">District</label>
                    <input
                      id="adminNewDistrict"
                      type="text"
                      placeholder="District"
                      value={newDistrict}
                      onChange={(e) => setNewDistrict(e.target.value)}
                    />
                  </div>
                </div>
                <div className="field-grid">
                  <div className="field">
                    <label htmlFor="adminNewRole">Role</label>
                    <select
                      id="adminNewRole"
                      value={newRole}
                      onChange={(e) => setNewRole(e.target.value)}
                    >
                      <option value="staff">Staff</option>
                      <option value="farmer">Farmer</option>
                      <option value="equipment_owner">Equipment Owner</option>
                      <option value="admin">Admin</option>
                    </select>
                  </div>
                  <div className="field">
                    <label htmlFor="adminNewPassword">Password</label>
                    <input
                      id="adminNewPassword"
                      type="password"
                      placeholder="At least 6 characters"
                      value={newUserPwd}
                      onChange={(e) => setNewUserPwd(e.target.value)}
                    />
                  </div>
                </div>
                <button className="btn btn-primary" type="submit" disabled={creatingUser}>
                  {creatingUser && <span className="btn-spinner" aria-hidden="true" />}
                  <span className="btn-text">{creatingUser ? 'Adding...' : 'Add User'}</span>
                </button>
              </form>
            </div>
          )}

          <div className="users-header">
            <h3>Registered Users</h3>
            <button
              className="btn btn-outline btn-sm"
              type="button"
              onClick={fetchUsers}
              disabled={loadingUsers}
            >
              {loadingUsers ? 'Refreshing...' : 'Refresh'}
            </button>
          </div>
          <div className="users-list">
            {users.length === 0 ? (
              <p className="hint">No users found.</p>
            ) : (
              users.map((u) => (
                <div key={u.id} className="user-item">
                  <strong>
                    {u.fullName} ({ROLE_LABELS[u.role] || u.role})
                  </strong>
                  <div className="user-meta">
                    Mobile: {u.mobileNumber} | Village: {u.village}
                    {u.mandal ? ` | Mandal: ${u.mandal}` : ''} | District: {u.district}
                    {u.state ? ` | State: ${u.state}` : ''}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      <div className="card">
        <h2>Change Password</h2>
        <p className="hint">Update your password any time.</p>
        <form className="form" onSubmit={handleChangePassword} noValidate>
          <div className="field">
            <label htmlFor="currentPassword">Current Password</label>
            <input
              id="currentPassword"
              type="password"
              autoComplete="current-password"
              placeholder="Enter current password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
            />
          </div>
          <div className="field-grid">
            <div className="field">
              <label htmlFor="newPassword">New Password</label>
              <input
                id="newPassword"
                type="password"
                autoComplete="new-password"
                placeholder="At least 6 characters"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="confirmNewPassword">Confirm New Password</label>
              <input
                id="confirmNewPassword"
                type="password"
                autoComplete="new-password"
                placeholder="Type new password again"
                value={confirmNewPassword}
                onChange={(e) => setConfirmNewPassword(e.target.value)}
              />
            </div>
          </div>
          <button className="btn btn-primary btn-block" type="submit" disabled={changingPwd}>
            {changingPwd && <span className="btn-spinner" aria-hidden="true" />}
            <span className="btn-text">{changingPwd ? 'Saving...' : 'Save New Password'}</span>
          </button>
        </form>
      </div>
    </div>
  );
}
