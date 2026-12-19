import { useCallback, useEffect, useState } from 'react'
import { HashRouter, useLocation, useNavigate } from 'react-router-dom'
import {
  AlertTriangle, AreaChart, Boxes, ChevronRight, Download, LayoutDashboard,
  Menu, PackagePlus, Search, Settings as SettingsIcon, ShieldAlert, Sparkles, Users, X
} from 'lucide-react'
import {
  BarChart, Bar, CartesianGrid, LineChart, Line, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, ResponsiveContainer
} from 'recharts'
import './App.css'

const API = (
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? 'http://localhost:8000' : '')
).replace(/\/+$/, '')
const ROUTES = {
  Dashboard: '/',
  'Inventory Management': '/inventory',
  'Affected Areas': '/areas',
  'AI Predictions': '/predictions',
  'Shortage Alerts': '/alerts',
  'Analytics & Reports': '/analytics',
  Settings: '/settings',
}
const ROUTE_PAGES = Object.fromEntries(Object.entries(ROUTES).map(([label, path]) => [path, label]))
const CATEGORIES = ['Food', 'Drinking Water', 'Medicines', 'Blankets', 'Clothing', 'Emergency Kits']
const COLORS = ['#1d4ed8', '#f97316', '#ef4444', '#14b8a6', '#8b5cf6', '#64748b']

