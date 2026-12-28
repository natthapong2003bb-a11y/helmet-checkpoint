const app=document.getElementById('app');
const state={me:null,csrf:'',page:location.hash.slice(2)||'dashboard',filters:{page:1,class:''},muted:false};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(url,opts={}){opts.headers={...(opts.headers||{}),'Content-Type':'application/json','X-CSRF-Token':state.csrf};const r=await fetch('/api'+url,{...opts,credentials:'same-origin'});if(r.status===401&&url!='/login'){state.me=null;location.hash='#/login';render();throw Error('หมดเวลาการใช้งาน กรุณาเข้าสู่ระบบอีกครั้ง')}const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||'ไม่สามารถดำเนินการได้');return d}
function toast(t){const area=document.querySelector('.toast-area');if(!area)return;const el=document.createElement('div');el.className='toast';el.textContent=t;area.append(el);setTimeout(()=>el.remove(),5000)}
function go(p){location.hash='#/'+p}
function loginView(){app.innerHTML=`<div class="login-wrap"><form class="login-card" id="login"><h1>ระบบตรวจจับการสวมหมวกนิรภัย</h1><p class="muted">จุดตรวจภายในวิทยาลัย · ระบบเพื่อการศึกษา</p><label>ชื่อผู้ใช้<input name="username" autocomplete="username" required></label><label>รหัสผ่าน<input name="password" type="password" autocomplete="current-password" required></label><div id="loginmsg" class="error" role="alert"></div><button>เข้าสู่ระบบ</button><p class="privacy">การใช้งานกล้องมีวัตถุประสงค์เพื่อการเรียนรู้และทดสอบระบบเท่านั้น ภาพและข้อมูลเหตุการณ์จะจัดเก็บตามระยะเวลาที่ผู้ดูแลกำหนด ไม่ใช้เพื่อบังคับใช้กฎหมาย</p></form></div>`;
document.getElementById('login').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{const d=await api('/login',{method:'POST',body:JSON.stringify({username:f.get('username'),password:f.get('password')})});state.me=d;state.csrf=d.csrf_token;go('dashboard')}catch(err){document.getElementById('loginmsg').textContent=err.message}}}
const nav=[['dashboard','Overview','▦'],['live','Live Camera','◉'],['history','Detection History','▤'],['model','Model Performance','⌁'],['reports','Reports','▧'],['system','System Status','⌘'],['users','Users & Audit','♙'],['settings','Settings','⚙']];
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
   '<div class="topbar-right"><span class="topbar-date">'+new Date().toLocaleDateString('th-TH',{weekday:'short',day:'numeric',month:'short',year:'numeric'})+'</span>'+
    '<div class="user-chip">'+(admin?'<img class="user-avatar" src="/static/img/college-logo.webp" alt="ตราวิทยาลัยการอาชีวศึกษาปทุมธานี">':'<span class="user-avatar">'+initials+'</span>')+'<span class="user-meta"><strong>'+esc(state.me.username)+'</strong><small>'+role+'</small></span></div>'+
    '<button id="logout">Sign out</button></div></header>'+
   '<section class="content">'+content+'<p class="privacy" style="margin-top:25px">Helmet Checkpoint · ระบบต้นแบบเพื่อการศึกษาและทดสอบภายในวิทยาลัย</p></section>'+
  '</main></div><div class="toast-area" aria-live="polite"></div>';
 document.getElementById('logout').onclick=async()=>{try{await api('/logout',{method:'POST'})}catch{}state.me=null;go('login')};
 document.getElementById('menu').onclick=()=>document.getElementById('sidebar').classList.toggle('open');
}
async function dashboard(){const d=await api('/dashboard');const s=d.summary;return `<h1 class="page-title">ภาพรวมการตรวจจับ</h1><p class="muted">สรุปเหตุการณ์ที่บันทึกในวันนี้</p><div class="grid">${[['ตรวจพบวันนี้',s.today],['ไม่สวมหมวก',s.no_helmet],['สวมหมวก',s.helmet],['รถจักรยานยนต์',s.motorcycle],['สัดส่วนไม่สวมหมวก',s.ratio+'%']].map(x=>`<div class="card"><div class="metric-label">${x[0]}</div><div class="metric">${x[1]}</div></div>`).join('')}</div><div class="card"><h3>เหตุการณ์ล่าสุด</h3>${d.recent.length?`<div class="table-wrap"><table><tr><th>เวลา</th><th>กล้อง</th><th>ผลตรวจจับ</th><th>Confidence</th></tr>${d.recent.map(x=>`<tr><td>${new Date(x.time).toLocaleString('th-TH')}</td><td>${esc(x.camera||x.camera_id)}</td><td>${esc(x.class_name)}</td><td>${(x.confidence*100).toFixed(1)}%</td></tr>`).join('')}</table></div>`:'<div class="empty">ยังไม่มีข้อมูล</div>'}</div>`}
async function live(){const d=await api('/cameras');return `<h1 class="page-title">กล้องตรวจจับ</h1><p class="muted">ภาพสดจากแหล่งภาพที่เปิดใช้งาน</p><div class="camera-grid">${d.cameras.length?d.cameras.map(c=>`<div class="card camera"><h3>${esc(c.name||c.id)}</h3><p>${esc(c.location||'ไม่ระบุจุดติดตั้ง')} · <span class="pill ${c.online?'':'red'}">${c.online?'ออนไลน์':'ออฟไลน์'}</span> · ${c.fps||0} FPS</p><img src="/api/cameras/${encodeURIComponent(c.id)}/stream" alt="ภาพจาก ${esc(c.id)}" onerror="this.style.opacity=.35"><p class="muted">${esc(c.message||'')}</p>${state.me.role==='admin'?`<button onclick="reconnect('${esc(c.id)}')">เชื่อมต่อใหม่</button>`:''}</div>`).join(''):'<div class="empty">ยังไม่ได้กำหนดกล้อง</div>'}</div>`}
async function reconnect(id){try{await api('/cameras/'+id+'/reconnect',{method:'POST'});toast('ส่งคำสั่งเชื่อมต่อใหม่แล้ว')}catch(e){toast(e.message)}}
async function history(){const d=await api('/history?page='+state.filters.page+'&class='+encodeURIComponent(state.filters.class));return `<h1 class="page-title">ประวัติการตรวจจับ</h1><div class="toolbar"><select id="classfilter"><option value="">ทุกคลาส</option><option>no_helmet</option><option>helmet</option><option>motorcycle</option></select><button id="apply">ค้นหา</button></div><div class="table-wrap"><table><tr><th>ภาพ</th><th>วันเวลา</th><th>กล้อง</th><th>คลาส</th><th>Confidence</th></tr>${d.items.map(x=>`<tr><td>${x.has_evidence?`<a href="${x.thumbnail}" target="_blank" rel="noopener">ดูภาพ</a>`:'<span class="muted">ไม่มีภาพหลักฐาน</span>'}</td><td>${new Date(x.time).toLocaleString('th-TH')}</td><td>${esc(x.camera_name||x.camera_id)}</td><td>${esc(x.class_name)}</td><td>${(x.confidence*100).toFixed(1)}%</td></tr>`).join('')}</table></div><p>ทั้งหมด ${d.total} รายการ · หน้า ${d.page}</p><button ${d.page<=1?'disabled':''} id="prev">ก่อนหน้า</button> <button ${d.page*d.size>=d.total?'disabled':''} id="next">ถัดไป</button>`;
}
async function model(){return `<h1 class="page-title">ประสิทธิภาพโมเดล</h1><div class="notice">หน้านี้จะแสดงค่าประเมินจากผลการฝึกโมเดล เช่น Precision, Recall, F1 และ mAP เมื่อเตรียมไฟล์ผลประเมินไว้ใน data/model/ แล้ว รุ่นเริ่มต้นยังไม่มีผลประเมินแนบมา</div><div class="card"><h3>ข้อมูลโมเดล</h3><p>สถาปัตยกรรม: YOLOv8</p><p>คลาส: motorcycle, helmet, no_helmet</p><p>ไฟล์น้ำหนัก: data/model/best.pt</p><p class="muted">ห้ามใช้ค่าประเมินที่ไม่ได้มาจากการทดสอบจริง</p></div>`}
async function adminPage(p){if(p==='reports')return `<h1 class="page-title">รายงาน</h1><div class="card"><p>ส่งออกรายการตรวจจับทั้งหมดเป็น CSV หรือพิมพ์รายงานจากเบราว์เซอร์</p><a href="/api/admin/report.csv">ดาวน์โหลด CSV</a>　<button onclick="window.print()">พิมพ์ / บันทึก PDF</button></div>`;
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
async function render(){if(!state.me){loginView();return}const p=state.page;try{let content,title; if(p==='dashboard'){content=await dashboard();title='ภาพรวม'}else if(p==='live'){content=await live();title='กล้องสด'}else if(p==='history'){content=await history();title='ประวัติการตรวจจับ'}else if(p==='model'){content=await model();title='ประสิทธิภาพโมเดล'}else{if(state.me.role!=='admin')throw Error('ไม่มีสิทธิ์เข้าถึง');content=await adminPage(p);title=nav.find(x=>x[0]===p)?.[1]||'ระบบ'}shell(content,title);wire(p)}catch(e){shell(`<div class="card"><h2>ไม่สามารถแสดงข้อมูลได้</h2><p class="error">${esc(e.message)}</p><button onclick="render()">ลองอีกครั้ง</button></div>`,'แจ้งเตือน')}}
function wire(p){if(p==='history'){document.getElementById('classfilter').value=state.filters.class;document.getElementById('apply').onclick=()=>{state.filters.class=document.getElementById('classfilter').value;state.filters.page=1;render()};document.getElementById('prev').onclick=()=>{state.filters.page--;render()};document.getElementById('next').onclick=()=>{state.filters.page++;render()}}
if(p==='settings'){
 document.querySelectorAll('.settings-index a').forEach(link=>link.addEventListener('click',e=>{e.preventDefault();const target=document.querySelector(link.getAttribute('href'));if(target)target.scrollIntoView({behavior:'smooth',block:'start'})}));
 const pw=document.getElementById('pw');
 if(pw)pw.onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{await api('/password',{method:'POST',body:JSON.stringify({current:f.get('current'),new:f.get('new'),confirm:f.get('confirm')})});toast('เปลี่ยนรหัสผ่านแล้ว');e.target.reset()}catch(x){toast(x.message)}};
 const backup=document.getElementById('backup');
 if(backup)backup.onclick=async()=>{try{const d=await api('/admin/backup',{method:'POST'});toast('สำรองข้อมูลแล้ว: '+d.file)}catch(e){toast(e.message)}};
 const drive=document.getElementById('driveconnect');
 if(drive)drive.onclick=()=>{window.location.href='/api/google-drive/connect'};
 const liveButton=document.getElementById('gotolive');
 if(liveButton)liveButton.onclick=()=>go('live');
}
if(p==='users')document.getElementById('clearaudit').onclick=async()=>{if(confirm('ยืนยันล้างประวัติ Audit log?')){await api('/admin/audit',{method:'DELETE'});render()}}}
window.addEventListener('hashchange',()=>{state.page=location.hash.slice(2)||'dashboard';render()});
(async()=>{try{const d=await api('/me');if(d.authenticated){state.me=d;state.csrf=d.csrf_token;if(!location.hash)go('dashboard');else render()}else loginView()}catch{loginView()}})();
