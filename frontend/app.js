/* ── CONFIG ─────────────────────────────────────────────────── */
const API = 'http://localhost:5000/api';
let currentRunId = null;
let modalAction = null;

/* ── API HELPERS ─────────────────────────────────────────────── */
async function apiFetch(path, opts={}) {
  const res = await fetch(API + path, {
    headers:{'Content-Type':'application/json'}, ...opts
  });
  return res.json();
}

/* ── TOAST ───────────────────────────────────────────────────── */
function toast(msg, type='info') {
  const t = document.createElement('div');
  t.className = `toast toast-${type}`;
  t.textContent = msg;
  document.getElementById('toastContainer').appendChild(t);
  setTimeout(() => t.remove(), 3500);
}

/* ── MODAL ───────────────────────────────────────────────────── */
function openModal(title, bodyHTML, action) {
  document.getElementById('modalTitle').textContent = title;
  document.getElementById('modalBody').innerHTML = bodyHTML;
  document.getElementById('modalOverlay').classList.add('open');
  modalAction = action;
}
function closeModal() {
  document.getElementById('modalOverlay').classList.remove('open');
  modalAction = null;
}
async function submitModal() {
  if (modalAction) await modalAction();
}

/* ── NAV ─────────────────────────────────────────────────────── */
const pageTitles = {
  dashboard:'Dashboard', scheduler:'Run Scheduler',
  timetable:'Timetable', faculty:'Faculty',
  rooms:'Rooms', subjects:'Subjects',
  sections:'Sections', algorithm:'Algorithm'
};

function showPage(name, el) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
  document.getElementById('page-'+name).classList.add('active');
  if (el) el.classList.add('active');
  document.getElementById('pageTitle').textContent = pageTitles[name] || name;
  document.getElementById('sidebar').classList.remove('open');
  pages[name]();
}

/* ── STATUS CHECK ────────────────────────────────────────────── */
async function checkStatus() {
  try {
    const r = await apiFetch('/stats');
    if (r.success) {
      document.getElementById('statusDot').className = 'status-dot online';
      document.getElementById('statusText').textContent = 'Online';
    }
  } catch {
    document.getElementById('statusDot').className = 'status-dot offline';
    document.getElementById('statusText').textContent = 'Offline';
  }
}

