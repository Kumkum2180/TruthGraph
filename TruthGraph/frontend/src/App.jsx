import React, {useMemo, useState} from "react";
import {Upload, FileText, GitBranch, AlertTriangle, Search, ShieldCheck, Network, RefreshCw, Download, ChevronRight} from "lucide-react";

const API = "http://127.0.0.1:8000";
export default function App(){
  const [data,setData]=useState(null), [selected,setSelected]=useState(null);
  const [busy,setBusy]=useState(false), [error,setError]=useState(""), [files,setFiles]=useState([]);
  const [query,setQuery]=useState("");
  async function analyze(uploaded){
    setBusy(true);setError("");
    try{
      let result;
      if(uploaded){
        const fd=new FormData(); uploaded.forEach(f=>fd.append("files",f));
        const r=await fetch(`${API}/api/analyze`,{method:"POST",body:fd});
        if(!r.ok) throw new Error((await r.json()).detail || "Analysis failed");
        result=await r.json();
      } else {
        const r=await fetch(`${API}/api/sample`); if(!r.ok) throw new Error("Could not load sample");
        result=await r.json();
      }
      setData(result);setSelected(result.contradictions[0]?.id || null);
    }catch(e){setError(e.message+" — Is the backend running on port 8000?");}
    finally{setBusy(false);}
  }
  const filtered=useMemo(()=> (data?.contradictions||[]).filter(x=>
    (x.claim_a.text+x.claim_b.text+x.reason+x.claim_a.document+x.claim_b.document).toLowerCase().includes(query.toLowerCase())
  ),[data,query]);
  const active=filtered.find(x=>x.id===selected)||filtered[0];
  function exportReport(){
    if(!data)return;
    const lines=["TRUTHGRAPH — CONTRADICTION REPORT","",`Documents: ${data.summary.documents}`,`Claims: ${data.summary.claims}`,`Contradictions: ${data.summary.contradictions}`,""];
    data.contradictions.forEach((x,i)=>lines.push(`${i+1}. ${x.reason} [${x.severity}; heuristic score ${x.confidence}]`,`${x.claim_a.document} (${x.claim_a.location}): ${x.claim_a.text}`,`${x.claim_b.document} (${x.claim_b.location}): ${x.claim_b.text}`,""));
    const blob=new Blob([lines.join("\n")],{type:"text/plain"}),url=URL.createObjectURL(blob),a=document.createElement("a");
    a.href=url;a.download="TruthGraph_Report.txt";a.click();URL.revokeObjectURL(url);
  }
  return <div className="app">
    <aside className="sidebar">
      <div className="brand"><div className="brand-icon"><Network size={22}/></div><div><b>TruthGraph</b><small>DOCUMENT INTELLIGENCE</small></div></div>
      <div className="side-label">WORKSPACE</div><div className="nav active"><GitBranch size={17}/> Contradiction analysis</div>
      <div className="nav"><FileText size={17}/> Claim explorer</div><div className="nav"><Network size={17}/> Knowledge graph</div>
      <div className="side-bottom"><ShieldCheck size={17}/><span>Evidence-first AI<br/><small>Every flag links to its source</small></span></div>
    </aside>
    <main className="main">
      <header><div><div className="eyebrow">AI RESEARCH WORKSPACE / OVERVIEW</div><h1>Evidence intelligence</h1><p>Discover conflicting claims across documents. Trace every finding to its source.</p></div>
      <button className="outline" onClick={()=>analyze(null)} disabled={busy}><RefreshCw size={15}/> Load demo</button></header>
      <section className="upload-panel">
        <div className="upload-copy"><div className="upload-icon"><Upload size={21}/></div><div><h3>Analyze your documents</h3><p>Upload at least two PDF, DOCX or TXT files (max 15 MB each).</p></div></div>
        <label className="upload-button">{busy?"Analyzing…":"Choose documents"}<input type="file" multiple accept=".pdf,.docx,.txt" onChange={e=>{setFiles([...e.target.files]);}}/></label>
        <div className="upload-bottom"><span>{files.length?files.map(f=>f.name).join(" · "):"No files selected"}</span><button className="primary" disabled={busy||files.length<2} onClick={()=>analyze(files)}>{busy?"Processing…":"Run analysis"} <ChevronRight size={16}/></button></div>
        {error&&<div className="error">{error}</div>}
      </section>
      {data&&<>
        <section className="metrics">
          <Metric icon={<FileText/>} label="Documents analyzed" value={data.summary.documents}/>
          <Metric icon={<GitBranch/>} label="Claims extracted" value={data.summary.claims}/>
          <Metric icon={<AlertTriangle/>} label="Contradictions found" value={data.summary.contradictions} alert/>
          <Metric icon={<Network/>} label="Related claim pairs" value={data.summary.related_pairs}/>
        </section>
        {data.summary.needs_ocr>0&&<div className="notice">Some pages contain no extractable text. Scanned pages may require OCR.</div>}
        <section className="content-grid">
          <div className="panel findings">
            <div className="panel-head"><div><h2>Detected contradictions</h2><p>Conflicting claims from different sources</p></div><span className="count">{filtered.length} findings</span></div>
            <div className="search"><Search size={16}/><input placeholder="Search claims or sources…" value={query} onChange={e=>setQuery(e.target.value)}/></div>
            {filtered.length===0?<div className="empty"><ShieldCheck size={28}/><b>No contradictions in this view</b><span>Try the demo or upload documents with conflicting claims.</span></div>:
              filtered.map(x=><button key={x.id} className={`finding ${active?.id===x.id?"chosen":""}`} onClick={()=>setSelected(x.id)}>
                <div className="finding-top"><span className="severity"><i/> {x.severity} conflict</span><span className="score">{Math.round(x.confidence*100)}% heuristic score</span></div>
                <b>{x.reason}</b><p>{x.claim_a.text}</p><p>{x.claim_b.text}</p>
                <small>{x.claim_a.document} ↔ {x.claim_b.document}</small>
              </button>)}
          </div>
          <div className="panel evidence">
            <div className="panel-head"><div><h2>Evidence trace</h2><p>Source-level explanation</p></div><button className="icon-btn" onClick={exportReport} title="Export report"><Download size={17}/></button></div>
            {active?<><div className="reason-box"><AlertTriangle size={17}/><div><b>Why this was flagged</b><span>{active.reason}</span></div></div>
              <Evidence title="SOURCE A" claim={active.claim_a}/>
              <div className="versus">CONFLICTS WITH</div>
              <Evidence title="SOURCE B" claim={active.claim_b}/>
              <div className="scorebox"><span>Similarity</span><b>{Math.round(active.similarity*100)}%</b><span>Heuristic confidence</span><b>{Math.round(active.confidence*100)}%</b></div>
              <small className="disclaimer">Scores are heuristic indicators, not calibrated probabilities. Verify the original source before relying on a finding.</small>
            </>:<div className="empty">Select a finding to inspect its evidence.</div>}
          </div>
        </section>
        <Graph data={data.graph}/>
        <section className="panel docs"><div className="panel-head"><div><h2>Source documents</h2><p>Files included in this analysis</p></div></div>
          {data.documents.map(d=><div className="doc-row" key={d.id}><FileText size={18}/><b>{d.name}</b><span>{d.pages} pages</span></div>)}
        </section>
      </>}
      {!data&&<div className="welcome"><div className="welcome-art"><Network size={42}/></div><h2>Your evidence workspace is ready</h2><p>Load the built-in demo to explore a sample analysis, or upload your own documents to begin.</p><button className="primary" onClick={()=>analyze(null)} disabled={busy}>Explore sample analysis <ChevronRight size={16}/></button></div>}
      <footer>TRUTHGRAPH MVP · Explainable baseline · Verify findings against original documents</footer>
    </main>
  </div>
}
function Metric({icon,label,value,alert}){return <div className="metric"><div className={`metric-icon ${alert?"red":""}`}>{icon}</div><div><span>{label}</span><b>{value}</b></div></div>}
function Evidence({title,claim}){return <div className="evidence-card"><div className="source-label">{title}<span>{claim.document}</span></div><p>“{claim.text}”</p><small><FileText size={13}/> {claim.location}</small></div>}
function Graph({data}){
 const [show,setShow]=useState(true);
 const nodes=data.nodes.slice(0,30);
 return <section className="panel graph-panel"><div className="panel-head"><div><h2>Claim relationship graph</h2><p>Nodes represent extracted claims; red links indicate detected contradictions.</p></div><button className="outline small" onClick={()=>setShow(!show)}>{show?"Hide graph":"Show graph"}</button></div>
 {show&&<div className="graph-wrap"><div className="graph-legend"><span><i className="blue-dot"/> Claim</span><span><i className="red-dot"/> Contradiction</span></div>
 <div className="graph-nodes">{nodes.map((n,i)=><div className="graph-node" key={n.id}><span>{n.id}</span><b>{n.label}</b><small>{n.document}</small></div>)}</div>
 <div className="graph-edges">{data.edges.filter(e=>e.type==="contradiction").map((e,i)=><span key={i}>{e.from} <b>⟷ CONTRADICTS ⟷</b> {e.to}</span>)}</div>
 </div>}</section>
}
