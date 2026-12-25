import React, { useEffect, useState } from 'react';
import { apiRequest } from './api/client';
import Header from './components/Header';
import AuthPage from './components/AuthPage';
import DashboardHome, { DASHBOARD_MODULES } from './components/DashboardHome';
import ModulePlaceholder from './components/ModulePlaceholder';
import ProfileView from './components/ProfileView';
import OwnerDashboard from './components/OwnerDashboard';
import OwnerEquipmentList from './components/OwnerEquipmentList';
import OwnerEquipmentForm from './components/OwnerEquipmentForm';
import NearbyEquipment from './components/NearbyEquipment';
import FarmerBookingForm from './components/FarmerBookingForm';
import FarmerBookings from './components/FarmerBookings';
import OwnerBookings from './components/OwnerBookings';
import GovSupportPage from './components/GovSupportPage';
import AdminGovSupport from './components/AdminGovSupport';
import WeatherPage from './components/WeatherPage';
import MandiPricesPage from './components/MandiPricesPage';
import AdminMandiCrops from './components/AdminMandiCrops';

function parseHashRoute() {
  const hash = window.location.hash.replace(/^#/, '');
  if (hash === 'profile') return { view: 'profile', moduleKey: null, equipmentId: null };
  if (hash === 'admin-gov-support') return { view: 'admin-gov-support', moduleKey: null, equipmentId: null };
  if (hash === 'admin-mandi-crops') return { view: 'admin-mandi-crops', moduleKey: null, equipmentId: null };
  if (hash === 'farmer-bookings') return { view: 'farmer-bookings', moduleKey: null, equipmentId: null };
  if (hash === 'owner-equipment') return { view: 'owner-equipment', moduleKey: null, equipmentId: null };
  if (hash === 'owner-bookings') return { view: 'owner-bookings', moduleKey: null, equipmentId: null };
  if (hash === 'owner-add-equipment') return { view: 'owner-add-equipment', moduleKey: null, equipmentId: null };
  if (hash.startsWith('owner-edit-equipment/')) {
    const id = hash.split('/')[1];
    if (id) return { view: 'owner-edit-equipment', moduleKey: null, equipmentId: id };
  }
  if (DASHBOARD_MODULES[hash]) return { view: 'module', moduleKey: hash, equipmentId: null };
  return { view: 'dashboard', moduleKey: null, equipmentId: null };
}

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [alert, setAlert] = useState({ message: '', type: 'error' });
  const [route, setRoute] = useState(parseHashRoute);
  const [bookingEquipment, setBookingEquipment] = useState(null);

  function showAlert(message, type = 'error') {
    setAlert({ message, type });
  }

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await apiRequest('/api/auth/me');
        if (active) setUser(data.user);
      } catch {
        if (active) setUser(null);
      } finally {
        if (active) setCheckingAuth(false);
      }
    })();

    const onHashChange = () => setRoute(parseHashRoute());
    window.addEventListener('hashchange', onHashChange);
    return () => {
      active = false;
      window.removeEventListener('hashchange', onHashChange);
    };
  }, []);

  function navigate(hash, nextRoute) {
    window.location.hash = hash;
    setRoute(nextRoute);
    showAlert('', 'error');
  }

  const navigateDashboard = () => navigate('dashboard', { view: 'dashboard', moduleKey: null, equipmentId: null });
  const navigateProfile = () => navigate('profile', { view: 'profile', moduleKey: null, equipmentId: null });
  const navigateAdminGovSupport = () => navigate('admin-gov-support', { view: 'admin-gov-support', moduleKey: null, equipmentId: null });
  const navigateAdminMandiCrops = () => navigate('admin-mandi-crops', { view: 'admin-mandi-crops', moduleKey: null, equipmentId: null });
  const navigateModule = (moduleKey) => navigate(moduleKey, { view: 'module', moduleKey, equipmentId: null });
  const navigateFarmerBookings = () => navigate('farmer-bookings', { view: 'farmer-bookings', moduleKey: null, equipmentId: null });
  const navigateOwnerEquipment = () => navigate('owner-equipment', { view: 'owner-equipment', moduleKey: null, equipmentId: null });
  const navigateOwnerBookings = () => navigate('owner-bookings', { view: 'owner-bookings', moduleKey: null, equipmentId: null });
  const navigateOwnerAdd = () => navigate('owner-add-equipment', { view: 'owner-add-equipment', moduleKey: null, equipmentId: null });
  const navigateOwnerEdit = (id) => navigate(`owner-edit-equipment/${id}`, { view: 'owner-edit-equipment', moduleKey: null, equipmentId: id });

  async function handleLogout() {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' });
    } finally {
      setUser(null);
      window.location.hash = 'login';
      showAlert('You have logged out.', 'success');
    }
  }

  const isOwner = user?.role === 'equipment_owner';

  function renderAuthenticatedView() {
    if (route.view === 'profile') {
      return (
        <ProfileView
          user={user}
          onUserUpdate={setUser}
          onBack={navigateDashboard}
          onAlert={showAlert}
          onOpenAdminGovSupport={navigateAdminGovSupport}
          onOpenAdminMandiCrops={navigateAdminMandiCrops}
        />
      );
    }

    if (route.view === 'admin-gov-support') {
      if (user?.role !== 'admin') {
        return <DashboardHome user={user} onOpenModule={navigateModule} />;
      }
      return <AdminGovSupport onBack={navigateProfile} onAlert={showAlert} />;
    }

    if (route.view === 'admin-mandi-crops') {
      if (user?.role !== 'admin') {
        return <DashboardHome user={user} onOpenModule={navigateModule} />;
      }
      return <AdminMandiCrops onBack={navigateProfile} onAlert={showAlert} />;
    }

    // Role-protected Equipment Owner routes
    if (
      route.view === 'owner-equipment' ||
      route.view === 'owner-bookings' ||
      route.view === 'owner-add-equipment' ||
      route.view === 'owner-edit-equipment'
    ) {
      if (!isOwner) {
        return <DashboardHome user={user} onOpenModule={navigateModule} />;
      }
      if (route.view === 'owner-bookings') {
        return <OwnerBookings onBack={navigateDashboard} onAlert={showAlert} />;
      }
      if (route.view === 'owner-equipment') {
        return (
          <OwnerEquipmentList
            onBack={navigateDashboard}
            onAdd={navigateOwnerAdd}
            onEdit={navigateOwnerEdit}
            onAlert={showAlert}
          />
        );
      }
      if (route.view === 'owner-add-equipment') {
        return (
          <OwnerEquipmentForm
            onBack={navigateOwnerEquipment}
            onSaved={(msg) => {
              navigateOwnerEquipment();
              showAlert(msg, 'success');
            }}
            onAlert={showAlert}
          />
        );
      }
      return (
        <OwnerEquipmentForm
          equipmentId={route.equipmentId}
          onBack={navigateOwnerEquipment}
          onSaved={(msg) => {
            navigateOwnerEquipment();
            showAlert(msg, 'success');
          }}
          onAlert={showAlert}
        />
      );
    }

    if (route.view === 'farmer-bookings' && user?.role === 'farmer') {
      return (
        <FarmerBookings
          onBack={() => navigateModule('equipment')}
          onAlert={showAlert}
        />
      );
    }

    if (route.view === 'farmer-book' && user?.role === 'farmer' && bookingEquipment) {
      return (
        <FarmerBookingForm
          equipment={bookingEquipment}
          onBack={() => navigateModule('equipment')}
          onSuccess={(_booking, msg) => {
            setBookingEquipment(null);
            navigateFarmerBookings();
            showAlert(msg, 'success');
          }}
          onAlert={showAlert}
        />
      );
    }

    if (route.view === 'module' && route.moduleKey) {
      if (route.moduleKey === 'equipment' && user?.role === 'farmer') {
        return (
          <NearbyEquipment
            onBack={navigateDashboard}
            onOpenProfile={navigateProfile}
            onOpenMyBookings={navigateFarmerBookings}
            onBookEquipment={(item) => {
              setBookingEquipment(item);
              setRoute({ view: 'farmer-book', moduleKey: null, equipmentId: null });
              showAlert('', 'error');
            }}
          />
        );
      }
      if (route.moduleKey === 'government-support') {
        return <GovSupportPage onBack={navigateDashboard} onAlert={showAlert} />;
      }
      if (route.moduleKey === 'weather-forecast') {
        return <WeatherPage onBack={navigateDashboard} onOpenProfile={navigateProfile} />;
      }
      if (route.moduleKey === 'mandi-prices') {
        return <MandiPricesPage onBack={navigateDashboard} onOpenProfile={navigateProfile} />;
      }
      return <ModulePlaceholder moduleKey={route.moduleKey} onBack={navigateDashboard} />;
    }

    if (isOwner) {
      return (
        <OwnerDashboard
          user={user}
          onOpenMyEquipment={navigateOwnerEquipment}
          onOpenAddEquipment={navigateOwnerAdd}
          onOpenBookings={navigateOwnerBookings}
        />
      );
    }

    return <DashboardHome user={user} onOpenModule={navigateModule} />;
  }

  return (
    <>
      <Header
        user={user}
        onHome={navigateDashboard}
        onProfile={navigateProfile}
        onLogout={handleLogout}
      />

      <main className="container">
        {alert.message && (
          <div className={`alert ${alert.type}`} role="alert" aria-live="polite">
            {alert.message}
          </div>
        )}

        {checkingAuth ? (
          <div className="card auth-card" style={{ margin: '0 auto', textAlign: 'center' }}>
            <p className="hint" style={{ margin: 0 }}>Loading Agro Assist...</p>
          </div>
        ) : !user ? (
          <AuthPage
            onAuthSuccess={(loggedInUser, msg) => {
              setUser(loggedInUser);
              window.location.hash = 'dashboard';
              setRoute({ view: 'dashboard', moduleKey: null, equipmentId: null });
              showAlert(msg, 'success');
            }}
            onAlert={showAlert}
          />
        ) : (
          <section className="dashboard-wrapper">
            {user.mustChangePassword && (
              <div className="notice">
                You are using your mobile number as your password. Open{' '}
                <a
                  href="#profile"
                  className="text-link"
                  onClick={(e) => {
                    e.preventDefault();
                    navigateProfile();
                  }}
                >
                  Profile
                </a>{' '}
                to change it for better safety.
              </div>
            )}

            {renderAuthenticatedView()}
          </section>
        )}
      </main>
    </>
  );
}
