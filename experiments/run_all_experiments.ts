import hre from 'hardhat';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {deploy,execute,writeCSV,stringify,codeHash} from './scenario_helpers.js';
import type {Op} from './scenario_helpers.js';

const specs=JSON.parse(fs.readFileSync('experiment_design/test_cases.json','utf8'));
const repeats=Number(process.env.EXPERIMENT_REPEATS??3);
if(!Number.isInteger(repeats)||repeats<1||repeats>100)throw Error('EXPERIMENT_REPEATS must be an integer 1..100');
if(specs.length!==53||new Set(specs.map((s:any)=>s.id)).size!==53)throw Error('Expected exactly 53 unique test IDs');
const connection:any=await hre.network.getOrCreate();
const hash=codeHash();const runId=new Date().toISOString().replaceAll(':','-')+'-'+hash.slice(0,8);
const dir=path.join('results','runs',runId);fs.mkdirSync(dir,{recursive:true});
const raw:any[]=[],cases:any[]=[];const metadata:any={run_id:runId,code_hash:hash};
const manifest:any={...metadata,repeats,started_at:new Date().toISOString(),node:process.version,platform:process.platform,hardhat:JSON.parse(fs.readFileSync('node_modules/hardhat/package.json','utf8')).version,solidity:'0.8.34',profile:'default',network:'Hardhat in-process L1',gas_unit:'gas units, not ETH',failure_method:'eth_call preflight (no transaction, no gasUsed)',token_unit:'18-decimal human Token amounts',random_seed:null,deterministic:true,files:{}};
for(const f of ['contracts/ERC20Baseline.sol','contracts/ERC1400Style.sol','contracts/ERC3643Style.sol','experiment_design/test_cases.json','experiment_design/Test_Cases.xlsx','package-lock.json'])manifest.files[f]=createHash('sha256').update(fs.readFileSync(f)).digest('hex');
let group:any=null,groupHealthy=true;
function opFor(c:any,s:any):Op {
  const id=s.id,q=c.q;
  let reason=s.expected_reason?.replace('（自定义错误）','');
  const op:Op={method:'transfer',actor:'alice',args:[c.bob.address,q('10')],expected:s.expected,reason:s.expected==='revert'?reason:undefined,kind:'transfer',from:'alice',to:'bob',amount:q('10')};
  if(['G01','G02','G03'].includes(id)){op.args[1]=q('101');op.amount=q('101');if(id!=='G02')op.reasonArgs=[c.alice.address,q('100'),q('101')];}
  if(['E03','G07','G16','G21'].includes(id)){
    op.method=id==='G21'?'mint':'mintToPartition';op.actor=['G16','G21'].includes(id)?'alice':'owner';op.args=op.method==='mint'?[c.bob.address,q('10')]:[c.alice.address,q('10'),id==='G16'?c.GENERAL:c.ethers.id('BAD')];op.kind='mint';delete op.from;delete op.to;
  }
  if(['F05','F06','G19'].includes(id)){
    op.method='setInvestorStatus';op.actor=id==='G19'?'alice':'owner';op.args=id==='F06'?[c.alice.address,true,true]:id==='G19'?[c.alice.address,true,false]:[c.bob.address,true,false];op.kind='admin';delete op.from;delete op.to;delete op.amount;
  }
  if(['F07','G20'].includes(id)){
    op.method='setLockup';op.actor=id==='G20'?'alice':'owner';op.args=[id==='G20'?c.bob.address:c.alice.address,c.lockTarget];op.kind='admin';delete op.from;delete op.to;delete op.amount;
  }
  if(['G09','G10','G11','G17','G18','G22'].includes(id)){
    op.method='transferFrom';op.actor='operator';op.kind='transferFrom';op.amount=q(id==='G09'?'5':id==='G22'?'6':'10');op.args=[c.alice.address,c.bob.address,op.amount];
  }
  if(id==='G14'){op.to='alice';op.amount=q('5');op.args=[c.alice.address,op.amount];}
  if(id==='G15'){op.to='zero';op.amount=q('1');op.args=[c.ethers.ZeroAddress,op.amount];op.reasonArgs=[c.ethers.ZeroAddress];}
  if(['G16','G19','G20','G21'].includes(id))op.reasonArgs=[c.alice.address];
  return op;
}
async function action(c:any,s:any,op:Op,repeat:number) {
  const row=await execute(c,s,op,{...metadata,repeat});raw.push(row);return row;
}
for(let repeat=1;repeat<=repeats;repeat++){
  group=null;groupHealthy=true;
  for(const s of specs){
    const start=raw.length;
    if(s.readiness==='不支持'){
      cases.push({...metadata,repeat,test_id:s.id,scenario:s.scenario,architecture:s.architecture,expected:'N/A',actual:'N/A',status:'N/A',test_passed:null,operation_count:0,policy_pending:false,reason:s.expected_reason});continue;
    }
    try{
      if(['F02','F03'].includes(s.id)&&!groupHealthy)throw Error('F01/F02 prerequisite failed; sequence blocked');
      const c=['F02','F03'].includes(s.id)?group:await deploy(connection,s.architecture,s.id);
      if(s.id==='F01')group=c;
      if(['F02','F03'].includes(s.id)){
        await action(c,s,{method:'setInvestorStatus',actor:'owner',args:[c.bob.address,s.id==='F03',false],expected:'success',kind:'admin',role:'setup_update',step:'update'},repeat);
      }
      if(['F07','G20'].includes(s.id))c.lockTarget=(await connection.networkHelpers.time.latest())+86400;
      if(s.id==='C02')await connection.networkHelpers.time.setNextBlockTimestamp(c.lockTarget);
      if(s.id==='G13'){
        await action(c,s,{method:'transfer',actor:'alice',args:[c.bob.address,c.q('30')],expected:'success',kind:'transfer',from:'alice',to:'bob',amount:c.q('30'),step:'outbound'},repeat);
        await action(c,s,{method:'approve',actor:'bob',args:[c.operator.address,c.q('10')],expected:'success',kind:'approve',role:'setup_approval',step:'approval'},repeat);
        await action(c,s,{method:'transferFrom',actor:'operator',args:[c.bob.address,c.alice.address,c.q('10')],expected:'success',kind:'transferFrom',from:'bob',to:'alice',amount:c.q('10'),step:'return'},repeat);
      }else{
        const op=opFor(c,s);if(s.id==='C02')op.skipPreflight=true;
        await action(c,s,op,repeat);
      }
      const batch=raw.slice(start),passed=batch.every(x=>x.test_passed),main=batch.filter(x=>x.role==='action');
      const summary:any={...metadata,repeat,test_id:s.id,scenario:s.scenario,architecture:s.architecture,expected:s.expected,actual:main.length===1?main[0].actual:main.map(x=>x.actual).join('+'),status:batch.some(x=>x.actual==='error')?'BLOCKED':passed?'PASS':'FAIL',test_passed:passed,operation_count:batch.length,policy_pending:s.id==='G12',reason:batch.map(x=>x.failure_reason||x.assertion_error).filter(Boolean).join('; ')};
      cases.push(summary);if(['F01','F02','F03'].includes(s.id))groupHealthy=passed;
    }catch(e:any){cases.push({...metadata,repeat,test_id:s.id,scenario:s.scenario,architecture:s.architecture,expected:s.expected,actual:'error',status:'BLOCKED',test_passed:false,operation_count:raw.length-start,policy_pending:s.id==='G12',reason:e.stack??e.message});if(s.scenario==='F')groupHealthy=false;}
  }
  console.log(`Repeat ${repeat}/${repeats}: ${cases.filter(x=>x.repeat===repeat&&x.status==='PASS').length} PASS; ${cases.filter(x=>x.repeat===repeat&&x.status==='N/A').length} N/A`);
}
manifest.completed_at=new Date().toISOString();manifest.counts={case_runs:cases.length,pass:cases.filter(c=>c.status==='PASS').length,fail:cases.filter(c=>c.status==='FAIL').length,blocked:cases.filter(c=>c.status==='BLOCKED').length,not_applicable:cases.filter(c=>c.status==='N/A').length,operations:raw.length};
for(const [name,data] of [['raw_experiment_results',raw],['case_results',cases]] as const){
  fs.writeFileSync(path.join(dir,name+'.json'),stringify(data));writeCSV(path.join(dir,name+'.csv'),data);
  fs.copyFileSync(path.join(dir,name+'.json'),'results/'+name+'.json');fs.copyFileSync(path.join(dir,name+'.csv'),'results/'+name+'.csv');
}
fs.writeFileSync(path.join(dir,'manifest.json'),JSON.stringify(manifest,null,2));fs.copyFileSync(path.join(dir,'manifest.json'),'results/manifest.json');
console.log(JSON.stringify(manifest.counts,null,2));console.log('Results: '+dir);
if(manifest.counts.fail||manifest.counts.blocked)process.exitCode=1;
