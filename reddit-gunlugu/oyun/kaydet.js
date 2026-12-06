// kullanım: node kaydet.js tema sure_sn fps cikti.mp4 [kayit_sn]
const {chromium}=require('playwright'); const {spawn}=require('child_process');
const [tema,sure,fps,cikti,kayit]=[process.argv[2],+process.argv[3],+process.argv[4],process.argv[5],+(process.argv[6]||process.argv[3])];
(async()=>{
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const p=await b.newPage({viewport:{width:1280,height:720}});
 p.on('pageerror',e=>console.log('ERR',e.message));
 await p.goto(`file://${__dirname}/sahne.html?tema=${tema}&sure=${sure}`); await p.waitForFunction('window.hazir');
 const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(fps),'-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-f','mp4',cikti+'.part'],{stdio:['pipe','inherit','inherit']});
 const N=Math.round(kayit*fps); const t0=Date.now();
 for(let i=0;i<N;i++){
   const d=await p.evaluate(t=>{ciz(t); return document.querySelector('canvas').toDataURL('image/jpeg',0.9);}, i/fps);
   if(!ff.stdin.write(Buffer.from(d.split(',')[1],'base64'))) await new Promise(r=>ff.stdin.once('drain',r));
   if(i%30==0) console.log(tema,i,'/',N, ((Date.now()-t0)/(i+1)).toFixed(0),'ms/kare');
 }
 ff.stdin.end(); await new Promise(r=>ff.on('close',r)); await b.close(); require('fs').renameSync(cikti+'.part',cikti); console.log('bitti',cikti,((Date.now()-t0)/1000).toFixed(0),'sn');
})();
