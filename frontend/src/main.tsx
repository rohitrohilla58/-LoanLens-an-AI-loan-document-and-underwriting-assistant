import React from 'react';
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import './style.css';

type Application = {id:string;applicant_name:string;status:string;declared_monthly_income:number;loan_amount:number;property_value:number;monthly_housing_payment:number;monthly_debts:number;monthly_reserves:number;credit_score:number;created_at:string};
const API_KEY = import.meta.env.VITE_API_KEY || 'synthetic-demo-key-change-me';
async function api<T>(path:string,init:RequestInit={}):Promise<T>{
  const headers=new Headers(init.headers); headers.set('X-API-Key',API_KEY);
  if(init.body && !(init.body instanceof FormData)) headers.set('Content-Type','application/json');
  const response=await fetch('/api/v1'+path,{...init,headers});
  const data=await response.json();
  if(!response.ok) throw new Error(data.error?.message || 'Request failed: '+response.status);
  return data as T;
}
const cash=(value:number)=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0}).format(value||0);

function App(){
  const qc=useQueryClient();
  const [selected,setSelected]=React.useState<string|null>(null);
  const [view,setView]=React.useState('applications');
  const [tab,setTab]=React.useState('overview');
  const [search,setSearch]=React.useState('');
  const [creating,setCreating]=React.useState(false);
  const [uploadType,setUploadType]=React.useState('pay_stub');
  const [uploadError,setUploadError]=React.useState('');
  const [question,setQuestion]=React.useState('What are the debt-to-income ratio requirements?');
  const [answer,setAnswer]=React.useState<any>(null);
  const [questionError,setQuestionError]=React.useState('');
  const [form,setForm]=React.useState({applicant_name:'Synthetic Sample',declared_monthly_income:6500,loan_amount:320000,property_value:400000,monthly_debts:350,monthly_housing_payment:1800,credit_score:700,monthly_reserves:9000});
  const [decision,setDecision]=React.useState({decision:'refer',reason:'Manual document review required',decided_by:'Demo reviewer'});
  const list=useQuery({queryKey:['apps',search],queryFn:()=>api<{items:Application[];total:number}>('/applications?q='+encodeURIComponent(search))});
  const detail=useQuery({queryKey:['app',selected],queryFn:()=>api<Application>('/applications/'+selected),enabled:!!selected});
  const resource=useQuery({queryKey:['app-resource',selected,tab],queryFn:()=>api<any>('/applications/'+selected+'/'+tab),enabled:!!selected && ['documents','fields','checks','risk','memo','audit'].includes(tab)});
  const create=useMutation({mutationFn:()=>api<Application>('/applications',{method:'POST',body:JSON.stringify(form)}),onSuccess:app=>{qc.invalidateQueries({queryKey:['apps']});setSelected(app.id);setCreating(false);setTab('overview');}});
  const process=useMutation({mutationFn:()=>api('/applications/'+selected+'/process',{method:'POST'}),onSuccess:()=>{qc.invalidateQueries({queryKey:['app',selected]});qc.invalidateQueries({queryKey:['app-resource',selected]});setTab('overview');}});
  const decide=useMutation({mutationFn:()=>api('/applications/'+selected+'/decision',{method:'POST',body:JSON.stringify(decision)}),onSuccess:()=>{qc.invalidateQueries({queryKey:['app',selected]});qc.invalidateQueries({queryKey:['apps']});}});
  async function upload(file?:File){
    if(!file||!selected)return;setUploadError('');
    const body=new FormData();body.set('file',file);body.set('document_type',uploadType);
    try{await api('/applications/'+selected+'/documents',{method:'POST',body});await qc.invalidateQueries({queryKey:['app-resource',selected]});await qc.invalidateQueries({queryKey:['app',selected]});}
    catch(error){setUploadError(error instanceof Error?error.message:'Upload failed');}
  }
  async function ask(event:React.FormEvent){
    event.preventDefault();setQuestionError('');setAnswer(null);
    try{setAnswer(await api('/guidelines/ask',{method:'POST',body:JSON.stringify({question})}));}
    catch(error){setQuestionError(error instanceof Error?error.message:'Search failed');}
  }
  const tabs=['overview','documents','fields','checks','risk','memo','audit'];
  return <div className="shell">
    <aside className="sidebar"><div className="brand"><span>LL</span><div><b>LoanLens</b><small>Review workspace</small></div></div>
      <nav><button className={view==='applications'?'active':''} onClick={()=>setView('applications')}>▤ Applications</button><button className={view==='guidelines'?'active':''} onClick={()=>setView('guidelines')}>⌕ Guideline assistant</button><button className={view==='metrics'?'active':''} onClick={()=>setView('metrics')}>▥ Workspace metrics</button></nav>
      <div className="side-note">● Offline-first demo<small>Synthetic records only.</small></div>
    </aside>
    <main><header><div><small>LOAN OPERATIONS / WORKSPACE</small><h1>{view==='applications'?'Applications':view==='guidelines'?'Guideline assistant':'Workspace metrics'}</h1></div><span className="demo">SYNTHETIC DEMO</span></header>
    {view==='applications'&&<div className="workspace">
      <section className="panel queue"><div className="queue-head"><div><h2>Application queue</h2><small>{list.data?.total??'—'} records</small></div><button className="primary" onClick={()=>setCreating(!creating)}>＋ New</button></div>
        <input className="search" aria-label="Search applicants" placeholder="Search applicants…" value={search} onChange={e=>setSearch(e.target.value)}/>
        {list.isLoading&&<p className="muted">Loading applications…</p>}{list.isError&&<p className="error">{list.error.message}</p>}
        {list.data?.items.length===0&&<p className="muted empty">No applications yet. Create a synthetic sample to start.</p>}
        <div className="records">{list.data?.items.map(a=><button key={a.id} onClick={()=>{setSelected(a.id);setTab('overview');}} className={'record '+(selected===a.id?'chosen':'')}><span className="avatar">{a.applicant_name[0]?.toUpperCase()}</span><span className="record-name"><b>{a.applicant_name}</b><small>{cash(a.loan_amount)}</small></span><span className={'status '+a.status}>{a.status.replaceAll('_',' ')}</span></button>)}</div>
      </section>
      <section className="detail">
        {creating&&<div className="panel form-panel"><div className="queue-head"><h2>New synthetic application</h2><button className="plain" onClick={()=>setCreating(false)}>×</button></div>
          <form onSubmit={e=>{e.preventDefault();create.mutate();}}><label>Applicant display name<input required value={form.applicant_name} onChange={e=>setForm({...form,applicant_name:e.target.value})}/></label>
            <div className="form-grid">{(['declared_monthly_income','loan_amount','property_value','monthly_housing_payment','monthly_debts','monthly_reserves','credit_score'] as const).map(k=><label key={k}>{k.replaceAll('_',' ')}<input type="number" min="0" value={form[k]} onChange={e=>setForm({...form,[k]:Number(e.target.value)})}/></label>)}</div>
            <button className="primary" disabled={create.isPending}>Create application</button>{create.isError&&<p className="error">{create.error.message}</p>}
          </form></div>}
        {!selected&&!creating&&<div className="panel welcome"><span className="welcome-icon">⌂</span><h2>Select an application</h2><p>Choose a record from the queue or create a synthetic application to begin a review.</p><button className="primary" onClick={()=>setCreating(true)}>Create application</button></div>}
        {selected&&detail.data&&<><div className="panel detail-head"><div><small>APPLICATION / {selected}</small><h2>{detail.data.applicant_name}</h2><span className={'status '+detail.data.status}>{detail.data.status.replaceAll('_',' ')}</span></div><button className="primary" disabled={process.isPending||['approved','referred','declined'].includes(detail.data.status)} onClick={()=>process.mutate()}>{process.isPending?'Processing…':'Run review'}</button></div>
          <div className="tabs" role="tablist">{tabs.map(t=><button key={t} role="tab" aria-selected={tab===t} className={tab===t?'tab-active':''} onClick={()=>setTab(t)}>{t[0].toUpperCase()+t.slice(1)}</button>)}</div>
          {tab==='overview'&&<div className="overview"><Metric label="Declared monthly income" value={cash(detail.data.declared_monthly_income)}/><Metric label="Requested loan" value={cash(detail.data.loan_amount)}/><Metric label="Property value" value={cash(detail.data.property_value)}/><Metric label="Declared credit score" value={String(detail.data.credit_score)}/>
            <div className="panel wide"><h3>Review workflow</h3><p>Upload the three source documents, run the review, inspect extracted values and checks, then record a human decision. Automated output is advisory only.</p><button onClick={()=>setTab('documents')}>Manage documents</button><button onClick={()=>setTab('checks')}>View checks</button></div>
            {detail.data.status==='needs_review'&&<div className="panel wide"><h3>Human decision</h3><form onSubmit={e=>{e.preventDefault();decide.mutate();}}><label>Decision<select value={decision.decision} onChange={e=>setDecision({...decision,decision:e.target.value})}><option value="approve">Approve</option><option value="refer">Refer</option><option value="decline">Decline</option></select></label><label>Reason<textarea required minLength={8} value={decision.reason} onChange={e=>setDecision({...decision,reason:e.target.value})}/></label><label>Reviewer<input required value={decision.decided_by} onChange={e=>setDecision({...decision,decided_by:e.target.value})}/></label><button className="primary" disabled={decide.isPending}>Record human decision</button></form>{decide.isError&&<p className="error">{decide.error.message}</p>}</div>}
          </div>}
          {tab==='documents'&&<div className="panel content"><h3>Source documents</h3><div className="upload"><select aria-label="Document type" value={uploadType} onChange={e=>setUploadType(e.target.value)}><option value="pay_stub">Pay stub</option><option value="bank_statement">Bank statement</option><option value="loan_application_form">Loan application form</option></select><label className="file-button">Choose PDF<input type="file" accept="application/pdf,.pdf" onChange={e=>upload(e.target.files?.[0])}/></label></div>{uploadError&&<p className="error">{uploadError}</p>}<Records data={resource.data}/></div>}
          {tab==='fields'&&<div className="panel content"><h3>Extracted fields</h3><p className="muted">Heuristic and OCR values. Verify against the source PDF.</p><Records data={resource.data}/></div>}
          {tab==='checks'&&<div className="panel content"><h3>Verification and underwriting checks</h3><Records data={resource.data}/></div>}
          {tab==='risk'&&<div className="panel content"><h3>Review-priority indicator</h3><p className="muted">Not a default probability, credit score or lending recommendation.</p><Records data={resource.data}/></div>}
          {tab==='memo'&&<div className="panel content"><h3>Underwriting memo</h3><pre className="memo">{resource.data?.markdown||'Run review to generate the memo.'}</pre></div>}
          {tab==='audit'&&<div className="panel content"><h3>Audit trail</h3><Records data={resource.data}/></div>}
        </>}
        {selected&&detail.isLoading&&<div className="panel content">Loading application…</div>}
      </section>
    </div>}
    {view==='guidelines'&&<section className="panel guide"><small>SOURCE-ATTRIBUTED LOOKUP</small><h2>Ask a guideline question</h2><p className="muted">Extractive answers from a small indexed set of official source summaries. If no source is found, LoanLens abstains.</p><form onSubmit={ask}><input value={question} onChange={e=>setQuestion(e.target.value)} aria-label="Guideline question"/><button className="primary">Ask</button></form>{questionError&&<p className="error">{questionError}</p>}{answer&&<div className="answer"><h3>Answer</h3><p>{answer.answer}</p><h3>Sources</h3>{answer.citations.map((c:any)=><article key={c.section_id}><b>{c.section_id} · {c.title}</b><p>{c.snippet}</p><a href={c.url} target="_blank" rel="noreferrer">Open official guide ↗</a></article>)}</div>}</section>}
    {view==='metrics'&&<Metrics/>}
    <footer>Educational prototype · Synthetic data only · Not for real lending decisions</footer>
    </main>
  </div>;
}
function Metric({label,value}:{label:string;value:string}){return <div className="metric"><small>{label}</small><b>{value}</b></div>}
function Records({data}:{data:any}){if(!data)return <p className="muted">Loading or no data available.</p>;if(data.risk_index!==undefined)return <pre className="memo">{JSON.stringify(data,null,2)}</pre>;if(!data.items?.length)return <p className="muted">No records available yet.</p>;return <div className="record-data">{data.items.map((item:any,i:number)=><pre key={item.id||i}>{JSON.stringify(item,null,2)}</pre>)}</div>}
function Metrics(){const q=useQuery({queryKey:['metrics'],queryFn:()=>api<{applications_by_status:Record<string,number>;documents_total:number}>('/metrics')});return <div className="metrics"><Metric label="Documents uploaded" value={String(q.data?.documents_total??'—')}/>{Object.entries(q.data?.applications_by_status||{}).map(([k,v])=><Metric key={k} label={k.replaceAll('_',' ')} value={String(v)}/>)}</div>}
const client=new QueryClient({defaultOptions:{queries:{retry:1,staleTime:3000}}});
createRoot(document.getElementById('root')!).render(<React.StrictMode><QueryClientProvider client={client}><App/></QueryClientProvider></React.StrictMode>);