/* ── DASHBOARD ───────────────────────────────────────────────── */
async function renderDashboard() {
  const el = document.getElementById('page-dashboard');
  el.innerHTML = `
  <div class="hero">
    <div style="display:grid;grid-template-columns:1fr auto;gap:24px;align-items:center">
      <div>
        <div style="display:inline-flex;align-items:center;gap:8px;background:rgba(99,102,241,.15);border:1px solid rgba(99,102,241,.3);border-radius:99px;padding:4px 14px;font-size:.75rem;font-weight:600;color:var(--primary2);margin-bottom:16px">
          <span style="width:6px;height:6px;background:var(--green);border-radius:50%;animation:pulse 2s infinite"></span>
          Engine Active · DSatur + CSP
        </div>
        <div class="hero-title">Smart Classroom &amp;<br><span>Timetable Scheduler</span></div>
        <div class="hero-desc">Automated conflict-free scheduling using Graph Coloring (DSatur) and Constraint Satisfaction Problem (AC-3 + Backtracking). Eliminates all scheduling overlaps in milliseconds.</div>
        <div class="hero-actions">
          <button class="btn btn-primary" onclick="showPage('scheduler',document.querySelector('[data-page=scheduler]'))">⚡ Generate Schedule</button>
          <button class="btn btn-ghost" onclick="showPage('algorithm',document.querySelector('[data-page=algorithm]'))">📊 View Algorithm</button>
        </div>
        <div class="hero-tags">
          <span class="hero-tag">Python 3</span><span class="hero-tag">SQLite</span>
          <span class="hero-tag">Graph Coloring</span><span class="hero-tag">CSP · AC-3</span>
          <span class="hero-tag">DSatur Heuristic</span><span class="hero-tag">MRV · LCV</span>
        </div>
      </div>
      <div style="font-size:7rem;opacity:.15;user-select:none;line-height:1">🎓</div>
    </div>
  </div>
  <div class="stat-grid" id="statGrid"><div class="spinner"></div></div>
  <div class="quick-actions" id="quickActions" style="display:none">
    <div class="quick-action" onclick="showPage('faculty',document.querySelector('[data-page=faculty]'))">
      <div class="quick-action-icon">👨‍🏫</div>
      <div><div class="quick-action-label">Manage Faculty</div><div class="quick-action-sub">Add or view faculty</div></div>
    </div>
    <div class="quick-action" onclick="showPage('rooms',document.querySelector('[data-page=rooms]'))">
      <div class="quick-action-icon">🏫</div>
      <div><div class="quick-action-label">Manage Rooms</div><div class="quick-action-sub">Classrooms & labs</div></div>
    </div>
    <div class="quick-action" onclick="showPage('timetable',document.querySelector('[data-page=timetable]'))">
      <div class="quick-action-icon">📅</div>
      <div><div class="quick-action-label">View Timetable</div><div class="quick-action-sub">Section-wise schedule</div></div>
    </div>
    <div class="quick-action" onclick="showPage('algorithm',document.querySelector('[data-page=algorithm]'))">
      <div class="quick-action-icon">🔬</div>
      <div><div class="quick-action-label">Algorithm Details</div><div class="quick-action-sub">Graph coloring viz</div></div>
    </div>
  </div>
  <div class="section-divider"></div>
  <div class="section-header">
    <div><div class="section-title">Recent Schedule Runs</div><div class="section-sub">Click any run to view its timetable</div></div>
    <button class="btn btn-primary btn-sm" onclick="showPage('scheduler',document.querySelector('[data-page=scheduler]'))">⚡ New Run</button>
  </div>
  <div id="runsListDash"><div class="spinner"></div></div>`;
  try {
    const s = await apiFetch('/stats');
    const d = s.data;
    const statsConf = [
      {icon:'👨\u200d🏫', label:'Faculty', val:d.faculty_count, color:'#6366f1', page:'faculty'},
      {icon:'🏫', label:'Rooms', val:d.room_count, color:'#06b6d4', page:'rooms'},
      {icon:'📚', label:'Subjects', val:d.subject_count, color:'#8b5cf6', page:'subjects'},
      {icon:'👥', label:'Sections', val:d.section_count, color:'#10b981', page:'sections'},
      {icon:'⚡', label:'Total Runs', val:d.total_runs, color:'#f59e0b', page:'scheduler'},
      {icon:'📅', label:'Slots Scheduled', val:d.total_scheduled, color:'#ec4899', page:'timetable'},
    ];
    document.getElementById('statGrid').innerHTML = statsConf.map(s => `
      <div class="stat-card" style="--card-color:${s.color};cursor:pointer" onclick="showPage('${s.page}',document.querySelector('[data-page=${s.page}]'))">
        <div style="display:flex;align-items:center;justify-content:space-between">
          <div class="stat-icon" style="background:${s.color}22;font-size:1.2rem">${s.icon}</div>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="${s.color}" stroke-width="2"><path d="m9 18 6-6-6-6"/></svg>
        </div>
        <div class="stat-label">${s.label}</div>
        <div class="stat-num" style="-webkit-text-fill-color:${s.color}">${s.val}</div>
      </div>`).join('');
    document.getElementById('quickActions').style.display = 'flex';

    const runs = await apiFetch('/schedule/runs');
    const list = runs.data || [];
    document.getElementById('runsListDash').innerHTML = list.length === 0
      ? `<div class="empty-state">
          <div style="font-size:3rem;margin-bottom:16px">🗓️</div>
          <p>No schedule runs yet.</p>
          <p style="margin-top:8px"><button class="btn btn-primary btn-sm" onclick="showPage('scheduler',document.querySelector('[data-page=scheduler]'))">Generate First Timetable</button></p>
         </div>`
      : `<div class="runs-list">${list.slice(0,6).map(r => `
        <div class="run-card" onclick="viewRun(${r.id})">
          <div style="display:flex;align-items:center;gap:14px">
            <div style="width:40px;height:40px;border-radius:12px;background:rgba(99,102,241,.15);display:flex;align-items:center;justify-content:center;font-size:1.2rem">📅</div>
            <div class="run-card-left">
              <div class="run-card-label">${r.label}</div>
              <div class="run-card-meta">${r.created_at ? r.created_at.substring(0,19).replace('T',' ') : ''} · ${r.algorithm}</div>
            </div>
          </div>
          <div class="run-card-right">
            <div class="run-stat"><div class="run-stat-val">${r.total_slots}</div><div class="run-stat-label">Slots</div></div>
            <div class="run-stat"><div class="run-stat-val">${r.chromatic_number}</div><div class="run-stat-label">Colors</div></div>
            <div class="run-stat"><div class="run-stat-val">${r.duration_ms||'—'}</div><div class="run-stat-label">ms</div></div>
            <span class="badge badge-${r.status}">${r.status}</span>
          </div>
        </div>`).join('')}</div>`;
  } catch(e) { console.error(e); }
}

/* ── SCHEDULER ───────────────────────────────────────────────── */
function renderScheduler() {
  const el = document.getElementById('page-scheduler');
  el.innerHTML = `
  <div class="section-header"><div><div class="section-title">Run Scheduling Engine</div>
  <div class="section-sub">Executes DSatur graph coloring then CSP backtracking</div></div></div>
  <div class="scheduler-grid">
    <div class="card">
      <div class="card-title">Schedule Label</div>
      <div class="form-group" style="margin-top:12px">
        <input id="schedLabel" placeholder="e.g. Semester 3 — July 2025" style="width:100%"/>
      </div>
      <button class="btn btn-primary" id="runBtn" onclick="runSchedule()" style="width:100%">
        ⚡ Generate Timetable
      </button>
      <div class="progress-bar-wrap"><div class="progress-bar" id="progressBar"></div></div>
      <div class="run-log" id="runLog"><div class="log-line log-info">Ready. Click generate to start…</div></div>
    </div>
    <div class="card">
      <div class="card-title">Algorithm Steps</div>
      <div style="margin-top:12px" id="algoSteps">
        ${['Load Data from SQLite','Build Conflict Graph','DSatur Graph Coloring','AC-3 Arc Consistency','CSP Backtracking + MRV','Assign Rooms & Persist'].map((s,i)=>`
        <div class="algo-step" id="step${i}">
          <div class="algo-step-icon">${i+1}</div>
          <div class="algo-step-text">${s}</div>
        </div>`).join('')}
      </div>
    </div>
  </div>
  <div id="runResult" style="margin-top:24px"></div>`;
}

