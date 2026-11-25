import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

export const stringify = (v: any) => JSON.stringify(v, (_k, x) => typeof x === 'bigint' ? x.toString() : x);
export function writeCSV(file: string, records: any[], fields?: string[]) {
  fs.mkdirSync(path.dirname(file), {recursive:true});
  const cols = fields ?? [...new Set(records.flatMap(r=>Object.keys(r)))];
  const cell = (v:any) => { const s=v==null?'':typeof v==='object'?stringify(v):String(v); return /[",\r\n]/.test(s)?'"'+s.replaceAll('"','""')+'"':s; };
  fs.writeFileSync(file, '\ufeff'+[cols.join(','),...records.map(r=>cols.map(k=>cell(r[k])).join(','))].join('\n')+'\n');
}
export function codeHash() {
  const files=['contracts/ERC20Baseline.sol','contracts/ERC1400Style.sol','contracts/ERC3643Style.sol','hardhat.config.ts','package.json','package-lock.json','experiment_design/test_cases.json','experiment_design/Evaluation_Metrics.md','experiments/scenario_helpers.ts','experiments/run_all_experiments.ts','experiments/analyze_results.py'];
  return createHash('sha256').update(files.map(f=>f+'\n'+fs.readFileSync(f,'utf8')).join('\n')).digest('hex');
}
export async function deploy(connection:any, architecture:string, id:string) {
  const {ethers}=connection;
  const [owner,alice,bob,operator]=await ethers.getSigners();
  const token:any=await ethers.deployContract(architecture);await token.waitForDeployment();
  const ctx:any={connection,ethers,token,architecture,owner,alice,bob,operator,q:ethers.parseEther,lockTarget:0};
  ctx.GENERAL=ethers.id('GENERAL');ctx.LOCKED=ethers.id('LOCKED');
  const send=async(p:any)=>await (await p).wait();ctx.send=send;
  const empty=['E03','G07','G16','G19','G20','G21','F05'].includes(id);
  if(!empty){
    if(architecture==='ERC3643Style'){
      await send(token.setInvestorStatus(alice.address,true,false));
      await send(token.setInvestorStatus(bob.address,true,false));
      await send(token.mint(alice.address,ctx.q('100')));
    } else if(architecture==='ERC1400Style') {
      let g=100,l=0;
      if(id==='E01'){g=10;l=5;}if(id==='E02'||id==='G22'){g=5;l=10;}
      if(id==='C04'){g=0;l=100;}if(id==='G09'){g=0;l=5;}
      if(['G13','G14'].includes(id)){g=100;l=20;}if(id==='G15'){g=10;l=0;}
      if(g)await send(token.mintToPartition(alice.address,ctx.q(String(g)),ctx.GENERAL));
      if(l)await send(token.mintToPartition(alice.address,ctx.q(String(l)),ctx.LOCKED));
    } else await send(token.mint(alice.address,ctx.q('100')));
  }
  if(id==='G21')await send(token.setInvestorStatus(bob.address,true,false));
  if(['B05','G04','G11'].includes(id))await send(token.setInvestorStatus(bob.address,false,false));
  if(['D01','G05','G17'].includes(id))await send(token.setInvestorStatus(alice.address,true,true));
  if(id==='D02')await send(token.setInvestorStatus(bob.address,true,true));
  if(['C01','C02','F04','G06','G18'].includes(id)){
    ctx.lockTarget=(await connection.networkHelpers.time.latest())+86400;
    await send(token.setLockup(alice.address,ctx.lockTarget));
  }
  if(id==='G12')await send(token.setInvestorStatus(alice.address,false,false));
  if(['G09','G10','G11','G17','G18','G22'].includes(id)){
    const n=id==='G09'?5:id==='G22'?15:10;
    await send(token.connect(alice).approve(operator.address,ctx.q(String(n))));
  }
  return ctx;
}
export async function snapshot(c:any) {
  const s:any={supply:(await c.token.totalSupply()).toString(),accounts:{}};
  for(const key of ['owner','alice','bob','operator','zero']){
    const address=key==='zero'?c.ethers.ZeroAddress:c[key].address;
    const a:any={balance:(await c.token.balanceOf(address)).toString(),allowance:(await c.token.allowance(address,c.operator.address)).toString()};
    if(c.architecture==='ERC1400Style'){
      a.general=(await c.token.balanceOfPartition(c.GENERAL,address)).toString();
      a.locked=(await c.token.balanceOfPartition(c.LOCKED,address)).toString();
    }
    if(c.architecture==='ERC3643Style'){
      a.approved=await c.token.approved(address);a.revoked=await c.token.revoked(address);
      a.lockup=(await c.token.lockupUntil(address)).toString();
    }s.accounts[key]=a;
  }
  return s;
}
function validateState(s:any, architecture:string) {
  if(architecture==='ERC1400Style')for(const [key,a] of Object.entries(s.accounts) as [string,any][])
    assert.equal(BigInt(a.balance),BigInt(a.general)+BigInt(a.locked),`partition invariant: ${key}`);
  assert.equal(Object.values(s.accounts).reduce((v:bigint,a:any)=>v+BigInt(a.balance),0n),BigInt(s.supply),'supply invariant');
}
export type Op = {method:string,actor:string,args:any[],expected:string,reason?:string,reasonArgs?:any[],kind:string,from?:string,to?:string,amount?:bigint,role?:string,step?:string,skipPreflight?:boolean};
function decodedError(e:any, token:any):any {
  const candidates=[e?.data,e?.error?.data,e?.info?.error?.data,e?.cause?.data];
  for(const raw of candidates){
    const data=typeof raw==='string'?raw:raw?.data;
    if(typeof data==='string'&&data.startsWith('0x'))try{
      const p=token.interface.parseError(data);
      if(p)return {name:p.name,reason:p.name==='Error'?String(p.args[0]):p.name,args:[...p.args].map(String)};
    }catch{}
  }
  return {name:'',reason:'',args:[],detail:e?.shortMessage??e?.message??String(e)};
}
export async function execute(c:any, spec:any, op:Op, meta:any) {
  const before=await snapshot(c), bound=c.token.connect(c[op.actor])[op.method];
  validateState(before,c.architecture);
  let actual='error',error:any=null,receipt:any=null,tx:any=null,stage='environment_error',returnValue:any=null;
  if(!op.skipPreflight){
    try{returnValue=await bound.staticCall(...op.args);}catch(e){error=e;}
  }
  if(error){
    const d=decodedError(error,c.token);
    if(d.reason){actual='revert';stage='preflight_rejected';} // Never treat an RPC error as a policy rejection.
  } else {
    try {tx=await bound(...op.args,{gasLimit:1000000n});receipt=await tx.wait();actual=receipt.status===1?'success':'revert';stage='mined';}
    catch(e:any){error=e;receipt=e.receipt??null;if(receipt){actual=receipt.status===0?'revert':'error';stage='mined';}}
  }
  const decoded=error?decodedError(error,c.token):{reason:'',args:[]};
  const after=await snapshot(c), problems:string[]=[];
  try {
    validateState(after,c.architecture);
    assert.equal(actual,op.expected,'transaction outcome');
    if(op.expected==='revert'){
      assert.equal(decoded.reason,op.reason,'revert reason');
      if(op.reasonArgs)assert.deepEqual(decoded.args,op.reasonArgs.map(String),'custom error arguments');
      assert.deepEqual(after,before,'failed operation must preserve token state');
    } else {
      const model=JSON.parse(stringify(before));
      const shift=(who:string,field:string,n:bigint)=>{model.accounts[who][field]=(BigInt(model.accounts[who][field])+n).toString();};
      if(['transfer','transferFrom'].includes(op.kind)){
        if(!op.skipPreflight)assert.equal(returnValue,true,'ERC20 return value');
        shift(op.from!,'balance',-op.amount!);shift(op.to!,'balance',op.amount!);
        if(c.architecture==='ERC1400Style'){shift(op.from!,'general',-op.amount!);shift(op.to!,'general',op.amount!);}
        if(op.kind==='transferFrom')shift(op.from!,'allowance',-op.amount!);
        const events=receipt.logs.map((l:any)=>{try{return c.token.interface.parseLog(l);}catch{return null;}}).filter(Boolean);
        assert(events.some((x:any)=>x.name==='Transfer'&&x.args[0]===c[op.from!].address&&x.args[1]===c[op.to!].address&&x.args[2]===op.amount),'Transfer event');
      } else if(op.method==='approve') model.accounts[op.actor].allowance=op.args[1].toString();
      else if(op.method==='setInvestorStatus'){
        const key=Object.keys(c).find(k=>c[k]?.address===op.args[0])!;
        model.accounts[key].approved=op.args[1];model.accounts[key].revoked=op.args[2];
      } else if(op.method==='setLockup'){
        const key=Object.keys(c).find(k=>c[k]?.address===op.args[0])!;model.accounts[key].lockup=op.args[1].toString();
      }
      assert.deepEqual(after,model,'exact balances/partitions/status/allowances');
      if(spec.id==='C02')assert.equal((await c.ethers.provider.getBlock(receipt.blockNumber)).timestamp,c.lockTarget,'unlock equality boundary');
    }
  }catch(e:any){problems.push(e.message);}
  const row:any={...meta,test_id:spec.id,scenario:spec.scenario,architecture:spec.architecture,step:op.step??'main',role:op.role??'action',operation_type:op.kind,method:op.method,actor:op.actor,sender:op.from?c[op.from].address:c[op.actor].address,receiver:op.to?(op.to==='zero'?c.ethers.ZeroAddress:c[op.to].address):op.args[0]??'',amount:op.amount?c.ethers.formatEther(op.amount):'',expected:op.expected,actual,success:actual==='success',test_passed:problems.length===0,submission_status:stage,gas_used:receipt?.gasUsed?.toString()??null,tx_hash:receipt?.hash??tx?.hash??null,failure_reason:decoded.reason||decoded.detail||'',error_arguments:decoded.args,assertion_error:problems.join('; '),before_state:before,after_state:after,contract_address:await c.token.getAddress(),policy_pending:spec.id==='G12'};
  return row;
}
