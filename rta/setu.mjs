// SETU Mobile v2 itself handles pairing, delivery, path verification and RNKE receipts.
// All endpoints are disposable. No keys, invitations or safety numbers leave this process.
import assert from 'node:assert/strict';
import {once} from 'node:events';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';

const upstream = p => import(pathToFileURL(resolve(p)).href);
const {createTestRelay} = await upstream('relay/server.ts');
const {mobileApi} = await upstream('client/lib/transport.ts');
const {PairingClient, buildQRPayload, parseQRPayload, pairingAnchor} = await upstream('lib/setu-pq/src/index.ts');
const {mobileVault} = await upstream('lib/setu-pq/src/mobile-vault.ts');
const {messageSteps} = await upstream('lib/setu-pq/src/message-path.ts');
const {anchor,certifyPath} = await upstream('lib/setu-pq/src/curvature.ts');
const {SecurityEventChain} = await upstream('lib/rnke/src/event-chain.ts');
const input = JSON.parse(readFileSync(0,'utf8'));

function storage() {
  const map = new Map();
  return {
    async get(k){return map.get(k) ?? null;},
    async set(k,v){map.set(k,v);},
    async remove(k){map.delete(k);}
  };
}

function verify(evidence, text, chain=new SecurityEventChain()) {
  const {steps,receipt,submission_bytes} = evidence;
  assert.ok(Number.isSafeInteger(submission_bytes) && submission_bytes>0);
  assert.equal(steps[4],anchor('text',text));
  assert.equal(receipt.pathCommitment,certifyPath(steps).commitment);
  assert.equal(receipt.protocolVersion,'SETU-RNKE-v2/EMK-1');
  assert.deepEqual(receipt.closedObligations,
    ['NULL','RECEIVED','INTENDED_RECIPIENT','FRESH','VALID_KEY_EPOCH','DECRYPTABLE','PATH_RECOGNIZED','COMMITTED']);
  assert.equal(receipt.rejectionReason,undefined);
  chain.appendCert(receipt);
  assert.equal(chain.verifyChain(),null);
}

async function pair(api) {
  const posted = [];
  const tapped = {...api, async sendEncryptedMessage(packet) {
    posted.push(Buffer.byteLength(JSON.stringify(packet)));
    return api.sendEncryptedMessage(packet);
  }};
  const phone = () => new PairingClient(mobileVault(storage(),storage()),tapped);
  const a=phone(), b=phone(), left=await a.identity(), right=await b.identity();
  const invite = parseQRPayload(buildQRPayload(right,'RTA'));
  const id=await a.begin(left,invite.p);
  const code=await b.accept(id,right,left);
  assert.equal(await a.complete(id,left,right),code);
  await a.confirm(id,left,right,code);
  await b.confirm(id,right,left,code);
  const pairing=pairingAnchor((await api.getSession(id)).answer);
  const seen = new Set();
  const chains=[new SecurityEventChain(),new SecurityEventChain()];
  return async (text,reverse=false)=>{
    const [src,dst,sender,recipient]=reverse?[b,a,right,left]:[a,b,left,right];
    await src.send(id,sender,recipient,text);
    const inbox=(await api.pollMessages(id,recipient,0)).messages;
    const fresh=inbox.filter(record=>!seen.has(record.id));
    assert.equal(fresh.length,1);
    const opened=await dst.receive(id,recipient,sender,fresh);
    seen.add(fresh[0].id);
    assert.equal(opened.length,1);
    const {record,receipt,text:delivered}=opened[0];
    assert.equal(delivered,text);
    assert.deepEqual(await dst.receive(id,recipient,sender,fresh),[]);
    const header={dh:record.ratchetPub,n:record.msgN,pn:record.pn};
    const steps=messageSteps({pairing,sender,recipient,counter:record.counter,header},delivered);
    const evidence={steps,receipt,submission_bytes:posted.shift()};
    verify(evidence,delivered,chains[Number(reverse)]);
    return {delivered,evidence};
  };
}