async function runSchedule() {
  const btn = document.getElementById('runBtn');
  const log = document.getElementById('runLog');
  const bar = document.getElementById('progressBar');
  const label = document.getElementById('schedLabel').value || `Schedule ${new Date().toLocaleString()}`;

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Running…';
  log.innerHTML = '';

  const addLog = (msg, cls='log-line') => {
    log.innerHTML += `<div class="${cls}">${msg}</div>`;
    log.scrollTop = log.scrollHeight;
  };

  const steps = [0,1,2,3,4,5];
  const msgs = [
    ['Loading faculty, rooms, subjects, sections…','log-info'],
    ['Building conflict graph (shared faculty/section edges)…','log-info'],
    ['Running DSatur coloring — assigning time slot colors…','log-info'],
    ['Running AC-3 arc consistency pruning…','log-info'],
    ['Backtracking search with MRV + LCV heuristics…','log-info'],
    ['Persisting timetable entries to SQLite…','log-info'],
  ];

  for (let i = 0; i < steps.length; i++) {
    document.getElementById('step'+i).className = 'algo-step active';
    addLog(msgs[i][0], msgs[i][1]);
    bar.style.width = ((i+1)/6*80)+'%';
    await new Promise(r => setTimeout(r, 600));
  }

  try {
    const res = await apiFetch('/schedule/generate', {
      method:'POST', body: JSON.stringify({label})
    });
    bar.style.width = '100%';
    steps.forEach(i => document.getElementById('step'+i).className = 'algo-step done');
    if (res.success) {
      const d = res.data;
      currentRunId = d.run_id;
      addLog(`✅ Done! ${d.total_slots} slots scheduled in ${d.duration_ms}ms`, 'log-success');
      addLog(`   Chromatic number: ${d.chromatic_number}`, 'log-success');
      addLog(`   Conflicts resolved: ${d.conflicts_resolved}`, 'log-success');
      document.getElementById('runResult').innerHTML = `
        <div class="card" style="border-color:rgba(16,185,129,.3)">
          <div class="section-header">
            <div><div class="section-title">✅ Schedule Generated!</div></div>
            <button class="btn btn-accent" onclick="viewRun(${d.run_id})">View Timetable →</button>
          </div>
          <div class="stat-grid">
            <div class="stat-card"><div class="stat-label">Slots</div><div class="stat-num">${d.total_slots}</div></div>
            <div class="stat-card"><div class="stat-label">Colors Used</div><div class="stat-num">${d.chromatic_number}</div></div>
            <div class="stat-card"><div class="stat-label">Conflicts</div><div class="stat-num">${d.conflicts_resolved}</div></div>
            <div class="stat-card"><div class="stat-label">Time (ms)</div><div class="stat-num">${d.duration_ms}</div></div>
          </div>
        </div>`;
      toast('Timetable generated successfully!', 'success');
    } else {
      addLog('❌ Error: ' + res.error, 'log-error');
      toast(res.error, 'error');
    }
  } catch(e) {
    addLog('❌ Network error: ' + e.message, 'log-error');
    toast('Backend not reachable', 'error');
  }
  btn.disabled = false;
  btn.innerHTML = '⚡ Generate Timetable';
}

/* ── TIMETABLE VIEW ──────────────────────────────────────────── */
async function renderTimetable() {
  const el = document.getElementById('page-timetable');
  const runs = await apiFetch('/schedule/runs');
  const list = (runs.data || []).filter(r => r.status === 'success');

  el.innerHTML = `<div class="section-header">
    <div><div class="section-title">Timetable Viewer</div></div>
    <div style="display:flex;gap:10px;align-items:center">
      <select id="runSelect" onchange="loadTimetable()"
        style="background:var(--bg3);border:1px solid var(--border);color:var(--text);padding:8px 12px;border-radius:9px">
        ${list.map(r=>`<option value="${r.id}">${r.label}</option>`).join('')}
      </select>
    </div>
  </div>
  <div id="ttContent"><div class="empty-state"><p>Select a run above</p></div></div>`;

  if (list.length) loadTimetable();
}

