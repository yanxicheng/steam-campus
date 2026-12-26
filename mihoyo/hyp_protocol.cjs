'use strict';
// One connection, one pending request. Only verified, unsigned public HYP manifests.
const http2=require('node:http2');
const tls=require('node:tls');
const crypto=require('node:crypto');
const net=require('node:net');
const fs=require('node:fs');
const {performance}=require('node:perf_hooks');
const config=JSON.parse(fs.readFileSync(0,'utf8'));
const {host,ip,src,path,size,total,n,deadline}=config;
if (!/^autopatchcn\.(hygxbgd|yuanshen|bhsr|juequling)\.com$/.test(host) ||
    !net.isIP(ip) || net.isIP(ip)!==net.isIP(src) ||
    !/^\/[A-Za-z0-9_.\/-]+\/manifests\/[A-Za-z0-9_.\/-]+\/manifest_[A-Za-z0-9_-]+$/.test(path) ||
    path.includes('..') || !(size>10000&&size<=1500000) || !(n>=3&&n<=8) ||
    !Number.isSafeInteger(total)||total<size||total>12000000||
    !Number.isFinite(deadline)||deadline<=Date.now()||deadline>Date.now()+65000) throw Error('scope');
async function run(){
 const timer=setTimeout(()=>{process.stderr.write('timeout');process.exit(3)},9500);
 const socket=tls.connect({host:ip,port:443,localAddress:src,servername:host,
      rejectUnauthorized:true,checkServerIdentity:(_,cert)=>tls.checkServerIdentity(host,cert),
      ALPNProtocols:['h2']});
 await new Promise((resolve,reject)=>{socket.once('secureConnect',resolve);socket.once('error',reject)});
 if(!socket.authorized||socket.alpnProtocol!=='h2')throw Error('no verified HTTP/2');
 const large=config.window==='large';
 const opts={createConnection:()=>socket};
 if(large)opts.settings={initialWindowSize:4*1024*1024};
 const client=http2.connect('https://'+host,opts);
 if(large)client.setLocalWindowSize(8*1024*1024);
 client.on('error',e=>{process.stderr.write(String(e.code||'h2'));process.exit(4)});
 const data=[];
 for(let i=0;i<n;i++){
    const sample=await new Promise((resolve,reject)=>{
       const hash=crypto.createHash('sha256');
       const t0=performance.now();
       const headers={':path':path,':method':'GET','accept-encoding':'identity'};
       if(total>size)headers.range='bytes=0-'+(size-1);
       const req=client.request(headers);
       let bytes=0, first=0;
       req.on('response',h=>{
           if(h[':status']!==(total>size?206:200)||Number(h['content-length'])!==size||
               (total>size&&h['content-range']!=='bytes 0-'+(size-1)+'/'+total)){
               req.close();reject(Error('size/status'));
           }
           first=performance.now();
       });
       req.on('data',b=>{
           bytes+=b.length;
           if(bytes>size){req.close();reject(Error('body overflow'));return}
           hash.update(b);
       });
       req.on('error',reject);
       req.on('end',()=>{
           if(bytes!==size||!first){reject(Error('incomplete'));return}
           resolve({id:req.id,ms:performance.now()-t0,ttfb:first-t0,bytes,sha256:hash.digest('hex')});
       });
       req.end();
    });
    data.push(sample);
 }
 client.close();socket.end();
 clearTimeout(timer);
 console.log(JSON.stringify(data));
}
run().catch(e=>{process.stderr.write(String(e.code||e.message).slice(0,64));process.exit(2)});
