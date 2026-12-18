# Azure deployment pathway (not deployed)

Local Compose uses PostgreSQL with TimescaleDB. For a production pilot consider Azure Container Apps (FastAPI) and Azure Static Web Apps (built frontend). Check whether your chosen Azure Database for PostgreSQL Flexible Server configuration supports the required TimescaleDB extension; otherwise use a compatible managed Timescale service or PostgreSQL without hypertables (requires code changes).

Before deployment add HTTPS, Entra authentication, Key Vault, private database connectivity, backups, monitoring, audit logging, migrations, RBAC, tenant isolation, data retention, and an engineering validation process. Replace local-only database credentials and CORS. Do not deploy the Vite dev server publicly.
