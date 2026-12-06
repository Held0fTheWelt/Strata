import test from 'node:test';
import assert from 'node:assert/strict';
import {adaptivePcieRows} from '../server/native-settings.mjs';
import {switchIsOn, withSwitch} from '../src/lib/speed-switch.ts';
import {nativeFixture} from './helpers/native-fixture.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';

const gpu={name:'AMD Radeon AI PRO R9700',vendor:'amd',arch:'gfx1201'};
const config={model_name:'swift-1.5-iq2_xs',backend:'hip',env:{STRATA_PCIE_EVIDENCE_TUNER:'1',STRATA_PCIE_RECHECK:'1'}};
const context={platform:'win32',backend:'hip',gpus:[gpu]};

test('the row reflects and explicitly persists both engine values',()=>{
 const [row]=adaptivePcieRows(config,context);
 assert.equal(row.id,'adaptive_pcie_evidence');assert.equal(row.on,true);
 assert.equal(switchIsOn(row,config.env),true);
 const off=withSwitch(row,config.env,false);
 assert.deepEqual(off,{STRATA_PCIE_EVIDENCE_TUNER:'0',STRATA_PCIE_RECHECK:'1'});
 assert.equal(switchIsOn(row,off),false);
 const on=withSwitch(row,off,true);
 assert.deepEqual(on,config.env);assert.equal(switchIsOn(row,on),true);
 assert.equal(switchIsOn(row,{STRATA_PCIE_EVIDENCE_TUNER:'unexpected'}),false);
});
test('only compatible Flash-Next and Windows HIP cards offer it',()=>{
 for(const name of ['qwen3.8-flash-next-iq3_s','qwen3.8-flash-next-gyro-gyro-s','swift-1.5-iq2_xs'])
  assert.equal(adaptivePcieRows({...config,model_name:name},context).length,1,name);
 for(const name of ['ornith-1.5','qwen3.6-35b','qwen4-35b','inkling-2','hy4-flash'])
  assert.equal(adaptivePcieRows({...config,model_name:name},context).length,0,name);
 assert.equal(adaptivePcieRows(config,{...context,platform:'linux'}).length,0);
 assert.equal(adaptivePcieRows(config,{...context,backend:'cuda'}).length,0);
 assert.equal(adaptivePcieRows(config,{...context,gpus:[]}).length,0);
 assert.equal(adaptivePcieRows(config,{...context,gpus:[{name:'RX 7900',arch:'gfx1100'}]}).length,0);
 assert.equal(adaptivePcieRows(config,{...context,gpus:[gpu,{name:'AMD Radeon RX 7900',vendor:'amd',arch:'gfx1100'}]}).length,0);
});
test('existing switches retain their original default and legacy behavior',()=>{
 const sw={default:'off',env:{STRATA_KVA:'1'},legacy:{STRATA_KVA:'old'}};
 assert.equal(switchIsOn(sw,{}),false);assert.equal(switchIsOn(sw,{STRATA_KVA:'old'}),true);
 assert.deepEqual(withSwitch(sw,{other:'x'},true),{other:'x',STRATA_KVA:'1'});
 assert.deepEqual(withSwitch(sw,{other:'x',STRATA_KVA:'old'},false),{other:'x'});
});

test('model settings save both choices while preserving other flags and credentials', {skip:process.platform!=='win32'}, async()=>{
 const f=nativeFixture();try {
  const path=join(f.repo,'strata-iq2_xs.json'),cfg=JSON.parse(readFileSync(path));
  cfg.model_name='swift-1.5-iq2_xs';cfg.backend='hip';cfg.env.STRATA_PCIE_RECHECK='1';cfg.env.STRATA_PCIE_EVIDENCE_TUNER='1';
  writeFileSync(path,JSON.stringify(cfg)); f.setHardware({ram_gb:64,gpus:[{...gpu,index:0,vram_gb:32,usable:true}]});
  await f.control.refresh(true);
  let original=f.control.settings('iq2_xs'),row=original.speedSwitches.find(s=>s.id==='adaptive_pcie_evidence');
  assert.ok(row);assert.equal(row.on,true);
  f.control.save('iq2_xs',{values:{...original.values,env:withSwitch(row,original.values.env,false)},base:original.values});
  let saved=JSON.parse(readFileSync(path));assert.equal(saved.env.STRATA_PCIE_EVIDENCE_TUNER,'0');assert.equal(saved.env.STRATA_PCIE_RECHECK,'1');assert.equal(saved.env.STRATA_TOKEN,'private');
  original=f.control.settings('iq2_xs');row=original.speedSwitches.find(s=>s.id==='adaptive_pcie_evidence');assert.equal(row.on,false);
  f.control.save('iq2_xs',{values:{...original.values,env:withSwitch(row,original.values.env,true)},base:original.values});
  saved=JSON.parse(readFileSync(path));assert.equal(saved.env.STRATA_PCIE_EVIDENCE_TUNER,'1');assert.equal(saved.env.STRATA_PCIE_RECHECK,'1');
 } finally {await f.cleanup();}
});
