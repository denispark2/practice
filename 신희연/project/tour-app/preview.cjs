// Local preview: execute the production Apps Script recommendation, never save surveys.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),http=require('node:http');
const root=__dirname,context=vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(root,'Code.gs'),'utf8')+'\n'+fs.readFileSync(path.join(root,'Data.gs'),'utf8'),context);
const bridge=`<script>
function LocalRunner(){this.ok=function(){};this.fail=function(e){console.error(e);};}
LocalRunner.prototype.withSuccessHandler=function(fn){this.ok=fn;return this;};
LocalRunner.prototype.withFailureHandler=function(fn){this.fail=fn;return this;};
LocalRunner.prototype.recommendTour=function(a){var self=this;fetch('/api/recommend',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(a)}).then(function(r){if(!r.ok)throw Error('recommendation failed');return r.json();}).then(self.ok).catch(self.fail);};
LocalRunner.prototype.logRecommendation=function(){this.ok('');};
LocalRunner.prototype.saveSurvey=function(){this.fail(Error('Local preview does not save survey responses'));};
window.google={script:{get run(){return new LocalRunner();}}};
</script>`;
http.createServer((req,res)=>{
 const url=new URL(req.url,'http://127.0.0.1');
 if(req.method==='GET'&&url.pathname==='/'){
  const params={remain:url.searchParams.get('remain')||'',companion:url.searchParams.get('with')||''};
  let html=fs.readFileSync(path.join(root,'Index.html'),'utf8').replace('<?!= params ?>',JSON.stringify(params).replace(/</g,'\\u003c')).replace('</head>',bridge+'</head>').replace('<body>','<body><div style="text-align:center;padding:6px;background:#fff0cc;font-size:12px">로컬 확인용 · 설문 저장 안 함</div>');
  res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html);return;
 }
 if(req.method==='POST'&&url.pathname==='/api/recommend'){
  let input='';req.on('data',b=>{input+=b;if(input.length>32768)req.destroy();});req.on('end',()=>{try{const result=context.recommendTour(JSON.parse(input));res.writeHead(200,{'Content-Type':'application/json; charset=utf-8'});res.end(JSON.stringify(result));}catch(e){res.writeHead(400);res.end(JSON.stringify({error:'Invalid recommendation input'}));}});return;
 }
 res.writeHead(404);res.end();
}).listen(Number(process.env.PORT||8772),'127.0.0.1',()=>process.stdout.write('Local production-code preview: http://127.0.0.1:'+(process.env.PORT||8772)+'\n'));
