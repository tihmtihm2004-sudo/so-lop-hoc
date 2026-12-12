#!/usr/bin/env python3
"""Tạo bản app riêng (GitHub Pages + Firebase) từ bản Sổ lớp học gốc.
Dùng: python3 tools/build_app.py <index_goc.html> <index_ra.html>"""
import sys, re
src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()

def R(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)

# ---- head: manifest, icons, firebase ----
R('<script type="application/json" id="claude-artifacts-manifest">{"permissions":["notifications"]}</script>\n', '')
s = re.sub(r'<meta name="claude:search"[^>]*>\n', '', s)
R('<link rel="apple-touch-icon" href="apple-touch-icon.png">',
  '<link rel="apple-touch-icon" href="apple-touch-icon.png">\n<link rel="manifest" href="manifest.webmanifest">\n'
  '<script src="vendor/firebase-app-compat.js"></script>\n<script src="vendor/firebase-auth-compat.js"></script>\n'
  '<script src="vendor/firebase-firestore-compat.js"></script>\n<script src="firebase-config.js"></script>')

# ---- không để thông tin cá nhân trong mã công khai ----
s = re.sub(r"teacher:'[^']*',phone:'[^']*',bank:'[^']*',qrBank:'(\d*)',qrAcct:'[^']*',qrName:'[^']*'",
           r"teacher:'',phone:'',bank:'',qrBank:'\1',qrAcct:'',qrName:''", s, count=1)
s = re.sub(r"const OWNER=\{[^}]*\};", "const OWNER={};", s)
s = re.sub(r"if\(/\^Chuyển khoản: STK \d+/\.test\(settings\.bank\|\|''\)\)settings\.bank=OWNER\.bank;", "", s)
# Kiểm tra: bản công khai không còn số điện thoại / số tài khoản của giáo viên
assert "phone:''" in s and "qrAcct:''" in s and 'const OWNER={};' in s and 'Chuyển khoản: STK' not in s, 'còn thông tin cá nhân'

# ---- màn hình đăng nhập ----
R('<nav class="bnav" id="bnav"></nav>', '''<nav class="bnav" id="bnav"></nav>
<div id="login" hidden><form id="loginForm" class="card"><div class="brand" id="brandLogin"></div><h2 style="margin:6px 0 0">Đăng nhập Sổ lớp học</h2>
<p class="mute" id="loginSub">App riêng của giáo viên. Chỉ tài khoản đã được cấp mới đăng nhập được.</p>
<label for="lgEmail">Email</label><input id="lgEmail" type="email" autocomplete="username" required>
<label for="lgPass">Mật khẩu (ít nhất 6 ký tự)</label><input id="lgPass" type="password" autocomplete="current-password" minlength="6" required>
<p id="lgErr" class="lgErr" role="alert"></p>
<div class="acts" style="justify-content:stretch"><button class="pri" id="lgIn" style="flex:1">Đăng nhập</button></div>
<div class="row" style="justify-content:flex-end;margin-top:10px"><button type="button" class="sm ghost" id="lgReset">Quên mật khẩu</button></div>
</form></div>''')
R('.kpi.y{background:var(--acc);', '''#login{position:fixed;inset:0;z-index:50;background:var(--band);display:grid;place-items:center;padding:20px;overflow:auto}
#login[hidden]{display:none}#login form{width:min(420px,100%);padding:24px}#login .brand{color:var(--ink)}#login .brand small{color:var(--mute)}.lgErr{color:var(--red);min-height:1.2em;margin:8px 0 0;font-size:14px}
.kpi.y{background:var(--acc);''')

