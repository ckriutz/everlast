import os
from uuid import uuid4

from azure.identity import DefaultAzureCredential
from durabletask.azuremanaged.client import DurableTaskSchedulerClient
from durabletask.client import OrchestrationStatus
from fastapi import FastAPI, File, HTTPException, UploadFile
from everlast_config import require_env
from api.tools.azurite_blob import add_blob

# Configure the Durable Task Scheduler client and AI agent client
SCHEDULER_ENDPOINT = require_env("DURABLE_TASK_SCHEDULER_ENDPOINT")
TASKHUB = os.getenv("DURABLE_TASK_TASKHUB", "general")

scheduler_client = DurableTaskSchedulerClient(
    host_address=SCHEDULER_ENDPOINT,
    taskhub=TASKHUB,
    token_credential=DefaultAzureCredential(),
    secure_channel=True,
)

# Create FastAPI instance
app = FastAPI(title="Example FastAPI App for Durable Task Scheduler!", version="0.3")


# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Welcome to the FastAPI example!"}

# page_info uses the Milton agent to extract info about the page that was passed in as an image.
@app.post("/page_info", status_code=202)
def get_page_info(image: UploadFile = File(...)):
    verify_png_upload(image)

    # Store the upload first so the worker can fetch it as soon as DTS starts.
    blob_name = f"uploads/{uuid4().hex}.png"
    add_blob("blueprints", blob_name, image.file, overwrite=False)
    instance_id = scheduler_client.schedule_new_orchestration("milton_orchestrator", input=blob_name)
    return {"instance_id": instance_id, "status": "sent", "status_url": f"/page_info/{instance_id}"}

@app.get("/page_info/{instance_id}")
def get_page_info_status(instance_id: str):
    return get_run_status(instance_id, "milton_orchestrator", "Milton")

# project_title uses the Surveyor agent to extract the overall project title from a PNG blueprint.
@app.post("/project_title", status_code=202)
def get_project_title(image: UploadFile = File(...)):
    verify_png_upload(image)

    blob_name = f"uploads/{uuid4().hex}.png"
    add_blob("blueprints", blob_name, image.file, overwrite=False)
    instance_id = scheduler_client.schedule_new_orchestration("surveyor_orchestrator", input=blob_name)
    return {"instance_id": instance_id, "status": "sent", "status_url": f"/project_title/{instance_id}"}

@app.get("/project_title/{instance_id}")
def get_project_title_status(instance_id: str):
    return get_run_status(instance_id, "surveyor_orchestrator", "Surveyor")


# project_team uses the Labrador agent to extract project team details from a PNG blueprint.
@app.post("/project_team", status_code=202)
def get_project_team(image: UploadFile = File(...)):
    verify_png_upload(image)

    blob_name = f"uploads/{uuid4().hex}.png"
    add_blob("blueprints", blob_name, image.file, overwrite=False)
    instance_id = scheduler_client.schedule_new_orchestration("labrador_orchestrator", input=blob_name)
    return {"instance_id": instance_id, "status": "sent", "status_url": f"/project_team/{instance_id}"}


@app.get("/project_team/{instance_id}")
def get_project_team_status(instance_id: str):
    return get_run_status(instance_id, "labrador_orchestrator", "Labrador")


# notary_team_details runs Labrador followed by Notary to verify team credentials & seals from a PNG blueprint.
@app.post("/notary_team_details", status_code=202)
def get_notary_team_details(image: UploadFile = File(...)):
    verify_png_upload(image)

    blob_name = f"uploads/{uuid4().hex}.png"
    add_blob("blueprints", blob_name, image.file, overwrite=False)
    instance_id = scheduler_client.schedule_new_orchestration("notary_team_details_orchestrator", input=blob_name)
    return {"instance_id": instance_id, "status": "sent", "status_url": f"/notary_team_details/{instance_id}"}


@app.get("/notary_team_details/{instance_id}")
def get_notary_team_details_status(instance_id: str):
    return get_run_status(instance_id, "notary_team_details_orchestrator", "Notary")


def verify_png_upload(image: UploadFile) -> None:
    signature = image.file.read(8)
    if not signature:
        raise HTTPException(status_code=400, detail="Uploaded image is empty.")
    if signature != b"\x89PNG\r\n\x1a\n":
        raise HTTPException(status_code=415, detail="Uploaded file must be a PNG image.")
    image.file.seek(0)



def get_run_status(instance_id: str, orchestration_name: str, label: str):
    state = scheduler_client.get_orchestration_state(instance_id)
    if state is None or state.name != orchestration_name:
        raise HTTPException(status_code=404, detail=f"{label} run not found.")
    if state.runtime_status == OrchestrationStatus.COMPLETED:
        return {"status": "complete", "result": state.get_output(str)}
    if state.runtime_status in (OrchestrationStatus.FAILED, OrchestrationStatus.TERMINATED):
        return {"status": "failed", "error": f"{label} run failed. See the DTS instance for details."}
    return {"status": "processing"}
