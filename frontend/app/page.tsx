"use client";
import { useEffect, useState, type FormEvent } from "react";
import { ArrowUp, ArrowUpRight, BookOpen, Check, ChevronRight, CircleHelp, FileText, History, LayoutDashboard, LogOut, MessageSquare, Plus, Search, Settings, ShieldCheck, Sparkles, Upload, Workflow } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

type User = {email:string; role:string};
type Citation = {title:string; version:number; section:string; excerpt:string; url:string; effective_date:string; page:number|null};
type Answer = {answer:string; citations:Citation[]; status:string; conversation_id:string; message_id:string};
type Policy = {id:string; title:string; version_id:string; version:number; status:string; indexed:boolean; effective_date:string; jurisdiction:string};
type Job = {id:string; status:string; chunks:number; duration_ms:number; error:string|null};
type Run = {id:string; created_at:string; metrics:Record<string,number>};
type Conversation = {id:string; created_at:string};
const sections = ["Assistant", "Policy library", "Conversations", "Policy management", "Evaluations", "Data pipelines", "Administration"];
const icons = [MessageSquare, BookOpen, History, FileText, LayoutDashboard, Workflow, Settings];

export default function Home() {
  const [token,setToken] = useState(""); const [user,setUser] = useState<User|null>(null);
  const [email,setEmail] = useState("employee@meridian.example"); const [password,setPassword] = useState("");
  const [section,setSection] = useState("Assistant"); const [question,setQuestion] = useState("");
  const [answers,setAnswers] = useState<{question:string; response:Answer}[]>([]);
  const [conversation,setConversation] = useState<string|undefined>(); const [busy,setBusy] = useState(false);
  const [error,setError] = useState(""); const [notice,setNotice] = useState("");
  const [policies,setPolicies] = useState<Policy[]>([]); const [jobs,setJobs] = useState<Job[]>([]);
  const [runs,setRuns] = useState<Run[]>([]); const [conversations,setConversations] = useState<Conversation[]>([]);
  const [adminData,setAdminData] = useState<unknown[]>([]); const [search,setSearch] = useState("");
  const [source,setSource] = useState<Citation|null>(null);

  async function api(path:string, init:RequestInit = {}, auth = token) {
    const headers = new Headers(init.headers);
    if(auth) headers.set("Authorization", `Bearer ${auth}`);
    if(init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
    const response = await fetch(`/api/v1${path}`, {...init, headers});
    if(!response.ok) {
      if(response.status === 401) { setUser(null); setToken(""); }
      const body = await response.json().catch(()=>({detail:"Request failed"}));
      throw new Error(typeof body.detail === "string" ? body.detail : "Please check the supplied information.");
    }
    return response.json();
  }
  async function login(event:FormEvent) {
    event.preventDefault(); setBusy(true); setError("");
    try { const result = await api("/auth/login", {method:"POST",body:JSON.stringify({email,password})});
      setToken(result.access_token); setUser(await api("/auth/me",{},result.access_token)); setPassword("");
    } catch(e) {setError((e as Error).message);} finally {setBusy(false);}
  }
  async function load() {
    try {
      if(section === "Policy library" || section === "Policy management") setPolicies(await api(section === "Policy library" ? "/policies" : "/admin/policies"));
      if(section === "Data pipelines") setJobs(await api("/pipelines/jobs"));
      if(section === "Evaluations") setRuns(await api("/evaluations/results"));
      if(section === "Conversations") setConversations(await api("/conversations"));
      if(section === "Administration") setAdminData(await api("/admin/users"));
    } catch(e) {setError((e as Error).message);}
  }
  useEffect(()=>{ if(user) void load(); },[section,user]); // Session stays in memory.
  async function ask(text = question) {
    if(!text.trim() || busy) return; setBusy(true); setError(""); setQuestion("");
    try { const result:Answer = await api("/chat", {method:"POST", body:JSON.stringify({question:text, conversation_id:conversation})});
      setAnswers(old=>[...old,{question:text,response:result}]); setConversation(result.conversation_id);
    } catch(e) {setError((e as Error).message);} finally {setBusy(false);}
  }
  async function action(path:string) {
    setBusy(true); setError(""); try {await api(path,{method:"POST"}); await load(); setNotice("Completed successfully.");}
    catch(e) {setError((e as Error).message);} finally {setBusy(false);}
  }
  async function upload(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); const form = event.currentTarget; setBusy(true); setError("");
    try {await api("/policies/upload",{method:"POST",body:new FormData(form)}); form.reset(); await load(); setNotice("Uploaded as a draft. Approve and index it to publish.");}
    catch(e) {setError((e as Error).message);} finally {setBusy(false);}
  }
  async function openDocument(citation:Citation) {
    try { const result = await fetch(citation.url,{headers:{Authorization:`Bearer ${token}`}});
      if(!result.ok) throw new Error("This source is no longer available to your account.");
      const url = URL.createObjectURL(await result.blob()); const link=document.createElement("a");
      link.href=url; link.download=citation.title; link.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
    } catch(e) {setError((e as Error).message);}
  }
  if(!user) return <main className="login"><div className="login-art"><div className="brand"><span className="brand-mark">m</span> meridian<span className="brand-dot">.</span></div><div><p className="eyebrow">PEOPLE, AT THE CENTRE</p><h1>A little clarity.<br/>A better workday.</h1><p>Your policies, benefits, and workplace questions.<br/>All in one thoughtful space.</p></div><small>MERIDIAN FINANCIAL TECHNOLOGIES · FICTIONAL DEMONSTRATION</small></div><form className="login-form" onSubmit={login}><span className="mini-icon"><Sparkles size={24}/></span><h2>Welcome to PeopleOps</h2><p>Sign in to your workplace knowledge assistant.</p><label>Work email<input type="email" required value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Password<input type="password" required value={password} onChange={e=>setPassword(e.target.value)} autoComplete="current-password"/></label>{error && <p role="alert" className="error">{error}</p>}<button className="primary" disabled={busy}>{busy ? "Signing in…" : "Sign in"}<ArrowUpRight size={17}/></button><small>Use a synthetic account and the password set during local setup.</small><div className="secure"><ShieldCheck size={16}/> Your access is scoped to your role and region.</div></form></main>;
  return <div className="shell"><aside className="sidebar"><div className="brand"><span className="brand-mark">m</span> meridian<span className="brand-dot">.</span></div><div className="workspace"><span className="workspace-icon">P</span><div>PeopleOps AI<small>Your workplace companion</small></div><ChevronRight size={15}/></div><p className="nav-label">WORKSPACE</p><nav>{sections.map((name,i)=>{if(i>=3 && user.role==="employee")return null;if(i===6 && user.role!=="system_admin")return null;const Icon=icons[i];return <button key={name} className={section===name?"nav-item active":"nav-item"} onClick={()=>{setSection(name);setError("");setNotice("");}}><Icon size={18}/>{name}{name==="Assistant" && <span className="new-tag">AI</span>}</button>;})}</nav><div className="sidebar-bottom"><div className="help-card"><CircleHelp size={20}/><strong>People are here to help</strong><p>For personal or sensitive matters, reach your HR team through the employee portal.</p></div><div className="profile"><span className="avatar">{user.role==="employee"?"EM":"HR"}</span><div>{user.role.replaceAll("_"," ")}<small>Meridian workspace</small></div><button aria-label="Sign out" onClick={async()=>{try{await api("/auth/logout",{method:"POST"});}finally{setUser(null);setToken("");setAnswers([]);setConversation(undefined);}}}><LogOut size={17}/></button></div></div></aside>
    <main className="main"><header><div>Workspace <ChevronRight size={14}/><strong>{section}</strong></div><span className="demo"><span/> Fictional company · Demo environment</span></header><div className="content"><div className="page-heading"><div><p className="eyebrow">YOUR PEOPLE. YOUR POLICIES.</p><h1>{section==="Assistant"?"A clearer way to work.":section}</h1><p>{section==="Assistant"?"Answers you can trace. Guidance you can trust.":"Connected to your Meridian workspace."}</p></div>{section==="Assistant" && <button className="secondary" onClick={()=>{setAnswers([]);setConversation(undefined);}}><Plus size={16}/> New conversation</button>}</div>
    {error && <div role="alert" className="error">{error}</div>}{notice && <div role="status" className="notice">{notice}</div>}
    {section==="Assistant" && <><div className="assistant-grid"><div className="chat-panel"><div className="panel-title"><span className="mini-icon"><Sparkles size={18}/></span><div><strong>PeopleOps assistant</strong><small>Grounded in your approved policies</small></div><span className="ready"><span/> Ready to help</span></div><div className="chat-content">{answers.length===0?<><div className="welcome-symbol"><Sparkles size={30}/></div><h2>What&apos;s on your mind?</h2><p>From your next day off to your next big step,<br/>let&apos;s find the information you need.</p><div className="suggestions">{[["Time to recharge","What is my annual vacation entitlement?"],["Benefits, made clear","When am I eligible for employee benefits?"],["Your leave balance","What is my remaining vacation balance?"],["A new beginning","What is the employee onboarding checklist?"]].map(([title,q])=><button disabled={busy} key={title} onClick={()=>ask(q)}><span>{title}<small>{q}</small></span><ArrowUpRight size={18}/></button>)}</div></>:answers.map((item,i)=><div className="exchange" key={i}><div className="question">{item.question}</div><div className="answer"><span className="answer-label"><Sparkles size={15}/> PEOPLEOPS</span><p>{item.response.answer}</p><div className="citations">{item.response.citations.map((c,j)=><button key={j} onClick={()=>setSource(c)}><FileText size={13}/>[{j+1}] {c.title} · v{c.version}</button>)}</div><div className="feedback">Was this helpful? <button onClick={async()=>{try{await api("/feedback",{method:"POST",body:JSON.stringify({message_id:item.response.message_id,helpful:true})});setNotice("Thank you. Your feedback was saved.");}catch(e){setError((e as Error).message);}}}>Yes</button><button onClick={async()=>{try{await api("/feedback",{method:"POST",body:JSON.stringify({message_id:item.response.message_id,helpful:false})});setNotice("Thank you. Your feedback was saved.");}catch(e){setError((e as Error).message);}}}>No</button></div></div></div>)}{busy && <p role="status">Finding your approved sources…</p>}</div><form className="composer" onSubmit={e=>{e.preventDefault();void ask();}}><input aria-label="Ask a workplace question" placeholder="Ask a question about your workplace…" value={question} onChange={e=>setQuestion(e.target.value)} maxLength={2000}/><button aria-label="Send question" disabled={busy || !question.trim()}><ArrowUp size={20}/></button></form><p className="chat-disclaimer"><ShieldCheck size={13}/> Based on approved sources. Contact HR for individual advice.</p></div><aside className="context-rail"><div className="rail-card green"><span className="eyebrow">BUILT AROUND YOU</span><h3>Workplace knowledge.<br/>Without the guesswork.</h3><p>Get answers from the policies that apply to your role and location.</p><div className="orb"><BookOpen size={42}/></div></div><div className="rail-card"><h3>Every answer has a source.</h3>{["Approved company policies","Verifiable source citations","Access scoped to you"].map(t=><p className="check-row" key={t}><Check size={15}/>{t}</p>)}<button className="text-button" onClick={()=>setSection("Policy library")}>Explore the policy library <ArrowUpRight size={15}/></button></div><div className="rail-note"><ShieldCheck size={18}/><p>This workspace uses synthetic employee data and fictional policies.</p></div></aside></div></>}
    {(section==="Policy library" || section==="Policy management") && <><div className="search"><Search size={18}/><input aria-label="Search policies" placeholder="Find a policy…" value={search} onChange={e=>setSearch(e.target.value)}/></div>{section==="Policy management" && <form className="upload-form" onSubmit={upload}><h3><Upload size={18}/> Add a policy version</h3><input name="title" placeholder="Policy title" required/><input name="policy_id" placeholder="Existing policy ID (optional)"/><input name="effective_date" type="date" required/><select name="jurisdiction"><option>ALL</option><option>CA-ON</option><option>CA-BC</option><option>CA-QC</option><option>UK</option><option>US-NY</option></select><input aria-label="Policy file" name="file" type="file" accept=".pdf,.docx,.md,.txt,.csv,.json" required/><button disabled={busy} className="primary">Upload draft</button></form>}<div className="policy-grid">{policies.filter(p=>p.title.toLowerCase().includes(search.toLowerCase())).map(p=><article className="policy-card" key={p.version_id}><FileText size={24}/><span className="pill">{p.status}</span><h3>{p.title}</h3><p>{p.id} · Version {p.version}</p><small>Effective {p.effective_date} · {p.jurisdiction}</small>{section==="Policy management"?<div className="card-actions">{p.status==="draft" && <button onClick={()=>action(`/policies/${p.id}/approve?version_id=${p.version_id}`)} disabled={busy}>Approve</button>}{p.status==="approved" && !p.indexed && <button disabled={busy} onClick={()=>action(`/pipelines/ingest?version_id=${p.version_id}`)}>Index</button>}{p.status==="approved" && <button disabled={busy} onClick={()=>action(`/policies/${p.id}/archive?version_id=${p.version_id}`)}>Archive</button>}</div>:<button className="text-button" onClick={async()=>{try{const d=await api(`/policies/${p.id}`);setSource({title:p.title,version:p.version,section:"Policy",excerpt:d.content.join("\n\n"),effective_date:p.effective_date,page:null,url:`/api/v1/policies/${p.id}/document?version_id=${p.version_id}`});}catch(e){setError((e as Error).message);}}}>Read policy <ArrowUpRight size={14}/></button>}</article>)}</div></>}
    {section==="Conversations" && <div className="list">{conversations.length===0 && <p>No conversations yet. Start with a workplace question.</p>}{conversations.map(c=><article key={c.id}><MessageSquare size={20}/><span>{new Date(c.created_at).toLocaleString()}</span><button onClick={async()=>{try{const messages=await api(`/conversations/${c.id}`);setAnswers(messages.map((m:{question:string;response:Answer;id:string})=>({question:m.question,response:{...m.response,message_id:m.id}})));setConversation(c.id);setSection("Assistant");}catch(e){setError((e as Error).message);}}}>Open</button><button onClick={async()=>{try{await api(`/conversations/${c.id}`,{method:"DELETE"});await load();}catch(e){setError((e as Error).message);}}}>Delete</button></article>)}</div>}
    {section==="Evaluations" && <><button className="primary" disabled={busy} onClick={()=>action("/evaluations/run")}>{busy?"Running evaluation…":"Run benchmark"}</button><p className="muted">Measured results from the deterministic synthetic benchmark. No live model quality claim.</p>{runs.length===0?<div className="empty">No evaluation runs yet. Run a benchmark to collect measurements.</div>:<><div className="metrics">{Object.entries(runs[0].metrics).filter(([,v])=>typeof v==="number").map(([k,v])=><div key={k}><small>{k.replaceAll("_"," ")}</small><strong>{v.toFixed(3)}</strong></div>)}</div><div className="chart"><ResponsiveContainer width="100%" height={240}><BarChart data={runs.map((r,i)=>({name:`Run ${runs.length-i}`,recall:r.metrics.recall_at_5}))}><XAxis dataKey="name"/><YAxis domain={[0,1]}/><Tooltip/><Bar dataKey="recall" fill="#36775d" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div></>}</>}
    {section==="Data pipelines" && <div className="table-wrap"><table><thead><tr><th>Job</th><th>Status</th><th>Chunks</th><th>Duration</th><th>Details</th></tr></thead><tbody>{jobs.map(j=><tr key={j.id}><td>{j.id.slice(0,8)}</td><td><span className="pill">{j.status}</span></td><td>{j.chunks}</td><td>{j.duration_ms.toFixed(1)} ms</td><td>{j.error || "—"}</td></tr>)}</tbody></table></div>}
    {section==="Administration" && <><h3>Workspace users</h3><pre className="admin-data">{JSON.stringify(adminData,null,2)}</pre><button className="secondary" onClick={async()=>{try{setAdminData(await api("/admin/audit"));}catch(e){setError((e as Error).message);}}}>View audit log</button></>}
    <footer><span>PeopleOps AI</span><span>Thoughtful answers. Informed people.</span><span><ShieldCheck size={13}/> Meridian workspace</span></footer></div></main>
    {source && <div className="modal-backdrop" onClick={()=>setSource(null)}><section className="source-modal" role="dialog" aria-modal="true" aria-label="Policy source" onClick={e=>e.stopPropagation()}><button className="close" onClick={()=>setSource(null)}>Close</button><FileText size={28}/><h2>{source.title}</h2><p>Version {source.version} · Effective {source.effective_date}{source.page?` · Page ${source.page}`:""}</p><h3>{source.section}</h3><pre>{source.excerpt}</pre><button className="primary" onClick={()=>openDocument(source)}>Download original document <ArrowUpRight size={16}/></button></section></div>}
  </div>;
}