# ---- lưu trữ: Firebase thay cho Claude ----
i = s.index('(async()=>{\n  const cl=window.claude')
j = s.index('setInterval(()=>{check();', i)
s = s[:i] + r'''let fbAuth=null,fbUser=null,unsub=null,installEvt=null;
addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEvt=e;renderDesk()});
if('serviceWorker' in navigator)navigator.serviceWorker.register('sw.js').catch(()=>{});
function lgMsg(e){const c=e?.code||'';return{'auth/invalid-email':'Email chưa đúng.','auth/missing-password':'Chưa nhập mật khẩu.','auth/weak-password':'Mật khẩu cần ít nhất 6 ký tự.','auth/invalid-credential':'Sai email hoặc mật khẩu.','auth/wrong-password':'Sai mật khẩu.','auth/user-not-found':'Sai email hoặc mật khẩu.','auth/too-many-requests':'Thử sai nhiều lần – đợi vài phút rồi thử lại.','auth/network-request-failed':'Không có mạng – kiểm tra kết nối Internet.','auth/admin-restricted-operation':'App không cho tạo tài khoản mới.','auth/user-disabled':'Tài khoản này đã bị khoá.'}[c]||('Lỗi: '+(e?.message||e))}
function showLogin(on){const L=$('#login');L.hidden=!on;if(on){$('#brandLogin').innerHTML=brandHTML();setTimeout(()=>$('#lgEmail').focus(),50)}}
function startSync(u){
  const fs=firebase.firestore();db=fs;dbPath='users/'+u.uid+'/so-lop-hoc';mode='db';dbReady=false;$('#saveMode').textContent='Đang đồng bộ…';
  const localCopy=classes;classes={};render();
  unsub=fs.collection(dbPath).onSnapshot({includeMetadataChanges:true},snap=>{
    const next={};let gotSet=null;
    for(const doc of snap.docs){const v=JSON.parse(JSON.stringify(doc.data()));if(doc.id==='_settings')gotSet=v;else next[doc.id]=v}
    for(const k in writing)if(writing[k]&&k!=='_settings'){if(classes[k])next[k]=classes[k];else delete next[k]}
    if(gotSet&&!writing._settings){delete gotSet.kind;settings={...settings,...gotSet};fixBrand()}
    const fromCache=snap.metadata?.fromCache;
    if(!fromCache&&!dbReady){dbReady=true;
      const extra=Object.keys(localCopy).filter(k=>!next[k]);
      if(extra.length){view.offerImport=extra.length;view.localCopy=Object.fromEntries(extra.map(k=>[k,localCopy[k]]))}
      $('#saveMode').textContent='Đã đồng bộ · '+(u.email||'');}
    classes=next;saveLocal();
    if(!(dlg.open))render();else shell();setIcon();
    if(dbReady&&!fromCache)check();
  },err=>{$('#saveMode').textContent='Chưa đồng bộ được';toast('Không đồng bộ được: '+(err?.message||err))});
}
(()=>{
  if(!window.firebase||!window.FIREBASE_CONFIG){check();return}
  firebase.initializeApp(window.FIREBASE_CONFIG);
  try{firebase.firestore().enablePersistence({synchronizeTabs:true}).catch(()=>{})}catch{}
  fbAuth=firebase.auth();
  fbAuth.onAuthStateChanged(u=>{
    if(u&&!dbReady)setTimeout(()=>{if(fbUser===u&&mode==='db'&&!dbReady)$('#saveMode').textContent='Tài khoản này không có quyền'},8000);
    if(unsub){unsub();unsub=null}
    fbUser=u;
    if(!u){mode='local';showLogin(true);return}
    showLogin(false);startSync(u);
  });
  const go2=async(kind)=>{const em=$('#lgEmail').value.trim(),pw=$('#lgPass').value;$('#lgErr').textContent='';
    try{await fbAuth.signInWithEmailAndPassword(em,pw)}catch(e){$('#lgErr').textContent=lgMsg(e)}};
  $('#loginForm').addEventListener('submit',e=>{e.preventDefault();go2('in')});
  $('#lgReset').onclick=async()=>{const em=$('#lgEmail').value.trim();if(!em){$('#lgErr').textContent='Nhập email rồi bấm Quên mật khẩu.';return}
    try{await fbAuth.sendPasswordResetEmail(em);$('#lgErr').textContent='Nếu '+em+' đã có tài khoản, thư đặt lại mật khẩu sẽ đến trong vài phút (gửi từ noreply@so-lop-hoc.firebaseapp.com, xem cả mục Spam). '}catch(e){$('#lgErr').textContent=lgMsg(e)}};
})();
''' + s[j:]

