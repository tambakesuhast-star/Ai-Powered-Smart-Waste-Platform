# WASTEWISE — AI-Powered Smart Waste Management Platform

**Tagline:** *Turn Waste Into Worth.*

WASTEWISE is a modular, full-stack waste management platform built for India's urban and semi-urban waste ecosystem (aligned with India's Solid Waste Management Rules, 2016, E-Waste Management Rules, 2022, and DPDP Act, 2023).

## Project Structure

- `backend/` — FastAPI + SQLAlchemy (47 tables across 10 domains) + Alembic + Argon2 & JWT Auth + RBAC + Rate Limiting + CV Preprocessing + RAG Knowledge System + Gemini Vision/Chat wrapper + CSV/PDF Export.
- `web/` — React + TypeScript + Vite + Tailwind CSS + Framer Motion + TanStack Query + React Hook Form + Zod + Leaflet/OpenStreetMap + 10 Indian Languages + Web Speech API Voice Assistant + Offline Guide Caching.
- `mobile/` — React Native + Expo Router + TypeScript + React Native Paper + Expo Camera + Expo Location + Expo Notifications + Expo SecureStore + React Native Maps.

## Quick Start

### 1. Backend (FastAPI)

```powershell
cd backend
copy .env.example .env
# Optional: set GEMINI_API_KEY in .env for live Gemini Vision & Chat
python -m uvicorn app.main:app --reload --port 8000
```

- Swagger API Docs: `http://127.0.0.1:8000/docs`
- Default local dev DB: `sqlite:///./wastewise.db` (PostgreSQL + PostGIS supported via `DATABASE_URL` and `alembic`).
- Run Backend Integration Tests:
  ```powershell
  python backend/tests/run_tests.py
  ```

### 2. Web Application (React + Vite)

```powershell
cd web
npm.cmd install
npm.cmd run dev
```

- Opens at `http://localhost:5173` (proxies `/api` and `/uploads` to FastAPI on port `8000`).

### 3. Mobile Application (React Native + Expo)

```powershell
cd mobile
npm.cmd install
npx.cmd expo start
```

## Demo Accounts (Seeded for Development)

Password for all demo accounts: `WasteWise@2026`

- Citizen: `citizen@wastewise.in`
- Collector: `collector@wastewise.in`
- Recycler: `recycler@wastewise.in`
- Business / Apartment: `business@wastewise.in`
- Municipal Officer: `municipal@wastewise.in`
- Platform Admin: `admin@wastewise.in`

## Honesty, Safety & Privacy Guardrails

- **No Fabricated Live Data:** Impact numbers, municipal analytics, and activity stats are computed strictly from real database records. Sample facilities and slots are explicitly tagged (`is_sample`, `verification_status: "sample_reference"`), and unverified contact phone numbers are omitted.
- **No Exposed API Keys:** `GEMINI_API_KEY` stays strictly on the FastAPI backend. When unconfigured, the AI scanner and assistant transparently report local fallback/RAG mode and lower confidence.
- **Hazardous Waste Safety:** The scanner and WasteWise AI warn users never to open, dismantle, or identify unknown chemicals solely from an image.
- **DPDP Act, 2023:** Explicit consent at registration, `/api/v1/auth/export-data` JSON portability, and `/api/v1/auth/account` erasure/anonymization.
