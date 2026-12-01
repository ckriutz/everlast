const STEPS = [
  { key: 'sent', label: 'Sent' },
  { key: 'processing', label: 'Processing' },
  { key: 'complete', label: 'Complete' },
];

const STATUS_LABELS = {
  idle: 'Idle',
  sent: 'Sent',
  processing: 'Processing',
  complete: 'Complete',
  failed: 'Failed',
};

function getStepState(stepKey, currentStatus) {
  const order = { idle: -1, sent: 0, processing: 1, complete: 2, failed: 1 };
  const currentIdx = order[currentStatus] ?? -1;
  const stepIdx = STEPS.findIndex((s) => s.key === stepKey);

  if (currentStatus === 'failed') {
    if (stepIdx === 0) return 'done';
    if (stepIdx === 1) return 'error';
    return 'upcoming';
  }
  if (currentStatus === 'complete') return 'done';
  if (stepIdx < currentIdx) return 'done';
  if (stepIdx === currentIdx) return 'active';
  return 'upcoming';
}

function parseJsonResult(result) {
  if (typeof result !== 'string') return null;
  const cleaned = result
    .trim()
    .replace(/^```(?:json)?\s*/i, '')
    .replace(/\s*```$/, '')
    .trim();
  if (!cleaned.startsWith('[') && !cleaned.startsWith('{')) return null;

  try {
    return JSON.parse(cleaned);
  } catch {
    return null;
  }
}

function parseMiltonRecords(parsed) {
  if (!parsed) return null;
  const items = Array.isArray(parsed) ? parsed : [parsed];
  if (
    items.length > 0 &&
    items.every(
      (item) =>
        item &&
        typeof item === 'object' &&
        ('sheet_type' in item || 'sheet_id' in item || 'sheet_title' in item)
    )
  ) {
    return items;
  }
  return null;
}

function parseNotaryRecords(parsed, agentId) {
  if (!Array.isArray(parsed)) return null;
  if (parsed.length === 0) return agentId === 'notary' ? [] : null;
  if (
    parsed.every(
      (item) =>
        item &&
        typeof item === 'object' &&
        ('firm_license_number' in item ||
          'firm_license_status' in item ||
          'responsible_sheet_prefixes' in item ||
          'seals' in item)
    )
  ) {
    return parsed;
  }
  return null;
}

function parseLabradorRecords(parsed, agentId) {
  if (!Array.isArray(parsed)) return null;
  if (parsed.length === 0) return agentId === 'labrador' ? [] : null;
  if (
    parsed.every(
      (item) =>
        item &&
        typeof item === 'object' &&
        ('role' in item || 'organization' in item || 'contact_name' in item)
    )
  ) {
    return parsed;
  }
  return null;
}

