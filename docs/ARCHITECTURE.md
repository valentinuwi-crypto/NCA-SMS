# NCA School Management - JavaScript Architecture

The application is a server-rendered Node.js application using Express, EJS, Prisma, and Neon PostgreSQL.

## Request flow

```text
Browser
  -> Express routes (backend/src/routes)
  -> authentication middleware
  -> Prisma Client
  -> Neon PostgreSQL
  -> EJS page (frontend/views)
  -> browser JavaScript and CSS (frontend/static)
```

## Backend

- `backend/src/server.js` starts the Express server.
- `backend/src/app.js` configures views, static files, sessions, middleware, and routes.
- `backend/src/routes/` contains authentication, dashboard, school, and academic routes.
- `backend/src/middleware/auth.js` loads authenticated users and enforces role checks.
- `backend/src/lib/password.js` verifies existing Django PBKDF2 password hashes.
- `backend/src/lib/prisma.js` creates the Prisma client with the Neon serverless adapter.

## Frontend

- `frontend/views/` contains server-rendered EJS pages.
- `frontend/static/css/style.css` contains the application styles.
- `frontend/static/js/app.js` adds form feedback, password visibility, loading, and persistence enhancements.

## Database

- `database/schema.prisma` maps Prisma models to the existing Neon PostgreSQL tables.
- `database/seed.js` creates or updates the Admin and Teacher accounts.
- `DATABASE_URL` selects the Neon database.
- Prisma's `@prisma/adapter-neon` uses Neon's serverless WebSocket transport.

## Authentication

The login route finds a user case-insensitively, verifies the existing PBKDF2 password hash, and stores the user ID in a signed cookie session. Admin-only routes check `role === 'ADMIN'` or `isSuperuser`.