# ---- thông báo của máy (Android cần service worker) ----
R("function notify(body){", "function sysNotif(body){try{if(!('Notification' in window)||Notification.permission!=='granted')return false;if(navigator.serviceWorker?.controller){navigator.serviceWorker.ready.then(r=>r.showNotification(settings.brand||'Sổ lớp học',{body,icon:'icon-192.png'}));return true}new Notification(settings.brand||'Sổ lớp học',{body,icon:'icon-192.png'});return true}catch{return false}}\nfunction notify(body){")
R("  try{if('Notification' in window&&Notification.permission==='granted')new Notification(settings.brand||'Sổ lớp học',{body})}catch{}\n}", "  sysNotif(body);\n}")
R("if(Notification.permission==='granted'){new Notification(settings.brand||'Sổ lớp học',{body});toast('Đã gửi thông báo thử');return}",
  "if(Notification.permission==='granted'&&sysNotif(body)){toast('Đã gửi thông báo thử');return}")
R("try{const p=await Notification.requestPermission();if(p==='granted')new Notification(settings.brand,{body:'Đã bật thông báo.'});else toast('Chưa cho phép thông báo – hãy cài thành ứng dụng trên máy tính')}catch{toast('Chưa cho phép thông báo – hãy cài thành ứng dụng trên máy tính')}",
  "try{const p=await Notification.requestPermission();if(p==='granted')sysNotif('Đã bật thông báo. Mỗi ngày '+(settings.notifyAt||'14:30')+' máy sẽ báo các em đủ buổi.');else toast('Chưa cho phép thông báo – mở Cài đặt của máy để cho phép')}catch{toast('Máy này chưa hỗ trợ thông báo – hãy cài app ra màn hình chính')}")

# ---- nút cài app ----
R("    if(s==='available')h=`<button class=\"sm pri\" data-a=\"install\">Cài thành ứng dụng</button>`;",
  "    if(installEvt)h=`<button class=\"sm pri\" data-a=\"install\">Cài thành ứng dụng</button>`;else if(s==='available')h=`<button class=\"sm pri\" data-a=\"install\">Cài thành ứng dụng</button>`;")
R("    case'install':desk?.install.request().then(renderDesk).catch(()=>{});break;",
  "    case'install':if(installEvt){installEvt.prompt();installEvt.userChoice.finally(()=>{installEvt=null;renderDesk()})}else desk?.install.request().then(renderDesk).catch(()=>{});break;\n    case'logout':confirmAsk('Đăng xuất?','<p>Dữ liệu vẫn được lưu an toàn trên tài khoản. Đăng nhập lại bằng cùng email để dùng tiếp.</p>','Đăng xuất',()=>{fbAuth?.signOut();classes={};saveLocal()});break;\n    case'dlJson':dlBackup();break;\n    case'dlXlsx':dlExcel();break;")
R("    case'howInstall':howInstall();break;", "    case'howInstall':if(installEvt){installEvt.prompt();installEvt.userChoice.finally(()=>{installEvt=null;renderDesk()})}else howInstall();break;")

# ---- hướng dẫn cài (không cần Claude) ----
i = s.index("function howInstall(){"); j = s.index("\n}\n", i) + 3
s = s[:i] + r'''function howInstall(){
  const ua=navigator.userAgent||'',ios=/iPhone|iPad|iPod/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1),android=/Android/.test(ua);
  const step=(t,l)=>`<div class="card" style="margin-top:12px"><h3>${t}</h3><ol style="margin:8px 0 0;padding-left:22px">${l.map(x=>`<li style="margin:4px 0">${x}</li>`).join('')}</ol></div>`;
  const I=step('iPhone / iPad',['Mở địa chỉ app bằng <b>Safari</b> (không mở trong Zalo hay Facebook).','Bấm nút <b>Chia sẻ</b> (ô vuông có mũi tên lên).','Chọn <b>Thêm vào MH chính</b> → <b>Thêm</b>.','Mở app bằng biểu tượng mới trên màn hình chính, đăng nhập email của thầy.']);
  const A=step('Điện thoại Android',['Mở địa chỉ app bằng <b>Chrome</b>.','Bấm menu <b>⋮</b> góc trên bên phải.','Chọn <b>Cài đặt ứng dụng</b> (hoặc <b>Thêm vào màn hình chính</b>).','Mở app bằng biểu tượng mới, đăng nhập email của thầy.']);
  const D=step('Máy tính (Chrome hoặc Edge)',['Mở địa chỉ app bằng <b>Chrome</b> hoặc <b>Edge</b>.','Bấm biểu tượng <b>Cài đặt</b> (màn hình có mũi tên) ở cuối thanh địa chỉ.','Chọn <b>Cài đặt</b>. App có cửa sổ và biểu tượng riêng trên máy.','Đăng nhập cùng email như trên điện thoại.']);
  const first=ios?I+A+D:android?A+I+D:D+I+A;
  modal('Cài Sổ lớp học như ứng dụng',`<p class="mute">Địa chỉ app: <b>${esc(location.origin+location.pathname)}</b>. Dữ liệu đồng bộ theo email đăng nhập, nên điện thoại và máy tính thấy chung một sổ lớp.</p>${first}`,null);
}
''' + s[j:]

