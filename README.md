# Everlast

Extract page details, project titles, project teams, and professional credentials
from PNG construction drawings with Microsoft Agent Framework and Azure Durable
Task Scheduler.

The recommended local setup runs the API, worker, and website directly on
Windows, with Azurite in either a Docker or WSL container. Commands below use
PowerShell and start from the repository root unless stated otherwise.

## Services and startup order

| Service | Purpose | Local address |
| --- | --- | --- |
| Azurite | Stores uploaded blueprint images for the API and worker | `127.0.0.1:10000` |
| Python worker | Processes orchestrations and calls the AI agents | Outbound connections; no local HTTP port |
| FastAPI API | Accepts uploads, schedules work, and reports results | `http://127.0.0.1:8000` |
| React/Vite website | Uploads a PNG and runs the agents through the API | `http://localhost:5173` |

Start Azurite first, then the worker, API, and website. Keep the last three
running in separate terminals. Durable Task Scheduler and Azure OpenAI run in
Azure; Azurite replaces only Blob storage, not those services.

## Prerequisites

- Windows with PowerShell, [uv](https://docs.astral.sh/uv/), and
  [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli).
- Python 3.12, selected by `.python-version`; uv can install it if needed.
- A supported Node.js LTS release with npm for the website.
- Either Docker Desktop running Linux containers, or WSL with the `wslc` CLI.
  Check availability with `docker version` or `wslc version`.
- An existing Azure Durable Task Scheduler and task hub.
- An Azure OpenAI resource with a deployed model supporting image input and the
  agents' tool calls.
- Network access to the Azure resources and dependency feeds. Python's
  `pyproject.toml` and the npm lockfile reference Microsoft-hosted feeds; their
  availability is required for the current dependency setup.

Creating the Azure resources is not automated by this repository. Local model
calls and orchestration execution still use Azure and can incur charges.

## 1. Install dependencies

```powershell
uv sync --frozen
npm --prefix .\src\ui ci
```

uv creates `.venv`. Activation is optional because the commands below invoke
that environment's Python explicitly. Commit `uv.lock` and
`src\ui\package-lock.json` when intentionally changing dependencies.

## 2. Configure the root `.env`

Copy the template only if `.env` does not already exist:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Fill in the root `.env`; do not create another one under `src\worker` or
`src\api`. Both Python services use `src\everlast_config.py` to load only the
root file. Existing process environment variables take precedence, blank file
values are ignored, and `.env.example` is never loaded automatically.

| Variable | What to enter |
| --- | --- |
| `DURABLE_TASK_SCHEDULER_ENDPOINT` | Required scheduler hostname and port, such as `your-scheduler.your-region.durabletask.io:443`. Copy it from your Azure scheduler resource and use host/port form without `https://`. |
| `DURABLE_TASK_TASKHUB` | Your existing task hub name. Default: `general`; the API and worker must use the same hub. |
| `DURABLE_TASK_DEPLOYMENT_MODE` | Keep `isolated_v2` unless your deployment requires another supported mode. |
| `AZURE_OPENAI_BASE_URL` | Required OpenAI v1 base URL, such as `https://your-resource.openai.azure.com/openai/v1/`. Do not append `/responses` or `/chat/completions`; the client chooses the operation. |
| `AZURE_OPENAI_MODEL` | The deployment name from your Azure resource, not necessarily the model's display name. Replace the template's `gpt-6-luna` if your deployment has another name. |
| `AZURE_TOKEN_CREDENTIALS` | Use `AzureCliCredential` for the local Windows setup described here. |
| `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` | Leave blank for Azure CLI authentication. These are only needed if deliberately selecting service-principal authentication instead. |
| `AZURITE_CONNECTION_STRING` | Use `UseDevelopmentStorage=true` when the Python services run on Windows and Azurite is published on local port `10000`. |

The template's core local settings look like this; replace both endpoint
placeholders and the deployment name as appropriate:

```dotenv
DURABLE_TASK_SCHEDULER_ENDPOINT=your-scheduler.your-region.durabletask.io:443
DURABLE_TASK_TASKHUB=general
DURABLE_TASK_DEPLOYMENT_MODE=isolated_v2
AZURE_OPENAI_BASE_URL=https://your-resource.openai.azure.com/openai/v1/
AZURE_OPENAI_MODEL=your-model-deployment
AZURE_TOKEN_CREDENTIALS=AzureCliCredential
AZURITE_CONNECTION_STRING=UseDevelopmentStorage=true
```

The storage helpers also accept `AZURE_STORAGE_CONNECTION_STRING` when
`AZURITE_CONNECTION_STRING` is unset, and an optional `AZURITE_API_VERSION`
override (default `2023-11-03`). Neither is needed for the default local setup.

Keep `.env` ignored by Git and commit only `.env.example`. Do not paste secrets
into the README or put Azure credentials in frontend `VITE_*` variables, whose
values can be exposed to browsers. Restart the API and worker after `.env`
changes; API Python-file reload does not reliably reload `.env`.

### Sign in to Azure

```powershell
az login
az account show --query "{subscription:name,subscriptionId:id,tenantId:tenantId}" --output table
```

If needed, sign in with `az login --tenant "YOUR_TENANT_ID"` and select the
subscription with `az account set --subscription "YOUR_SUBSCRIPTION_ID"`.
The worker and API use this Azure CLI session through
`AZURE_TOKEN_CREDENTIALS=AzureCliCredential`; no client secret is needed for
this local workflow.

Signing in is not the same as having resource access. Ask an administrator to
grant the identity running each service the appropriate data-plane roles:

| Identity/use | Role | Recommended scope |
| --- | --- | --- |
| API scheduling and reading results | Durable Task Data Contributor | The selected task hub |
| Worker processing tasks | Durable Task Worker | The same task hub |
| Worker agents calling the model | Cognitive Services OpenAI User | The Azure OpenAI resource |

For one developer identity running both services, Durable Task Data Contributor
includes the worker permissions, so a separate Durable Task Worker assignment
is unnecessary. A subscription/resource Contributor role alone does not
necessarily grant these data-plane permissions. See
[Durable Task Scheduler RBAC](https://learn.microsoft.com/azure/durable-task/scheduler/durable-task-scheduler-identity).

## 3. Start Azurite

Choose **one** option below. Both expose Blob storage on
`127.0.0.1:10000`; do not start both on that port. This application does not
require Azurite's Queue or Table services.

Each option uses a named volume so uploaded images survive container restarts.
Docker and `wslc` have separate container/volume stores, even when the names
match.

### Option A: Docker

```powershell
docker volume create everlast-azurite-data
docker run -d `
    --name everlast-azurite `
    -p 127.0.0.1:10000:10000 `
    -v everlast-azurite-data:/data `
    mcr.microsoft.com/azure-storage/azurite:latest `
    azurite-blob --blobHost 0.0.0.0 --blobPort 10000 --location /data
```

Inspect the container and follow its logs:

```powershell
docker ps --filter name=everlast-azurite
docker logs -f everlast-azurite
```

Pressing Ctrl+C while following logs stops only the log viewer. On later runs,
reuse the existing container instead of repeating `docker run`:

```powershell
docker start everlast-azurite
```

### Option B: WSL containers (`wslc`)

Run these commands from Windows PowerShell with a WSL installation that includes
`wslc`. They do not require Docker Desktop.

```powershell
wslc volume create everlast-azurite-data
wslc run -d `
    --name everlast-azurite `
    -p 127.0.0.1:10000:10000 `
    -v everlast-azurite-data:/data `
    mcr.microsoft.com/azure-storage/azurite:latest `
    azurite-blob --blobHost 0.0.0.0 --blobPort 10000 --location /data
```

Inspect the container and follow its logs:

```powershell
wslc container list
wslc container logs -f everlast-azurite
```

On later runs, reuse the existing container:

```powershell
wslc container start everlast-azurite
```

For either option, check the published port:

```powershell
Test-NetConnection 127.0.0.1 -Port 10000
```

`TcpTestSucceeded` should be `True`. The API creates the `blueprints` container
inside Blob storage on the first upload; you do not need to create it manually.
See the [Azurite documentation](https://learn.microsoft.com/azure/storage/common/storage-install-azurite)
for emulator details.

## 4. Start the worker

In a PowerShell terminal at the repository root:

```powershell
$env:PYTHONPATH = (Resolve-Path .\src).Path
.\.venv\Scripts\python.exe -m worker.worker
```

Keep this terminal open. Look for the worker startup message and check that
there are no authentication or connection retry errors. The worker registers
Milton, Surveyor, Labrador, and Notary along with their activities and
orchestrations.

`PYTHONPATH` is terminal-local; set it again in a new terminal. It lets Python
find the `worker` package and the shared `everlast_config` module.

## 5. Start the API

In another PowerShell terminal at the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn --app-dir .\src api.main:app --reload
```

Use `api.main:app`, **not** `src.api.main:app`. The `--app-dir .\src` argument
makes the source directory available to both the API and shared configuration.

Open [Swagger UI](http://127.0.0.1:8000/docs), or check the root endpoint:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/
```

A successful root response confirms the API is reachable, not that Azure access
or model execution has been verified.

## 6. Start the website

In a third PowerShell terminal at the repository root:

```powershell
npm --prefix .\src\ui run dev -- --strictPort
```

Open [the website](http://localhost:5173), select a PNG blueprint, and run an
agent. The Vite development server proxies `/api` requests to
`http://127.0.0.1:8000`; no additional frontend `.env` is needed for these
defaults. The website polls the API until work completes or fails.

If the API uses another port, set `VITE_API_TARGET` in the website terminal
before starting Vite, for example:

```powershell
$env:VITE_API_TARGET = "http://127.0.0.1:8001"
npm --prefix .\src\ui run dev -- --strictPort
```

The root `.env` loader is Python-only; it does not configure Vite. These
development servers are intended for local use, not public hosting.

## Verify an end-to-end request

Uploads must contain actual **PNG data**, not a PDF or a renamed JPEG. Use your
own authorized sample; `blueprint-images` is intentionally ignored by Git.
Images are stored locally in Azurite, but model processing and durable
orchestration data use Azure.

| Agent | POST endpoint | Result |
| --- | --- | --- |
| Milton | `/page_info` | Sheet/page information |
| Surveyor | `/project_title` | Project title |
| Labrador | `/project_team` | Project team and contact details |
| Labrador then Notary | `/notary_team_details` | Team credentials and seals |

All four endpoints accept multipart field `image` and return `202 Accepted`
with `instance_id` and `status_url`. For example:

```powershell
$image = "D:\path\to\your-blueprint.png"
$run = curl.exe --fail-with-body --silent --show-error `
    -F "image=@$image" http://127.0.0.1:8000/project_title | ConvertFrom-Json
$run
Invoke-RestMethod ("http://127.0.0.1:8000" + $run.status_url)
```

Poll the returned URL again while `status` is `processing`. A finished run
returns `complete` and a `result`, or `failed` and an error. On failure, inspect
the worker terminal and the orchestration in Azure Durable Task Scheduler.
Keep Azurite data available while runs or retries are active.

## Stop and restart

Press Ctrl+C in the website, API, and worker terminals. Stop Azurite using the
runtime you chose:

```powershell
docker stop everlast-azurite
# Or, for WSL containers:
wslc container stop everlast-azurite
```

The named volume retains uploads. Do not delete it while a run needs its images.
Storage cleanup is not automated by this application.

To restart, start the existing Azurite container, refresh `az login` if needed,
and repeat the worker, API, and website commands. After changing `.env`, restart
both Python services even if the API was started with `--reload`.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `No module named everlast_config` or `worker` | Run from the repository root. Use API `--app-dir .\src` and `api.main:app`; set worker `PYTHONPATH` as shown above. |
| Missing required environment variable | Fill in the root `.env`, not `.env.example` or a service-specific file. Check for process environment variables shadowing it, then restart both Python services. |
| `AADSTS7000222`, expired secret, or malformed `client_id` | For this local setup, use `AZURE_TOKEN_CREDENTIALS=AzureCliCredential`, leave service-principal fields blank, run `az login`, and restart. Check for a conflicting process-level `AZURE_TOKEN_CREDENTIALS`. |
| Azure authentication fails or access is forbidden | Confirm the CLI tenant/account, resource network access, and the data-plane roles above. Allow time for new role assignments to propagate. |
| Azure OpenAI deployment not found | Confirm the base URL belongs to the resource containing your deployment and that `AZURE_OPENAI_MODEL` is its exact deployment name. |
| Upload hangs or Blob connection is refused | Check Azurite logs, port `10000`, and `AZURITE_CONNECTION_STRING`. The API and worker must reach the same Blob storage. |
| Request stays `processing` | Keep the worker running. Confirm the API and worker use the same scheduler endpoint/task hub, and inspect worker retry errors. |
| Website cannot reach the API | Start the API on port `8000`, or set `VITE_API_TARGET` in the Vite terminal. Use the Vite proxy rather than bypassing it with an unconfigured cross-origin URL. |
| Port or container name already in use | Start the existing Azurite container rather than creating another. Use only one storage runtime, and check existing listeners before changing ports. |
| Dependency restore cannot reach a feed | Check access/authentication for the Microsoft-hosted feeds referenced by the manifests and lockfiles. Do not commit feed credentials. |
| Upload returns `400` or `415` | Supply a nonempty PNG file in multipart field `image`; PDF uploads are not currently supported. |

## Development checks and container boundaries

Configuration tests and the website production build can be run with:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s .\tests -v
npm --prefix .\src\ui run build
```

The configuration tests do not require live Azure resources. Building the
website alone does not deploy the API or configure a production `/api` proxy.

This guide containerizes **Azurite only**. The existing worker Dockerfile still
references `src\worker\tasks`, which no longer exists; it needs updating for
the current activities/orchestrators before it is a supported startup path.
Containerized Python services would also need their own reachable storage
endpoint and an authentication method available inside the container.
`UseDevelopmentStorage=true` points to the container's own loopback when used
there, and a Windows `az login` session is not automatically inherited.

For Azure deployment, inject configuration per service and prefer managed
identities instead of client secrets. Treat deployment automation, production
authentication, and upload retention/cleanup as separate work.
