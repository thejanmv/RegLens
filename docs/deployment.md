# Deployment

RegLens was deployed to Google Cloud Run in Sydney on 2027-01-01 for a short demo and
removed the same day. It was private: only the owner's Google account could open it.

## Setup

| Part | Choice | Why |
|---|---|---|
| Access | Google sign-in required | Short demo; nobody else can use up the model quota |
| Size | 1 CPU, 1 GB, 0 to 1 instances | Off when idle, and cost cannot grow with traffic |
| Keys | Secret Manager, Sydney | Not in the image or the service settings |
| App identity | Its own service account | Can read four secrets and has no other role |
| Region | Sydney, same as the database | Shorter trips between app and database |
| Spending | Budget alert at A$1 | It warns only; it does not stop charges |

## What was measured

| Check | Result |
|---|---|
| Request without sign-in | 403 |
| Cold start, from Google's logs | about 12 s |
| Three questions, warm | 3.2 s and 3.2 s answered, 1.5 s declined |
| Image in storage | 276 MB |

Three questions show that it works, not how it performs under load.

## What was learned

- Traces arrived in Langfuse late. Cloud Run slows the CPU between requests, which probably holds up
  sending in the background. A service kept online should send each trace before it replies.
- The model library logs a harmless warning at startup, because its cache files are not readable by
  the app's user. Search still works. Setting their permissions in the Dockerfile would remove it.

## Repeat it

```bash
P=your-project-id R=australia-southeast1
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com --project $P
gcloud artifacts repositories create reglens --repository-format=docker --location=$R --project $P
gcloud iam service-accounts create reglens-app --project $P
# For each of database-url, groq-api-key, langfuse-public-key and langfuse-secret-key, paste the
# value, then press Ctrl-D twice:
gcloud secrets create NAME --data-file=- --replication-policy=user-managed --locations=$R --project $P
gcloud secrets add-iam-policy-binding NAME --project $P --role=roles/secretmanager.secretAccessor \
  --member=serviceAccount:reglens-app@$P.iam.gserviceaccount.com
gcloud auth configure-docker $R-docker.pkg.dev
docker build --platform linux/amd64 -t $R-docker.pkg.dev/$P/reglens/app:demo .
docker push $R-docker.pkg.dev/$P/reglens/app:demo
gcloud run deploy reglens --project $P --region $R --image $R-docker.pkg.dev/$P/reglens/app:demo \
  --service-account reglens-app@$P.iam.gserviceaccount.com --no-allow-unauthenticated \
  --cpu 1 --memory 1Gi --min-instances 0 --max-instances 1 --concurrency 8 --cpu-boost \
  --set-env-vars LANGFUSE_HOST=https://your-langfuse-host \
  --set-secrets DATABASE_URL=database-url:1   # add the other three the same way, separated by commas
gcloud run services proxy reglens --project $P --region $R   # opens it on localhost as you
```

## Take it down

1. Shut down the Google Cloud project, which removes the service, image and secrets:
   `gcloud projects delete $P`. Delete the budget alert separately; it belongs to the billing account.
2. Delete the Neon and Langfuse projects.
3. Revoke the Groq and Langfuse keys, and empty `.env`.
4. Sign `gcloud` out: `gcloud auth revoke`.
