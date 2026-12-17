// Run: node tests/test_frontend.cjs
const fs = require('fs'), vm = require('vm'), assert = require('assert'), path = require('path');
const root = path.join(__dirname, '../backend/static');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const make = () => ({textContent:'',children:[],append(n){this.children.push(n)},replaceChildren(){this.children=[]},setAttribute(){}});
const nodes = {};
for (const m of html.matchAll(/\bid="([^"]+)"/g)) nodes[m[1]] = make();
const t = {simulation:true,temperature_valid:true,temperature_c:28,sensor_model:'DHT22 (Wokwi)',dust_valid:true,dust_distance_cm:8,dust_full:false,received_at_ms:1000};
const state = {device_online:true,broker_connected:true,telemetry:t,
  actuators:{suction_enabled:false,buzzer_enabled:false,motion_state:'forward'},
  command:null,storage:{mode:'firebase',total:1,synced:1,error:null,last_sync_ms:1000},zalo:{enabled:true,error:null},alerts:[]};
const calls = [];
const ctx = vm.createContext({
  document:{getElementById:id=>nodes[id],createElement:make,createElementNS:make},
  fetch:async(url,opts)=>{
    if (opts.method==='POST'){
      calls.push(url);
      const actuator=url.split('/').at(-1);
      state.actuators[actuator+'_enabled']=JSON.parse(opts.body).enabled;
      state.command={action:'set_'+actuator,status:'applied'};
    }
    return {ok:true,json:async()=>url.startsWith('/api/history')?{source:'firebase',records:[t]}:state};
  },setTimeout(){},setInterval(){},alert:msg=>{throw Error(msg)}
});
vm.runInContext(fs.readFileSync(path.join(root,'app.js'),'utf8'),ctx);
(async()=>{
  await ctx.update();
  assert.equal(nodes.temperature.textContent,'28.0 °C');
  assert.equal(nodes.motion.textContent,'Đi thẳng');
  assert.equal(nodes['buzzer-on'].disabled,false);
  await nodes['buzzer-on'].onclick();
  assert.equal(nodes.buzzer.textContent,'Đang phát còi');
  assert.equal(nodes['buzzer-command'].textContent,'ESP đã xác nhận');
  assert.equal(nodes.command.textContent,'—');
  assert.equal(nodes.suction.textContent,'Đã đặt TẮT');
  await nodes['buzzer-off'].onclick();
  assert.equal(nodes.buzzer.textContent,'Đang tắt');
  await nodes.on.onclick();
  assert.equal(nodes.suction.textContent,'Đã đặt BẬT');
  state.actuators.motion_state='stuck';
  await ctx.update();
  assert.equal(nodes.motion.textContent,'Nghi bị kẹt');
  state.device_online=false;
  await ctx.update();
  assert(nodes['buzzer-on'].disabled&&nodes.on.disabled);
  assert.equal(nodes.temperature.textContent,'— °C');
  assert.deepEqual(calls,['/api/buzzer','/api/buzzer','/api/suction']);
  assert.deepEqual([...html.matchAll(/class="eyebrow">ID (\d+)/g)].map(m=>m[1]),['1','2','3','4','5','6','7','8']);
  console.log('PASS: frontend DOM mock, all ID order, commands and offline status');
})().catch(e=>{console.error(e);process.exitCode=1});
