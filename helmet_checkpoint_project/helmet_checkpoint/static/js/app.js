const app=document.getElementById('app');
const state={me:null,csrf:'',page:location.hash.slice(2)||'dashboard',filters:{page:1,class:'',camera:'',from:'',to:'',confidence:'0'},eventSource:null,eventsConnected:false};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(url,opts={}){opts.headers={...(opts.headers||{}),'Content-Type':'application/json','X-CSRF-Token':state.csrf};const r=await fetch('/api'+url,{...opts,credentials:'same-origin'});if(r.status===401&&url!='/login'){if(state.eventSource){state.eventSource.close();state.eventSource=null}state.eventsConnected=false;state.me=null;location.hash='#/login';render();throw Error('หมดเวลาการใช้งาน กรุณาเข้าสู่ระบบอีกครั้ง')}const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||'ไม่สามารถดำเนินการได้');return d}
function toast(t){const area=document.querySelector('.toast-area');if(!area)return;const el=document.createElement('div');el.className='toast';el.textContent=t;area.append(el);setTimeout(()=>el.remove(),5000)}
function go(p){location.hash='#/'+p}
function updateEventIndicator(){const el=document.getElementById('event-status');if(!el)return;el.classList.toggle('is-online',state.eventsConnected);el.textContent=state.eventsConnected?'Live updates connected':'Reconnecting live updates';}
function connectEvents(){
 if(state.eventSource||!state.me||!window.EventSource)return;
 const source=new EventSource('/api/events');state.eventSource=source;
 source.onopen=()=>{state.eventsConnected=true;updateEventIndicator()};
 source.onerror=()=>{state.eventsConnected=false;updateEventIndicator()};
 source.onmessage=event=>{
  let item;try{item=JSON.parse(event.data)}catch{return}
  if(item.type==='detection'){
   if(item.class_name==='no_helmet')toast('New no-helmet event recorded');
   if(state.page==='dashboard')render();
  }else if(item.type==='camera_status'&&state.page==='live'){
   const online=typeof item.status==='string'?item.status==='online':Boolean(item.status&&item.status.online);
   document.querySelectorAll('[data-camera-agent]').forEach(el=>{if(el.dataset.cameraAgent===item.camera_id){el.classList.toggle('green',online);el.classList.toggle('red',!online);el.textContent=online?'Agent online':'Agent offline'}});
  }
 };
}
function loginView(){app.innerHTML=`<div class="login-wrap"><form class="login-card" id="login"><h1>ระบบตรวจจับการสวมหมวกนิรภัย</h1><p class="muted">จุดตรวจภายในวิทยาลัย · ระบบเพื่อการศึกษา</p><label>ชื่อผู้ใช้<input name="username" autocomplete="username" required></label><label>รหัสผ่าน<input name="password" type="password" autocomplete="current-password" required></label><div id="loginmsg" class="error" role="alert"></div><button>เข้าสู่ระบบ</button><p class="privacy">การใช้งานกล้องมีวัตถุประสงค์เพื่อการเรียนรู้และทดสอบระบบเท่านั้น ภาพและข้อมูลเหตุการณ์จะจัดเก็บตามระยะเวลาที่ผู้ดูแลกำหนด ไม่ใช้เพื่อบังคับใช้กฎหมาย</p></form></div>`;
document.getElementById('login').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{const d=await api('/login',{method:'POST',body:JSON.stringify({username:f.get('username'),password:f.get('password')})});state.me=d;state.csrf=d.csrf_token;connectEvents();go('dashboard')}catch(err){document.getElementById('loginmsg').textContent=err.message}}}
const nav=[['dashboard','Overview','▦'],['live','Live Camera','◉'],['history','Detection History','▤'],['model','Model & Detection','⌁'],['reports','Reports','▧'],['system','System Status','⌘'],['users','Users & Audit','♙'],['settings','Settings','⚙']];
function shell(content,title){
 const admin=state.me.role==='admin';
 const allowed=nav.filter(([p])=>admin||['dashboard','live','history','model'].includes(p));
 const sections=[{label:'WORKSPACE',items:['dashboard','live']},{label:'ANALYTICS',items:['history','model','reports']},{label:'ADMINISTRATION',items:['system','users','settings']}];
 const links=sections.map(section=>{
   const items=allowed.filter(([p])=>section.items.includes(p));
   if(!items.length)return '';
   return '<div class="nav-group">'+section.label+'</div>'+items.map(([p,n,ico])=>'<a href="#/'+p+'" class="'+(state.page===p?'active':'')+'"><span class="nav-icon">'+ico+'</span><span>'+n+'</span></a>').join('');
 }).join('');
 const initials=String(state.me.username||'U').slice(0,1).toUpperCase();
 const role=admin?'Administrator':'Operator';
 app.innerHTML='<div class="shell"><aside class="sidebar" id="sidebar">'+
  '<div class="brand-lockup"><img class="brand-mark" src="/static/img/college-logo.webp" alt="ตราวิทยาลัยการอาชีวศึกษาปทุมธานี"><div><div class="brand-title">HELMET CHECKPOINT</div><div class="brand-caption">INTELLIGENT SAFETY MONITOR</div></div></div>'+
  '<nav class="nav">'+links+'</nav>'+
  '<div class="sidebar-footer"><strong>EDUCATION PROTOTYPE</strong><span>Safety monitoring for campus use.<br>Not for law enforcement.</span></div>'+
  '</aside><main class="main"><header class="topbar">'+
   '<div class="topbar-left"><button class="mobile-menu" id="menu" aria-label="Open menu">☰</button><div><span class="topbar-eyebrow">HELMET CHECKPOINT / WORKSPACE</span><strong>'+esc(title)+'</strong></div></div>'+
   '<div class="topbar-right"><span class="live-sync" id="event-status">Reconnecting live updates</span><span class="topbar-date">'+new Date().toLocaleDateString('th-TH',{weekday:'short',day:'numeric',month:'short',year:'numeric',timeZone:'Asia/Bangkok'})+'</span>'+
    '<div class="user-chip">'+(admin?'<img class="user-avatar" src="/static/img/college-logo.webp" alt="ตราวิทยาลัยการอาชีวศึกษาปทุมธานี">':'<span class="user-avatar">'+initials+'</span>')+'<span class="user-meta"><strong>'+esc(state.me.username)+'</strong><small>'+role+'</small></span></div>'+
    '<button id="logout">Sign out</button></div></header>'+
   '<section class="content">'+content+'<p class="privacy" style="margin-top:25px">Helmet Checkpoint · ระบบต้นแบบเพื่อการศึกษาและทดสอบภายในวิทยาลัย</p></section>'+
  '</main></div><div class="toast-area" aria-live="polite"></div>';
 document.getElementById('logout').onclick=async()=>{try{await api('/logout',{method:'POST'})}catch{}if(state.eventSource){state.eventSource.close();state.eventSource=null}state.eventsConnected=false;state.me=null;go('login')};
 document.getElementById('menu').onclick=()=>document.getElementById('sidebar').classList.toggle('open');
}
async function dashboard(){
 const [d,cameraResult]=await Promise.all([api('/dashboard'),api('/cameras').catch(()=>({cameras:[]}))]);
 const summary=d.summary||{};const camera=(cameraResult.cameras||[]).find(x=>x.id==='CAM_01')||(cameraResult.cameras||[])[0];
 const metrics=[['Detections today',summary.today??0,'All recorded detection events'],['No helmet',summary.no_helmet??0,'Events requiring review'],['Helmet detected',summary.helmet??0,'Helmet class events'],['Motorcycles',summary.motorcycle??0,'Reported by active detector'],['No-helmet ratio',(summary.ratio??0)+'%','Of recorded events today']];
 const metricHtml=metrics.map((x,i)=>'<article class="metric-card metric-'+i+'"><div class="metric-label">'+x[0]+'</div><div class="metric-value">'+x[1]+'</div><div class="metric-foot">'+x[2]+'</div></article>').join('');
 const cameraHtml=camera?'<div class="camera-status-line"><span class="status-dot '+(camera.online?'':'offline')+'"></span><div><strong>CAM_01 · '+esc(camera.name||'Primary camera')+'</strong><small>'+(camera.online?'Camera Agent connected':'Camera Agent disconnected')+'</small></div><span class="pill '+(camera.preview_online?'green':'red')+'">'+(camera.preview_online?'Live preview receiving':'Preview unavailable')+'</span><button class="button-quiet" id="open-live">Open camera</button></div>':'<div class="empty">No camera has been configured.</div>';
 const recentHtml=d.recent&&d.recent.length?'<div class="table-wrap"><table><thead><tr><th>Time</th><th>Camera</th><th>Detection result</th><th>Confidence</th></tr></thead><tbody>'+d.recent.map(x=>'<tr><td>'+new Date(x.time).toLocaleString('th-TH',{timeZone:'Asia/Bangkok'})+'</td><td>'+esc(x.camera||x.camera_id||'CAM_01')+'</td><td><span class="pill '+(x.class_name==='no_helmet'?'red':'')+'">'+esc(x.class_name)+'</span></td><td>'+((Number(x.confidence)||0)*100).toFixed(1)+'%</td></tr>').join('')+'</tbody></table></div>':'<div class="empty"><strong>No detection events yet</strong><p>New results from CAM_01 will appear here automatically.</p></div>';
 return '<div class="page-heading"><div><div class="page-kicker">LIVE MONITORING / CAMPUS CHECKPOINT</div><h1 class="page-title">Overview</h1><p>Today’s detection activity · Bangkok time</p></div><button class="button-secondary" id="refreshdash">Refresh data</button></div>'+
 '<div class="metric-grid">'+metricHtml+'</div>'+
 '<div class="dashboard-layout"><section class="card"><div class="section-heading"><div><div class="section-kicker">CAMERA HEALTH</div><h3>Primary camera</h3></div><span class="section-note">One camera configured</span></div>'+cameraHtml+'</section>'+
 '<section class="card"><div class="section-heading"><div><div class="section-kicker">SYSTEM GUIDE</div><h3>Detection workflow</h3></div></div><div class="workflow-steps"><div><span>01</span><p><strong>Camera Agent</strong><small>Reads the CCTV stream on the local network.</small></p></div><div><span>02</span><p><strong>AI detection</strong><small>Classifies helmet status and tracking events.</small></p></div><div><span>03</span><p><strong>Evidence storage</strong><small>Only no-helmet evidence is uploaded to Drive.</small></p></div></div></section></div>'+
 '<section class="card recent-card"><div class="section-heading"><div><div class="section-kicker">LATEST ACTIVITY</div><h3>Recent detection events</h3></div><button class="button-quiet" id="open-history">View all history</button></div>'+recentHtml+'</section>';
}
async function live(){
 const d=await api('/cameras');
 return '<div class="page-heading"><div><div class="page-kicker">CAMERA MONITORING</div><h1 class="page-title">Live Camera</h1><p>Live preview with AI annotations from the local Camera Agent.</p></div><button class="button-secondary" id="refresh-camera">Refresh status</button></div>'+
 '<div class="notice">CAM_01 is the only configured camera. The Camera Agent must remain running on a computer that can access the CCTV network.</div>'+
 '<div class="camera-grid">'+((d.cameras||[]).length?(d.cameras||[]).map(c=>'<article class="card camera-card"><div class="camera-card-head"><div><div class="section-kicker">'+esc(c.id)+'</div><h3>'+esc(c.name||c.id)+'</h3><p>'+esc(c.location||'Location not specified')+'</p></div><span class="pill '+(c.online?'green':'red')+'" data-camera-agent="'+esc(c.id)+'">'+(c.online?'Agent online':'Agent offline')+'</span></div>'+
 '<div class="feed-frame"><img class="camera-stream" src="/api/cameras/'+encodeURIComponent(c.id)+'/stream" alt="Live preview from '+esc(c.id)+'"><div class="feed-placeholder"><strong>Waiting for live preview</strong><span>'+(c.online?'The Agent is connected. Waiting for the next annotated frame.':'Start the Camera Agent on the local camera computer.')+'</span></div></div>'+
 '<div class="camera-meta"><span><i class="status-dot '+(c.preview_online?'':'offline')+'"></i>'+(c.preview_online?'Frames arriving':'No recent frames')+'</span><span>'+(c.preview_age_seconds==null?'No frame received':('Last frame '+c.preview_age_seconds+'s ago'))+'</span><span>'+(Number(c.fps)||0)+' FPS</span></div>'+
 '<div class="camera-card-actions">'+(state.me.role==='admin'?'<button class="button-secondary" data-reconnect-camera="'+esc(c.id)+'">Reconnect camera</button>':'')+'<span class="muted">'+esc(c.message||'')+'</span></div></article>').join(''):'<div class="empty">No camera has been configured.</div>')+'</div>';
}
async function reconnect(id){try{await api('/cameras/'+encodeURIComponent(id)+'/reconnect',{method:'POST'});toast('Reconnect request sent')}catch(e){toast(e.message)}}
function classNameLabel(value){return value==='no_helmet'?'No helmet':value==='helmet'?'Helmet':value==='motorcycle'?'Motorcycle':value}
async function history(){
 const query=new URLSearchParams({page:String(state.filters.page),class:state.filters.class,camera:state.filters.camera,from:state.filters.from,to:state.filters.to,confidence:state.filters.confidence||'0'});
 const [d,cameraResult]=await Promise.all([api('/history?'+query.toString()),api('/cameras').catch(()=>({cameras:[]}))]);
 const options=(cameraResult.cameras||[]).map(c=>'<option value="'+esc(c.id)+'" '+(state.filters.camera===c.id?'selected':'')+'>'+esc(c.id+' · '+(c.name||c.id))+'</option>').join('');
 const rows=(d.items||[]).map(x=>'<tr><td class="record-id">#'+x.id+'</td><td>'+new Date(x.time).toLocaleString('th-TH',{timeZone:'Asia/Bangkok'})+'</td><td>'+esc(x.camera_name||x.camera_id)+'</td><td><span class="pill '+(x.class_name==='no_helmet'?'red':'')+'">'+esc(classNameLabel(x.class_name))+'</span></td><td><div class="confidence-cell"><span>'+((Number(x.confidence)||0)*100).toFixed(1)+'%</span><span class="confidence-track"><i style="width:'+Math.max(0,Math.min(100,(Number(x.confidence)||0)*100))+'%"></i></span></div></td><td>'+(x.has_evidence?'<button class="table-link" data-preview-id="'+x.id+'">Preview</button>'+(state.me.role==='admin'?' · <a href="/api/history/'+x.id+'/download">Download</a>':''):'<span class="muted">No evidence</span>')+'</td></tr>').join('');
 return '<div class="page-heading"><div><div class="page-kicker">EVENT ARCHIVE</div><h1 class="page-title">Detection History</h1><p>Search and review recorded events. Evidence is available only for no-helmet events.</p></div><span class="result-count">'+d.total+' records</span></div>'+
 '<form class="filter-panel" id="history-filter"><label>From date<input type="date" name="from" id="history-from" value="'+esc(state.filters.from)+'"></label><label>To date<input type="date" name="to" id="history-to" value="'+esc(state.filters.to)+'"></label><label>Camera<select name="camera" id="history-camera"><option value="">All cameras</option>'+options+'</select></label><label>Class<select name="class" id="history-class"><option value="">All classes</option><option value="no_helmet" '+(state.filters.class==='no_helmet'?'selected':'')+'>No helmet</option><option value="helmet" '+(state.filters.class==='helmet'?'selected':'')+'>Helmet</option><option value="motorcycle" '+(state.filters.class==='motorcycle'?'selected':'')+'>Motorcycle</option></select></label><label>Min confidence<input type="number" id="history-confidence" min="0" max="1" step="0.05" value="'+esc(state.filters.confidence||'0')+'"></label><div class="filter-actions"><button type="submit">Apply filters</button><button type="button" class="button-secondary" id="reset-history">Reset</button></div></form>'+
 '<section class="card history-card"><div class="table-wrap"><table><thead><tr><th>ID</th><th>Date & time</th><th>Camera</th><th>Detection</th><th>Confidence</th><th>Evidence</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+(rows?'':'<div class="empty"><strong>No matching records</strong><p>Try changing the date range or filters.</p></div>')+
 '<div class="pagination"><span>Showing page '+d.page+' · '+d.total+' total records</span><div><button class="button-secondary" id="prev" '+(d.page<=1?'disabled':'')+'>Previous</button><button id="next" '+(d.page*d.size>=d.total?'disabled':'')+'>Next</button></div></div></section>';
}
async function model(){
 return '<div class="page-heading"><div><div class="page-kicker">AI MODEL INFORMATION</div><h1 class="page-title">Model & Detection</h1><p>Configuration and model output information used by the checkpoint.</p></div></div>'+
 '<div class="model-hero"><div><div class="section-kicker">CURRENT DETECTOR</div><h2>YOLOv8 · Helmet classification</h2><p>Inference runs on the local Camera Agent, not on the hosted web server.</p></div><span class="model-badge">CAM_01</span></div>'+
 '<div class="model-info-grid"><article class="card"><div class="section-kicker">DETECTION LABELS</div><h3>No helmet</h3><p>Candidate safety event. Evidence is captured and uploaded for this class only.</p><span class="pill red">Evidence enabled</span></article><article class="card"><div class="section-kicker">DETECTION LABELS</div><h3>Helmet</h3><p>Recorded as a detection event for dashboard counts and history.</p><span class="pill green">Metadata only</span></article><article class="card"><div class="section-kicker">MODEL EVALUATION</div><h3>Not yet evaluated</h3><p>Precision, Recall, F1 and mAP are not displayed until a real validation report is supplied.</p><span class="pill">No fabricated metrics</span></article></div>'+
 '<div class="card model-note"><h3>Important validation notes</h3><ul><li>Test the model with representative CCTV footage and different lighting conditions.</li><li>Detection confidence is an AI estimate, not a guarantee that the classification is correct.</li><li>This is an educational prototype and must not be used for automatic penalties or legal enforcement.</li></ul></div>';
}
async function adminPage(p){if(p==='reports'){const cameraResult=await api('/cameras').catch(()=>({cameras:[]}));const options=(cameraResult.cameras||[]).map(c=>'<option value="'+esc(c.id)+'">'+esc(c.id+' · '+(c.name||c.id))+'</option>').join('');return '<div class="page-heading"><div><div class="page-kicker">DATA EXPORT</div><h1 class="page-title">Reports</h1><p>Export filtered detection records for project review and documentation.</p></div></div><form class="filter-panel report-filter" id="report-filter"><label>From date<input type="date" id="report-from"></label><label>To date<input type="date" id="report-to"></label><label>Camera<select id="report-camera"><option value="">All cameras</option>'+options+'</select></label><label>Class<select id="report-class"><option value="">All classes</option><option value="no_helmet">No helmet</option><option value="helmet">Helmet</option><option value="motorcycle">Motorcycle</option></select></label><div class="filter-actions"><a class="button-link" id="export-csv" href="/api/admin/report.csv">Download CSV</a><button type="button" class="button-secondary" id="print-report">Print / Save PDF</button></div></form><div class="card report-note"><h3>Report contents</h3><p>Includes event ID, camera, detection class, confidence and event timestamp. The date filters use Bangkok local time. Evidence images are not embedded in the CSV export.</p></div>'}
if(p==='system'){const d=await api('/admin/system');return `<h1 class="page-title">สถานะระบบ</h1><div class="grid">${[['CPU',d.cpu+'%'],['RAM',d.ram+'%'],['พื้นที่ว่าง',d.disk_free_gb+' GB'],['ขนาดฐานข้อมูล',(d.db_size/1048576).toFixed(2)+' MB']].map(x=>`<div class="card"><div class="metric-label">${x[0]}</div><div class="metric">${x[1]}</div></div>`).join('')}</div><div class="card">โมเดล: ${esc(d.model)}</div>`}
if(p==='users'){const [u,a]=await Promise.all([api('/admin/users'),api('/admin/audit')]);return `<h1 class="page-title">ผู้ใช้และบันทึกการทำงาน</h1><div class="card"><h3>บัญชีระบบ</h3><table><tr><th>ชื่อผู้ใช้</th><th>สิทธิ์</th><th>สถานะล็อก</th></tr>${u.items.map(x=>`<tr><td>${esc(x.username)}</td><td>${x.role}</td><td>${x.locked?'ล็อก':'ปกติ'}</td></tr>`).join('')}</table></div><div class="card"><h3>Audit log</h3><table><tr><th>เวลา</th><th>ผู้ใช้</th><th>การทำงาน</th><th>รายละเอียด</th></tr>${a.items.map(x=>`<tr><td>${new Date(x.time).toLocaleString('th-TH')}</td><td>${esc(x.username)}</td><td>${esc(x.action)}</td><td>${esc(x.detail)}</td></tr>`).join('')}</table><button class="danger" id="clearaudit">ล้างประวัติ</button></div>`}
if(p==='settings'){
 const [cameraResult,driveResult]=await Promise.all([
   api('/cameras').catch(()=>({cameras:[]})),
   api('/google-drive/status').catch(()=>({connected:false}))
 ]);
 const cameras=cameraResult.cameras||[];
 const cam=cameras.find(x=>x.id==='CAM_01')||cameras[0];
 const drive=driveResult.connected;
 const cameraStatus=cam?'<span class="status-dot '+(cam.online?'':'offline')+'"></span>'+(cam.online?'Connected':'Disconnected'):'Not configured';
 const cameraName=cam?esc(cam.name||cam.id):'ยังไม่ได้กำหนดกล้อง';
 const cameraDetail=cam?esc(cam.location||'ยังไม่ได้ระบุจุดติดตั้ง'):'เพิ่มข้อมูลกล้อง CAM_01 ในไฟล์กำหนดค่ากล้อง';
 const driveDetail=drive?'เชื่อมต่อบัญชี Google Drive แล้ว':'ยังไม่ได้เชื่อมต่อ Google Drive';
 return '<div class="page-heading"><div><div class="page-kicker">PREFERENCES & CONTROL</div><h1 class="page-title">System Settings</h1><p>จัดการบัญชี กล้อง AI พื้นที่จัดเก็บ และการดูแลระบบจากหน้าเดียว</p></div></div>'+
 '<div class="settings-layout"><aside class="settings-index"><div class="index-title">SETTINGS MENU</div><a href="#settings-camera">◉　Camera & AI</a><a href="#settings-storage">▣　Evidence Storage</a><a href="#settings-account">♙　Account & Security</a><a href="#settings-maintenance">⌘　Maintenance</a></aside>'+
 '<div class="settings-main">'+
 '<section class="settings-section" id="settings-camera"><div class="settings-section-head"><div><h3>Camera & AI Configuration</h3><p>สถานะกล้องหลักและองค์ประกอบที่ใช้ในการตรวจจับ</p></div><span class="settings-icon">◉</span></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Primary camera</strong><small>'+cameraName+' · '+cameraDetail+'</small></div><div class="setting-value">'+cameraStatus+'</div></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Detection model</strong><small>YOLOv8 · motorcycle / helmet / no_helmet</small></div><div class="setting-value">best.pt</div></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Camera Agent</strong><small>ประมวลผลภาพจากเครื่องที่เชื่อมต่อกับกล้อง CCTV</small></div><div class="setting-value">CAM_01</div></div>'+
 '<div class="settings-actions"><button id="gotolive">Open Live Camera</button></div>'+
 '<div class="setting-note" style="margin-top:14px">การเปลี่ยน IP, RTSP และข้อมูลรับรองกล้องยังจัดการผ่าน Camera Agent บนเครื่องที่ติดตั้งไว้ หน้านี้แสดงสถานะโดยไม่เปิดเผยรหัสผ่านหรือ RTSP URL</div></section>'+
 '<section class="settings-section" id="settings-storage"><div class="settings-section-head"><div><h3>Evidence Storage</h3><p>การจัดเก็บภาพหลักฐานและการเชื่อมต่อพื้นที่เก็บข้อมูล</p></div><span class="settings-icon">▣</span></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Google Drive</strong><small>'+driveDetail+'</small></div><div class="setting-value"><span class="status-dot '+(drive?'':'offline')+'"></span>'+(drive?'Connected':'Not connected')+'</div></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Evidence retention</strong><small>ลบไฟล์ภาพหลักฐานเมื่อครบกำหนด โดยคงข้อมูลเหตุการณ์ไว้ในประวัติ</small></div><div class="setting-value">30 days</div></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Capture rule</strong><small>จัดเก็บภาพเมื่อ AI ตรวจพบ no_helmet เท่านั้น</small></div><div class="setting-value">no_helmet only</div></div>'+
 '<div class="settings-actions">'+(drive?'':'<button id="driveconnect">Connect Google Drive</button>')+'</div>'+
 '<div class="setting-note" style="margin-top:14px">ระบบจะไม่บันทึกภาพหลักฐานสำหรับเหตุการณ์ที่สวมหมวกนิรภัย และจะไม่แสดงภาพหากไม่มีไฟล์หลักฐานแนบอยู่</div></section>'+
 '<section class="settings-section" id="settings-account"><div class="settings-section-head"><div><h3>Account & Security</h3><p>ข้อมูลบัญชีที่กำลังใช้งานและการเปลี่ยนรหัสผ่าน</p></div><span class="settings-icon">♙</span></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Signed-in account</strong><small>บัญชีที่กำลังใช้งานอยู่ในขณะนี้</small></div><div class="setting-value">'+esc(state.me.username)+'</div></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Permission level</strong><small>กำหนดสิทธิ์การเข้าถึงเมนูและข้อมูล</small></div><div class="setting-value">'+(state.me.role==='admin'?'Administrator':'Operator')+'</div></div>'+
 '<form id="pw"><input name="current" type="password" placeholder="รหัสผ่านปัจจุบัน" autocomplete="current-password" required><input name="new" type="password" placeholder="รหัสผ่านใหม่ (อย่างน้อย 8 ตัว)" autocomplete="new-password" required><input name="confirm" type="password" placeholder="ยืนยันรหัสผ่านใหม่" autocomplete="new-password" required><button>Update Password</button></form></section>'+
 '<section class="settings-section" id="settings-maintenance"><div class="settings-section-head"><div><h3>System Maintenance</h3><p>เครื่องมือดูแลและสำรองข้อมูลระบบ</p></div><span class="settings-icon">⌘</span></div>'+
 '<div class="setting-row"><div class="setting-label"><strong>Database backup</strong><small>สร้างไฟล์สำรองฐานข้อมูลจากระบบปัจจุบัน</small></div><div class="setting-value">Admin only</div></div>'+
 '<div class="settings-actions"><button id="backup">Create Database Backup</button></div>'+
 '<div class="setting-note" style="margin-top:14px">ค่าความลับของระบบ, DATABASE_URL และการตั้งค่า deployment จะไม่ถูกเปิดเผยหรือแก้ไขจากหน้าเว็บนี้</div></section>'+
 '</div></div>';
}
}
async function render(){
 if(!state.me){loginView();return}
 const p=state.page;app.innerHTML='<div class="loading-screen"><span class="loading-spinner"></span><strong>Loading workspace</strong><small>Retrieving the latest system information…</small></div>';
 try{
  let content,title;
  if(p==='dashboard'){content=await dashboard();title='Overview'}
  else if(p==='live'){content=await live();title='Live Camera'}
  else if(p==='history'){content=await history();title='Detection History'}
  else if(p==='model'){content=await model();title='Model & Detection'}
  else{if(state.me.role!=='admin')throw Error('You do not have permission to access this page');content=await adminPage(p);title=nav.find(x=>x[0]===p)?.[1]||'Workspace'}
  shell(content,title);wire(p);updateEventIndicator();
 }catch(e){
  shell('<div class="card error-state"><div class="section-kicker">WORKSPACE ERROR</div><h2>Unable to load this page</h2><p class="error">'+esc(e.message)+'</p><button id="retry-page">Try again</button></div>','Notice');
  const retry=document.getElementById('retry-page');if(retry)retry.onclick=()=>render();
 }
}
function showEvidence(id){
 const existing=document.getElementById('evidence-modal');if(existing)existing.remove();
 const modal=document.createElement('div');modal.className='evidence-modal';modal.id='evidence-modal';
 modal.innerHTML='<div class="evidence-dialog" role="dialog" aria-modal="true" aria-label="Evidence preview"><div class="evidence-head"><div><div class="section-kicker">DETECTION EVIDENCE</div><strong>Event #'+Number(id)+'</strong></div><button class="button-secondary" id="close-evidence" aria-label="Close preview">Close</button></div><img src="/api/history/'+Number(id)+'/thumbnail" alt="Evidence image for event '+Number(id)+'"><div class="evidence-actions">'+(state.me.role==='admin'?'<a class="button-link" href="/api/history/'+Number(id)+'/download">Download image</a>':'')+'</div></div>';
 document.body.appendChild(modal);modal.addEventListener('click',e=>{if(e.target===modal)modal.remove()});
 document.getElementById('close-evidence').onclick=()=>modal.remove();
}
function wire(p){
 if(p==='dashboard'){
  const refresh=document.getElementById('refreshdash');if(refresh)refresh.onclick=()=>render();
  const liveButton=document.getElementById('open-live');if(liveButton)liveButton.onclick=()=>go('live');
  const historyButton=document.getElementById('open-history');if(historyButton)historyButton.onclick=()=>go('history');
 }
 if(p==='live'){
  const refresh=document.getElementById('refresh-camera');if(refresh)refresh.onclick=()=>render();
  document.querySelectorAll('.camera-stream').forEach(img=>{img.onload=()=>img.parentElement.classList.add('has-frame');img.onerror=()=>img.parentElement.classList.remove('has-frame')});
  document.querySelectorAll('[data-reconnect-camera]').forEach(button=>button.onclick=()=>reconnect(button.dataset.reconnectCamera));
 }
 if(p==='history'){
  const form=document.getElementById('history-filter');
  if(form)form.onsubmit=e=>{e.preventDefault();state.filters.from=document.getElementById('history-from').value;state.filters.to=document.getElementById('history-to').value;state.filters.camera=document.getElementById('history-camera').value;state.filters.class=document.getElementById('history-class').value;state.filters.confidence=document.getElementById('history-confidence').value||'0';state.filters.page=1;render()};
  const reset=document.getElementById('reset-history');if(reset)reset.onclick=()=>{state.filters={...state.filters,page:1,class:'',camera:'',from:'',to:'',confidence:'0'};render()};
  document.querySelectorAll('[data-preview-id]').forEach(button=>button.onclick=()=>showEvidence(button.dataset.previewId));
  const prev=document.getElementById('prev');if(prev)prev.onclick=()=>{state.filters.page--;render()};
  const next=document.getElementById('next');if(next)next.onclick=()=>{state.filters.page++;render()};
 }
 if(p==='reports'){
  const form=document.getElementById('report-filter');const exportLink=document.getElementById('export-csv');
  const updateExport=()=>{const params=new URLSearchParams({from:document.getElementById('report-from').value,to:document.getElementById('report-to').value,camera:document.getElementById('report-camera').value,class:document.getElementById('report-class').value});exportLink.href='/api/admin/report.csv?'+params.toString()};
  if(form)form.addEventListener('change',updateExport);
  const print=document.getElementById('print-report');if(print)print.onclick=()=>window.print();
 }
 if(p==='settings'){
  document.querySelectorAll('.settings-index a').forEach(link=>link.addEventListener('click',e=>{e.preventDefault();const target=document.querySelector(link.getAttribute('href'));if(target)target.scrollIntoView({behavior:'smooth',block:'start'})}));
  const pw=document.getElementById('pw');
  if(pw)pw.onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{await api('/password',{method:'POST',body:JSON.stringify({current:f.get('current'),new:f.get('new'),confirm:f.get('confirm')})});toast('Password updated');e.target.reset()}catch(x){toast(x.message)}};
  const backup=document.getElementById('backup');
  if(backup)backup.onclick=async()=>{try{const d=await api('/admin/backup',{method:'POST'});toast('Database backup created: '+d.file)}catch(e){toast(e.message)}};
  const drive=document.getElementById('driveconnect');if(drive)drive.onclick=()=>{window.location.href='/api/google-drive/connect'};
  const liveButton=document.getElementById('gotolive');if(liveButton)liveButton.onclick=()=>go('live');
 }
 if(p==='users'){const clear=document.getElementById('clearaudit');if(clear)clear.onclick=async()=>{if(confirm('Clear all Audit Log records? This action cannot be undone.')){await api('/admin/audit',{method:'DELETE'});render()}}}
}
window.addEventListener('hashchange',()=>{state.page=location.hash.slice(2)||'dashboard';render()});
(async()=>{try{const d=await api('/me');if(d.authenticated){state.me=d;state.csrf=d.csrf_token;connectEvents();if(!location.hash)go('dashboard');else render()}else loginView()}catch{loginView()}})();
