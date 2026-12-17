'use strict';
const $=id=>document.getElementById(id);
const time=ms=>ms?new Date(ms).toLocaleString('vi-VN'):'—';
const commandNames={pending:'Đang chờ ESP xác nhận',applied:'ESP đã xác nhận',timeout:'Hết thời gian chờ; trạng thái thực thi chưa chắc chắn',rejected:'ESP từ chối lệnh',publish_failed:'Không gửi được lệnh',device_offline:'Thiết bị mất kết nối',device_restarted:'Thiết bị đã khởi động lại'};
const alertNames={pending:'Chờ gửi',sending:'Đang gửi',sent:'Đã gửi',disabled:'Chưa bật Zalo',failed_or_unknown:'Gửi lỗi hoặc chưa xác nhận'};
let posting=false;
async function api(url,options={}){const r=await fetch(url,{cache:'no-store',...options});const d=await r.json();if(!r.ok)throw Error(d.error||`HTTP ${r.status}`);return d;}
async function update(){try{const s=await api('/api/state');const t=s.telemetry;
$('connection').textContent=s.device_online?'Robot trực tuyến':s.broker_connected?'Robot ngoại tuyến':'Mất kết nối MQTT';$('connection').className='badge'+(s.device_online?' online':'');
$('notice').textContent=s.device_online?(t?.simulation?'Chế độ mô phỏng Wokwi · Đang nhận dữ liệu trực tiếp.':'Đang nhận dữ liệu thiết bị.'):'Robot chưa kết nối. Vui lòng kiểm tra kết nối thiết bị.';
$('on').disabled=$('off').disabled=posting||!s.device_online||s.command?.status==='pending';
const buzzerKnown=s.device_online&&typeof t?.buzzer_enabled==='boolean';
const busy=posting||!s.device_online||s.command?.status==='pending';
$('buzzer-on').disabled=busy||!buzzerKnown||t.buzzer_enabled;
$('buzzer-off').disabled=busy||!buzzerKnown||!t.buzzer_enabled;
$('buzzer').textContent=buzzerKnown?(t.buzzer_enabled?'Đang phát còi':'Đang tắt'):'Chưa xác nhận';
$('buzzer-command').textContent=!buzzerKnown?'Chưa nhận trạng thái buzzer.':s.command?.action==='set_buzzer'?(commandNames[s.command.status]||s.command.status):'Sẵn sàng.';
$('suction').textContent=s.device_online&&t?(t.suction_enabled?'Đã đặt BẬT':'Đã đặt TẮT'):'Chưa xác nhận';
$('temperature').textContent=s.device_online&&t?.temperature_valid?`${Number(t.temperature_c).toFixed(1)} °C`:'— °C';
$('sensor').textContent=t?`${t.sensor_model} · ${!s.device_online?'Dữ liệu cũ':t.temperature_valid?'Hoạt động':'Không có số đo hợp lệ'}`:'Chưa có dữ liệu';
$('updated').textContent='Cập nhật lần cuối: '+time(t?.received_at_ms);
$('dust').textContent=s.device_online&&t?.dust_valid?(t.dust_full?'Đầy — cần kiểm tra':'Chưa đầy'):'Chưa có số đo hợp lệ';
$('distance').textContent='Khoảng cách đến bề mặt bụi: '+(s.device_online&&t?.dust_valid?Number(t.dust_distance_cm).toFixed(1)+' cm':'—');
$('command').textContent=s.command&&s.command.action!=='set_buzzer'?`${commandNames[s.command.status]||s.command.status}`:'Chưa gửi lệnh.';
$('storage').textContent=s.storage.mode==='firebase'?(s.storage.error?'Lỗi đồng bộ Firebase':s.storage.last_sync_ms?'Firebase đã đồng bộ':'Firebase · Chờ đồng bộ'):'Lưu trữ cục bộ';
$('counts').textContent=`Bản ghi: ${s.storage.total} · Đã đồng bộ: ${s.storage.synced}`;
$('storage-error').textContent=s.storage.error||(s.storage.mode==='firebase'?'Đồng bộ thành công gần nhất: '+time(s.storage.last_sync_ms):'Chưa bật đồng bộ Firebase.');
$('zalo').textContent=s.zalo.enabled?(s.zalo.error||'Thông báo Zalo đã bật.'):'Thông báo Zalo đã tắt. Cảnh báo vẫn được lưu.';
$('alerts').replaceChildren();if(!s.alerts.length){const li=document.createElement('li');li.textContent='Chưa có cảnh báo.';$('alerts').append(li);}for(const a of s.alerts){const li=document.createElement('li');li.textContent=`${time(a.created_at_ms)} — ${a.message} [${alertNames[a.status]||a.status}]${a.detail?' — '+a.detail:''}`;$('alerts').append(li);}
}catch(e){$('connection').textContent='Máy chủ ngoại tuyến';$('connection').className='badge';$('notice').textContent='Không thể cập nhật dữ liệu. Vui lòng kiểm tra kết nối máy chủ.';$('on').disabled=$('off').disabled=$('buzzer-on').disabled=$('buzzer-off').disabled=true;$('buzzer').textContent='Chưa xác nhận';$('buzzer-command').textContent='Mất kết nối máy chủ.';$('temperature').textContent='— °C';$('suction').textContent='Chưa xác nhận';$('dust').textContent='Chưa có số đo hợp lệ';$('distance').textContent='Khoảng cách đến bề mặt bụi: —';$('sensor').textContent='Không thể cập nhật cảm biến';}}
async function command(enabled, actuator='suction'){if(posting)return;posting=true;$('on').disabled=$('off').disabled=$('buzzer-on').disabled=$('buzzer-off').disabled=true;try{await api('/api/'+actuator,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled})});}catch(e){alert(e.message);}finally{posting=false;await update();}}
$('on').onclick=()=>command(true);$('off').onclick=()=>command(false);
$('buzzer-on').onclick=()=>command(true,'buzzer');$('buzzer-off').onclick=()=>command(false,'buzzer');
function drawChart(rows){const svg=$('chart');svg.replaceChildren();const NS='http://www.w3.org/2000/svg';function node(tag,attrs,text){const n=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;svg.append(n);return n;}
const valid=rows.filter(r=>r.temperature_valid&&Number.isFinite(r.temperature_c));if(!valid.length){node('text',{x:40,y:110,fill:'#526b77','font-size':22},'Chưa có dữ liệu nhiệt độ.');return;}
const lo=Math.floor(Math.min(...valid.map(r=>r.temperature_c)))-1,hi=Math.ceil(Math.max(...valid.map(r=>r.temperature_c)))+1;
const t0=rows[0].received_at_ms,t1=rows.at(-1).received_at_ms;const x=t=>70+(t-t0)/Math.max(1,t1-t0)*850;const y=v=>185-(v-lo)/(hi-lo)*145;
for(let i=0;i<=3;i++){const v=lo+(hi-lo)*i/3;node('line',{x1:70,y1:y(v),x2:920,y2:y(v),stroke:'#dce6e9'});node('text',{x:8,y:y(v)+5,fill:'#526b77','font-size':16},v.toFixed(1)+'°C');}
let points=[];function flush(){if(points.length)node('polyline',{points:points.join(' '),fill:'none',stroke:'#126a62','stroke-width':3});points=[];}
for(const r of rows){if(r.temperature_valid&&Number.isFinite(r.temperature_c)){points.push(`${x(r.received_at_ms)},${y(r.temperature_c)}`);node('circle',{cx:x(r.received_at_ms),cy:y(r.temperature_c),r:3,fill:'#126a62'});}else flush();}flush();node('text',{x:70,y:222,fill:'#526b77','font-size':15},new Date(t0).toLocaleTimeString('vi-VN'));node('text',{x:920,y:222,fill:'#526b77','font-size':15,'text-anchor':'end'},new Date(t1).toLocaleTimeString('vi-VN'));}
async function history(){try{const h=await api('/api/history?limit=120');$('history-source').textContent=h.source==='firebase'?'Nguồn dữ liệu: Firebase':'Nguồn dữ liệu: SQLite cục bộ';$('history').replaceChildren();for(const r of [...h.records].reverse()){const tr=document.createElement('tr');for(const v of [time(r.received_at_ms),r.temperature_valid?r.temperature_c+' °C':'Lỗi đọc',r.dust_valid?(r.dust_full?'Đầy':'Chưa đầy'):'Không hợp lệ',r.sensor_model]){const td=document.createElement('td');td.textContent=v;tr.append(td);}$('history').append(tr);}drawChart(h.records);}catch(e){$('history-source').textContent=e.message;$('history').replaceChildren();drawChart([]);}}
$('refresh').onclick=history;
async function poll(){await update();setTimeout(poll,1500);}poll();history();setInterval(history,15000);
