# CrisisMesh frontend

Run the backend on `http://localhost:8001`, copy `.env.example` to `.env.local`, and run:

```powershell
npm install
npm run dev
```

The app is a Next.js PWA with citizen, coordinator, responder, and admin workspaces. Public Supabase settings belong in `.env.local`; never put a service-role key in a `NEXT_PUBLIC_` variable.

Checks:

```powershell
npm run generate:api
npm run typecheck
npm run build
npm test
```

Node.js 22.13+ is required for the test script.