async function api(path, options = {}) {
  try {
    if (!API) throw new Error('Backend URL is not configured')
    const response = await fetch(`${API}${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    })
    if (!response.ok) throw new Error(`API request failed (${response.status})`)
    const result = response.status === 204 ? null : await response.json()
    window.dispatchEvent(new CustomEvent('disasteraid:api-status', { detail: '' }))
    return result
  } catch (error) {
    window.dispatchEvent(new CustomEvent('disasteraid:api-status', {
      detail: `${error.message}. Check VITE_API_BASE_URL and backend availability.`,
    }))
    throw error
  }
}

function Login({ onLogin }) {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('admin')
  return (
    <div className="login-page">
      <div className="login-brand">
        <div className="brand-mark"><ShieldAlert size={30} /></div>
        <h1>DisasterAid <span>AI</span></h1>
        <p>Predict Resources. Reduce Shortages. Support Recovery.</p>
      </div>
      <form className="login-card" onSubmit={(e) => { e.preventDefault(); onLogin() }}>
        <div className="login-icon"><ShieldAlert size={24} /></div>
        <h2>Administrator Login</h2>
        <p className="muted">Simulated access for demonstration</p>
        <label>Username<input value={username} onChange={e => setUsername(e.target.value)} /></label>
        <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} /></label>
        <button className="primary-btn" type="submit">Sign in <ChevronRight size={17} /></button>
      </form>
    </div>
  )
}

function Sidebar({ page, setPage, open, setOpen }) {
  const items = [
    ['Dashboard', LayoutDashboard], ['Inventory Management', Boxes],
    ['Affected Areas', Users], ['AI Predictions', Sparkles],
    ['Shortage Alerts', AlertTriangle], ['Analytics & Reports', AreaChart], ['Settings', SettingsIcon],
  ]
  return (
    <aside className={`sidebar ${open ? 'open' : ''}`}>
      <div className="sidebar-head">
        <div className="brand-mark small"><ShieldAlert size={20} /></div>
        <div><strong>DisasterAid</strong><span>AI</span></div>
        <button className="mobile-close" onClick={() => setOpen(false)}><X size={18} /></button>
      </div>
      <nav>
        {items.map(([label, Icon]) => (
          <button key={label} className={page === label ? 'active' : ''} onClick={() => { setPage(label); setOpen(false) }}>
            <Icon size={18} /><span>{label}</span>
          </button>
        ))}
      </nav>
      <div className="simulated-badge"><span /> SIMULATED DATA</div>
    </aside>
  )
}

function Header({ page, setOpen }) {
  return (
    <header className="topbar">
      <button className="menu-btn" onClick={() => setOpen(true)}><Menu size={20} /></button>
      <div><h1>{page}</h1><p>Disaster recovery resource planning</p></div>
      <div className="admin"><div className="avatar">OM</div><div><strong>Om Jee Maurya</strong><span>Administrator</span></div></div>
    </header>
  )
}

function Card({ title, value, icon: Icon, tone, detail }) {
  return (
    <article className="kpi-card">
      <div className={`kpi-icon ${tone}`}><Icon size={20} /></div>
      <div><p>{title}</p><h2>{value}</h2>{detail && <span>{detail}</span>}</div>
    </article>
  )
}

function PanelHead({ title, subtitle }) {
  return <div className="panel-head"><div><h3>{title}</h3><p>{subtitle}</p></div></div>
}

function Dashboard({ refreshKey, refresh }) {
  const [data, setData] = useState(null)
  const [analytics, setAnalytics] = useState(null)
  const [loadError, setLoadError] = useState('')
  useEffect(() => {
    let active = true
    Promise.all([api('/api/dashboard'), api('/api/analytics')])
      .then(([d, a]) => {
        if (active) {
          setData(d)
          setAnalytics(a)
          setLoadError('')
        }
      })
      .catch(error => {
        if (active) setLoadError(error.message)
      })
    return () => { active = false }
  }, [refreshKey])
  if (loadError) return <div className="page"><section className="panel" role="alert">
    <h2>Dashboard data is unavailable</h2>
    <p>Could not connect to the live API: {loadError}. Check the deployed VITE_API_BASE_URL and backend health, then retry.</p>
    <button className="primary-btn" onClick={refresh}>Retry</button>
  </section></div>
  if (!data || !analytics) return <div className="loading">Loading dashboard…</div>
  return (
    <div className="page">
      <div className="kpi-grid">
        <Card title="Total Resources Available" value={data.total_resources.toLocaleString()} icon={Boxes} tone="blue" detail="All categories" />
        <Card title="Predicted 7-Day Demand" value={data.predicted_demand.toLocaleString()} icon={Sparkles} tone="purple" detail="AI estimate" />
        <Card title="Total Resource Shortages" value={data.resource_shortages.toLocaleString()} icon={AlertTriangle} tone="orange" detail="Units or kits" />
        <Card title="Affected Areas" value={data.affected_areas} icon={Users} tone="green" detail="Simulated regions" />
        <Card title="Critical Resources" value={data.critical_resources} icon={ShieldAlert} tone="red" detail="Immediate attention" />
      </div>
      <div className="chart-grid">
        <section className="panel wide">
          <PanelHead title="Resource Demand vs Availability" subtitle="Next 7-day estimate" />
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={analytics.resource_comparison}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" tick={{ fontSize: 11 }} /><YAxis /><Tooltip /><Bar dataKey="available" fill="#1d4ed8" radius={[4,4,0,0]} /><Bar dataKey="demand" fill="#f97316" radius={[4,4,0,0]} /></BarChart>
          </ResponsiveContainer>
        </section>
        <section className="panel">
          <PanelHead title="Resource Distribution" subtitle="Available stock mix" />
          <ResponsiveContainer width="100%" height={260}><PieChart><Pie data={analytics.resource_distribution} dataKey="value" nameKey="name" innerRadius={58} outerRadius={88}>{analytics.resource_distribution.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer>
        </section>
        <section className="panel wide">
          <PanelHead title="Consumption Trend" subtitle="Historical simulated consumption" />
          <ResponsiveContainer width="100%" height={230}><LineChart data={analytics.consumption_trend}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="date" hide /><YAxis /><Tooltip /><Line type="monotone" dataKey="consumption" stroke="#1d4ed8" strokeWidth={3} dot={false} /></LineChart></ResponsiveContainer>
        </section>
        <section className="panel">
          <PanelHead title="Recent Shortage Alerts" subtitle="Most recent events" />
          <div className="alert-list">{data.alerts.map(a => <div className="alert-row" key={a.id}><div className={`severity-dot ${a.severity.toLowerCase() === 'critical' ? 'critical' : ''}`} /><div><strong>{a.message}</strong><span>{a.severity} · {a.status}</span></div></div>)}{!data.alerts.length && <div className="empty-state">No active alerts</div>}</div>
        </section>
      </div>
    </div>
  )
}

function Inventory({ refresh }) {
  const [resources, setResources] = useState([])
  const [areas, setAreas] = useState([])
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [areaId, setAreaId] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ name: '', category: 'Food', area_id: '', available_quantity: '', unit: 'kg', daily_consumption: '' })
  const load = useCallback(
    () => api(`/api/resources?search=${encodeURIComponent(search)}&category=${encodeURIComponent(category)}${areaId ? `&area_id=${areaId}` : ''}`).then(setResources),
    [search, category, areaId],
  )
  useEffect(() => { load() }, [load])
  useEffect(() => { api('/api/areas').then(setAreas) }, [])
  const submit = async e => { e.preventDefault(); await api('/api/resources', { method: 'POST', body: JSON.stringify({ ...form, area_id: Number(form.area_id), available_quantity: Number(form.available_quantity), daily_consumption: Number(form.daily_consumption) }) }); setShowForm(false); load(); refresh() }
  const remove = async id => { await api(`/api/resources/${id}`, { method: 'DELETE' }); load(); refresh() }
  return (
    <div className="page">
      <div className="toolbar">
        <div className="search-box"><Search size={17} /><input placeholder="Search resources" value={search} onChange={e => setSearch(e.target.value)} /></div>
        <select value={category} onChange={e => setCategory(e.target.value)}><option value="">All categories</option>{CATEGORIES.map(c => <option key={c}>{c}</option>)}</select>
        <select value={areaId} onChange={e => setAreaId(e.target.value)}><option value="">All areas</option>{areas.map(a => <option value={a.id} key={a.id}>{a.name}</option>)}</select>
        <button className="primary-btn" onClick={() => setShowForm(true)}><PackagePlus size={17} /> Add Resource</button>
      </div>
      {showForm && <form className="resource-form" onSubmit={submit}>
        <input required placeholder="Resource name" value={form.name} onChange={e => setForm({...form, name: e.target.value})} />
        <select value={form.category} onChange={e => setForm({...form, category: e.target.value})}>{CATEGORIES.map(c => <option key={c}>{c}</option>)}</select>
        <select required value={form.area_id} onChange={e => setForm({...form, area_id: e.target.value})}><option value="">Affected area</option>{areas.map(a => <option value={a.id} key={a.id}>{a.name}</option>)}</select>
        <input required type="number" min="0" placeholder="Stock" value={form.available_quantity} onChange={e => setForm({...form, available_quantity: e.target.value})} />
        <input required placeholder="Unit" value={form.unit} onChange={e => setForm({...form, unit: e.target.value})} />
        <input required type="number" min="0" placeholder="Daily use" value={form.daily_consumption} onChange={e => setForm({...form, daily_consumption: e.target.value})} />
        <button className="primary-btn" type="submit">Save</button><button type="button" className="secondary-btn" onClick={() => setShowForm(false)}>Cancel</button>
      </form>}
      <section className="panel table-panel">
        <table><thead><tr><th>Resource</th><th>Category</th><th>Affected Area</th><th>Available Stock</th><th>Daily Use</th><th>Status</th><th /></tr></thead>
          <tbody>{resources.map(r => { const status = r.available_quantity < r.daily_consumption * 3 ? 'CRITICAL' : r.available_quantity < r.daily_consumption * 7 ? 'LOW' : 'ADEQUATE'; return <tr key={r.id}><td><strong>{r.name}</strong></td><td>{r.category}</td><td>{r.area_name}</td><td>{r.available_quantity} {r.unit}</td><td>{r.daily_consumption} / day</td><td><span className={`status ${status.toLowerCase()}`}>{status}</span></td><td><button className="icon-delete" onClick={() => remove(r.id)}><X size={15} /></button></td></tr> })}</tbody>
        </table>{!resources.length && <div className="empty-state">No resources found</div>}
      </section>
    </div>
  )
}

function Areas() {
  const [areas, setAreas] = useState([])
  const [show, setShow] = useState(false)
  const [form, setForm] = useState({ name: '', disaster_type: 'Flood', affected_population: '', severity_level: 'Moderate' })
  const load = useCallback(() => api('/api/areas').then(setAreas), [])
  useEffect(() => { load() }, [load])
  const submit = async e => { e.preventDefault(); await api('/api/areas', { method: 'POST', body: JSON.stringify({...form, affected_population: Number(form.affected_population)}) }); setShow(false); load() }
  return <div className="page"><div className="toolbar right"><button className="primary-btn" onClick={() => setShow(true)}><PackagePlus size={17} /> Add Area</button></div>
    {show && <form className="resource-form" onSubmit={submit}><input required placeholder="Area name" value={form.name} onChange={e => setForm({...form, name:e.target.value})} /><select value={form.disaster_type} onChange={e=>setForm({...form, disaster_type:e.target.value})}>{['Flood','Earthquake','Cyclone','Landslide'].map(x=><option key={x}>{x}</option>)}</select><input required type="number" min="1" placeholder="Affected population" value={form.affected_population} onChange={e=>setForm({...form, affected_population:e.target.value})} /><select value={form.severity_level} onChange={e=>setForm({...form,severity_level:e.target.value})}>{['Low','Moderate','High','Critical'].map(x=><option key={x}>{x}</option>)}</select><button className="primary-btn">Save</button><button type="button" className="secondary-btn" onClick={()=>setShow(false)}>Cancel</button></form>}
    <div className="area-grid">{areas.map(a => <article className="area-card" key={a.id}><div className={`area-icon ${a.severity_level.toLowerCase()}`}><Users size={22} /></div><h3>{a.name}</h3><p>{a.disaster_type} disaster</p><div className="area-meta"><span><strong>{a.affected_population.toLocaleString()}</strong> affected</span><span className={`status ${a.severity_level.toLowerCase()}`}>{a.severity_level}</span></div><div className="resource-count">{a.resource_count} resource records</div></article>)}</div>
  </div>
}

function Predictions({ refresh }) {
  const [predictions, setPredictions] = useState([])
  const [loading, setLoading] = useState(false)
  const load = useCallback(() => api('/api/predictions').then(setPredictions), [])
  useEffect(() => { load() }, [load])
  const generate = async () => { setLoading(true); await api('/api/predictions/generate', { method: 'POST', body: '{}' }); await load(); setLoading(false); refresh() }
  return <div className="page"><div className="toolbar right"><button className="primary-btn" onClick={generate} disabled={loading}><Sparkles size={17} /> {loading ? 'Generating…' : 'Generate 7-Day Predictions'}</button></div>
    <section className="panel table-panel"><table><thead><tr><th>Resource</th><th>Affected Area</th><th>Predicted 7-Day Demand</th><th>Available Stock</th><th>Resource Gap</th><th>Coverage</th><th>Status</th></tr></thead><tbody>{predictions.map(p => <tr key={p.id}><td><strong>{p.resource_name}</strong></td><td>{p.area_name}</td><td>{p.predicted_demand}</td><td>{p.available_stock}</td><td className={p.resource_gap > 0 ? 'danger-text' : ''}>{p.resource_gap}</td><td>{p.coverage_days} days</td><td><span className={`status ${p.shortage_status.toLowerCase()}`}>{p.shortage_status}</span></td></tr>)}</tbody></table>{!predictions.length && <div className="empty-state">Generate predictions to view demand forecasts</div>}</section>
  </div>
}

function Alerts({ refresh }) {
  const [alerts, setAlerts] = useState([])
  const load = useCallback(() => api('/api/alerts').then(setAlerts), [])
  useEffect(() => { load() }, [load])
  const review = async id => { await api(`/api/alerts/${id}/review`, { method: 'PUT' }); load(); refresh() }
  return <div className="page"><div className="alert-summary"><AlertTriangle /><div><strong>{alerts.filter(a => a.status !== 'Reviewed').length}</strong><span>Active alerts</span></div></div><section className="panel table-panel"><table><thead><tr><th>Alert</th><th>Area</th><th>Shortage</th><th>Severity</th><th>Status</th><th>Action</th></tr></thead><tbody>{alerts.map(a => <tr key={a.id}><td><strong>{a.resource_name}</strong></td><td>{a.area_name}</td><td>{a.shortage_quantity}</td><td><span className={`status ${a.severity.toLowerCase()}`}>{a.severity}</span></td><td>{a.status}</td><td>{a.status !== 'Reviewed' && <button className="secondary-btn" onClick={() => review(a.id)}>Mark reviewed</button>}</td></tr>)}</tbody></table>{!alerts.length && <div className="empty-state">No alerts generated</div>}</section></div>
}

function Analytics() {
  const [data, setData] = useState(null)
  useEffect(() => { api('/api/analytics').then(setData) }, [])
  if (!data) return <div className="loading">Loading analytics…</div>
  return <div className="page"><div className="toolbar right"><a className="primary-btn" href={`${API}/api/reports/export`}><Download size={17} /> Export CSV Report</a></div><div className="chart-grid"><section className="panel wide"><PanelHead title="Area-wise Resource Shortage" subtitle="Predicted gap by affected area" /><ResponsiveContainer width="100%" height={300}><BarChart data={data.area_shortages}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" tick={{fontSize:11}} /><YAxis /><Tooltip /><Bar dataKey="gap" fill="#ef4444" radius={[5,5,0,0]} /></BarChart></ResponsiveContainer></section><section className="panel"><PanelHead title="Availability Comparison" subtitle="Available versus predicted demand" /><ResponsiveContainer width="100%" height={300}><BarChart data={data.resource_comparison}><CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="name" hide /><YAxis /><Tooltip /><Bar dataKey="available" fill="#1d4ed8" /><Bar dataKey="demand" fill="#f97316" /></BarChart></ResponsiveContainer></section></div></div>
}

function Settings() {
  const [threshold, setThreshold] = useState(110)
  return <div className="page"><section className="panel settings-panel"><h3>Prediction Settings</h3><p>Configure the safety threshold used for LOW and CRITICAL classifications.</p><label>Safety threshold (%)<input type="number" value={threshold} onChange={e => setThreshold(e.target.value)} /></label><button className="primary-btn" onClick={() => window.alert(`Safety threshold set to ${threshold}%`)}>Save Settings</button><div className="data-note">All operational values are simulated and not connected to real emergency systems.</div></section></div>
}

function AppContent() {
  const [loggedIn, setLoggedIn] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [apiError, setApiError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const location = useLocation()
  const navigate = useNavigate()
  const page = ROUTE_PAGES[location.pathname] || 'Dashboard'
  const setPage = label => navigate(ROUTES[label])
  const refresh = () => setRefreshKey(k => k + 1)
  useEffect(() => {
    const onApiStatus = event => setApiError(event.detail)
    window.addEventListener('disasteraid:api-status', onApiStatus)
    return () => window.removeEventListener('disasteraid:api-status', onApiStatus)
  }, [])
  if (!loggedIn) return <Login onLogin={() => setLoggedIn(true)} />
  const views = {
    Dashboard: <Dashboard refreshKey={refreshKey} refresh={refresh} />,
    'Inventory Management': <Inventory refresh={refresh} />,
    'Affected Areas': <Areas />,
    'AI Predictions': <Predictions refresh={refresh} />,
    'Shortage Alerts': <Alerts refresh={refresh} />,
    'Analytics & Reports': <Analytics />,
    Settings: <Settings />,
  }
  return <div className="app-shell"><Sidebar page={page} setPage={setPage} open={sidebarOpen} setOpen={setSidebarOpen} /><main><Header page={page} setOpen={setSidebarOpen} />{apiError && <div className="api-error-banner" role="alert">{apiError}</div>}{views[page]}</main></div>
}

export default function App() {
  return <HashRouter><AppContent /></HashRouter>
}
