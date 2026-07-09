import React, { useState, useEffect, useRef } from 'react';
import { 
  Activity, Database, Key, Folder, LineChart, RefreshCw, 
  ExternalLink, ThumbsUp, ThumbsDown, Clock, Coins, ChevronRight, 
  User, ShieldAlert, Code, CheckCircle, Play, Sparkles, HelpCircle 
} from 'lucide-react';
import { 
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, 
  ResponsiveContainer, BarChart, Bar, Legend, Cell
} from 'recharts';

export default function App() {
  const [activeTab, setActiveTab] = useState('traces');
  const [projects, setProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState(null);
  
  // Local project API Key storage mapping: { project_id: api_key }
  const [projectKeys, setProjectKeys] = useState(() => {
    const saved = localStorage.getItem('agentlens_project_keys');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch (e) {}
    }
    return { 'project_default': 'al_pk_default_key' };
  });

  // Persist keys to localStorage
  useEffect(() => {
    localStorage.setItem('agentlens_project_keys', JSON.stringify(projectKeys));
  }, [projectKeys]);

  const getProjectKey = (projId) => {
    return projectKeys[projId] || 'al_pk_default_key';
  };

  // Traces view states
  const [traces, setTraces] = useState([]);
  const [totalTraces, setTotalTraces] = useState(0);
  const [tracesLimit] = useState(20);
  const [tracesOffset, setTracesOffset] = useState(0);
  const [selectedTraceId, setSelectedTraceId] = useState(null);
  
  // Traces filters
  const [filterStatus, setFilterStatus] = useState('');
  const [filterModel, setFilterModel] = useState('');
  const [filterName, setFilterName] = useState('');
  
  // Live WS updates
  const [liveMode, setLiveMode] = useState(true);
  const wsRef = useRef(null);

  // Detail view states
  const [traceDetail, setTraceDetail] = useState(null);
  const [selectedSpan, setSelectedSpan] = useState(null);

  // Sessions view states
  const [sessions, setSessions] = useState([]);
  const [selectedSessionId, setSelectedSessionId] = useState(null);

  // Analytics states
  const [analyticsOverview, setAnalyticsOverview] = useState({
    total_traces: 0, total_cost: 0.0, total_tokens: 0, avg_latency: 0.0, error_rate: 0.0
  });
  const [costByModel, setCostByModel] = useState([]);
  const [latencyDistribution, setLatencyDistribution] = useState({ p50: 0, p90: 0, p99: 0 });
  const [errorRateTrends, setErrorRateTrends] = useState([]);

  // Fetch initial project list
  useEffect(() => {
    fetchProjects();
  }, []);

  // Fetch data on project switch or key change
  useEffect(() => {
    if (selectedProject) {
      setTracesOffset(0);
      fetchTraces();
      fetchSessions();
      fetchAnalytics();
    }
  }, [selectedProject, filterStatus, filterModel, filterName, projectKeys]);

  // Handle live WebSocket connection
  useEffect(() => {
    if (liveMode && selectedProject) {
      connectWebSocket();
    } else {
      disconnectWebSocket();
    }
    return () => disconnectWebSocket();
  }, [liveMode, selectedProject]);

  const connectWebSocket = () => {
    disconnectWebSocket();
    
    const proto = window.location.protocol === 'https:' ? 'wss://' : 'ws://';
    const wsUrl = `${proto}${window.location.host}/ws/v1/traces/live?project_id=${selectedProject.id}`;
    
    console.log(`Connecting to WebSocket: ${wsUrl}`);
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (selectedProject && data.project_id === selectedProject.id) {
          setTraces(prev => {
            const filtered = prev.filter(t => t.trace_id !== data.trace_id);
            return [data, ...filtered].slice(0, 50);
          });
          setTotalTraces(prev => prev + 1);
        }
      } catch (e) {
        console.error("Error parsing WS trace message:", e);
      }
    };

    ws.onclose = () => {
      console.log("WebSocket connection closed. Retrying...");
      setTimeout(() => {
        if (liveMode && wsRef.current === ws) {
          connectWebSocket();
        }
      }, 3000);
    };
  };

  const disconnectWebSocket = () => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  };

  const fetchProjects = async () => {
    try {
      const res = await fetch('/api/v1/projects', {
        headers: { 'X-API-Key': 'al_pk_default_key' }
      });
      if (res.ok) {
        const data = await res.json();
        setProjects(data);
        if (data.length > 0) {
          const defaultProj = data.find(p => p.id === 'project_default') || data[0];
          setSelectedProject(defaultProj);
        }
      }
    } catch (e) {
      console.error("Failed to load projects:", e);
    }
  };

  const fetchTraces = async () => {
    if (!selectedProject) return;
    try {
      let url = `/api/v1/traces?limit=${tracesLimit}&offset=${tracesOffset}`;
      if (filterStatus) url += `&status=${filterStatus}`;
      if (filterModel) url += `&model=${filterModel}`;
      if (filterName) url += `&name=${filterName}`;
      
      const res = await fetch(url, {
        headers: { 'X-API-Key': getProjectKey(selectedProject.id) }
      });
      if (res.ok) {
        const data = await res.json();
        setTraces(data.traces || []);
        setTotalTraces(data.total || 0);
      } else {
        setTraces([]);
      }
    } catch (e) {
      console.error("Failed to load traces:", e);
      setTraces([]);
    }
  };

  const fetchTraceDetail = async (traceId) => {
    if (!selectedProject) return;
    try {
      const res = await fetch(`/api/v1/traces/${traceId}`, {
        headers: { 'X-API-Key': getProjectKey(selectedProject.id) }
      });
      if (res.ok) {
        const data = await res.json();
        setTraceDetail(data);
        if (data.spans && data.spans.length > 0) {
          setSelectedSpan(data.spans[0]);
        }
      }
    } catch (e) {
      console.error("Failed to load trace detail:", e);
    }
  };

  const fetchSessions = async () => {
    if (!selectedProject) return;
    try {
      const res = await fetch('/api/v1/sessions', {
        headers: { 'X-API-Key': getProjectKey(selectedProject.id) }
      });
      if (res.ok) {
        const data = await res.json();
        setSessions(data || []);
      } else {
        setSessions([]);
      }
    } catch (e) {
      console.error("Failed to load sessions:", e);
      setSessions([]);
    }
  };

  const fetchAnalytics = async () => {
    if (!selectedProject) return;
    try {
      const headers = { 'X-API-Key': getProjectKey(selectedProject.id) };
      
      const [overviewRes, costRes, latencyRes, errorRes] = await Promise.all([
        fetch('/api/v1/analytics/overview', { headers }),
        fetch('/api/v1/analytics/cost-by-model', { headers }),
        fetch('/api/v1/analytics/latency-distribution', { headers }),
        fetch('/api/v1/analytics/error-rate', { headers })
      ]);

      if (overviewRes.ok) setAnalyticsOverview(await overviewRes.json());
      if (costRes.ok) setCostByModel(await costRes.json());
      if (latencyRes.ok) setLatencyDistribution(await latencyRes.json());
      if (errorRes.ok) setErrorRateTrends(await errorRes.json());
    } catch (e) {
      console.error("Failed to load analytics:", e);
    }
  };

  const createProject = async (projectName) => {
    try {
      const res = await fetch('/api/v1/projects', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': 'al_pk_default_key'
        },
        body: JSON.stringify({ name: projectName })
      });
      if (res.ok) {
        const data = await res.json();
        // Capture returned key
        setProjectKeys(prev => ({
          ...prev,
          [data.project_id]: data.api_key
        }));
        fetchProjects();
      }
    } catch (e) {
      console.error("Failed to create project:", e);
    }
  };

  const submitFeedback = async (traceId, score, text) => {
    if (!selectedProject) return;
    try {
      const res = await fetch(`/api/v1/traces/${traceId}/feedback`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': getProjectKey(selectedProject.id)
        },
        body: JSON.stringify({ score, text })
      });
      if (res.ok) {
        fetchTraceDetail(traceId);
      }
    } catch (e) {
      console.error("Failed to submit feedback:", e);
    }
  };

  const generateNewKey = async (projectId, keyName) => {
    try {
      const res = await fetch(`/api/v1/projects/${projectId}/api-keys`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': getProjectKey(projectId)
        },
        body: JSON.stringify({ name: keyName })
      });
      if (res.ok) {
        const data = await res.json();
        setProjectKeys(prev => ({
          ...prev,
          [projectId]: data.api_key
        }));
        fetchProjects();
      }
    } catch (e) {
      console.error("Failed to generate new key:", e);
    }
  };

  const getTreeLayout = (spans) => {
    if (!spans || spans.length === 0) return { nodes: [], edges: [], width: 800, height: 400 };

    const map = {};
    spans.forEach(s => {
      map[s.span_id] = { ...s, children: [] };
    });

    const rootNodes = [];
    spans.forEach(s => {
      const node = map[s.span_id];
      if (s.parent_span_id && map[s.parent_span_id]) {
        map[s.parent_span_id].children.push(node);
      } else {
        rootNodes.push(node);
      }
    });

    const positions = {};
    let index = 0;

    const layout = (nodes, depth = 0) => {
      nodes.forEach(node => {
        const x = index * 260 + 130;
        const y = depth * 140 + 80;
        positions[node.span_id] = { x, y, ...node };
        if (node.children.length > 0) {
          layout(node.children, depth + 1);
        } else {
          index += 1;
        }
      });
    };

    layout(rootNodes);

    const nodesList = Object.values(positions);
    const edgesList = [];

    spans.forEach(s => {
      if (s.parent_span_id && positions[s.parent_span_id]) {
        edgesList.push({
          source: positions[s.parent_span_id],
          target: positions[s.span_id]
        });
      }
    });

    const width = Math.max(index * 260 + 100, 800);
    const maxDepth = Math.max(...nodesList.map(n => n.y), 0) + 120;

    return { nodes: nodesList, edges: edgesList, width, height: maxDepth };
  };

  // Safe type guards to prevent mapping errors on non-array payloads
  const safeTraces = Array.isArray(traces) ? traces : [];
  const safeSessions = Array.isArray(sessions) ? sessions : [];
  const safeCostByModel = Array.isArray(costByModel) ? costByModel : [];
  const safeErrorRateTrends = Array.isArray(errorRateTrends) ? errorRateTrends : [];

  return (
    <div className="flex min-h-screen">
      {/* Sidebar navigation */}
      <aside className="w-64 bg-[#0F1626] border-r border-white/5 flex flex-col justify-between shrink-0">
        <div>
          {/* Brand header */}
          <div className="h-16 flex items-center gap-3 px-6 border-b border-white/5">
            <div className="h-9 w-9 bg-gradient-to-tr from-violet-600 to-indigo-600 rounded-lg flex items-center justify-center shadow-lg shadow-violet-500/20">
              <Sparkles className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="font-extrabold text-sm tracking-wider text-white">AGENTLENS</h1>
              <span className="text-[10px] text-violet-400 font-semibold tracking-widest">OBSERVABILITY</span>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="p-4 space-y-1">
            <button 
              onClick={() => { setActiveTab('traces'); setSelectedTraceId(null); }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${activeTab === 'traces' ? 'bg-violet-600/10 text-violet-400 border border-violet-500/20' : 'text-gray-400 hover:bg-white/5 hover:text-gray-200 border border-transparent'}`}
            >
              <Activity className="h-4.5 w-4.5" />
              <span>Traces</span>
            </button>
            <button 
              onClick={() => { setActiveTab('sessions'); setSelectedSessionId(null); }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${activeTab === 'sessions' ? 'bg-violet-600/10 text-violet-400 border border-violet-500/20' : 'text-gray-400 hover:bg-white/5 hover:text-gray-200 border border-transparent'}`}
            >
              <Database className="h-4.5 w-4.5" />
              <span>Sessions</span>
            </button>
            <button 
              onClick={() => { setActiveTab('analytics'); }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${activeTab === 'analytics' ? 'bg-violet-600/10 text-violet-400 border border-violet-500/20' : 'text-gray-400 hover:bg-white/5 hover:text-gray-200 border border-transparent'}`}
            >
              <LineChart className="h-4.5 w-4.5" />
              <span>Analytics</span>
            </button>
            <button 
              onClick={() => { setActiveTab('projects'); }}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all ${activeTab === 'projects' ? 'bg-violet-600/10 text-violet-400 border border-violet-500/20' : 'text-gray-400 hover:bg-white/5 hover:text-gray-200 border border-transparent'}`}
            >
              <Folder className="h-4.5 w-4.5" />
              <span>Projects</span>
            </button>
          </nav>
        </div>

        {/* Selected Project Box */}
        <div className="p-4 border-t border-white/5">
          <div className="glass-panel p-3 flex flex-col gap-2">
            <span className="text-[10px] text-gray-500 uppercase font-semibold">Active Scope</span>
            <div className="flex items-center gap-2">
              <div className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></div>
              <span className="text-sm font-bold truncate text-white">
                {selectedProject ? selectedProject.name : 'No Project'}
              </span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 bg-[#080B11]">
        {/* Top-bar header */}
        <header className="h-16 bg-[#0F1626] border-b border-white/5 flex items-center justify-between px-8 z-10 shrink-0">
          <div className="flex items-center gap-4">
            <span className="text-xs text-gray-400">Switch Workspace:</span>
            <select 
              value={selectedProject ? selectedProject.id : ''} 
              onChange={(e) => {
                const found = projects.find(p => p.id === e.target.value);
                if (found) setSelectedProject(found);
              }}
              className="bg-white/5 border border-white/10 rounded-lg px-3 py-1.5 text-sm font-semibold text-white focus:outline-none focus:border-violet-500"
            >
              {projects.map(p => (
                <option key={p.id} value={p.id} className="bg-[#0F1626]">{p.name}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-4">
            {activeTab === 'traces' && (
              <label className="flex items-center gap-2 cursor-pointer bg-white/5 border border-white/10 px-3 py-1.5 rounded-lg text-xs font-semibold select-none text-white">
                <input 
                  type="checkbox" 
                  checked={liveMode}
                  onChange={(e) => setLiveMode(e.target.checked)}
                  className="rounded border-white/10 text-violet-600 focus:ring-0 bg-transparent"
                />
                <span className="flex items-center gap-1">
                  <span className={`h-1.5 w-1.5 rounded-full ${liveMode ? 'bg-emerald-400 animate-pulse' : 'bg-gray-500'}`}></span>
                  Live Feed (Websocket)
                </span>
              </label>
            )}
            
            <button 
              onClick={() => {
                fetchTraces();
                fetchSessions();
                fetchAnalytics();
              }}
              className="btn btn-secondary !p-2"
              title="Refresh Telemetry"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
          </div>
        </header>

        {/* Route / Tab Content */}
        <div className="flex-1 overflow-y-auto p-8">
          
          {/* TRACES VIEW */}
          {activeTab === 'traces' && !selectedTraceId && (
            <div className="space-y-6">
              <div className="flex justify-between items-center">
                <div>
                  <h2 className="text-2xl font-bold tracking-tight text-white">Traces</h2>
                  <p className="text-sm text-gray-400">Monitor nested execution trees, costs, and timings in real-time.</p>
                </div>
              </div>

              {/* Filters Bar */}
              <div className="glass-panel p-4 flex flex-wrap gap-4 items-center">
                <div className="flex flex-col gap-1">
                  <span className="text-[10px] text-gray-500 font-semibold uppercase">Search trace name</span>
                  <input 
                    type="text" 
                    placeholder="e.g. chat_completion"
                    value={filterName}
                    onChange={(e) => setFilterName(e.target.value)}
                    className="input-text w-48"
                  />
                </div>

                <div className="flex flex-col gap-1">
                  <span className="text-[10px] text-gray-500 font-semibold uppercase">Filter by LLM model</span>
                  <input 
                    type="text" 
                    placeholder="e.g. gpt-4o"
                    value={filterModel}
                    onChange={(e) => setFilterModel(e.target.value)}
                    className="input-text w-48"
                  />
                </div>

                <div className="flex flex-col gap-1">
                  <span className="text-[10px] text-gray-500 font-semibold uppercase">Status</span>
                  <select 
                    value={filterStatus}
                    onChange={(e) => setFilterStatus(e.target.value)}
                    className="input-text w-32"
                  >
                    <option value="">ALL</option>
                    <option value="OK">OK</option>
                    <option value="ERROR">ERROR</option>
                  </select>
                </div>

                <button 
                  onClick={() => { setFilterName(''); setFilterModel(''); setFilterStatus(''); }}
                  className="btn btn-secondary mt-5"
                >
                  Clear Filters
                </button>
              </div>

              {/* Traces Table List */}
              <div className="glass-panel overflow-hidden">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="bg-white/2 border-b border-white/5 text-[10px] text-gray-400 font-semibold uppercase tracking-wider">
                      <th className="px-6 py-4">Trace Execution ID</th>
                      <th className="px-6 py-4">Trace Name</th>
                      <th className="px-6 py-4">Status</th>
                      <th className="px-6 py-4">Duration</th>
                      <th className="px-6 py-4">Est. Cost</th>
                      <th className="px-6 py-4">Token Count</th>
                      <th className="px-6 py-4">User Feedback</th>
                      <th className="px-6 py-4">Started At</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5 text-sm">
                    {safeTraces.length === 0 ? (
                      <tr>
                        <td colSpan="8" className="px-6 py-12 text-center text-gray-500">
                          No trace execution payloads found. Send traffic using the SDK to view logs.
                        </td>
                      </tr>
                    ) : (
                      safeTraces.map(t => (
                        <tr 
                          key={t.trace_id} 
                          onClick={() => { setSelectedTraceId(t.trace_id); fetchTraceDetail(t.trace_id); }}
                          className="hover:bg-white/3 cursor-pointer transition-colors"
                        >
                          <td className="px-6 py-4 font-mono text-xs text-violet-400">{t.trace_id}</td>
                          <td className="px-6 py-4 font-semibold text-white">{t.name}</td>
                          <td className="px-6 py-4">
                            <span className={`badge ${t.status === 'ERROR' ? 'badge-error' : 'badge-success'}`}>
                              {t.status}
                            </span>
                          </td>
                          <td className="px-6 py-4 font-semibold text-white">{Number(t.duration_ms || 0).toFixed(1)}ms</td>
                          <td className="px-6 py-4 text-emerald-400 font-mono">${Number(t.total_cost_usd || 0).toFixed(6)}</td>
                          <td className="px-6 py-4 text-white font-mono">{t.total_tokens || 0}</td>
                          <td className="px-6 py-4">
                            {t.user_feedback_score !== undefined && t.user_feedback_score !== null ? (
                              <span className="flex items-center gap-1.5">
                                {t.user_feedback_score > 0 ? (
                                  <ThumbsUp className="h-4 w-4 text-emerald-400" />
                                ) : (
                                  <ThumbsDown className="h-4 w-4 text-rose-400" />
                                )}
                                <span className="text-xs text-gray-400 truncate max-w-28">{t.user_feedback_text}</span>
                              </span>
                            ) : (
                              <span className="text-xs text-gray-500">-</span>
                            )}
                          </td>
                          <td className="px-6 py-4 text-xs text-gray-400">
                            {t.start_time ? new Date(t.start_time).toLocaleString() : '-'}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TRACE DETAIL VIEW */}
          {activeTab === 'traces' && selectedTraceId && traceDetail && (
            <div className="space-y-6">
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <button onClick={() => setSelectedTraceId(null)} className="hover:text-white">Traces</button>
                <ChevronRight className="h-4.5 w-4.5" />
                <span className="font-semibold text-white truncate max-w-96">{traceDetail.name}</span>
              </div>

              <div className="grid grid-cols-4 gap-4">
                <div className="glass-panel p-4 flex flex-col gap-1">
                  <span className="text-[10px] text-gray-500 font-semibold uppercase">Total Latency</span>
                  <span className="text-xl font-bold text-white">{Number(traceDetail.duration_ms || 0).toFixed(1)}ms</span>
                </div>
                <div className="glass-panel p-4 flex flex-col gap-1">
                  <span className="text-[10px] text-gray-500 font-semibold uppercase">Accumulated Cost</span>
                  <span className="text-xl font-bold text-emerald-400">${Number(traceDetail.total_cost_usd || 0).toFixed(6)}</span>
                </div>
                <div className="glass-panel p-4 flex flex-col gap-1">
                  <span className="text-[10px] text-gray-500 font-semibold uppercase">Total Tokens</span>
                  <span className="text-xl font-bold text-white">{traceDetail.total_tokens || 0}</span>
                </div>
                <div className="glass-panel p-4 flex flex-col gap-1">
                  <span className="text-[10px] text-gray-500 font-semibold uppercase">User & Session</span>
                  <span className="text-sm font-semibold truncate text-white">
                    {traceDetail.user_id || 'anonymous'} / {traceDetail.session_id || 'no-session'}
                  </span>
                </div>
              </div>

              {/* Execution graph visual layout */}
              <div className="glass-panel p-4 space-y-4">
                <h3 className="text-md font-bold text-white">Visual Spans Execution Tree</h3>
                <div className="border border-white/5 rounded-lg bg-black/30 overflow-auto flex justify-center">
                  {(() => {
                    const { nodes, edges, width, height } = getTreeLayout(traceDetail.spans);
                    return (
                      <svg width={width} height={height} className="overflow-visible min-h-[300px]">
                        <defs>
                          <marker id="arrow" viewBox="0 0 10 10" refX="28" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                            <path d="M 0 0 L 10 5 L 0 10 z" fill="rgba(139, 92, 246, 0.4)" />
                          </marker>
                        </defs>
                        {edges.map((edge, idx) => {
                          const px = edge.source.x;
                          const py = edge.source.y;
                          const cx = edge.target.x;
                          const cy = edge.target.y;
                          return (
                            <path
                              key={idx}
                              d={`M ${px} ${py + 30} C ${px} ${py + 80}, ${cx} ${cy - 80}, ${cx} ${cy - 30}`}
                              stroke="rgba(139, 92, 246, 0.35)"
                              strokeWidth="2"
                              fill="none"
                              markerEnd="url(#arrow)"
                            />
                          );
                        })}
                        {nodes.map(n => {
                          const isSelected = selectedSpan && selectedSpan.span_id === n.span_id;
                          return (
                            <g 
                              key={n.span_id} 
                              transform={`translate(${n.x - 110}, ${n.y - 28})`} 
                              className="cursor-pointer"
                              onClick={() => setSelectedSpan(n)}
                            >
                              <rect 
                                width="220" 
                                height="65" 
                                rx="8" 
                                fill={isSelected ? "rgba(139, 92, 246, 0.18)" : "rgba(15, 22, 38, 0.85)"}
                                stroke={isSelected ? "var(--accent)" : "rgba(255,255,255,0.06)"}
                                strokeWidth={isSelected ? "2" : "1"}
                                className="transition-all"
                              />
                              <text x="12" y="20" fill="var(--accent-light)" fontSize="10" fontWeight="bold" fontFamily="var(--font-mono)">
                                {n.span_kind}
                              </text>
                              <text x="12" y="38" fill="white" fontSize="12" fontWeight="600" className="truncate w-44">
                                {n.name.length > 25 ? `${n.name.substring(0, 22)}...` : n.name}
                              </text>
                              <text x="12" y="53" fill="var(--text-muted)" fontSize="9">
                                {Number(n.duration_ms || 0).toFixed(1)}ms
                              </text>
                              <circle 
                                cx="204" 
                                cy="32" 
                                r="4.5" 
                                fill={n.status === 'ERROR' ? "var(--error)" : "var(--success)"} 
                              />
                            </g>
                          );
                        })}
                      </svg>
                    );
                  })()}
                </div>
              </div>

              {/* Detail split view */}
              <div className="grid grid-cols-3 gap-6">
                <div className="glass-panel p-4 space-y-4">
                  <h3 className="text-md font-bold text-white">Execution Spans</h3>
                  <div className="space-y-2">
                    {Array.isArray(traceDetail.spans) && traceDetail.spans.map(s => {
                      const isSelected = selectedSpan && selectedSpan.span_id === s.span_id;
                      return (
                        <div 
                          key={s.span_id} 
                          onClick={() => setSelectedSpan(s)}
                          className={`p-3 rounded-lg border cursor-pointer transition-all flex items-center justify-between ${isSelected ? 'bg-white/5 border-violet-500/30' : 'bg-transparent border-white/5 hover:border-white/10'}`}
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="text-[10px] code-font text-violet-400 font-bold uppercase">{s.span_kind}</span>
                              <span className={`h-1.5 w-1.5 rounded-full ${s.status === 'ERROR' ? 'bg-rose-500' : 'bg-emerald-500'}`}></span>
                            </div>
                            <h4 className="font-semibold text-sm text-white truncate max-w-44 mt-0.5">{s.name}</h4>
                          </div>
                          <span className="text-xs text-gray-500">{Number(s.duration_ms || 0).toFixed(1)}ms</span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className="col-span-2 glass-panel p-6 space-y-6">
                  {selectedSpan ? (
                    <>
                      <div className="flex justify-between items-start border-b border-white/5 pb-4">
                        <div>
                          <div className="flex items-center gap-3">
                            <span className="badge badge-info">{selectedSpan.span_kind}</span>
                            <span className={`badge ${selectedSpan.status === 'ERROR' ? 'badge-error' : 'badge-success'}`}>
                              {selectedSpan.status}
                            </span>
                          </div>
                          <h3 className="text-lg font-bold text-white mt-2">{selectedSpan.name}</h3>
                          <span className="text-xs text-gray-500 font-mono">ID: {selectedSpan.span_id}</span>
                        </div>
                        <div className="text-right">
                          <span className="block text-2xl font-bold text-white">{Number(selectedSpan.duration_ms || 0).toFixed(1)}ms</span>
                          <span className="text-xs text-gray-500">Latency</span>
                        </div>
                      </div>

                      {selectedSpan.span_kind === 'LLM' && (
                        <div className="grid grid-cols-3 gap-4 border-b border-white/5 pb-6">
                          <div className="glass-panel p-3">
                            <span className="block text-[10px] text-gray-500 font-bold uppercase">LLM Model</span>
                            <span className="text-sm font-semibold text-white truncate">{selectedSpan.model || 'unknown'}</span>
                          </div>
                          <div className="glass-panel p-3">
                            <span className="block text-[10px] text-gray-500 font-bold uppercase">Token Count</span>
                            <span className="text-sm font-semibold text-white">{selectedSpan.total_tokens || 0}</span>
                          </div>
                          <div className="glass-panel p-3">
                            <span className="block text-[10px] text-gray-500 font-bold uppercase">Span Cost</span>
                            <span className="text-sm font-semibold text-emerald-400">${Number(selectedSpan.cost_usd || 0).toFixed(6)}</span>
                          </div>
                        </div>
                      )}

                      <div className="space-y-4">
                        <div className="space-y-2">
                          <span className="text-xs font-bold text-gray-400 block">Input Arguments</span>
                          <div className="bg-black/30 border border-white/5 rounded-lg p-4 font-mono text-xs text-gray-300 max-h-48 overflow-y-auto whitespace-pre-wrap">
                            {selectedSpan.input_full ? JSON.stringify(selectedSpan.input_full, null, 2) : 
                             selectedSpan.input ? JSON.stringify(selectedSpan.input, null, 2) : 'No inputs captured.'}
                          </div>
                        </div>

                        <div className="space-y-2">
                          <span className="text-xs font-bold text-gray-400 block">Returned Output / Completion</span>
                          <div className="bg-black/30 border border-white/5 rounded-lg p-4 font-mono text-xs text-gray-300 max-h-48 overflow-y-auto whitespace-pre-wrap">
                            {selectedSpan.output_full ? JSON.stringify(selectedSpan.output_full, null, 2) : 
                             selectedSpan.output ? JSON.stringify(selectedSpan.output, null, 2) : 'No output captured.'}
                          </div>
                        </div>

                        {selectedSpan.metadata && Object.keys(selectedSpan.metadata).length > 0 && (
                          <div className="space-y-2">
                            <span className="text-xs font-bold text-gray-400 block">Metadata Context</span>
                            <div className="bg-black/30 border border-white/5 rounded-lg p-4 font-mono text-xs text-gray-300 max-h-48 overflow-y-auto">
                              {JSON.stringify(selectedSpan.metadata, null, 2)}
                            </div>
                          </div>
                        )}
                      </div>
                    </>
                  ) : (
                    <div className="h-full flex flex-col items-center justify-center text-gray-500 py-12">
                      <HelpCircle className="h-10 w-10 text-gray-600 mb-2" />
                      Select a span node in the tree to inspect parameters.
                    </div>
                  )}
                </div>
              </div>

              {/* Submit Feedback */}
              <div className="glass-panel p-6 space-y-4">
                <h3 className="text-md font-bold text-white">Record User Evaluation Feedback</h3>
                <div className="flex gap-4">
                  <button 
                    onClick={() => submitFeedback(traceDetail.trace_id, 1, "Satisfactory response")}
                    className="btn btn-secondary text-emerald-400 flex items-center gap-2 border-emerald-500/10 hover:border-emerald-500/30 hover:bg-emerald-500/5"
                  >
                    <ThumbsUp className="h-4 w-4" /> Good Response
                  </button>
                  <button 
                    onClick={() => submitFeedback(traceDetail.trace_id, -1, "Poor completion logic")}
                    className="btn btn-secondary text-rose-400 flex items-center gap-2 border-rose-500/10 hover:border-rose-500/30 hover:bg-rose-500/5"
                  >
                    <ThumbsDown className="h-4 w-4" /> Bad / Inaccurate
                  </button>
                  
                  <div className="flex-1 flex gap-2">
                    <input 
                      type="text" 
                      id="feedbackText"
                      placeholder="Optional details..." 
                      className="input-text flex-1"
                    />
                    <button 
                      onClick={() => {
                        const input = document.getElementById('feedbackText');
                        submitFeedback(traceDetail.trace_id, 1, input.value || "Custom evaluation feedback");
                        input.value = '';
                      }}
                      className="btn btn-primary"
                    >
                      Submit Feedback
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* SESSIONS VIEW */}
          {activeTab === 'sessions' && !selectedSessionId && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold tracking-tight text-white">User Agent Sessions</h2>
                <p className="text-sm text-gray-400">View performance metrics and total LLM costs grouped by sessions.</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {safeSessions.length === 0 ? (
                  <div className="col-span-full glass-panel p-12 text-center text-gray-500">
                    No active sessions found. Ensure `session_id` is set in the SDK context.
                  </div>
                ) : (
                  safeSessions.map(s => (
                    <div 
                      key={s.session_id} 
                      onClick={() => setSelectedSessionId(s.session_id)}
                      className="glass-panel glass-panel-hover p-6 flex flex-col justify-between gap-4 cursor-pointer"
                    >
                      <div className="space-y-1">
                        <span className="text-[10px] text-violet-400 font-bold uppercase code-font">Session Token</span>
                        <h3 className="font-bold text-white truncate">{s.session_id}</h3>
                      </div>

                      <div className="grid grid-cols-2 gap-4 border-t border-white/5 pt-4">
                        <div>
                          <span className="block text-[10px] text-gray-500 uppercase font-semibold">Traces</span>
                          <span className="text-lg font-bold text-white">{s.trace_count}</span>
                        </div>
                        <div>
                          <span className="block text-[10px] text-gray-500 uppercase font-semibold">Total Cost</span>
                          <span className="text-lg font-bold text-emerald-400">${Number(s.total_cost_usd || 0).toFixed(5)}</span>
                        </div>
                      </div>

                      <div className="text-xs text-gray-500">
                        Last Active: {new Date(s.last_seen).toLocaleString()}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* SESSIONS DETAIL VIEW */}
          {activeTab === 'sessions' && selectedSessionId && (
            <div className="space-y-6">
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <button onClick={() => setSelectedSessionId(null)} className="hover:text-white">Sessions</button>
                <ChevronRight className="h-4.5 w-4.5" />
                <span className="font-semibold text-white truncate max-w-96">Session ID: {selectedSessionId}</span>
              </div>

              <div className="glass-panel p-6 space-y-4">
                <h3 className="text-md font-bold text-white">Execution Traces for Session</h3>
                {(() => {
                  const sessionTraces = safeTraces.filter(t => t.session_id === selectedSessionId);
                  return (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left border-collapse">
                        <thead>
                          <tr className="border-b border-white/5 text-xs text-gray-400 uppercase font-semibold">
                            <th className="py-3 px-4">Trace ID</th>
                            <th className="py-3 px-4">Name</th>
                            <th className="py-3 px-4">Status</th>
                            <th className="py-3 px-4">Duration</th>
                            <th className="py-3 px-4">Cost</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-white/5 text-sm">
                          {sessionTraces.length === 0 ? (
                            <tr>
                              <td colSpan="5" className="py-8 text-center text-gray-500">
                                No traces found for this session in the current buffer.
                              </td>
                            </tr>
                          ) : (
                            sessionTraces.map(t => (
                              <tr 
                                key={t.trace_id} 
                                onClick={() => { setActiveTab('traces'); setSelectedTraceId(t.trace_id); fetchTraceDetail(t.trace_id); }}
                                className="hover:bg-white/3 cursor-pointer"
                              >
                                <td className="py-3 px-4 font-mono text-xs text-violet-400">{t.trace_id}</td>
                                <td className="py-3 px-4 text-white font-semibold">{t.name}</td>
                                <td className="py-3 px-4">
                                  <span className={`badge ${t.status === 'ERROR' ? 'badge-error' : 'badge-success'}`}>
                                    {t.status}
                                  </span>
                                </td>
                                <td className="py-3 px-4 text-white font-semibold">{Number(t.duration_ms || 0).toFixed(1)}ms</td>
                                <td className="py-3 px-4 text-emerald-400 font-mono">${Number(t.total_cost_usd || 0).toFixed(6)}</td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                  );
                })()}
              </div>
            </div>
          )}

          {/* ANALYTICS VIEW */}
          {activeTab === 'analytics' && (
            <div className="space-y-8">
              <div>
                <h2 className="text-2xl font-bold tracking-tight text-white">Analytics Dashboard</h2>
                <p className="text-sm text-gray-400">Aggregated performance and cost statistics loaded directly from ClickHouse.</p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                <div className="glass-panel p-6 flex items-center justify-between">
                  <div>
                    <span className="block text-xs text-gray-500 uppercase font-semibold">Total Traces</span>
                    <span className="text-2xl font-black text-white mt-1 block">{analyticsOverview.total_traces || 0}</span>
                  </div>
                  <div className="p-3 bg-violet-500/10 rounded-lg text-violet-400"><Activity className="h-6 w-6" /></div>
                </div>

                <div className="glass-panel p-6 flex items-center justify-between">
                  <div>
                    <span className="block text-xs text-gray-500 uppercase font-semibold">Estimated Cost</span>
                    <span className="text-2xl font-black text-emerald-400 mt-1 block">${Number(analyticsOverview.total_cost || 0).toFixed(4)}</span>
                  </div>
                  <div className="p-3 bg-emerald-500/10 rounded-lg text-emerald-400"><Coins className="h-6 w-6" /></div>
                </div>

                <div className="glass-panel p-6 flex items-center justify-between">
                  <div>
                    <span className="block text-xs text-gray-500 uppercase font-semibold">Average Latency</span>
                    <span className="text-2xl font-black text-white mt-1 block">{Number(analyticsOverview.avg_latency || 0).toFixed(1)}ms</span>
                  </div>
                  <div className="p-3 bg-blue-500/10 rounded-lg text-blue-400"><Clock className="h-6 w-6" /></div>
                </div>

                <div className="glass-panel p-6 flex items-center justify-between">
                  <div>
                    <span className="block text-xs text-gray-500 uppercase font-semibold">Execution Failure Rate</span>
                    <span className="text-2xl font-black text-rose-400 mt-1 block">{Number(analyticsOverview.error_rate * 100 || 0).toFixed(1)}%</span>
                  </div>
                  <div className="p-3 bg-rose-500/10 rounded-lg text-rose-400"><ShieldAlert className="h-6 w-6" /></div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                <div className="glass-panel p-6 space-y-4">
                  <h3 className="text-md font-bold text-white">Daily Error Rate Trend</h3>
                  <div className="h-72">
                    {safeErrorRateTrends.length === 0 ? (
                      <div className="h-full flex items-center justify-center text-gray-500">No time-series trends found.</div>
                    ) : (
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={safeErrorRateTrends}>
                          <defs>
                            <linearGradient id="colorError" x1="0" y1="0" x2="0" y2="1">
                              <stop offset="5%" stopColor="var(--error)" stopOpacity={0.4}/>
                              <stop offset="95%" stopColor="var(--error)" stopOpacity={0}/>
                            </linearGradient>
                          </defs>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                          <XAxis dataKey="date" stroke="var(--text-muted)" fontSize={10} tickFormatter={(val) => val.split('T')[0]} />
                          <YAxis stroke="var(--text-muted)" fontSize={10} tickFormatter={(val) => `${(val * 100).toFixed(0)}%`} />
                          <Tooltip contentStyle={{ backgroundColor: '#0F1626', border: '1px solid rgba(255,255,255,0.08)' }} labelStyle={{ color: 'white' }} />
                          <Area type="monotone" dataKey="rate" stroke="var(--error)" fillOpacity={1} fill="url(#colorError)" strokeWidth={2} name="Error Rate" />
                        </AreaChart>
                      </ResponsiveContainer>
                    )}
                  </div>
                </div>

                <div className="glass-panel p-6 space-y-4">
                  <h3 className="text-md font-bold text-white">LLM Model Ingestion Costs</h3>
                  <div className="h-72">
                    {safeCostByModel.length === 0 ? (
                      <div className="h-full flex items-center justify-center text-gray-500">No model usage data recorded.</div>
                    ) : (
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={safeCostByModel}>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                          <XAxis dataKey="model" stroke="var(--text-muted)" fontSize={10} />
                          <YAxis stroke="var(--text-muted)" fontSize={10} />
                          <Tooltip contentStyle={{ backgroundColor: '#0F1626', border: '1px solid rgba(255,255,255,0.08)' }} />
                          <Bar dataKey="total_cost_usd" fill="var(--accent)" radius={[4, 4, 0, 0]} name="USD Cost">
                            {safeCostByModel.map((entry, index) => (
                              <Cell key={`cell-${index}`} fill={index % 2 === 0 ? 'var(--accent)' : 'var(--accent-light)'} />
                            ))}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    )}
                  </div>
                </div>

                <div className="glass-panel p-6 space-y-4 col-span-2">
                  <h3 className="text-md font-bold text-white">Latency Distribution Percentiles</h3>
                  <div className="grid grid-cols-3 gap-6 text-center">
                    <div className="bg-black/30 border border-white/5 rounded-xl p-6">
                      <span className="block text-sm text-gray-500 uppercase font-semibold">P50 (Median)</span>
                      <span className="block text-3xl font-black text-white mt-2">{Number(latencyDistribution.p50).toFixed(1)}ms</span>
                    </div>
                    <div className="bg-black/30 border border-white/5 rounded-xl p-6 border-violet-500/10">
                      <span className="block text-sm text-violet-400 uppercase font-bold">P90 (Typical Bound)</span>
                      <span className="block text-3xl font-black text-violet-300 mt-2">{Number(latencyDistribution.p90).toFixed(1)}ms</span>
                    </div>
                    <div className="bg-black/30 border border-white/5 rounded-xl p-6 border-rose-500/10">
                      <span className="block text-sm text-rose-400 uppercase font-bold">P99 (Max Outliers)</span>
                      <span className="block text-3xl font-black text-rose-300 mt-2">{Number(latencyDistribution.p99).toFixed(1)}ms</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* PROJECTS VIEW */}
          {activeTab === 'projects' && (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold tracking-tight text-white">Project Workspaces</h2>
                <p className="text-sm text-gray-400">Add observation spaces and configure API credentials for authentication.</p>
              </div>

              {/* Create new project */}
              <div className="glass-panel p-6 space-y-4">
                <h3 className="text-md font-bold text-white">Create New Project</h3>
                <form 
                  onSubmit={(e) => {
                    e.preventDefault();
                    const input = e.target.elements.projName;
                    if (input.value.trim()) {
                      createProject(input.value.trim());
                      input.value = '';
                    }
                  }}
                  className="flex gap-4"
                >
                  <input 
                    type="text" 
                    name="projName"
                    placeholder="e.g. Finance Agent Workspace" 
                    className="input-text flex-1"
                  />
                  <button type="submit" className="btn btn-primary">
                    Create Project
                  </button>
                </form>
              </div>

              {/* Projects List cards grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {projects.map(p => {
                  const pKey = projectKeys[p.id] || '';
                  return (
                    <div key={p.id} className="glass-panel p-6 space-y-4 flex flex-col justify-between">
                      <div className="space-y-2">
                        <div className="flex justify-between items-start">
                          <div>
                            <h3 className="font-extrabold text-white text-md">{p.name}</h3>
                            <span className="text-xs text-gray-500 font-mono">ID: {p.id}</span>
                          </div>
                          <CheckCircle className="h-5 w-5 text-emerald-400" />
                        </div>

                        {/* Interactive local key configuration */}
                        <div className="bg-black/30 border border-white/5 rounded-lg p-3 space-y-2">
                          <span className="text-[10px] text-gray-500 font-bold uppercase block">API Key (Stored locally in Browser)</span>
                          <div className="flex gap-2">
                            <input 
                              type="text"
                              value={pKey}
                              onChange={(e) => {
                                setProjectKeys(prev => ({
                                  ...prev,
                                  [p.id]: e.target.value
                                }));
                              }}
                              placeholder="Enter API Key manually..."
                              className="input-text flex-1 !py-1 !text-xs font-mono"
                            />
                          </div>
                        </div>
                      </div>

                      <button 
                        onClick={() => generateNewKey(p.id, "Generated Key")}
                        className="btn btn-secondary !py-1 text-xs w-full mt-2"
                      >
                        Generate New API Key
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

        </div>
      </main>
    </div>
  );
}