async function loadTimetable() {
  const runId = document.getElementById('runSelect').value;
  if (!runId) return;
  document.getElementById('ttContent').innerHTML = '<div style="padding:40px;text-align:center"><div class="spinner"></div></div>';
  const res = await apiFetch('/schedule/'+runId);
  if (!res.success) return;
  const entries = res.data;
  const DAYS = ['Monday','Tuesday','Wednesday','Thursday','Friday'];
  const DAY_SHORT = ['Mon','Tue','Wed','Thu','Fri'];
  const PERIODS = [1,2,3,4,5,6,7,8];
  const TIMES = {1:'08:00',2:'09:00',3:'10:00',4:'11:00',5:'13:00',6:'14:00',7:'15:00',8:'16:00'};
  const TIMES_END = {1:'09:00',2:'10:00',3:'11:00',4:'12:00',5:'14:00',6:'15:00',7:'16:00',8:'17:00'};

  // Build subject→color map from color_slot field
  const subjColors = {};
  entries.forEach(e => { if (e.subject_code && e.color_slot != null) subjColors[e.subject_code] = e.color_slot % 10; });

  const sections = [...new Set(entries.map(e => e.section))].filter(Boolean).sort();
  let activeSection = sections[0];

  function buildGrid(sec) {
    const secEntries = entries.filter(e => e.section === sec);
    const map = {};
    secEntries.forEach(e => { map[`${e.day}-${e.period}`] = e; });
    return `<div class="tt-wrap"><div class="tt-grid">
      <div class="tt-header">
        <div class="tt-header-cell" style="font-size:.7rem">Period</div>
        ${DAYS.map((d,i)=>`<div class="tt-header-cell tt-header-${DAY_SHORT[i].toLowerCase()}">
          <div>${DAY_SHORT[i]}</div>
          <div class="tt-day-label">${d}</div>
        </div>`).join('')}
      </div>
      ${PERIODS.map(p=>`<div class="tt-row">
        <div class="tt-period">
          <div class="tt-period-num">P${p}</div>
          <div class="tt-period-time">${TIMES[p]}<br>${TIMES_END[p]}</div>
        </div>
        ${DAYS.map(d => {
          const e = map[`${d}-${p}`];
          const col = e ? (subjColors[e.subject_code] ?? 0) : 0;
          return e
            ? `<div class="tt-cell"><div class="tt-item" data-color="${col}">
                <div class="tt-item-subj">${e.subject_code}</div>
                <div class="tt-item-fac">👤 ${e.faculty ? e.faculty.split(' ').slice(-1)[0] : ''}</div>
                <div class="tt-item-room">📍 ${e.room}</div>
              </div></div>`
            : `<div class="tt-cell"><div class="tt-empty">·</div></div>`;
        }).join('')}
      </div>`).join('')}
    </div></div>`;
  }

  // Build color legend
  const SLOT_COLORS = ['#6366f1','#06b6d4','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#fb923c','#34d399','#a78bfa'];
  const usedSubjects = [...new Set(entries.map(e=>e.subject_code))].filter(Boolean).sort();
  const legend = `<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px">${usedSubjects.map(code=>{
    const col = subjColors[code]??0;
    return `<div style="display:flex;align-items:center;gap:6px;background:${SLOT_COLORS[col]}22;border:1px solid ${SLOT_COLORS[col]}44;border-radius:99px;padding:4px 12px">
      <div style="width:8px;height:8px;border-radius:50%;background:${SLOT_COLORS[col]}"></div>
      <span style="font-size:.72rem;color:#fff;font-weight:600">${code}</span>
    </div>`;
  }).join('')}</div>`;

  const tabs = `<div class="section-tabs">${sections.map(s=>`
    <div class="section-tab${s===activeSection?' active':''}" onclick="switchSection('${s}',this)">${s}</div>`).join('')}
  </div>`;

  document.getElementById('ttContent').innerHTML = legend + tabs + `<div id="ttGrid">${buildGrid(activeSection)}</div>`;

  window._ttEntries = entries;
  window._buildGrid = buildGrid;
}


/* -- CSV EXPORT -- */
function exportTimetableCSV() {
  if (!window._ttEntries || !window._ttEntries.length) { toast('No timetable data to export','error'); return; }
  var headers = ['Section','Day','Period','Time','Subject Code','Subject','Faculty','Room'];
  var rows = window._ttEntries.map(function(e){
    return [e.section||'',e.day||'',e.period||'',e.time_label||'',e.subject_code||'',e.subject||'',e.faculty||'',e.room||''].join(',');
  });
  var csv = [headers.join(',')].concat(rows).join('\n');
  var blob = new Blob([csv], {type:'text/csv'});
  var url = URL.createObjectURL(blob);
  var a = document.createElement('a');
  a.href=url; a.download='timetable_export.csv'; a.click();
  URL.revokeObjectURL(url);
  toast('Timetable exported as CSV!','success');
}

function switchSection(sec, el) {
  document.querySelectorAll('.section-tab').forEach(t=>t.classList.remove('active'));
  if(el) el.classList.add('active');
  document.getElementById('ttGrid').innerHTML = window._buildGrid(sec);
}

function viewRun(id) {
  currentRunId = id;
  const runSel = document.getElementById('runSelect');
  if (runSel) runSel.value = id;
  showPage('timetable', document.querySelector('[data-page=timetable]'));
}

/* -- GENERIC CRUD TABLE RENDERER -- */
function renderCrudPage(pageId, title, cols, rows, onAdd, onDelete) {
  const el = document.getElementById('page-'+pageId);
  el.innerHTML = [
    '<div class="section-header">',
    '<div><div class="section-title">'+title+'</div>',
    '<div class="section-sub">'+rows.length+' record'+(rows.length!==1?'s':'')+'</div></div>',
    '<div style="display:flex;gap:10px;align-items:center">',
    '<div class="search-bar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">',
    '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>',
    '<input id="search_'+pageId+'" placeholder="Search..." oninput="filterTable_'+pageId+'(this.value)"/></div>',
    '<button class="btn btn-primary btn-sm" onclick="openAddModal_'+pageId+'()">+ Add</button>',
    '</div></div>',
    '<div class="table-wrap"><table>',
    '<thead><tr>'+cols.map(c=>'<th>'+c.label+'</th>').join('')+'<th>Action</th></tr></thead>',
    '<tbody id="tbody_'+pageId+'">'+
      (rows.length===0
        ? '<tr><td colspan="'+(cols.length+1)+'" style="text-align:center;color:var(--text3);padding:48px">No records found</td></tr>'
        : rows.map(r=>'<tr data-search="'+cols.map(c=>String(r[c.key]||'')).join(' ').toLowerCase()+'">'+
            cols.map(c=>'<td>'+(c.render?c.render(r):(r[c.key]!=null?r[c.key]:'--'))+'</td>').join('')+
            '<td><button class="btn btn-danger btn-sm" onclick="'+onDelete+'('+r.id+')">Delete</button></td></tr>').join('')
      )+'</tbody></table></div>'
  ].join('');
  window['filterTable_'+pageId] = function(q) {
    document.querySelectorAll('#tbody_'+pageId+' tr[data-search]').forEach(function(tr){
      tr.style.display = tr.dataset.search.includes(q.toLowerCase()) ? '' : 'none';
    });
  };
}

