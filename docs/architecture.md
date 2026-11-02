# Architecture

The Next.js App Router frontend groups domain logic by feature. FastAPI is a modular monolith. Each business module separates routing, services, repositories, persistent models, and validation schemas. The browser reaches finance records through the versioned API. Supabase provides PostgreSQL, Auth and private receipt storage. React Query, React Hook Form, Zod, and Recharts are planned as their feature code is introduced.

Authenticate bearer tokens on the backend and check current organization membership for every scoped operation. The AI directory stays in the backend. A shared OpenRouter provider and orchestrator call permission-checked business services for verified facts. A PostgreSQL job worker shares the API codebase. Deployment targets Vercel and a Python host.
