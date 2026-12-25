# Agro Assist

Agro Assist is a full-stack web application built to help farmers access nearby agricultural equipment, government support programs, local weather forecasts, and live mandi crop prices using their saved profile location.

---

## Features (Phases 1–5)

1. **Phase 1 — Authentication & Profiles (`accounts`)**
   - Registration and login for Farmers and Equipment Owners (session cookies + CSRF protection).
   - Role-based access control (`farmer`, `equipment_owner`, `staff`, `admin`).
   - Profile management storing village, mandal, district, and state.
   - Password change and Admin user management panel.

2. **Phase 2 — Equipment Management & Bookings (`equipment`)**
   - Equipment Owners can add, edit, manage availability, and handle booking requests.
   - Farmers can browse nearby equipment and create/manage bookings.
   - Optional backend-only distance estimation service.

3. **Phase 3 — Government Schemes, Loans & Subsidies (`gov_support`)**
   - Browse active government schemes, crop loans, and subsidies.
   - Admin-only management panel to add, edit, activate/deactivate, and delete entries.

4. **Phase 4 — Weather Forecast (`weather`)**
   - Automatically fetches current weather and a 7-day forecast using the farmer's saved village, district, and state via Open-Meteo (free, keyless).

5. **Phase 5 — Live Mandi Prices (`mandi`)**
   - Admin-only crop list management (add, edit, activate/deactivate, delete, case-insensitive duplicate prevention).
   - Automatically displays latest available mandi prices for active admin-configured crops filtered strictly to the farmer's saved district and state.
   - Shows modal, minimum, and maximum prices (`₹ / quintal`, where **1 quintal = 100 kg**), original market price date, source, and fresh/cached status.
   - Backend caching (respecting upstream 30-minute `Cache-Control`) and same-location PostgreSQL fallback (`MandiPriceRecord`) if the upstream API is temporarily unavailable.

---

## Tech Stack

- **Backend:** Python, Django 6, Django REST Framework, `django-cors-headers`, `python-dotenv`, PostgreSQL (`psycopg` / `psycopg2-binary`).
- **Frontend:** React 19, Vite 6, plain responsive CSS (green-and-white theme).
- **Database:** PostgreSQL (Supabase-compatible).

---

## Architecture

```text
React + Vite Frontend (127.0.0.1:5173)
        │  (/api proxied via Vite in dev)
        ▼
Django + DRF Backend (127.0.0.1:8000)
        ├── PostgreSQL / Supabase (accounts, equipment, gov_support, mandi)
        ├── Open-Meteo Geocoding & Forecast API (weather)
        └── api.dharun.dev/v1/mandi (Agmarknet via data.gov.in, cached server-side)
```

All external API calls happen strictly on the Django backend. No API keys, database credentials, or external mandi calls are placed in the React frontend.

---

## Local Setup

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `backend/.env.example` to `backend/.env` and fill in your real local/Supabase values:

```powershell
Copy-Item .env.example .env
```

Apply database migrations:

```powershell
python manage.py migrate
```

*(Optional)* Seed initial Admin and Staff accounts by setting explicit environment variables first:

```powershell
$env:AGRO_ADMIN_PASSWORD = "your-strong-admin-password"
$env:AGRO_STAFF_PASSWORD = "your-strong-staff-password"
python manage.py seed_agro_accounts
```

Start the Django development server:

```powershell
python manage.py runserver 127.0.0.1:8000
```

### 2. Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173/** in your browser.

---

## Environment Variables (`backend/.env`)

| Variable | Required | Description |
| :--- | :---: | :--- |
| `DJANGO_SECRET_KEY` | Yes | Django secret key (use a strong random value in production) |
| `DJANGO_DEBUG` | Yes | `True` for local development, `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Yes | Comma-separated allowed hostnames |
| `DB_NAME` | Yes | PostgreSQL database name |
| `DB_USER` | Yes | PostgreSQL username |
| `DB_PASSWORD` | Yes | PostgreSQL password |
| `DB_HOST` | Yes | PostgreSQL host |
| `DB_PORT` | Yes | PostgreSQL port (default `5432`) |
| `DB_SSLMODE` | Yes | SSL mode (e.g. `require` for Supabase) |
| `GEMINI_API_KEY` | Optional | Backend-only API key for equipment distance estimation |
| `GEMINI_MODEL` | Optional | Gemini model name (default `gemini-3.1-flash-lite`) |
| `GEMINI_TIMEOUT_SECONDS` | Optional | Request timeout in seconds (default `15`) |
| `AGRO_ADMIN_PASSWORD` | Seed only | Required only when running `seed_agro_accounts` to create an Admin |
| `AGRO_STAFF_PASSWORD` | Seed only | Required only when running `seed_agro_accounts` to create a Staff user |

---

## Admin & Farmer Functionality

- **Farmer:** Register/login, update saved location (`village`, `mandal`, `district`, `state`), browse & book nearby equipment, read government schemes/loans/subsidies, view 7-day weather forecast, and view Live Mandi Prices automatically for their saved district and state.
- **Equipment Owner:** Manage owned equipment listings and respond to farmer booking requests.
- **Admin:** Manage users, manage Government Support entries (**Profile → Manage Government Support**), and manage Mandi crops (**Profile → Manage Mandi Crops**). Staff and Farmers cannot manage crops or government support entries.

---

## API Overview

| Prefix | Module | Key Endpoints |
| :--- | :--- | :--- |
| `/api/` | `accounts` | `auth/csrf`, `auth/register`, `auth/login`, `auth/logout`, `auth/me`, `auth/change-password`, `admin/users` |
| `/api/equipment/` | `equipment` | Owner listings, marketplace, and booking endpoints |
| `/api/gov-support/` | `gov_support` | Public read (`/`), Admin CRUD (`/admin/`) |
| `/api/weather/` | `weather` | `GET /` (uses authenticated user's saved location) |
| `/api/mandi/` | `mandi` | `GET /crops/`, `GET /prices/`, Admin CRUD `/admin/crops/` & `/admin/crops/<id>/` |

---

## Important Limitations & API Attributions

- **Mandi Prices Data Source:** `https://api.dharun.dev/v1/mandi`, which mirrors the official Agmarknet dataset published on **data.gov.in** (`resource/9ef84268-d588-465a-a308-a864a43d0070`) under the **Government Open Data License - India**.
- **Daily Reporting Gaps:** Not every district or market reports prices to Agmarknet every day (e.g., Suryapet may return `0` records on days with no reporting). Missing crops display `"Price currently unavailable for this crop."` without invented data.
- **Weather Data Source:** [Open-Meteo](https://open-meteo.com/) Geocoding and Forecast APIs (free for non-commercial use).
- **Production Hardening:** Before deploying publicly, set `DJANGO_DEBUG=False`, configure production `ALLOWED_HOSTS` / `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS`, enable HTTPS security settings (`SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`), configure a production email backend, and rotate all credentials.
