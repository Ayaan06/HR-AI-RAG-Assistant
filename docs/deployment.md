# Deployment

Compose starts PostgreSQL/pgvector, Redis, migration/seed initialization, API,
worker and frontend. Application containers run as non-root users. Database and
runtime volumes persist between restarts. Only frontend 3000 and API 8000 are
published, both on 127.0.0.1. Redis currently has no application consumers.

The frontend rewrite target is compiled at build time. Its Docker build sets
`BACKEND_URL=http://backend:8000`; local npm builds default to 127.0.0.1:8000.
Rebuild the frontend when changing this target.

GitHub Actions runs local checks and Compose smoke/browser verification. No workflow
deploys cloud resources. Review CI results in GitHub; committed workflow definitions
are not themselves evidence of successful hosted execution.

`infrastructure/azure/main.bicep` references an existing Container Apps environment,
managed identity and Key Vault, and defines an internal API app. It has not been
deployed or validated with Azure CLI. Before deployment, provision PostgreSQL with
the vector extension and TLS, configure Key Vault permissions, durable document
storage, registry authentication, migration jobs, frontend ingress, Azure OpenAI
and telemetry. Azure Blob and full cloud provisioning are not implemented.

Do not use container-local document storage for multi-replica production. Do not
increase replicas until shared storage, distributed rate limits, scheduler locking
and session configuration have been reviewed. No paid resources were provisioned.