/* -- FACULTY PAGE -- */
var AVATAR_COLORS = ['#6366f1','#8b5cf6','#06b6d4','#10b981','#f59e0b','#ef4444','#ec4899','#3b82f6'];
function avatarChip(name, idx) {
  var initials = name.split(' ').map(function(w){return w[0]}).join('').substring(0,2).toUpperCase();
  var col = AVATAR_COLORS[idx % AVATAR_COLORS.length];
  return '<div class="avatar-chip"><div class="avatar" style="background:'+col+'33;border:1.5px solid '+col+'66;color:'+col+'">'+initials+'</div><span>'+name+'</span></div>';
}
async function renderFaculty() {
  var res = await apiFetch('/faculty');
  var rows = res.data || [];
  renderCrudPage('faculty','Faculty Members',[
    {key:'name',label:'Name',render:function(r){return avatarChip(r.name, rows.indexOf(r));}},
    {key:'department',label:'Dept',render:function(r){return '<span class="dept-'+r.department+'">'+r.department+'</span>';}},
    {key:'specialization',label:'Specialization'},
    {key:'max_hours_per_week',label:'Max Hrs/Wk',render:function(r){return '<span style="background:rgba(99,102,241,.15);color:var(--primary2);padding:3px 10px;border-radius:6px;font-weight:600">'+r.max_hours_per_week+'h</span>';}},
    {key:'email',label:'Email',render:function(r){return '<span style="font-family:monospace;font-size:.78rem;color:var(--text3)">'+r.email+'</span>';}},
  ], rows, 'openAddModal_faculty', 'deleteFaculty');
}
window.openAddModal_faculty = function() {
  openModal('Add Faculty','<div class="form-row"><div class="form-group"><label>Name *</label><input id="fName" placeholder="Dr. John Doe"/></div><div class="form-group"><label>Email *</label><input id="fEmail" placeholder="john@college.edu"/></div></div><div class="form-row"><div class="form-group"><label>Department *</label><select id="fDept"><option>CSE</option><option>MATH</option><option>PHY</option><option>ECE</option></select></div><div class="form-group"><label>Max Hrs/Week</label><input id="fHrs" type="number" value="18"/></div></div><div class="form-group"><label>Specialization</label><input id="fSpec" placeholder="e.g. Machine Learning"/></div>',
  async function(){
    var r2 = await apiFetch('/faculty',{method:'POST',body:JSON.stringify({
      name:document.getElementById('fName').value,
      email:document.getElementById('fEmail').value,
      department:document.getElementById('fDept').value,
      max_hours_per_week:+document.getElementById('fHrs').value,
      specialization:document.getElementById('fSpec').value,
    })});
    if(r2.success){toast('Faculty added','success');closeModal();renderFaculty();}
    else toast(r2.error,'error');
  });
};
window.deleteFaculty = async function(id){
  if(!confirm('Delete this faculty member?'))return;
  await apiFetch('/faculty/'+id,{method:'DELETE'});
  toast('Deleted','success'); renderFaculty();
};


/* -- ROOMS PAGE -- */
async function renderRooms() {
  var res = await apiFetch('/rooms');
  renderCrudPage('rooms','Classrooms & Labs',[
    {key:'room_number',label:'Room',render:function(r){return '<span style="font-family:monospace;font-weight:700;color:var(--text)">'+r.room_number+'</span>';}},
    {key:'building',label:'Building',render:function(r){return String.fromCodePoint(0x1F3EB)+' '+(r.building||'--');}},
    {key:'capacity',label:'Capacity',render:function(r){return '<span style="background:rgba(6,182,212,.15);color:var(--accent);padding:3px 10px;border-radius:6px;font-weight:600">'+r.capacity+' seats</span>';}},
    {key:'room_type',label:'Type',render:function(r){var m={lecture:['#6366f1','Lecture'],lab:['#10b981','Lab'],seminar:['#f59e0b','Seminar']};var c=m[r.room_type]||['#94a3b8',r.room_type];return '<span style="background:'+c[0]+'22;color:'+c[0]+';padding:3px 10px;border-radius:99px;font-size:.72rem;font-weight:600">'+c[1]+'</span>';}},
    {key:'has_projector',label:'Projector',render:function(r){return r.has_projector?'<span style="color:#10b981">Yes</span>':'<span style="color:var(--text3)">No</span>';}},
    {key:'has_ac',label:'AC',render:function(r){return r.has_ac?'<span style="color:#06b6d4">Yes</span>':'<span style="color:var(--text3)">No</span>';}},
  ], res.data||[], 'openAddModal_rooms', 'deleteRoom');
}
window.openAddModal_rooms = function(){
  openModal('Add Room','<div class="form-row"><div class="form-group"><label>Room Number *</label><input id="rNum" placeholder="A201"/></div><div class="form-group"><label>Building</label><input id="rBld" placeholder="Block A"/></div></div><div class="form-row"><div class="form-group"><label>Capacity *</label><input id="rCap" type="number" value="60"/></div><div class="form-group"><label>Type</label><select id="rType"><option>lecture</option><option>lab</option><option>seminar</option></select></div></div>',
  async function(){
    var r2=await apiFetch('/rooms',{method:'POST',body:JSON.stringify({room_number:document.getElementById('rNum').value,building:document.getElementById('rBld').value,capacity:+document.getElementById('rCap').value,room_type:document.getElementById('rType').value})});
    if(r2.success){toast('Room added','success');closeModal();renderRooms();}else toast(r2.error,'error');
  });
};
window.deleteRoom=async function(id){if(!confirm('Delete this room?'))return;await apiFetch('/rooms/'+id,{method:'DELETE'});toast('Deleted','success');renderRooms();};