# ---- cài đặt: tài khoản, sao lưu ----
R("<div><span class=\"n\"><b>Lưu trữ</b><br><span class=\"mute\">${mode==='db'?'Dữ liệu được lưu vào tài khoản Claude, mở trên máy nào cũng thấy.':'Đang lưu trên trình duyệt của máy này.'}</span></span></div>",
  "<div><span class=\"n\"><b>Tài khoản</b><br><span class=\"mute\">${fbUser?'Đang đăng nhập '+esc(fbUser.email||'')+'. Dữ liệu lưu trên Firebase, mở trên máy nào cũng thấy.':'Chưa đăng nhập.'}</span></span>${fbUser?'<button class=\"sm\" data-a=\"logout\">Đăng xuất</button>':''}</div>")
i = s.index('<h2>Sao lưu</h2>'); j = s.index('`;', i)
s = s[:i] + '''<h2>Sao lưu</h2>
  <div class="card" style="max-width:760px"><p style="margin-top:0">Dữ liệu luôn được lưu trên Firebase của Google, và GitHub <b>tự sao lưu tối Chủ nhật hằng tuần</b> vào kho riêng tư <a href="https://github.com/tihmtihm2004-sudo/Sao-luu-lop-" target="_blank" rel="noopener">Sao-luu-lop-</a>. Có thể tải thêm bản sao lưu về máy bất cứ lúc nào: file <b>Excel</b> để xem, file <b>.json</b> để khôi phục khi cần.${settings.lastBackup?` Lần tải gần nhất: <b>${dmy(settings.lastBackup)}</b>.`:''}</p>
  <div class="row"><button class="pri" data-a="dlXlsx">Tải file Excel</button><button data-a="dlJson">Tải file khôi phục (.json)</button><button data-a="restore">Khôi phục từ bản sao</button></div></div>''' + s[j:]

