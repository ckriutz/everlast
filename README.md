# Everlast

Python project managed with [uv](https://docs.astral.sh/uv/) and
[Microsoft Agent Framework](https://learn.microsoft.com/agent-framework/).

## Set up the environment

Install uv, then run these commands from the repository root in PowerShell:

```powershell
uv sync
.\.venv\Scripts\Activate.ps1
```

uv creates the local `.venv` and installs the project dependencies. The generated
`uv.lock` records resolved versions and should be committed for reproducible
installs. The Python version is selected by `.python-version`.

The project explicitly uses the Microsoft package proxy already configured on
the development machine. uv does not read pip's `pip.ini`, so the index is also
declared in `pyproject.toml`. Access to that proxy is required for dependency
installation.

Prerelease resolution is enabled because Agent Framework's integration packages
include preview dependencies. `uv.lock` pins the selected versions.

You can also run commands through uv without activating the environment:

```powershell
uv run python
```

To confirm Agent Framework is installed without calling a model:

```powershell
uv run python -c "import agent_framework; print('Agent Framework is ready')"
```

Use `uv add <package>` to add dependencies and `deactivate` to leave an activated
environment.

## Durable Task Scheduler

The `durabletask-azuremanaged` dependency provides the Azure-managed Durable Task
Scheduler worker and installs the base `durabletask` SDK automatically:

```python
from durabletask.azuremanaged.worker import DurableTaskSchedulerWorker
```

Connecting a worker also requires a scheduler endpoint and Azure credentials;
these are not configured by installing the package.

## Model configuration

No model provider or credentials are configured yet. Those will be selected when
adding the first agent. Keep local secrets in environment variables or an ignored
`.env` file; Agent Framework does not automatically load `.env` files.