/* -- SUBJECTS PAGE -- */
async function renderSubjects() {
  var res = await apiFetch('/subjects');
  renderCrudPage('subjects','Subject Catalog',[
    {key:'code',label:'Code',render:function(r){return '<span style="font-family:monospace;font-weight:800;font-size:.82rem;color:var(--primary2)">'+r.code+'</span>';}},
    {key:'name',label:'Name',render:function(r){return '<span style="font-weight:500;color:var(--text)">'+r.name+'</span>';}},
    {key:'department',label:'Dept',render:function(r){return '<span class="dept-'+r.department+'">'+r.department+'</span>';}},
    {key:'credit_hours',label:'Credits',render:function(r){return '<span style="background:rgba(139,92,246,.15);color:#8b5cf6;padding:3px 10px;border-radius:6px;font-weight:700">'+r.credit_hours+'cr</span>';}},
    {key:'hours_per_week',label:'Hrs/Wk',render:function(r){return '<span style="background:rgba(99,102,241,.12);color:var(--primary2);padding:3px 10px;border-radius:6px;font-weight:600">'+r.hours_per_week+'h</span>';}},
    {key:'room_type_required',label:'Room',render:function(r){var m={lecture:['#6366f1','Lecture'],lab:['#10b981','Lab'],seminar:['#f59e0b','Seminar']};var c=m[r.room_type_required]||['#94a3b8',r.room_type_required];return '<span style="background:'+c[0]+'22;color:'+c[0]+';padding:3px 10px;border-radius:99px;font-size:.72rem;font-weight:600">'+c[1]+'</span>';}},
    {key:'semester',label:'Sem',render:function(r){return '<span style="background:rgba(6,182,212,.15);color:var(--accent);padding:3px 8px;border-radius:6px;font-weight:700">S'+r.semester+'</span>';}},
  ], res.data||[], 'openAddModal_subjects', 'deleteSubject');
}
window.openAddModal_subjects = function(){
  openModal('Add Subject','<div class="form-row"><div class="form-group"><label>Code *</label><input id="sCode" placeholder="CS401"/></div><div class="form-group"><label>Name *</label><input id="sName" placeholder="Compiler Design"/></div></div><div class="form-row"><div class="form-group"><label>Department</label><select id="sDept"><option>CSE</option><option>MATH</option><option>PHY</option><option>ECE</option></select></div><div class="form-group"><label>Semester</label><input id="sSem" type="number" value="5"/></div></div><div class="form-row"><div class="form-group"><label>Credit Hours</label><input id="sCred" type="number" value="3"/></div><div class="form-group"><label>Hours/Week</label><input id="sHrs" type="number" value="3"/></div></div><div class="form-row"><div class="form-group"><label>Room Type</label><select id="sRtype"><option>lecture</option><option>lab</option><option>seminar</option></select></div><div class="form-group"><label>Min Capacity</label><input id="sCap" type="number" value="30"/></div></div>',
  async function(){
    var r2=await apiFetch('/subjects',{method:'POST',body:JSON.stringify({code:document.getElementById('sCode').value,name:document.getElementById('sName').value,department:document.getElementById('sDept').value,semester:+document.getElementById('sSem').value,credit_hours:+document.getElementById('sCred').value,hours_per_week:+document.getElementById('sHrs').value,room_type_required:document.getElementById('sRtype').value,min_room_capacity:+document.getElementById('sCap').value})});
    if(r2.success){toast('Subject added','success');closeModal();renderSubjects();}else toast(r2.error,'error');
  });
};
window.deleteSubject=async function(id){if(!confirm('Delete this subject?'))return;await apiFetch('/subjects/'+id,{method:'DELETE'});toast('Deleted','success');renderSubjects();};

