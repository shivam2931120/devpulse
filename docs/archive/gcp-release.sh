# Historical GCP plan. Render is the approved active deployment as of 18 December 2026.
#!/usr/bin/env bash
set -euo pipefail

: "${PROJECT:?}" "${REGION:?}" "${REGISTRY:?}" "${SQL_INSTANCE:?}"
: "${RUNTIME_SA:?}" "${SERVICE_HOST:?}" "${GITHUB_SHA:?}"
: "${DJANGO_KEY_VERSION:?}" "${DB_PASSWORD_VERSION:?}" "${GOOGLE_SECRET_VERSION:?}"
service=devpulse
registry_host="${REGION}-docker.pkg.dev"
repository="${registry_host}/${PROJECT}/${REGISTRY}/devpulse"
tag="${repository}:${GITHUB_SHA}"
gcloud auth configure-docker "$registry_host" --quiet
docker build --tag "$tag" .
docker push "$tag"
digest=$(gcloud artifacts docker images describe "$tag" --format='value(image_summary.digest)')
[[ $digest == sha256:* ]]
image="${repository}@${digest}"

env_vars="DEVPULSE_ENV=production,PGHOST=/cloudsql/${SQL_INSTANCE},PGPORT=5432,DJANGO_ALLOWED_HOSTS=${SERVICE_HOST},DJANGO_CSRF_ORIGINS=https://${SERVICE_HOST}"
db_secrets="DJANGO_SECRET_KEY=devpulse-django-key:${DJANGO_KEY_VERSION},PGPASSWORD=devpulse-db-password:${DB_PASSWORD_VERSION}"
web_secrets="${db_secrets},GOOGLE_CLIENT_ID=devpulse-google-id:1,GOOGLE_CLIENT_SECRET=devpulse-google-secret:${GOOGLE_SECRET_VERSION}"
common=(--project "$PROJECT" --region "$REGION" --image "$image"
  --service-account "$RUNTIME_SA" --set-cloudsql-instances "$SQL_INSTANCE" --set-env-vars "$env_vars")
job=(--tasks 1 --parallelism 1 --max-retries 0 --task-timeout 600s --cpu 1 --memory 512Mi
  --set-secrets "$db_secrets" --command python)

gcloud run jobs deploy "${service}-migrate" "${common[@]}" "${job[@]}" --args manage.py,migrate,--noinput
gcloud run jobs execute "${service}-migrate" --project "$PROJECT" --region "$REGION" --wait
gcloud run jobs deploy "${service}-sync" "${common[@]}" "${job[@]}" --args manage.py,sync_data

# Public invocation reaches the sign-in page. Dashboard access requires approved OAuth.
gcloud run deploy "$service" "${common[@]}" --set-secrets "$web_secrets"  \
  --min-instances 0 --max-instances 4 --concurrency 8 --cpu 1 --memory 512Mi --port 8080  \
  --startup-probe tcpSocket.port=8080 --no-invoker-iam-check --quiet
curl -fsS --retry 3 "https://${SERVICE_HOST}/health/"
curl -fsS "https://${SERVICE_HOST}/login/" | awk '/Sign in with Google/ {found=1} END {exit !found}'
demo_status=$(curl -sS -o /dev/null -w '%{http_code}' "https://${SERVICE_HOST}/demo/login/")
[[ $demo_status == 404 ]]