function ResultDisplay({ agentId, result }) {
  const parsed = parseJsonResult(result);

  const miltonRecords = parseMiltonRecords(parsed);
  if (miltonRecords) {
    return (
      <div className="structured-results">
        {miltonRecords.map((rec, idx) => (
          <div key={rec.page_number ?? idx} className="structured-record">
            <div className="record-head">
              <span className="record-primary">{rec.sheet_id || 'No Sheet ID'}</span>
              {rec.sheet_type && <span className="record-badge">{rec.sheet_type}</span>}
            </div>
            {rec.sheet_title && <div className="record-title">{rec.sheet_title}</div>}
            {rec.discipline && (
              <div className="record-meta">
                <strong>Discipline:</strong> {rec.discipline}
              </div>
            )}
            {rec.evidence && <p className="record-note">{rec.evidence}</p>}
          </div>
        ))}
      </div>
    );
  }

  const notaryRecords = parseNotaryRecords(parsed, agentId);
  if (notaryRecords) {
    if (notaryRecords.length === 0) {
      return <p className="result-placeholder">No credentials or seals found.</p>;
    }

    return (
      <div className="structured-results">
        {notaryRecords.map((rec, idx) => {
          const prefixes = Array.isArray(rec.responsible_sheet_prefixes)
            ? rec.responsible_sheet_prefixes.filter(Boolean)
            : [];
          const seals = Array.isArray(rec.seals) ? rec.seals : [];
          const licenseBits = [
            rec.firm_license_number && `License #${rec.firm_license_number}`,
            rec.firm_license_expires && `Exp ${rec.firm_license_expires}`,
          ]
            .filter(Boolean)
            .join(' • ');

          return (
            <div key={idx} className="structured-record">
              <div className="record-head">
                <span className="record-primary">{rec.organization || 'Firm'}</span>
                {rec.firm_license_status && (
                  <span
                    className={`record-badge notary-status-${String(rec.firm_license_status).toLowerCase()}`}
                  >
                    {rec.firm_license_status.replaceAll('_', ' ')}
                  </span>
                )}
              </div>
              {rec.role && <div className="record-title">{rec.role}</div>}
              {licenseBits && <div className="record-meta">{licenseBits}</div>}
              {prefixes.length > 0 && (
                <div className="record-meta">
                  <strong>Sheets:</strong> {prefixes.join(', ')}
                </div>
              )}
              {seals.length > 0 && (
                <div className="notary-seals">
                  {seals.map((seal, sealIdx) => {
                    const sealInfo = [
                      seal.holder_name,
                      seal.license_type,
                      seal.state,
                      seal.license_number && `#${seal.license_number}`,
                      seal.expires && `exp ${seal.expires}`,
                    ]
                      .filter(Boolean)
                      .join(' · ');
                    return (
                      <div key={sealIdx} className="notary-seal-item">
                        <span>{sealInfo || 'Seal'}</span>
                        {seal.status && (
                          <span
                            className={`record-badge notary-status-${String(seal.status).toLowerCase()}`}
                          >
                            {seal.status.replaceAll('_', ' ')}
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
              {rec.notes && <p className="record-note">{rec.notes}</p>}
            </div>
          );
        })}
      </div>
    );
  }

  const labradorRecords = parseLabradorRecords(parsed, agentId);
  if (labradorRecords) {
    if (labradorRecords.length === 0) {
      return <p className="result-placeholder">No project team entries found.</p>;
    }

    return (
      <div className="structured-results">
        {labradorRecords.map((rec, idx) => {
          const contactBits = [rec.phone, rec.email].filter(Boolean).join(' • ');
          return (
            <div key={idx} className="structured-record">
              <div className="record-head">
                <span className="record-primary">
                  {rec.organization || rec.contact_name || 'Team Member'}
                </span>
                {rec.role && <span className="record-badge record-badge-teal">{rec.role}</span>}
              </div>
              {rec.organization && rec.contact_name && (
                <div className="record-title">{rec.contact_name}</div>
              )}
              {contactBits && <div className="record-meta">{contactBits}</div>}
              {rec.mailing_address && <p className="record-note">{rec.mailing_address}</p>}
            </div>
          );
        })}
      </div>
    );
  }

  return <div className="result-content">{result}</div>;
}

export function AgentCard({ agent, state, onRun }) {
  const { status, detail, instanceId, result, error } = state;
  const isBusy = status === 'sent' || status === 'processing';

  return (
    <article
      className={`agent-card status-${status}`}
      style={{ '--agent-accent': agent.accent }}
    >
      <div className="agent-accent-bar" />

      <div className="agent-card-body">
        <div className="agent-header">
          <div>
            <h3>{agent.name}</h3>
            <p className="agent-subtitle">{agent.subtitle}</p>
          </div>
          <span className={`status-pill status-pill-${status}`}>
            <span className="status-dot" />
            {STATUS_LABELS[status] || status}
          </span>
        </div>

        <div className="status-stepper" aria-label="Durable task progress">
          {STEPS.map((step) => {
            const stepState = getStepState(step.key, status);
            return (
              <div key={step.key} className={`step step-${stepState} step-kind-${step.key}`}>
                <span className="step-node" />
                <span className="step-label">{step.label}</span>
              </div>
            );
          })}
        </div>

        <div className="status-meta">
          <span className="status-detail">{detail || 'Waiting to run'}</span>
          {instanceId && (
            <span className="instance-chip" title={`DTS Instance ID: ${instanceId}`}>
              ID: {instanceId}
            </span>
          )}
        </div>

        <div className="result-box" aria-live="polite">
          <div className="result-label">Result</div>
          {error ? (
            <p className="result-error">{error}</p>
          ) : result ? (
            <ResultDisplay agentId={agent.id} result={result} />
          ) : (
            <p className="result-placeholder">
              {isBusy
                ? 'Awaiting response from Durable Task Scheduler…'
                : 'No output yet. Run this agent to see its response.'}
            </p>
          )}
        </div>

        <div className="agent-footer">
          <button
            type="button"
            className="btn-run"
            onClick={() => onRun(agent)}
            disabled={isBusy}
          >
            {isBusy ? (
              <>
                <span className="spinner" aria-hidden="true" />
                {status === 'sent' ? 'Sending…' : 'Processing…'}
              </>
            ) : status === 'complete' || status === 'failed' ? (
              `Run ${agent.name} Again`
            ) : (
              `Run ${agent.name}`
            )}
          </button>
        </div>
      </div>
    </article>
  );
}
