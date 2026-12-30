const app=document.getElementById('app');
const state={me:null,csrf:'',page:location.hash.slice(2)||'dashboard',filters:{page:1,class:'',camera:'',from:'',to:'',confidence:'0'},eventSource:null,eventsConnected:false};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(url,opts={}){opts.headers={...(opts.headers||{}),'Content-Type':'application/json','X-CSRF-Token':state.csrf};const r=await fetch('/api'+url,{...opts,credentials:'same-origin'});if(r.status===401&&url!='/login'){if(state.eventSource){state.eventSource.close();state.eventSource=null}state.eventsConnected=false;state.me=null;location.hash='#/login';render();throw Error('หมดเวลาการใช้งาน กรุณาเข้าสู่ระบบอีกครั้ง')}const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||'ไม่สามารถดำเนินการได้');return d}
function toast(t){const area=document.querySelector('.toast-area');if(!area)return;const el=document.createElement('div');el.className='toast';el.textContent=t;area.append(el);setTimeout(()=>el.remove(),5000)}
function go(p){location.hash='#/'+p}
function updateEventIndicator(){const el=document.getElementById('event-status');if(!el)return;el.classList.toggle('is-online',state.eventsConnected);el.textContent=state.eventsConnected?'การแจ้งเตือนเชื่อมต่อแล้ว':'กำลังเชื่อมต่อการแจ้งเตือน...';}
function connectEvents(){
 if(state.eventSource||!state.me||!window.EventSource)return;
 const source=new EventSource('/api/events');state.eventSource=source;
 source.onopen=()=>{state.eventsConnected=true;updateEventIndicator()};
 source.onerror=()=>{state.eventsConnected=false;updateEventIndicator()};
 source.onmessage=event=>{
  let item;try{item=JSON.parse(event.data)}catch{return}
  if(item.type==='detection'){
   if(item.class_name==='no_helmet')toast('มีการบันทึกเหตุการณ์ตรวจพบผู้ไม่สวมหมวก');
   if(state.page==='dashboard')render();
  }else if(item.type==='camera_status'&&state.page==='live'){
   const online=typeof item.status==='string'?item.status==='online':Boolean(item.status&&item.status.online);
   document.querySelectorAll('[data-camera-agent]').forEach(el=>{if(el.dataset.cameraAgent===item.camera_id){el.classList.toggle('green',online);el.classList.toggle('red',!online);el.textContent=online?'Agent เชื่อมต่อแล้ว':'Agent ขาดการเชื่อมต่อ'}});
  }
 };
}
function loginView(){app.innerHTML=`<div class="login-wrap"><form class="login-card" id="login"><h1>ระบบตรวจจับการสวมหมวกนิรภัย</h1><p class="muted">จุดตรวจภายในวิทยาลัย · ระบบเพื่อการศึกษา</p><label>ชื่อผู้ใช้<input name="username" autocomplete="username" required></label><label>รหัสผ่าน<input name="password" type="password" autocomplete="current-password" required></label><div id="loginmsg" class="error" role="alert"></div><button>เข้าสู่ระบบ</button><p class="privacy">การใช้งานกล้องมีวัตถุประสงค์เพื่อการเรียนรู้และทดสอบระบบเท่านั้น ภาพและข้อมูลเหตุการณ์จะจัดเก็บตามระยะเวลาที่ผู้ดูแลกำหนด ไม่ใช้เพื่อบังคับใช้กฎหมาย</p></form></div>`;
document.getElementById('login').onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{const d=await api('/login',{method:'POST',body:JSON.stringify({username:f.get('username'),password:f.get('password')})});state.me=d;state.csrf=d.csrf_token;connectEvents();go('dashboard')}catch(err){document.getElementById('loginmsg').textContent=err.message}}}
const nav=[['dashboard','ภาพรวม','▦'],['live','กล้องวงจรปิด','◉'],['history','ประวัติการตรวจจับ','▤'],['model','ข้อมูลโมเดล AI','⌁'],['reports','รายงาน','▧'],['system','สถานะระบบ','⌘'],['users','ผู้ใช้งานและบันทึก','♙'],['settings','ตั้งค่าระบบ','⚙']];
function shell(content,title){
 const admin=state.me.role==='admin';
 const allowed=nav.filter(([p])=>admin||['dashboard','live','history','model'].includes(p));
 const sections=[{label:'เมนูหลัก',items:['dashboard','live']},{label:'ข้อมูลและรายงาน',items:['history','model','reports']},{label:'การจัดการระบบ',items:['system','users','settings']}];
 const links=sections.map(section=>{
   const items=allowed.filter(([p])=>section.items.includes(p));
   if(!items.length)return '';
   return '<div class="nav-group">'+section.label+'</div>'+items.map(([p,n,ico])=>'<a href="#/'+p+'" class="'+(state.page===p?'active':'')+'"><span class="nav-icon">'+ico+'</span><span>'+n+'</span></a>').join('');
 }).join('');
 const initials=String(state.me.username||'U').slice(0,1).toUpperCase();
 const role=admin?'ผู้ดูแลระบบ':'ผู้ปฏิบัติงาน';
 app.innerHTML='<div class="shell"><aside class="sidebar" id="sidebar">'+
  '<div class="brand-lockup"><img class="brand-mark" src="/static/img/college-logo.webp" alt="ตราวิทยาลัยการอาชีวศึกษาปทุมธานี"><div><div class="brand-title">HELMET CHECKPOINT</div><div class="brand-caption">ระบบเฝ้าระวังความปลอดภัยอัจฉริยะ</div></div></div>'+
  '<nav class="nav">'+links+'</nav>'+
  '<div class="sidebar-footer"><strong>ระบบต้นแบบเพื่อการศึกษา</strong><span>ระบบตรวจสอบความปลอดภัยภายในวิทยาลัย<br>ไม่ใช้เพื่อการบังคับใช้กฎหมาย</span></div>'+
  '</aside><main class="main"><header class="topbar">'+
   '<div class="topbar-left"><button class="mobile-menu" id="menu" aria-label="เปิดเมนู">☰</button><div><span class="topbar-eyebrow">HELMET CHECKPOINT / ระบบตรวจจับหมวกนิรภัย</span><strong>'+esc(title)+'</strong></div></div>'+
   '<div class="topbar-right"><span class="live-sync" id="event-status">กำลังเชื่อมต่อการแจ้งเตือน...</span><span class="topbar-date">'+new Date().toLocaleDateString('th-TH',{weekday:'short',day:'numeric',month:'short',year:'numeric',timeZone:'Asia/Bangkok'})+'</span>'+
    '<div class="user-chip">'+(admin?'<img class="user-avatar" src="/static/img/college-logo.webp" alt="ตราวิทยาลัยการอาชีวศึกษาปทุมธานี">':'<span class="user-avatar">'+initials+'</span>')+'<span class="user-meta"><strong>'+esc(state.me.username)+'</strong><small>'+role+'</small></span></div>'+
    '<button id="logout">ออกจากระบบ</button></div></header>'+
   '<section class="content">'+content+'<p class="privacy" style="margin-top:25px">Helmet Checkpoint · ระบบต้นแบบเพื่อการศึกษาและทดสอบภายในวิทยาลัย</p></section>'+
  '</main></div><div class="toast-area" aria-live="polite"></div>';
 document.getElementById('logout').onclick=async()=>{try{await api('/logout',{method:'POST'})}catch{}if(state.eventSource){state.eventSource.close();state.eventSource=null}state.eventsConnected=false;state.me=null;go('login')};
 document.getElementById('menu').onclick=()=>document.getElementById('sidebar').classList.toggle('open');
}
async function dashboard(){
 const [d,cameraResult]=await Promise.all([api('/dashboard'),api('/cameras').catch(()=>({cameras:[]}))]);
 const summary=d.summary||{};
 const camera=(cameraResult.cameras||[]).find(x=>x.id==='CAM_01')||(cameraResult.cameras||[])[0];
 const metrics=[
  ['เหตุการณ์ตรวจจับวันนี้',summary.today??0,'จำนวนเหตุการณ์ที่บันทึกทั้งหมด'],
  ['ตรวจพบไม่สวมหมวก',summary.no_helmet??0,'เหตุการณ์ที่ควรตรวจสอบ'],
  ['ตรวจพบสวมหมวก',summary.helmet??0,'เหตุการณ์ที่ตรวจพบการสวมหมวก'],
  ['รถจักรยานยนต์',summary.motorcycle??0,'จำนวนที่ตัวตรวจจับรายงาน'],
  ['สัดส่วนไม่สวมหมวก',(summary.ratio??0)+'%','เทียบกับเหตุการณ์ที่บันทึกวันนี้']
 ];
 const metricHtml=metrics.map((x,i)=>'<article class="metric-card metric-'+i+'"><div class="metric-label">'+x[0]+'</div><div class="metric-value">'+x[1]+'</div><div class="metric-foot">'+x[2]+'</div></article>').join('');
 const cameraHtml=camera?
  '<div class="camera-status-line"><span class="status-dot '+(camera.online?'':'offline')+'"></span><div><strong>CAM_01 · '+esc(camera.name||'กล้องหลัก')+'</strong><small>'+(camera.online?'โปรแกรมเชื่อมต่อกล้องทำงานอยู่':'โปรแกรมเชื่อมต่อกล้องขาดการเชื่อมต่อ')+'</small></div><span class="pill '+(camera.preview_online?'green':'red')+'">'+(camera.preview_online?'กำลังรับภาพสด':'ยังไม่ได้รับภาพสด')+'</span><button class="button-quiet" id="open-live">เปิดกล้อง</button></div>':
  '<div class="empty">ยังไม่ได้กำหนดค่ากล้อง</div>';
 const recentHtml=d.recent&&d.recent.length?
  '<div class="table-wrap"><table><thead><tr><th>เวลา</th><th>กล้อง</th><th>ผลการตรวจจับ</th><th>ความมั่นใจ</th></tr></thead><tbody>'+
  d.recent.map(x=>'<tr><td>'+new Date(x.time).toLocaleString('th-TH',{timeZone:'Asia/Bangkok'})+'</td><td>'+esc(x.camera||x.camera_id||'CAM_01')+'</td><td><span class="pill '+(x.class_name==='no_helmet'?'red':'')+'">'+esc(classNameLabel(x.class_name))+'</span></td><td>'+((Number(x.confidence)||0)*100).toFixed(1)+'%</td></tr>').join('')+
  '</tbody></table></div>':
  '<div class="empty"><strong>ยังไม่มีเหตุการณ์ตรวจจับ</strong><p>เมื่อ CAM_01 ตรวจพบเหตุการณ์ใหม่ ข้อมูลจะแสดงในส่วนนี้โดยอัตโนมัติ</p></div>';
 return '<div class="page-heading"><div><div class="page-kicker">เฝ้าระวังความปลอดภัยภายในวิทยาลัย</div><h1 class="page-title">ภาพรวมระบบ</h1><p>สรุปข้อมูลการตรวจจับประจำวันนี้ · เวลาไทย</p></div><button class="button-secondary" id="refreshdash">รีเฟรชข้อมูล</button></div>'+
 '<div class="metric-grid">'+metricHtml+'</div>'+
 '<div class="dashboard-layout"><section class="card"><div class="section-heading"><div><div class="section-kicker">สถานะกล้อง</div><h3>กล้องหลัก</h3></div><span class="section-note">กำหนดค่าไว้ 1 กล้อง</span></div>'+cameraHtml+'</section>'+
 '<section class="card"><div class="section-heading"><div><div class="section-kicker">ขั้นตอนการทำงาน</div><h3>ลำดับการตรวจจับ</h3></div></div><div class="workflow-steps"><div><span>01</span><p><strong>โปรแกรมเชื่อมต่อกล้อง</strong><small>รับภาพจากกล้องวงจรปิดภายในเครือข่าย</small></p></div><div><span>02</span><p><strong>ปัญญาประดิษฐ์ (AI)</strong><small>วิเคราะห์การสวมหมวกและติดตามเหตุการณ์</small></p></div><div><span>03</span><p><strong>จัดเก็บภาพหลักฐาน</strong><small>อัปโหลดเฉพาะเหตุการณ์ที่ตรวจพบว่าไม่สวมหมวกไปยัง Google Drive</small></p></div></div></section></div>'+
 '<section class="card recent-card"><div class="section-heading"><div><div class="section-kicker">เหตุการณ์ล่าสุด</div><h3>รายการตรวจจับล่าสุด</h3></div><button class="button-quiet" id="open-history">ดูประวัติทั้งหมด</button></div>'+recentHtml+'</section>';
}
async function live(){
 const d=await api('/cameras');
 return '<div class="page-heading"><div><div class="page-kicker">การตรวจสอบกล้องวงจรปิด</div><h1 class="page-title">กล้องวงจรปิด</h1><p>ภาพสดพร้อมกรอบและป้ายกำกับผลการตรวจจับจากโปรแกรมเชื่อมต่อกล้อง</p></div><button class="button-secondary" id="refresh-camera">รีเฟรชสถานะ</button></div>'+
 '<div class="notice">ขณะนี้กำหนดค่าไว้เฉพาะ CAM_01 เท่านั้น ต้องเปิดโปรแกรมเชื่อมต่อกล้องไว้บนคอมพิวเตอร์ที่อยู่ในเครือข่ายเดียวกับกล้องวงจรปิด</div>'+
 '<div class="camera-grid">'+((d.cameras||[]).length?(d.cameras||[]).map(c=>'<article class="card camera-card"><div class="camera-card-head"><div><div class="section-kicker">'+esc(c.id)+'</div><h3>'+esc(c.name||c.id)+'</h3><p>'+esc(c.location||'ยังไม่ได้ระบุตำแหน่งติดตั้ง')+'</p></div><span class="pill '+(c.online?'green':'red')+'" data-camera-agent="'+esc(c.id)+'">'+(c.online?'โปรแกรมเชื่อมต่อแล้ว':'โปรแกรมขาดการเชื่อมต่อ')+'</span></div>'+
 '<div class="feed-frame"><img class="camera-stream" src="/api/cameras/'+encodeURIComponent(c.id)+'/stream" alt="ภาพสดจากกล้อง '+esc(c.id)+'"><div class="feed-placeholder"><strong>กำลังรอภาพจากกล้อง</strong><span>'+(c.online?'เชื่อมต่อโปรแกรมแล้ว กำลังรอภาพเฟรมถัดไป':'โปรดเริ่มโปรแกรมเชื่อมต่อกล้องบนคอมพิวเตอร์เครื่องกลาง')+'</span></div></div>'+
 '<div class="camera-meta"><span><i class="status-dot '+(c.preview_online?'':'offline')+'"></i>'+(c.preview_online?'ได้รับภาพจากกล้องแล้ว':'ยังไม่ได้รับภาพล่าสุด')+'</span><span>'+(c.preview_age_seconds==null?'ยังไม่ได้รับภาพ':('ภาพล่าสุดเมื่อ '+c.preview_age_seconds+' วินาทีที่แล้ว'))+'</span><span>'+((Number(c.fps)||0))+' FPS</span></div>'+
 '<div class="camera-card-actions">'+(state.me.role==='admin'?'<button class="button-secondary" data-reconnect-camera="'+esc(c.id)+'">เชื่อมต่อกล้องอีกครั้ง</button>':'')+'<span class="muted">'+esc(c.message||'')+'</span></div></article>').join(''):'<div class="empty">ยังไม่ได้กำหนดค่ากล้อง</div>')+'</div>';
}
async function reconnect(id){try{await api('/cameras/'+encodeURIComponent(id)+'/reconnect',{method:'POST'});toast('ส่งคำขอเชื่อมต่อกล้องอีกครั้งแล้ว')}catch(e){toast(e.message)}}
function classNameLabel(value){return value==='no_helmet'?'ไม่สวมหมวก':value==='helmet'?'สวมหมวก':value==='motorcycle'?'รถจักรยานยนต์':value}
async function history(){
 const query=new URLSearchParams({page:String(state.filters.page),class:state.filters.class,camera:state.filters.camera,from:state.filters.from,to:state.filters.to,confidence:state.filters.confidence||'0'});
 const [d,cameraResult]=await Promise.all([api('/history?'+query.toString()),api('/cameras').catch(()=>({cameras:[]}))]);
 const options=(cameraResult.cameras||[]).map(c=>'<option value="'+esc(c.id)+'" '+(state.filters.camera===c.id?'selected':'')+'>'+esc(c.id+' · '+(c.name||c.id))+'</option>').join('');
 const rows=(d.items||[]).map(x=>'<tr><td class="record-id">#'+x.id+'</td><td>'+new Date(x.time).toLocaleString('th-TH',{timeZone:'Asia/Bangkok'})+'</td><td>'+esc(x.camera_name||x.camera_id)+'</td><td><span class="pill '+(x.class_name==='no_helmet'?'red':'')+'">'+esc(classNameLabel(x.class_name))+'</span></td><td><div class="confidence-cell"><span>'+((Number(x.confidence)||0)*100).toFixed(1)+'%</span><span class="confidence-track"><i style="width:'+Math.max(0,Math.min(100,(Number(x.confidence)||0)*100))+'%"></i></span></div></td><td>'+(x.has_evidence?'<button class="table-link" data-preview-id="'+x.id+'">ดูภาพ</button>'+(state.me.role==='admin'?' · <a href="/api/history/'+x.id+'/download">ดาวน์โหลด</a>':''):'<span class="muted">ไม่มีภาพหลักฐาน</span>')+'</td></tr>').join('');
 return '<div class="page-heading"><div><div class="page-kicker">คลังข้อมูลเหตุการณ์</div><h1 class="page-title">ประวัติการตรวจจับ</h1><p>ค้นหาและตรวจสอบรายการที่บันทึกไว้ ภาพหลักฐานจะมีเฉพาะเหตุการณ์ที่ตรวจพบว่าไม่สวมหมวก</p></div><span class="result-count">'+d.total+' รายการ</span></div>'+
 '<form class="filter-panel" id="history-filter"><label>ตั้งแต่วันที่<input type="date" name="from" id="history-from" value="'+esc(state.filters.from)+'"></label><label>ถึงวันที่<input type="date" name="to" id="history-to" value="'+esc(state.filters.to)+'"></label><label>กล้อง<select name="camera" id="history-camera"><option value="">ทุกกล้อง</option>'+options+'</select></label><label>ผลการตรวจจับ<select name="class" id="history-class"><option value="">ทุกประเภท</option><option value="no_helmet" '+(state.filters.class==='no_helmet'?'selected':'')+'>ไม่สวมหมวก</option><option value="helmet" '+(state.filters.class==='helmet'?'selected':'')+'>สวมหมวก</option><option value="motorcycle" '+(state.filters.class==='motorcycle'?'selected':'')+'>รถจักรยานยนต์</option></select></label><label>ความมั่นใจขั้นต่ำ<input type="number" id="history-confidence" min="0" max="1" step="0.05" value="'+esc(state.filters.confidence||'0')+'"></label><div class="filter-actions"><button type="submit">ค้นหาข้อมูล</button><button type="button" class="button-secondary" id="reset-history">ล้างตัวกรอง</button></div></form>'+
 '<section class="card history-card"><div class="table-wrap"><table><thead><tr><th>รหัส</th><th>วันและเวลา</th><th>กล้อง</th><th>ผลการตรวจจับ</th><th>ความมั่นใจ</th><th>ภาพหลักฐาน</th></tr></thead><tbody>'+rows+'</tbody></table></div>'+(rows?'':'<div class="empty"><strong>ไม่พบรายการที่ตรงกับเงื่อนไข</strong><p>ลองเปลี่ยนช่วงวันที่หรือปรับตัวกรองอีกครั้ง</p></div>')+
 '<div class="pagination"><span>หน้า '+d.page+' · ทั้งหมด '+d.total+' รายการ</span><div><button class="button-secondary" id="prev" '+(d.page<=1?'disabled':'')+'>ก่อนหน้า</button><button id="next" '+(d.page*d.size>=d.total?'disabled':'')+'>ถัดไป</button></div></div></section>';
}
async function model(){
 return '<div class="page-heading"><div><div class="page-kicker">ข้อมูลปัญญาประดิษฐ์</div><h1 class="page-title">โมเดลและผลการตรวจจับ</h1><p>ข้อมูลการตั้งค่าและการทำงานของโมเดลที่ใช้ในระบบตรวจจับ</p></div></div>'+
 '<div class="model-hero"><div><div class="section-kicker">โมเดลที่ใช้งาน</div><h2>YOLOv8 · โมเดลตรวจจับการสวมหมวกนิรภัย</h2><p>ประมวลผลภาพบนคอมพิวเตอร์ที่ติดตั้งโปรแกรมเชื่อมต่อกล้อง ไม่ได้ประมวลผลบนเว็บเซิร์ฟเวอร์</p></div><span class="model-badge">CAM_01</span></div>'+
 '<div class="model-info-grid"><article class="card"><div class="section-kicker">ประเภทผลการตรวจจับ</div><h3>ไม่สวมหมวก</h3><p>เหตุการณ์ที่ต้องตรวจสอบ ระบบจะบันทึกและอัปโหลดภาพหลักฐานสำหรับประเภทนี้เท่านั้น</p><span class="pill red">บันทึกภาพหลักฐาน</span></article><article class="card"><div class="section-kicker">ประเภทผลการตรวจจับ</div><h3>สวมหมวก</h3><p>บันทึกเฉพาะข้อมูลเหตุการณ์ เพื่อนำไปใช้แสดงสถิติและประวัติการตรวจจับ</p><span class="pill green">บันทึกเฉพาะข้อมูล</span></article><article class="card"><div class="section-kicker">การประเมินประสิทธิภาพโมเดล</div><h3>ยังไม่มีผลประเมิน</h3><p>จะแสดงค่า Precision, Recall, F1 และ mAP เมื่อมีผลทดสอบจากชุดข้อมูลจริงเท่านั้น</p><span class="pill">ไม่แสดงค่าที่สมมติขึ้น</span></article></div>'+
 '<div class="card model-note"><h3>ข้อควรทราบในการทดสอบ</h3><ul><li>ควรทดสอบโมเดลด้วยภาพจากกล้องวงจรปิดจริง ทั้งในสภาพแสงและมุมกล้องที่แตกต่างกัน</li><li>ค่าความมั่นใจเป็นค่าประเมินจาก AI ไม่ได้รับประกันว่าผลการจำแนกถูกต้องทุกครั้ง</li><li>ระบบนี้เป็นต้นแบบเพื่อการศึกษา ไม่ควรใช้ผลตรวจจับเพื่อลงโทษหรือดำเนินการทางกฎหมายโดยอัตโนมัติ</li></ul></div>';
}
function roleLabel(role){return role==='admin'?'ผู้ดูแลระบบ':'ผู้ปฏิบัติงาน'}
function auditActionLabel(action){
 const labels={LOGIN:'เข้าสู่ระบบ',LOGOUT:'ออกจากระบบ',REPORT_EXPORT:'ส่งออกรายงาน',DETECTION_DELETE:'ลบเหตุการณ์ตรวจจับ',EVIDENCE_DOWNLOAD:'ดาวน์โหลดภาพหลักฐาน',USER_PASSWORD_RESET:'ตั้งรหัสผ่านผู้ใช้งานใหม่',AUDIT_CLEAR:'ล้างบันทึกการใช้งาน',DATABASE_BACKUP:'สำรองฐานข้อมูล',GOOGLE_DRIVE_CONNECT:'เชื่อมต่อ Google Drive',CAMERA_RECONNECT:'เชื่อมต่อกล้องอีกครั้ง'};
 return labels[action]||action;
}
async function adminPage(p){
 if(p==='reports'){
  const cameraResult=await api('/cameras').catch(()=>({cameras:[]}));
  const options=(cameraResult.cameras||[]).map(c=>'<option value="'+esc(c.id)+'">'+esc(c.id+' · '+(c.name||c.id))+'</option>').join('');
  return '<div class="page-heading"><div><div class="page-kicker">ส่งออกข้อมูล</div><h1 class="page-title">รายงาน</h1><p>ส่งออกรายการตรวจจับตามช่วงวันที่ กล้อง และประเภทผลการตรวจจับ เพื่อใช้ประกอบการตรวจสอบและจัดทำรายงานโครงงาน</p></div></div>'+
   '<form class="filter-panel report-filter" id="report-filter"><label>ตั้งแต่วันที่<input type="date" id="report-from"></label><label>ถึงวันที่<input type="date" id="report-to"></label><label>กล้อง<select id="report-camera"><option value="">ทุกกล้อง</option>'+options+'</select></label><label>ผลการตรวจจับ<select id="report-class"><option value="">ทุกประเภท</option><option value="no_helmet">ไม่สวมหมวก</option><option value="helmet">สวมหมวก</option><option value="motorcycle">รถจักรยานยนต์</option></select></label><div class="filter-actions"><a class="button-link" id="export-csv" href="/api/admin/report.csv">ดาวน์โหลดไฟล์ CSV</a><button type="button" class="button-secondary" id="print-report">พิมพ์ / บันทึกเป็น PDF</button></div></form>'+
   '<div class="card report-note"><h3>ข้อมูลภายในรายงาน</h3><p>ประกอบด้วยรหัสเหตุการณ์ กล้อง ประเภทผลการตรวจจับ ค่าความมั่นใจ และวันเวลาที่เกิดเหตุ ช่วงวันที่อ้างอิงตามเวลาไทย ไฟล์ CSV จะไม่รวมภาพหลักฐาน</p></div>';
 }
 if(p==='system'){
  const d=await api('/admin/system');
  return '<div class="page-heading"><div><div class="page-kicker">การตรวจสอบการทำงาน</div><h1 class="page-title">สถานะระบบ</h1><p>ข้อมูลทรัพยากรของเว็บเซิร์ฟเวอร์ ณ เวลาที่เรียกดู</p></div></div>'+
   '<div class="metric-grid">'+[['การใช้งาน CPU',d.cpu+'%'],['การใช้งาน RAM',d.ram+'%'],['พื้นที่จัดเก็บคงเหลือ',d.disk_free_gb+' GB'],['ขนาดฐานข้อมูล',(d.db_size/1048576).toFixed(2)+' MB']].map(x=>'<div class="metric-card"><div class="metric-label">'+x[0]+'</div><div class="metric-value">'+x[1]+'</div></div>').join('')+'</div>'+
   '<div class="card"><div class="section-kicker">โมเดล AI</div><h3>ตำแหน่งไฟล์โมเดล</h3><p>'+esc(d.model||'ยังไม่ได้ระบุ')+'</p></div>';
 }
 if(p==='users'){
  const [u,a]=await Promise.all([api('/admin/users'),api('/admin/audit')]);
  return '<div class="page-heading"><div><div class="page-kicker">บัญชีและความปลอดภัย</div><h1 class="page-title">ผู้ใช้งานและบันทึกการทำงาน</h1><p>ตรวจสอบบัญชีผู้ใช้ สิทธิ์การเข้าถึง และประวัติการใช้งานระบบ</p></div></div>'+
   '<div class="card"><div class="section-heading"><div><div class="section-kicker">บัญชีผู้ใช้งาน</div><h3>รายชื่อบัญชีในระบบ</h3></div><span class="result-count">'+u.items.length+' บัญชี</span></div><div class="table-wrap"><table><thead><tr><th>ชื่อผู้ใช้</th><th>สิทธิ์</th><th>สถานะบัญชี</th></tr></thead><tbody>'+
   u.items.map(x=>'<tr><td>'+esc(x.username)+'</td><td>'+roleLabel(x.role)+'</td><td><span class="pill '+(x.locked?'red':'green')+'">'+(x.locked?'ถูกระงับ':'ใช้งานได้')+'</span></td></tr>').join('')+
   '</tbody></table></div></div>'+
   '<div class="card"><div class="section-heading"><div><div class="section-kicker">ประวัติการใช้งาน</div><h3>บันทึกกิจกรรมของระบบ</h3></div><span class="result-count">'+a.items.length+' รายการล่าสุด</span></div><div class="table-wrap"><table><thead><tr><th>วันและเวลา</th><th>ผู้ใช้งาน</th><th>กิจกรรม</th><th>รายละเอียด</th></tr></thead><tbody>'+
   a.items.map(x=>'<tr><td>'+new Date(x.time).toLocaleString('th-TH',{timeZone:'Asia/Bangkok'})+'</td><td>'+esc(x.username)+'</td><td>'+esc(auditActionLabel(x.action))+'</td><td>'+esc(x.detail)+'</td></tr>').join('')+
   '</tbody></table></div><button class="danger" id="clearaudit">ล้างบันทึกการใช้งาน</button></div>';
 }
 if(p==='settings'){
  const [cameraResult,driveResult]=await Promise.all([api('/cameras').catch(()=>({cameras:[]})),api('/google-drive/status').catch(()=>({connected:false}))]);
  const cameras=cameraResult.cameras||[];const cam=cameras.find(x=>x.id==='CAM_01')||cameras[0];const drive=driveResult.connected;
  const cameraStatus=cam?'<span class="status-dot '+(cam.online?'':'offline')+'"></span>'+(cam.online?'เชื่อมต่อแล้ว':'ขาดการเชื่อมต่อ'):'ยังไม่ได้กำหนดค่า';
  const cameraName=cam?esc(cam.name||cam.id):'ยังไม่ได้กำหนดกล้อง';
  const cameraDetail=cam?esc(cam.location||'ยังไม่ได้ระบุตำแหน่งติดตั้ง'):'กำหนดข้อมูลกล้อง CAM_01 ในไฟล์ตั้งค่ากล้อง';
  const driveDetail=drive?'เชื่อมต่อบัญชี Google Drive แล้ว':'ยังไม่ได้เชื่อมต่อ Google Drive';
  return '<div class="page-heading"><div><div class="page-kicker">การตั้งค่าและควบคุมระบบ</div><h1 class="page-title">ตั้งค่าระบบ</h1><p>จัดการบัญชี กล้อง AI พื้นที่จัดเก็บภาพหลักฐาน และการดูแลระบบจากหน้าเดียว</p></div></div>'+
   '<div class="settings-layout"><aside class="settings-index"><div class="index-title">เมนูตั้งค่า</div><a href="#settings-camera">◉　กล้องและ AI</a><a href="#settings-storage">▣　พื้นที่จัดเก็บภาพหลักฐาน</a><a href="#settings-account">♙　บัญชีและความปลอดภัย</a><a href="#settings-maintenance">⌘　ดูแลและสำรองข้อมูล</a></aside>'+
   '<div class="settings-main">'+
   '<section class="settings-section" id="settings-camera"><div class="settings-section-head"><div><h3>การตั้งค่ากล้องและ AI</h3><p>สถานะกล้องหลักและองค์ประกอบที่ใช้ในการตรวจจับ</p></div><span class="settings-icon">◉</span></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>กล้องหลัก</strong><small>'+cameraName+' · '+cameraDetail+'</small></div><div class="setting-value">'+cameraStatus+'</div></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>โมเดลตรวจจับ</strong><small>YOLOv8 · รถจักรยานยนต์ / สวมหมวก / ไม่สวมหมวก</small></div><div class="setting-value">best.pt</div></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>โปรแกรมเชื่อมต่อกล้อง</strong><small>ประมวลผลภาพจากคอมพิวเตอร์ที่เชื่อมต่อกับกล้องวงจรปิด</small></div><div class="setting-value">CAM_01</div></div>'+
   '<div class="settings-actions"><button id="gotolive">เปิดหน้ากล้องวงจรปิด</button></div>'+
   '<div class="setting-note" style="margin-top:14px">การเปลี่ยน IP, RTSP และข้อมูลเข้าสู่ระบบกล้องจะจัดการผ่านโปรแกรมเชื่อมต่อกล้องบนเครื่องที่ติดตั้งไว้ หน้านี้จะแสดงสถานะโดยไม่เปิดเผยรหัสผ่านหรือ RTSP URL</div></section>'+
   '<section class="settings-section" id="settings-storage"><div class="settings-section-head"><div><h3>พื้นที่จัดเก็บภาพหลักฐาน</h3><p>การจัดเก็บภาพหลักฐานและการเชื่อมต่อพื้นที่เก็บข้อมูล</p></div><span class="settings-icon">▣</span></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>Google Drive</strong><small>'+driveDetail+'</small></div><div class="setting-value"><span class="status-dot '+(drive?'':'offline')+'"></span>'+(drive?'เชื่อมต่อแล้ว':'ยังไม่เชื่อมต่อ')+'</div></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>ระยะเวลาเก็บภาพหลักฐาน</strong><small>ลบไฟล์ภาพหลักฐานเมื่อครบกำหนด โดยคงข้อมูลเหตุการณ์ไว้ในประวัติ</small></div><div class="setting-value">30 วัน</div></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>เงื่อนไขการบันทึกภาพ</strong><small>จัดเก็บภาพเมื่อ AI ตรวจพบเหตุการณ์ไม่สวมหมวกเท่านั้น</small></div><div class="setting-value">ไม่สวมหมวกเท่านั้น</div></div>'+
   '<div class="settings-actions">'+(drive?'':'<button id="driveconnect">เชื่อมต่อ Google Drive</button>')+'</div>'+
   '<div class="setting-note" style="margin-top:14px">ระบบจะไม่บันทึกภาพหลักฐานสำหรับเหตุการณ์ที่สวมหมวกนิรภัย และจะไม่แสดงภาพหากไม่มีไฟล์หลักฐานแนบอยู่</div></section>'+
   '<section class="settings-section" id="settings-account"><div class="settings-section-head"><div><h3>บัญชีและความปลอดภัย</h3><p>ข้อมูลบัญชีที่กำลังใช้งานและการเปลี่ยนรหัสผ่าน</p></div><span class="settings-icon">♙</span></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>บัญชีที่เข้าสู่ระบบ</strong><small>บัญชีที่กำลังใช้งานอยู่ในขณะนี้</small></div><div class="setting-value">'+esc(state.me.username)+'</div></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>ระดับสิทธิ์</strong><small>กำหนดสิทธิ์การเข้าถึงเมนูและข้อมูล</small></div><div class="setting-value">'+roleLabel(state.me.role)+'</div></div>'+
   '<form id="pw"><input name="current" type="password" placeholder="รหัสผ่านปัจจุบัน" autocomplete="current-password" required><input name="new" type="password" placeholder="รหัสผ่านใหม่ (อย่างน้อย 8 ตัวอักษร)" autocomplete="new-password" required><input name="confirm" type="password" placeholder="ยืนยันรหัสผ่านใหม่" autocomplete="new-password" required><button>เปลี่ยนรหัสผ่าน</button></form></section>'+
   '<section class="settings-section" id="settings-maintenance"><div class="settings-section-head"><div><h3>ดูแลและสำรองข้อมูลระบบ</h3><p>เครื่องมือดูแลและสำรองข้อมูลระบบ</p></div><span class="settings-icon">⌘</span></div>'+
   '<div class="setting-row"><div class="setting-label"><strong>สำรองฐานข้อมูล</strong><small>สร้างไฟล์สำรองฐานข้อมูลจากระบบปัจจุบัน</small></div><div class="setting-value">สำหรับผู้ดูแลระบบ</div></div>'+
   '<div class="settings-actions"><button id="backup">สร้างไฟล์สำรองฐานข้อมูล</button></div>'+
   '<div class="setting-note" style="margin-top:14px">ค่าความลับของระบบ, DATABASE_URL และการตั้งค่า Deploy จะไม่ถูกเปิดเผยหรือแก้ไขจากหน้าเว็บนี้</div></section>'+
   '</div></div>';
 }
 throw Error('ไม่พบหน้าที่ต้องการ');
}
async function render(){
 if(!state.me){loginView();return}
 const p=state.page;app.innerHTML='<div class="loading-screen"><span class="loading-spinner"></span><strong>กำลังโหลดข้อมูล</strong><small>กำลังเรียกข้อมูลล่าสุดจากระบบ...</small></div>';
 try{
  let content,title;
  if(p==='dashboard'){content=await dashboard();title='ภาพรวมระบบ'}
  else if(p==='live'){content=await live();title='กล้องวงจรปิด'}
  else if(p==='history'){content=await history();title='ประวัติการตรวจจับ'}
  else if(p==='model'){content=await model();title='ข้อมูลโมเดล AI'}
  else{if(state.me.role!=='admin')throw Error('คุณไม่มีสิทธิ์เข้าถึงหน้านี้');content=await adminPage(p);title=nav.find(x=>x[0]===p)?.[1]||'หน้าระบบ'}
  shell(content,title);wire(p);updateEventIndicator();
 }catch(e){
  shell('<div class="card error-state"><div class="section-kicker">เกิดข้อผิดพลาด</div><h2>ไม่สามารถโหลดหน้านี้ได้</h2><p class="error">'+esc(e.message)+'</p><button id="retry-page">ลองอีกครั้ง</button></div>','แจ้งเตือน');
  const retry=document.getElementById('retry-page');if(retry)retry.onclick=()=>render();
 }
}
function showEvidence(id){
 const existing=document.getElementById('evidence-modal');if(existing)existing.remove();
 const modal=document.createElement('div');modal.className='evidence-modal';modal.id='evidence-modal';
 modal.innerHTML='<div class="evidence-dialog" role="dialog" aria-modal="true" aria-label="ดูภาพหลักฐาน"><div class="evidence-head"><div><div class="section-kicker">ภาพหลักฐานการตรวจจับ</div><strong>เหตุการณ์ #'+Number(id)+'</strong></div><button class="button-secondary" id="close-evidence" aria-label="ปิดหน้าต่าง">ปิด</button></div><img src="/api/history/'+Number(id)+'/thumbnail" alt="ภาพหลักฐานของเหตุการณ์ '+Number(id)+'"><div class="evidence-actions">'+(state.me.role==='admin'?'<a class="button-link" href="/api/history/'+Number(id)+'/download">ดาวน์โหลดภาพ</a>':'')+'</div></div>';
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
  if(pw)pw.onsubmit=async e=>{e.preventDefault();const f=new FormData(e.target);try{await api('/password',{method:'POST',body:JSON.stringify({current:f.get('current'),new:f.get('new'),confirm:f.get('confirm')})});toast('เปลี่ยนรหัสผ่านเรียบร้อยแล้ว');e.target.reset()}catch(x){toast(x.message)}};
  const backup=document.getElementById('backup');
  if(backup)backup.onclick=async()=>{try{const d=await api('/admin/backup',{method:'POST'});toast('สร้างไฟล์สำรองฐานข้อมูลแล้ว: '+d.file)}catch(e){toast(e.message)}};
  const drive=document.getElementById('driveconnect');if(drive)drive.onclick=()=>{window.location.href='/api/google-drive/connect'};
  const liveButton=document.getElementById('gotolive');if(liveButton)liveButton.onclick=()=>go('live');
 }
 if(p==='users'){const clear=document.getElementById('clearaudit');if(clear)clear.onclick=async()=>{if(confirm('ต้องการล้างบันทึกการใช้งานทั้งหมดหรือไม่? การดำเนินการนี้ไม่สามารถย้อนกลับได้')){await api('/admin/audit',{method:'DELETE'});render()}}}
}
window.addEventListener('hashchange',()=>{state.page=location.hash.slice(2)||'dashboard';render()});
(async()=>{try{const d=await api('/me');if(d.authenticated){state.me=d;state.csrf=d.csrf_token;connectEvents();if(!location.hash)go('dashboard');else render()}else loginView()}catch{loginView()}})();
