const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');
const POLL_INTERVAL_MS = 1500;

function normalizeStatus(rawStatus) {
  if (!rawStatus) return 'processing';
  const value = String(rawStatus).toLowerCase();
  if (value === 'sent' || value === 'pending' || value === 'queued') return 'sent';
  if (value === 'processing' || value === 'running' || value === 'in_progress') return 'processing';
  if (value === 'complete' || value === 'completed' || value === 'succeeded') return 'complete';
  if (value === 'failed' || value === 'error' || value === 'terminated' || value === 'canceled') {
    return 'failed';
  }
  return 'processing';
}

function extractResult(payload) {
  const value = payload?.result ?? payload?.message ?? payload?.output ?? null;
  if (value === null || value === undefined) return null;
  return typeof value === 'string' ? value : JSON.stringify(value, null, 2);
}

function buildUrl(path) {
  if (/^https?:\/\//i.test(path)) return path;
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return `${API_BASE}${normalized}`;
}

function sleep(ms, signal) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException('Aborted', 'AbortError'));
      return;
    }
    const timer = setTimeout(resolve, ms);
    signal?.addEventListener(
      'abort',
      () => {
        clearTimeout(timer);
        reject(new DOMException('Aborted', 'AbortError'));
      },
      { once: true }
    );
  });
}

async function readResponseBody(response) {
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return response.json();
  }
  const text = await response.text();
  return text ? { message: text } : {};
}

/**
 * Triggers an agent via the API and follows DTS execution until completion.
 * Supports both:
 *  - Async DTS flow: API returns { instance_id, status, status_url? } and UI polls for updates
 *  - Sync flow: API returns { message | result, instance_id? } directly
 */
export async function executeAgent({ agent, file, onUpdate, signal }) {
  if (agent.uploadField && !file) {
    onUpdate({
      status: 'failed',
      detail: 'Missing input file',
      instanceId: null,
      result: null,
      error: `Please select a PNG file above before running ${agent.name}.`,
    });
    return;
  }

  onUpdate({
    status: 'sent',
    detail: 'Dispatching request to API…',
    instanceId: null,
    result: null,
    error: null,
  });

  const formData = new FormData();
  formData.append('agent_id', agent.id);
  if (file) {
    formData.append(agent.uploadField || 'file', file, file.name);
  }

  let response;
  try {
    response = await fetch(buildUrl(agent.endpoint), {
      method: 'POST',
      body: formData,
      signal,
    });
  } catch (err) {
    if (err.name === 'AbortError') return;
    onUpdate({
      status: 'failed',
      detail: 'Unable to reach API',
      error: `Could not connect to API (${err.message}). Make sure the FastAPI server is running.`,
    });
    return;
  }

  const payload = await readResponseBody(response);

  if (!response.ok) {
    const errorMsg =
      payload?.detail || payload?.error || payload?.message || `API returned ${response.status}`;
    onUpdate({
      status: 'failed',
      detail: `Request failed (${response.status})`,
      error: typeof errorMsg === 'string' ? errorMsg : JSON.stringify(errorMsg),
    });
    return;
  }

  const instanceId = payload?.instance_id || payload?.instanceId || null;
  const statusUrl =
    payload?.status_url ||
    payload?.statusUrl ||
    (instanceId ? `/agents/${agent.id}/status/${encodeURIComponent(instanceId)}` : null);

  // If the API returned a final result right away (sync endpoint)
  const initialStatus = payload?.status ? normalizeStatus(payload.status) : null;
  const directResult = extractResult(payload);
  if (
    response.status !== 202 &&
    (initialStatus === 'complete' || (!statusUrl && directResult !== null))
  ) {
    onUpdate({
      status: 'complete',
      detail: 'Completed via Durable Task Scheduler',
      instanceId,
      result: directResult ?? 'Done.',
      error: null,
    });
    return;
  }

  if (initialStatus === 'failed') {
    onUpdate({
      status: 'failed',
      detail: 'Execution failed in DTS',
      instanceId,
      error: payload?.error || payload?.detail || directResult || 'Agent execution failed.',
    });
    return;
  }

  // Otherwise poll the API for DTS status updates
  onUpdate({
    status: initialStatus === 'sent' ? 'sent' : 'processing',
    detail: payload?.custom_status || payload?.detail || 'Scheduled in Durable Task Scheduler…',
    instanceId,
  });

  if (!statusUrl) {
    onUpdate({
      status: 'complete',
      detail: 'Request accepted',
      instanceId,
      result: directResult ?? 'Accepted by API.',
    });
    return;
  }

  while (!signal?.aborted) {
    try {
      await sleep(POLL_INTERVAL_MS, signal);
    } catch (err) {
      if (err.name === 'AbortError') return;
      throw err;
    }

    let pollResponse;
    try {
      pollResponse = await fetch(buildUrl(statusUrl), { signal });
    } catch (err) {
      if (err.name === 'AbortError') return;
      onUpdate({
        status: 'failed',
        detail: 'Lost connection while polling',
        instanceId,
        error: `Polling error: ${err.message}`,
      });
      return;
    }

    const pollData = await readResponseBody(pollResponse);
    if (!pollResponse.ok) {
      const errorMsg =
        pollData?.detail || pollData?.error || `Status check failed (${pollResponse.status})`;
      onUpdate({
        status: 'failed',
        detail: `Status error (${pollResponse.status})`,
        instanceId,
        error: typeof errorMsg === 'string' ? errorMsg : JSON.stringify(errorMsg),
      });
      return;
    }

    const nextStatus = normalizeStatus(pollData?.status || pollData?.runtime_status);
    const customDetail =
      typeof pollData?.custom_status === 'string'
        ? pollData.custom_status
        : pollData?.custom_status
          ? JSON.stringify(pollData.custom_status)
          : pollData?.detail || null;

    if (nextStatus === 'complete') {
      onUpdate({
        status: 'complete',
        detail: customDetail || 'Completed',
        instanceId,
        result: extractResult(pollData) ?? 'Completed with no output.',
        error: null,
      });
      return;
    }

    if (nextStatus === 'failed') {
      onUpdate({
        status: 'failed',
        detail: customDetail || 'Failed',
        instanceId,
        error: pollData?.error || pollData?.detail || extractResult(pollData) || 'Task failed.',
      });
      return;
    }

    onUpdate({
      status: nextStatus,
      detail:
        customDetail ||
        (nextStatus === 'sent' ? 'Queued in Durable Task Scheduler…' : 'Processing in worker…'),
      instanceId,
    });
  }
}