async function run() {
  const server=createTestRelay();
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  try {
    const api=mobileApi('http://127.0.0.1:'+server.address().port+'/api');
    const channels=[], batch=[], reports=[];
    for (const cache of input.caches) {
      const channel=await pair(api);
      const received=await channel(input.packet);
      channels.push(channel);
      batch.push({id:input.id,cache,packet:received.delivered});
      reports.push({primary:received.evidence});
    }
    // Receiver gets no source labels, original target or raw baseline.
    const answers=JSON.parse(execFileSync(process.argv[2],['-B','-m','rta.worker'],{
      cwd:fileURLToPath(new URL('../',import.meta.url)),input:JSON.stringify(batch),
      timeout:45000,encoding:'utf8',maxBuffer:2000000
    }));
    for (const [i,channel] of channels.entries()) {
      const response=await channel(answers[i].ack,true);
      reports[i].reply=response.evidence;
      reports[i].ack=response.delivered;
      reports[i].decoded=answers[i].decoded;
    }
    // Independent comparison sessions only after every reconstruction and acknowledgement.
    for (const row of reports) row.baseline=(await (await pair(api))(input.baseline)).evidence;
    return reports;
  } finally {
    server.closeAllConnections();
    await new Promise(done=>server.close(done));
  }
}

// Count actual HTTP bodies at the pinned client's fetch boundary, not a formula
// for ciphertext. The loopback relay sends uncompressed JSON responses.
async function lambdaRun() {
  const server=createTestRelay();
  server.listen(0,'127.0.0.1');
  await once(server,'listening');
  const base='http://127.0.0.1:'+server.address().port+'/api';
  const realFetch=globalThis.fetch;
  let observations=[];
  globalThis.fetch=async (url,init={})=>{
    assert.ok(String(url).startsWith(base+'/'));
    const path=new URL(url).pathname;
    const route=path==='/api/messages'?'send':path.startsWith('/api/messages/poll/')?'poll':'session';
    assert.ok(route!=='session'||path.startsWith('/api/sessions/'));
    const response=await realFetch(url,init);
    assert.equal(response.headers.get('content-encoding'),null);
    observations.push({route,method:init.method??'GET',request:Buffer.byteLength(init.body??''),
      response:(await response.clone().arrayBuffer()).byteLength,status:response.status});
    return response;
  };
  const drain=()=>{const output=observations;observations=[];return output;};
  const receiver=(packet,cache)=>JSON.parse(execFileSync(process.argv[2],['-B','-m','rta.lambda_worker'],{
    cwd:fileURLToPath(new URL('../',import.meta.url)),input:JSON.stringify({packet,cache,id:input.id}),
    timeout:45000,encoding:'utf8',maxBuffer:2000000}));
  try {
    const api=mobileApi(base), rows=[];
    for(const cache of input.caches){
      const row={};
      for(const method of ['lambda','raw','zip']){
        const channel=await pair(api), setup=drain(), messages=[];
        const exchange=async(kind,text,reverse=false)=>{
          const opened=await channel(text,reverse);
          messages.push({kind,evidence:opened.evidence,http:drain()});
          return opened.delivered;
        };
        let reply=receiver(await exchange('data',input.packets[method]),cache);
        if(reply.digest===null){
          assert.equal(method,'lambda');
          assert.equal(await exchange('nack',reply.ack,true),'NACK1:'+input.id+':NEED_FULL');
          reply=receiver(await exchange('fallback',input.packets[input.fallback]),cache);
        }
        assert.ok(reply.digest);
        assert.equal(await exchange('ack',reply.ack,true),'ACK1:'+input.id+':'+reply.digest);
        row[method]={setup,messages};
      }
      rows.push(row);
    }
    return rows;
  } finally {
    globalThis.fetch=realFetch;
    server.closeAllConnections();
    await new Promise(done=>server.close(done));
  }
}

if(input.action==='lambda-send'){
  process.stdout.write(JSON.stringify(await lambdaRun()));
}else if(input.action==='lambda-verify'){
  assert.equal(input.rows.length,input.texts.length);
  for(const [i,row] of input.rows.entries()){
    for(const method of ['lambda','raw','zip']){
      const messages=row[method].messages, texts=input.texts[i][method];
      assert.equal(messages.length,texts.length);
      const chains=[new SecurityEventChain(),new SecurityEventChain()];
      for(const [j,msg] of messages.entries())verify(msg.evidence,texts[j],chains[j%2]);
    }
  }
  process.stdout.write('true');
}else if (input.action === 'verify') {
  for (const row of input.rows) {
    verify(row.primary,input.packet);
    verify(row.reply,row.ack);
    verify(row.baseline,input.baseline);
    assert.equal(row.primary.steps[0],row.reply.steps[0]);
  }
  process.stdout.write('true');
} else {
  assert.equal(input.action,'send');
  process.stdout.write(JSON.stringify(await run()));
}
