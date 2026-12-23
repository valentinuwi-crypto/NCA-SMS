# NCA School Management System

A JavaScript school-management application built with Node.js, Express, EJS, and Prisma. The application uses Neon PostgreSQL for production and local development.

## Structure

```text
backend/src/       Express server, authentication, middleware, and routes
frontend/views/    EJS server-rendered pages
frontend/static/   CSS and browser JavaScript
database/          Prisma schema and Neon seed script
```

## Requirements

- Node.js 20 or newer
- A Neon PostgreSQL `DATABASE_URL`

## Setup

1. Install dependencies:

   ```powershell
   npm install
   ```

2. Copy `.env.example` to `.env` and set `DATABASE_URL` and `SESSION_SECRET`.

3. Generate the Prisma client:

   ```powershell
   npm run db:generate
   ```

4. Seed the requested accounts:

   ```powershell
   npm run db:seed
   ```

5. Start the application:

   ```powershell
   npm start
   ```

Open <http://localhost:8000/>.

## Accounts

- Admin: `admin@nca.rw`
- Teacher: `teacher@nca.rw`
- Password for both: `NCA2026`

The seed script updates these accounts in Neon. Change the password for a public deployment.

## Database

Prisma uses `DATABASE_URL` and the Neon serverless adapter, so the application connects to Neon through its serverless WebSocket transport.

The schema maps to the existing Neon tables created by the previous Django version. The application does not require a local SQLite database.

## Commands

- `npm run dev` — start with Node watch mode
- `npm start` — start the server
- `npm run db:generate` — generate Prisma Client
- `npm run db:seed` — create/update the Admin and Teacher accounts
- `npm test` — run JavaScript tests

## Windows shortcut

Double-click `start.bat`. It installs dependencies, generates Prisma Client, seeds the accounts, and starts the server.
