// Called inside ego-browser nodejs. The existing task is supplied by the caller.
// No purchase, subscription, limit change, key reissue, paid LLM or OCR is performed.
export async function run(task, base) {
  const fs=await import('node:fs/promises');
  const {spawn}=await import('node:child_process');
  const policy='https://guide.ncloud-docs.com/docs/apihub-overview';
  const pages=await task.pages();
  const consolePage=pages[0] ?? await task.newPage();
  await consolePage.goto('https://console.ncloud.com/naver-api-hub/application');
  await consolePage.waitForFunction(()=>document.body.innerText.includes('당일 사용량')&&/\d\/[\d,]+ 회/.test(document.body.innerText),undefined,{timeout:12000});
  const info=await consolePage.evaluate(()=>{
    const row=[...document.querySelectorAll('tr')].find(e=>e.innerText.includes('블로그'));
    const text=row?row.innerText:'';
    return {application:[...document.querySelectorAll('li')].some(e=>e.textContent.trim().includes('placelist')),usage:[...text.matchAll(/([\d,]+)\s*\/\s*([\d,]+)\s*회/g)].map(m=>({used:Number(m[1].replaceAll(',','')),limit:Number(m[2].replaceAll(',',''))}))};
  });
  if(!info.application||info.usage.length!==2)throw Error('중단: placelist 블로그 검색 계정 한도를 확인 못 함. 검색 호출 없음.');
  const doc=pages.find(p=>p.label!==consolePage.label) ?? await task.newPage();
  await doc.goto(policy);
  await doc.waitForFunction(()=>document.body.innerText.includes('한시적으로 무료로 제공'),undefined,{timeout:12000});
  const statement=await doc.evaluate(()=>document.body.innerText.match(/NAVER API HUB 서비스는 한시적으로 무료로 제공[^\n]*/)?.[0]||'');
  if(!statement)throw Error('중단: 무료 정책을 확인 못 함. 검색 호출 없음.');
  const checked_at=new Date().toISOString();
  const billing={checked_at,free_confirmed:true,additional_payment:false,policy_url:policy,daily_remaining:info.usage[0].limit-info.usage[0].used,monthly_remaining:info.usage[1].limit-info.usage[1].used,source:'NCP console / placelist / NAVER 검색 블로그 / 직접 조회',usage:info.usage};
  if(billing.daily_remaining<20||billing.monthly_remaining<20)throw Error('중단: 무료 한도 잔여량 부족. 검색 호출 없음.');
  const runDir=base+'/runs/'+new Date().toISOString().replaceAll(':','-').replaceAll('.','-');
  await fs.mkdir(runDir,{recursive:true});
  await fs.writeFile(runDir+'/billing-check.json',JSON.stringify(billing,null,2));
  await fs.writeFile(runDir+'/policy-check.json',JSON.stringify({url:policy,statement,checked_at,method:'공식 안내 브라우저 본문 직접 확인'},null,2));
  console.log(JSON.stringify({before_search:{max_calls:20,estimated_krw:0,estimated_ncp_credits:0,usage:info.usage,run_dir:runDir}}));
  // Do not snapshot or print the authentication dialog.
  await consolePage.click('button:text-is("인증 정보")');
  await consolePage.waitForFunction(()=>[...document.querySelectorAll('input[readonly]')].filter(e=>e.value).length===3,undefined,{timeout:10000});
  const credentials=await consolePage.evaluate(()=>{const v=[...document.querySelectorAll('input[readonly]')].map(e=>e.value);return {application:v[0],client_id:v[1],client_secret:v[2]}});
  await consolePage.click('button:text-is("확인")');
  if(credentials.application!=='placelist'||!credentials.client_id||!credentials.client_secret)throw Error('중단: 인증정보 확인 못 함. 키는 출력하지 않음.');
  const result=await new Promise((resolve,reject)=>{
    const child=spawn('python3',[base+'/pipeline.py','collect','--billing',runDir+'/billing-check.json','--policy-evidence',runDir+'/policy-check.json','--credentials-stdin','--run-dir',runDir],{stdio:['pipe','pipe','pipe']});
    let stdout='',stderr='';child.stdout.on('data',b=>{stdout+=b.toString()});child.stderr.on('data',b=>{stderr+=b.toString()});
    child.on('error',()=>reject(Error('로컬 실행기 시작 실패')));
    child.on('close',code=>resolve({code,stdout,stderr,runDir}));
    child.stdin.end(JSON.stringify({client_id:credentials.client_id,client_secret:credentials.client_secret}));
  });
  credentials.client_id='';credentials.client_secret='';
  console.log(JSON.stringify(result));
  return result;
}
