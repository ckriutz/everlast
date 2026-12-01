import { useCallback, useEffect, useRef, useState } from 'react';
import { executeAgent } from './api/client';
import { AgentCard } from './components/AgentCard';
import { FileUpload } from './components/FileUpload';
import { AGENTS } from './config/agents';

const INITIAL_AGENT_STATE = {
  status: 'idle',
  detail: 'Waiting to run',
  instanceId: null,
  result: null,
  error: null,
};

function createInitialStates() {
  return Object.fromEntries(AGENTS.map((agent) => [agent.id, { ...INITIAL_AGENT_STATE }]));
}

const PIPELINE_HOPS = ['UI', 'API', 'DTS', 'API', 'UI'];

export default function App() {
  const [file, setFile] = useState(null);
  const [agentStates, setAgentStates] = useState(createInitialStates);
  const controllersRef = useRef({});

  useEffect(() => {
    return () => {
      Object.values(controllersRef.current).forEach((controller) => controller.abort());
    };
  }, []);

  const updateAgent = useCallback((agentId, patch) => {
    setAgentStates((prev) => ({
      ...prev,
      [agentId]: {
        ...prev[agentId],
        ...patch,
      },
    }));
  }, []);

  const handleRunAgent = useCallback(
    async (agent) => {
      controllersRef.current[agent.id]?.abort();
      const controller = new AbortController();
      controllersRef.current[agent.id] = controller;

      await executeAgent({
        agent,
        file,
        signal: controller.signal,
        onUpdate: (patch) => updateAgent(agent.id, patch),
      });
    },
    [file, updateAgent]
  );

  const handleClearResults = () => {
    Object.values(controllersRef.current).forEach((controller) => controller.abort());
    controllersRef.current = {};
    setAgentStates(createInitialStates());
  };

  const statuses = Object.values(agentStates).map((s) => s.status);
  const hasAnyRun = statuses.some((s) => s !== 'idle');
  const activeStage = statuses.includes('processing')
    ? 'processing'
    : statuses.includes('sent')
      ? 'sent'
      : statuses.includes('complete')
        ? 'complete'
        : 'idle';

  return (
    <div className="app-shell">
      <div className="palette-strip" aria-hidden="true">
        <span style={{ background: '#73B1F4' }} />
        <span style={{ background: '#384A8E' }} />
        <span style={{ background: '#B2C0A3' }} />
        <span style={{ background: '#A93CEC' }} />
        <span style={{ background: '#4CC2AD' }} />
      </div>

      <header className="app-header">
        <div className="header-inner">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true" />
            <div>
              <h1>everlast</h1>
              <p className="brand-tagline">Durable Task Scheduler Proof of Concept</p>
            </div>
          </div>

          <div className={`pipeline-badge stage-${activeStage}`} aria-label="Execution flow">
            {PIPELINE_HOPS.map((hop, index) => (
              <span key={`${hop}-${index}`} className="pipeline-item">
                <span className={`hop hop-${index}`}>{hop}</span>
                {index < PIPELINE_HOPS.length - 1 && (
                  <span className="hop-arrow" aria-hidden="true">
                    →
                  </span>
                )}
              </span>
            ))}
          </div>
        </div>
      </header>

      <main className="main-content">
        <FileUpload
          file={file}
          onFileSelect={setFile}
          onClear={() => setFile(null)}
        />

        <section className="agents-section" aria-label="Durable agents">
          <div className="section-header">
            <div>
              <h2>Agents</h2>
              <p className="section-subtitle">
                Run each agent independently through the API and Azure Durable Task Scheduler.
              </p>
            </div>
            {hasAnyRun && (
              <button type="button" className="btn-ghost" onClick={handleClearResults}>
                Reset statuses
              </button>
            )}
          </div>

          <div className="agents-grid">
            {AGENTS.map((agent) => (
              <AgentCard
                key={agent.id}
                agent={agent}
                state={agentStates[agent.id]}
                onRun={handleRunAgent}
              />
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