/* -- SECTIONS PAGE -- */
async function renderSections() {
  var res = await apiFetch('/sections');
  var SC=['','#6366f1','#06b6d4','#10b981','#f59e0b','#8b5cf6','#ec4899','#ef4444','#3b82f6'];
  renderCrudPage('sections','Student Sections',[
    {key:'name',label:'Section',render:function(r){var parts=r.name.split(' ');var ini=parts.map(function(p){return p[0]}).join('').substring(0,3);var col=SC[r.semester%SC.length]||'#6366f1';return '<div style="display:flex;align-items:center;gap:8px"><div style="width:32px;height:32px;border-radius:8px;background:'+col+'22;border:1.5px solid '+col+'44;display:flex;align-items:center;justify-content:center;font-size:.65rem;font-weight:800;color:'+col+'">'+ini+'</div><span style="font-weight:600">'+r.name+'</span></div>';}},
    {key:'department',label:'Dept',render:function(r){return '<span class="dept-'+r.department+'">'+r.department+'</span>';}},
    {key:'semester',label:'Semester',render:function(r){var col=SC[r.semester%SC.length]||'#6366f1';return '<span style="background:'+col+'22;color:'+col+';padding:3px 10px;border-radius:99px;font-size:.72rem;font-weight:700">Semester '+r.semester+'</span>';}},
    {key:'strength',label:'Students',render:function(r){var pct=Math.min((r.strength/80)*100,100);return '<div style="display:flex;align-items:center;gap:6px"><div style="flex:1;max-width:80px;height:5px;background:rgba(255,255,255,.06);border-radius:3px;overflow:hidden"><div style="height:100%;width:'+pct+'%;background:var(--primary);border-radius:3px"></div></div><span style="font-size:.78rem">'+r.strength+'</span></div>';}},
  ], res.data||[], 'openAddModal_sections', 'deleteSection');
}
window.openAddModal_sections = function(){
  openModal('Add Section','<div class="form-row"><div class="form-group"><label>Name *</label><input id="secName" placeholder="CSE-C Sem5"/></div><div class="form-group"><label>Department</label><select id="secDept"><option>CSE</option><option>MATH</option><option>PHY</option><option>ECE</option></select></div></div><div class="form-row"><div class="form-group"><label>Semester</label><input id="secSem" type="number" value="5"/></div><div class="form-group"><label>Student Strength</label><input id="secStr" type="number" value="60"/></div></div>',
  async function(){
    var r2=await apiFetch('/sections',{method:'POST',body:JSON.stringify({name:document.getElementById('secName').value,department:document.getElementById('secDept').value,semester:+document.getElementById('secSem').value,strength:+document.getElementById('secStr').value})});
    if(r2.success){toast('Section added','success');closeModal();renderSections();}else toast(r2.error,'error');
  });
};
window.deleteSection=async function(id){if(!confirm('Delete this section?'))return;await apiFetch('/sections/'+id,{method:'DELETE'});toast('Deleted','success');renderSections();};



/* ── ALGORITHM PAGE ──────────────────────────────────────────── */
function renderAlgorithm() {
  const el = document.getElementById('page-algorithm');
  el.innerHTML = `
  <div class="section-header"><div class="section-title">Algorithm Deep Dive</div></div>
  <div class="algo-vis-grid">
    <div class="graph-canvas-wrap">
      <div class="card-title" style="margin-bottom:12px">Graph Coloring Visualization</div>
      <canvas id="graphCanvas" width="400" height="320"></canvas>
      <div style="font-size:.75rem;color:var(--text3);margin-top:8px;text-align:center">
        Each node = course · Each color = unique time slot · No adjacent nodes share a color
      </div>
    </div>
    <div style="display:flex;flex-direction:column;gap:16px">
      <div class="algo-explain">
        <h3>1. DSatur Graph Coloring</h3>
        <p>Builds a <code>conflict graph</code> where courses sharing faculty or section are connected.
        DSatur picks the node with highest <em>saturation degree</em> (most colored neighbours) first,
        yielding near-optimal chromatic number — the minimum number of time slots needed.</p>
        <table class="complexity-table">
          <tr><th>Metric</th><th>Value</th></tr>
          <tr><td>Time Complexity</td><td>O(n² log n)</td></tr>
          <tr><td>Space</td><td>O(n + m)</td></tr>
          <tr><td>Quality</td><td>Near-optimal (heuristic)</td></tr>
        </table>
      </div>
      <div class="algo-explain">
        <h3>2. CSP with AC-3 + Backtracking</h3>
        <p><code>AC-3</code> prunes domains via arc consistency before search begins.
        Backtracking uses <code>MRV</code> (Minimum Remaining Values) to select variables
        and <code>LCV</code> (Least Constraining Value) to order domain values.
        Forward checking detects failures early, making it highly efficient.</p>
        <table class="complexity-table">
          <tr><th>Metric</th><th>Value</th></tr>
          <tr><td>AC-3 Complexity</td><td>O(cd³)</td></tr>
          <tr><td>Backtracking</td><td>O(d^n) worst case</td></tr>
          <tr><td>With MRV+LCV</td><td>Polynomial in practice</td></tr>
        </table>
      </div>
    </div>
  </div>`;
  drawGraph();
}