# ---- tải bản sao lưu + nhắc mỗi tuần ----
R("/* ================= hộp thoại ================= */", r'''/* ================= tải bản sao lưu ================= */
function saveFile(name,blob){const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(u);a.remove()},2000)}
function markBackup(){settings.lastBackup=today();saveLocal();write('_settings');render()}
function dlBackup(){saveFile('so-lop-hoc-'+today()+'.json',new Blob([JSON.stringify({settings:{...settings,logo:''},classes},null,1)],{type:'application/json'}));markBackup();toast('Đã tải file khôi phục')}
function loadXlsx(){return window.XLSX?Promise.resolve():new Promise((ok,no)=>{const sc=document.createElement('script');sc.src='vendor/xlsx.mini.min.js';sc.onload=ok;sc.onerror=no;document.head.appendChild(sc)})}
async function dlExcel(){
  try{await loadXlsx()}catch{toast('Không tải được bộ tạo Excel – kiểm tra mạng');return}
  const L=sorted(),wb=XLSX.utils.book_new(),add=(n,rows)=>{const ws=XLSX.utils.aoa_to_sheet(rows);ws['!cols']=rows[0].map((_,i)=>({wch:Math.min(50,Math.max(8,...rows.map(r=>String(r[i]??'').length+2)))}));XLSX.utils.book_append_sheet(wb,ws,n)};
  add('Lớp',[['Lớp','Khối','Lịch học','Bắt đầu tính','Số buổi/kỳ','Học phí/kỳ','Đã học (buổi)','HS đang học','Nhóm Zalo','Nhóm Facebook'],...L.map(c=>{const x=info(c);return[c.name,c.level||'',schedTxt(c),dmy(c.start),x.cyc,Number(c.fee)||0,x.count,(c.students||[]).filter(s=>s.status!=='off').length,c.zaloGroup||'',c.fbGroup||'']})]);
  add('Học sinh',[['Lớp','Học sinh','Phụ huynh','Zalo PH','Trạng thái','Số buổi đã học','Kỳ hiện tại','Buổi trong kỳ','Học phí/kỳ','Kỳ đã đóng','Chưa đóng kỳ'],...L.flatMap(c=>(c.students||[]).map(s=>{const x=stuK(c,s),ow=[];for(let j=1;j<=x.k;j++)if(owes(c,s,j))ow.push(j);return[c.name,s.name,s.parent||'',s.zalo||'',s.status==='off'?'Đã nghỉ':'Đang học',x.n,x.k+1,x.inCycle+'/'+x.cyc,feeOf(c,s),(s.paid||[]).join(', '),ow.join(', ')]}))]);
  add('Học phí đã thu',[['Ngày thu','Lớp','Học sinh','Kỳ','Số tiền','Hình thức','Ghi chú'],...L.flatMap(c=>(c.students||[]).flatMap(s=>Object.entries(s.pay||{}).filter(([,p])=>p).map(([k,p])=>[dmy(p.d),c.name,s.name,+k,Number(p.a)||0,p.m||'',p.n||''])))]);
  add('Buổi học',[['Lớp','Ngày','Giờ','Buổi','Tình trạng','Vắng','Ghi chú buổi'],...L.flatMap(c=>info(c).all.filter(x=>x.d<=today()).map(x=>[c.name,dmy(x.d),tStr(timeOf(c,x.d)),x.off?'':x.n,x.off?'Nghỉ':x.extra?'Học bù':'Học',x.off?'':(c.students||[]).filter(s=>inClass(s,x.d)&&!present(c,x.d,s.id)).map(s=>s.name).join(', '),(c.lessons||{})[x.d]||'']))]);
  add('Điểm',[['Lớp','Bài kiểm tra','Ngày','Thang','Học sinh','Điểm'],...L.flatMap(c=>testsOf(c).flatMap(t=>(c.students||[]).filter(s=>t.scores&&t.scores[s.id]!==undefined&&t.scores[s.id]!=='').map(s=>[c.name,t.name,dmy(t.date),t.max||10,s.name,Number(t.scores[s.id])])))]);
  const buf=XLSX.write(wb,{bookType:'xlsx',type:'array'});
  saveFile('so-lop-hoc-'+today()+'.xlsx',new Blob([buf],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}));markBackup();toast('Đã tải file Excel');
}
const backupDue=()=>false&&mode==='db'&&dbReady&&Object.keys(classes).length&&(!settings.lastBackup||settings.lastBackup<=addDays(today(),-7));

/* ================= hộp thoại ================= */''')
R("function importBanner(){\n  if(!view.offerImport)return'';",
  "function importBanner(){\n  if(mode==='db'&&dbReady&&!Object.keys(classes).length)return`<div class=\"banner\"><span>Tài khoản chưa có dữ liệu. Chuyển dữ liệu cũ sang: bấm <b>Khôi phục</b> và chọn file <b>du-lieu-khoi-phuc.json</b> (tải từ kho GitHub Sao lưu lớp học).</span><button class=\"pri sm\" data-a=\"restore\">Khôi phục</button></div>`;\n  if(backupDue()&&!view.offerImport)return`<div class=\"banner\"><span>${settings.lastBackup?'Đã '+Math.round((parse(today())-parse(settings.lastBackup))/864e5)+' ngày':'Chưa lần nào'} tải bản sao lưu về máy. Tải ngay để phòng mất dữ liệu.</span><button class=\"pri sm\" data-a=\"dlXlsx\">Tải Excel</button><button class=\"sm\" data-a=\"dlJson\">Tải .json</button></div>`;\n  if(!view.offerImport)return'';")

R('<title>Sổ lớp học</title>', '<title>Sổ lớp học – Toán Thành Tihm</title>')
open(out, 'w', encoding='utf-8').write(s)
print('OK', len(s))