function drawGraph() {
  const canvas = document.getElementById('graphCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const COLORS = ['#6366f1','#06b6d4','#10b981','#f59e0b','#ef4444','#8b5cf6'];
  const nodes = [
    {x:200,y:60,label:'CS301\nCSE-A',color:0},
    {x:320,y:130,label:'CS302\nCSE-A',color:1},
    {x:290,y:240,label:'MA301\nCSE-A',color:2},
    {x:150,y:270,label:'CS301\nCSE-B',color:1},
    {x:80,y:160,label:'CS303\nCSE-A',color:3},
    {x:180,y:165,label:'OS\nCSE-A',color:4},
    {x:340,y:50,label:'CS302\nCSE-B',color:2},
    {x:90,y:60,label:'PH301\nCSE-B',color:0},
  ];
  const edges = [[0,1],[0,2],[0,3],[0,5],[1,2],[1,5],[2,3],[3,4],[4,5],[5,1],[6,1],[7,4]];

  // Draw edges
  ctx.strokeStyle = 'rgba(255,255,255,0.12)';
  ctx.lineWidth = 1.5;
  edges.forEach(([a,b]) => {
    ctx.beginPath();
    ctx.moveTo(nodes[a].x, nodes[a].y);
    ctx.lineTo(nodes[b].x, nodes[b].y);
    ctx.stroke();
  });

  // Draw nodes
  nodes.forEach(n => {
    const col = COLORS[n.color];
    ctx.beginPath();
    ctx.arc(n.x, n.y, 24, 0, Math.PI*2);
    ctx.fillStyle = col + '33';
    ctx.fill();
    ctx.strokeStyle = col;
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = '#fff';
    ctx.font = '600 9px Inter';
    ctx.textAlign = 'center';
    const lines = n.label.split('\n');
    lines.forEach((l,i) => ctx.fillText(l, n.x, n.y + (i-0.3)*11));
  });

  // Legend
  COLORS.slice(0,5).forEach((c,i) => {
    ctx.beginPath();
    ctx.arc(20 + i*75, H-18, 7, 0, Math.PI*2);
    ctx.fillStyle = c + '55';
    ctx.fill();
    ctx.strokeStyle = c;
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.fillStyle = '#94a3b8';
    ctx.font = '10px Inter';
    ctx.textAlign = 'left';
    ctx.fillText('Slot '+(i+1), 32 + i*75, H-14);
  });
}

/* ── PAGE MAP ────────────────────────────────────────────────── */
const pages = {
  dashboard: renderDashboard,
  scheduler: renderScheduler,
  timetable: renderTimetable,
  faculty:   renderFaculty,
  rooms:     renderRooms,
  subjects:  renderSubjects,
  sections:  renderSections,
  algorithm: renderAlgorithm,
};

/* ── BOOT ────────────────────────────────────────────────────── */
window.addEventListener('DOMContentLoaded', () => {
  checkStatus();
  setInterval(checkStatus, 15000);
  renderDashboard();
});


/* ===== PARTICLE BACKGROUND ===== */
(function() {
  var canvas = document.getElementById('particleCanvas');
  if (!canvas) return;
  var ctx = canvas.getContext('2d');
  var particles = [];
  var W, H;
  function resize() { W = canvas.width = window.innerWidth; H = canvas.height = window.innerHeight; }
  resize();
  window.addEventListener('resize', resize);
  var COLORS = ['rgba(99,102,241,', 'rgba(139,92,246,', 'rgba(6,182,212,', 'rgba(16,185,129,'];
  for (var i = 0; i < 60; i++) {
    particles.push({
      x: Math.random() * 1000,
      y: Math.random() * 1000,
      r: Math.random() * 1.5 + 0.3,
      dx: (Math.random() - 0.5) * 0.3,
      dy: (Math.random() - 0.5) * 0.3,
      color: COLORS[Math.floor(Math.random() * COLORS.length)],
      a: Math.random() * 0.5 + 0.1
    });
  }
  function draw() {
    ctx.clearRect(0, 0, W, H);
    particles.forEach(function(p) {
      p.x += p.dx; p.y += p.dy;
      if (p.x < 0) p.x = W; if (p.x > W) p.x = 0;
      if (p.y < 0) p.y = H; if (p.y > H) p.y = 0;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = p.color + p.a + ')';
      ctx.fill();
    });
    // Draw connecting lines
    for (var i = 0; i < particles.length; i++) {
      for (var j = i + 1; j < particles.length; j++) {
        var dx = particles[i].x - particles[j].x;
        var dy = particles[i].y - particles[j].y;
        var dist = Math.sqrt(dx*dx + dy*dy);
        if (dist < 120) {
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = 'rgba(99,102,241,' + (0.06 * (1 - dist/120)) + ')';
          ctx.lineWidth = 0.5;
          ctx.stroke();
        }
      }
    }
    requestAnimationFrame(draw);
  }
  draw();
})();

/* ===== RIPPLE EFFECT ON NAV ITEMS ===== */
document.querySelectorAll('.nav-item').forEach(function(item) {
  item.addEventListener('click', function(e) {
    var ripple = document.createElement('span');
    ripple.className = 'ripple';
    var rect = item.getBoundingClientRect();
    var size = Math.max(rect.width, rect.height) * 2;
    ripple.style.cssText = 'width:'+size+'px;height:'+size+'px;left:'+(e.clientX-rect.left-size/2)+'px;top:'+(e.clientY-rect.top-size/2)+'px;';
    item.appendChild(ripple);
    setTimeout(function() { ripple.remove(); }, 600);
  });
});

/* ===== SIDEBAR TOGGLE ===== */
function toggleSidebar() {
  var s = document.getElementById('sidebar');
  var o = document.getElementById('sidebarOverlay');
  s.classList.toggle('open');
  if (o) o.classList.toggle('open');
}

/* ===== KEYBOARD SHORTCUT Ctrl+K ===== */
document.addEventListener('keydown', function(e) {
  if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
    e.preventDefault();
    var pages = ['dashboard','scheduler','timetable','faculty','rooms','subjects','sections','algorithm'];
    var idx = (pages.indexOf(window._currentPage || 'dashboard') + 1) % pages.length;
    var el = document.querySelector('[data-page="' + pages[idx] + '"]');
    if (el) { showPage(pages[idx], el); toast('Navigated to ' + pages[idx], 'info'); }
  }
});

/* ===== ANIMATED COUNTER ===== */
function animateCounter(el, target) {
  var start = 0;
  var dur = 800;
  var startTime = null;
  function step(ts) {
    if (!startTime) startTime = ts;
    var progress = Math.min((ts - startTime) / dur, 1);
    var ease = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(start + (target - start) * ease);
    if (progress < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}
window.animateCounter = animateCounter;
