"use strict";
const $ = id => document.getElementById(id);
const el = (tag, cls, value) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (value !== undefined) n.textContent = String(value);
  return n;
};
const amount = n => Number.isFinite(Number(n)) ? new Intl.NumberFormat("en-PK", {minimumFractionDigits:2,maximumFractionDigits:2}).format(Number(n)) : "—";
const integer = n => Number.isFinite(Number(n)) ? new Intl.NumberFormat("en-PK", {maximumFractionDigits:0}).format(Number(n)) : "—";
const displayDate = date => new Date(date + "T12:00:00").toLocaleDateString("en-GB",{day:"numeric",month:"short",year:"numeric"});
const text = (id, value) => $(id).textContent = value ?? "—";
let snapshot = null, page = "overview", asking = false, lastTrace = [], loadingDashboard = false;
// Hold only completed, recent conversation exchanges in this browser tab.
// New chat clears the transcript and the context sent to the model.
let chatHistory = [];
const MAX_CONTEXT_TURNS = 6;
const clipContext = (value, limit) => {
  const chars = Array.from(String(value));
  if (chars.length <= limit) return chars.join("");
  const marker = "\n[… context truncated …]\n";
  const keep = limit - Array.from(marker).length;
  const first = Math.floor(keep * 0.65);
  return chars.slice(0, first).join("") + marker + chars.slice(-(keep-first)).join("");
};
function contextForRequest() {
  return chatHistory.slice(-MAX_CONTEXT_TURNS).map(turn => ({
    question: clipContext(turn.question, 1000),
    answer: clipContext(turn.answer, 1800)
  }));
}
let currentReport=null, salesBusy=false, reportInitialized=false;
const pageNames = {overview:"Overview",inventory:"Inventory",sales:"Sales",assistant:"AI assistant"};
const prefersDark=()=>document.documentElement.dataset.theme==="dark";
function chartColors(){
  return prefersDark()?{label:"#aeb1a2",grid:"#3e4239",line:"#b0bd82",paper:"#242622",fill:"rgba(176,189,130,.24)",fade:"rgba(176,189,130,.025)"}:
  {label:"#88877b",grid:"#e7e6de",line:"#838b50",paper:"#fffefa",fill:"rgba(143,151,96,.28)",fade:"rgba(143,151,96,.025)"};
}
function applyTheme(dark){
  document.documentElement.dataset.theme=dark?"dark":"light";
  try{localStorage.setItem("retailmcp-theme",dark?"dark":"light")}catch{}
  const button=$("theme-toggle");
  button.textContent=dark?"☀":"☾";
  button.title=dark?"Switch to light mode":"Switch to dark mode";
  button.setAttribute("aria-label",button.title);
  button.setAttribute("aria-pressed",String(dark));
  requestAnimationFrame(()=>{drawChart();drawReportChart()});
}
function initialTheme(){
  let saved;try{saved=localStorage.getItem("retailmcp-theme")}catch{}
  applyTheme(saved==="dark");
}
function setRail(compact){
  document.documentElement.dataset.rail=compact?"compact":"expanded";
  try{localStorage.setItem("retailmcp-rail",compact?"compact":"expanded")}catch{}
  const button=$("rail-toggle");
  button.title=compact?"Expand sidebar":"Collapse sidebar";
  button.setAttribute("aria-label",button.title);
  button.setAttribute("aria-expanded",String(!compact));
  requestAnimationFrame(()=>{drawChart();drawReportChart()});
}
function initialRail(){
  let saved;try{saved=localStorage.getItem("retailmcp-rail")}catch{}
  setRail(saved==="compact");
}
function ledgerAvatar(){
  const avatar=el("span","response-avatar"),mark=el("span","ledger-mark");
  avatar.setAttribute("aria-hidden","true");
  for(let i=0;i<3;i++)mark.append(el("i"));
  avatar.append(mark);
  return avatar;
}
function setPage(name) {
  page = pageNames[name] ? name : "overview";
  for (const key of Object.keys(pageNames)) $("page-"+key).hidden = key !== page;
  document.querySelectorAll(".nav-item").forEach(n => {
    n.classList.toggle("active",n.dataset.page===page);
    if(n.dataset.page===page) n.setAttribute("aria-current","page");
    else n.removeAttribute("aria-current");
  });
  text("breadcrumb",pageNames[page]);
  $("assistant-actions").hidden=page!=="assistant";
  document.querySelector(".main").classList.toggle("is-assistant",page==="assistant");
  document.documentElement.dataset.page=page;
  window.scrollTo({top:0,left:0,behavior:"instant"});
  history.replaceState(null,"","#"+page);
  if(page==="overview") requestAnimationFrame(drawChart);
  if(page==="assistant") scrollChat();
  if(page==="sales"){if(!reportInitialized){reportInitialized=true;setMonthDates();loadSales()}else requestAnimationFrame(drawReportChart)}
}
async function request(url, payload) {
  const options = payload === undefined ? {cache:"no-store"} : {
    method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)
  };
  const res = await fetch(url,options);
  if(!res.ok) {
    let reason;
    try { reason = (await res.json()).error; } catch {}
    throw new Error(reason || "The local server could not complete the request.");
  }
  return await res.json();
}
function stockStatus(p) {
  if(Number(p.stock_quantity)===0) return ["Out of stock","out"];
  if(Number(p.stock_quantity)<Number(p.reorder_threshold)) return ["Low stock","low"];
  if(Number(p.stock_quantity)===Number(p.reorder_threshold)) return ["At threshold","threshold"];
  return ["In stock","good"];
}
function stockBadge(p) {
  const [label,kind] = stockStatus(p);
  return el("span","status "+kind,label);
}
function productCell(p) {
  const cell=el("div","product-cell");
  cell.append(el("span","product-icon",String(p.name||p.sku||"P").slice(0,2).toUpperCase()),el("span","",p.name||p.sku));
  return cell;
}
function addCell(row,value,cls="") {
  const td=el("td",cls);
  if(value instanceof Node) td.append(value); else td.textContent=value??"—";
  row.append(td);
}
function productButton(p) {
  const button=el("button","row-link","↗");
  button.type="button";button.dataset.sku=p.sku;
  button.setAttribute("aria-label","Check "+p.name+" stock");
  return button;
}
function restockRows(products) {
  const tbody=$("restock-rows");tbody.replaceChildren();
  const watch=$("inventory-watch");watch.replaceChildren();
  if(!products.length){
    const tr=el("tr");const td=el("td","table-muted","No products need restocking.");td.colSpan=7;tr.append(td);tbody.append(tr);
    watch.append(el("p","muted","No products need restocking."));
  }
  for(const p of products){
    const row=el("tr");
    addCell(row,productCell(p));addCell(row,p.sku,"table-muted");addCell(row,p.category,"table-muted");
    addCell(row,integer(p.stock_quantity));addCell(row,integer(p.reorder_threshold));addCell(row,stockBadge(p));addCell(row,productButton(p));
    [...row.cells].forEach((cell,i)=>cell.dataset.label=["Product","SKU","Category","Available","Reorder level","Status","Details"][i]);
    tbody.append(row);
    const b=el("button","watch-row");b.type="button";b.dataset.sku=p.sku;
    b.append(el("span","",p.name+" · "+p.sku),stockBadge(p));watch.append(b);
  }
}
function populateDashboard(d) {
  const inv=d.inventory, sales=d.sales, low=d.low_stock;
  text("metric-products",integer(inv.product_count));text("metric-units",integer(inv.total_units));
  text("metric-low",integer(inv.low_stock_count));text("metric-out",integer(inv.out_of_stock_count)+" out of stock");
  text("metric-value",amount(inv.inventory_value_pkr));text("metric-revenue",amount(sales.revenue_pkr));
  text("sales-records",integer(sales.sales_count));text("sales-units",integer(sales.units_sold));
  text("sales-period",displayDate(d.start_date)+" – "+displayDate(d.end_date));
  text("restock-count",integer(low.total_count)+" products at or below their reorder threshold.");
  const total=Number(inv.product_count), out=Number(inv.out_of_stock_count), atOrBelow=Number(inv.low_stock_count);
  const healthy=Math.max(0,total-atOrBelow), below=Math.max(0,atOrBelow-out);
  text("health-total",integer(total));text("health-good",integer(healthy));text("health-low",integer(below));text("health-out",integer(out));
  for(const [key,val] of [["good",healthy],["low",below],["out",out]]) {
    $("bar-"+key).style.flexGrow=String(val);
    $("bar-"+key).style.display=val>0?"block":"none";
  }
  text("nav-low",integer(atOrBelow));$("nav-low").hidden=atOrBelow===0;
  restockRows(low.products||[]);
  $("export-restock").disabled=!(low.products||[]).length;
  const records=$("daily-data");records.replaceChildren();
  for(const day of d.daily_sales||[]){
    const node=el("div");node.append(el("span","",displayDate(day.date)),el("strong","","PKR "+amount(day.revenue_pkr)));records.append(node);
  }
  text("connection-text","MCP verified");
  text("connection-sub",d.tool_count+" tools · Read only");
  $("connection-dot").className="status-dot";
  text("composer-model",d.ai_configured?(d.model+" · MCP"):"Gemini API key not configured");
  $("dashboard-loading").hidden=true;$("dashboard-data").hidden=false;
  requestAnimationFrame(drawChart);
}
async function refreshDashboard() {
  if(loadingDashboard) return;
  loadingDashboard=true;$("refresh").disabled=true;
  $("global-error").hidden=true;
  if(!snapshot) {$("dashboard-loading").hidden=false;text("dashboard-loading","Retrieving business data through MCP…");}
  try{
    snapshot=await request("/api/dashboard");populateDashboard(snapshot);
  }catch(err){
    $("connection-dot").className="status-dot failed";text("connection-text","MCP unavailable");
    text("connection-sub",snapshot?"Showing previous snapshot":"Refresh to retry");
    text("global-error",err.message);$("global-error").hidden=false;
    if(!snapshot) text("dashboard-loading","Dashboard unavailable. Use the refresh button to retry.");
  }finally{loadingDashboard=false;$("refresh").disabled=false}
}
function drawChart() {
  if(!snapshot||page!=="overview")return;
  const canvas=$("sales-chart"),r=canvas.getBoundingClientRect();if(r.width<60||r.height<60)return;
  const ratio=window.devicePixelRatio||1;canvas.width=Math.floor(r.width*ratio);canvas.height=Math.floor(r.height*ratio);
  const c=canvas.getContext("2d");c.scale(ratio,ratio);const palette=chartColors();
  const w=r.width,h=r.height, left=46,right=12,top=12,bottom=28,plotW=w-left-right,plotH=h-top-bottom;
  const rows=snapshot.daily_sales||[];let sum=0;
  const data=rows.map(row=>({date:row.date,v:sum+=Number(row.revenue_pkr)||0}));
  if(!data.length)return;
  const max=Math.max(1,...data.map(x=>x.v)),power=10**Math.floor(Math.log10(max/4));
  const step=[1,2,2.5,5,10].map(x=>x*power).find(x=>x*4>=max)||max/4;
  const upper=step*4;
  const x=i=>left+(data.length===1?plotW/2:i*plotW/(data.length-1));
  const y=v=>top+plotH-v/upper*plotH;
  c.font="10px Segoe UI, sans-serif";c.fillStyle=palette.label;c.textAlign="right";c.textBaseline="middle";c.lineWidth=1;
  for(let i=0;i<=4;i++){let value=i*step,yy=y(value);c.strokeStyle=palette.grid;c.beginPath();c.moveTo(left,yy);c.lineTo(w-right,yy);c.stroke();c.fillText(value>=1000?(value/1000).toLocaleString("en-US",{maximumFractionDigits:1})+"k":String(value),left-9,yy)}
  const gradient=c.createLinearGradient(0,top,0,top+plotH);gradient.addColorStop(0,palette.fill);gradient.addColorStop(1,palette.fade);
  c.beginPath();c.moveTo(x(0),y(0));data.forEach((p,i)=>c.lineTo(x(i),y(p.v)));c.lineTo(x(data.length-1),y(0));c.closePath();c.fillStyle=gradient;c.fill();
  c.beginPath();data.forEach((p,i)=>{if(i===0)c.moveTo(x(i),y(p.v));else c.lineTo(x(i),y(p.v))});c.strokeStyle=palette.line;c.lineWidth=2;c.lineJoin="round";c.lineCap="round";c.stroke();
  let last=data.length-1;c.beginPath();c.arc(x(last),y(data[last].v),3.4,0,Math.PI*2);c.fillStyle=palette.line;c.fill();c.strokeStyle=palette.paper;c.lineWidth=1.5;c.stroke();
  c.font="10px Segoe UI, sans-serif";c.fillStyle=palette.label;c.textBaseline="top";c.textAlign="center";
  const count=Math.min(data.length,w<370?3:5),indices=new Set();
  for(let i=0;i<count;i++)indices.add(count===1?0:Math.round(i*(data.length-1)/(count-1)));
  for(const i of indices){const d=new Date(data[i].date+"T12:00:00");let xp=x(i);c.textAlign=i===0?"left":i===last?"right":"center";c.fillText(d.toLocaleDateString("en-GB",{day:"numeric",month:"short"}),xp,top+plotH+11)}
}
function renderSearch(result) {
  const products=Array.isArray(result.products)?result.products:[];
  text("search-status",products.length+" product"+(products.length===1?"":"s")+" returned by MCP.");
  const tbody=$("search-results");tbody.replaceChildren();
  if(!products.length){const tr=el("tr"),td=el("td","table-muted","No matching products.");td.colSpan=5;tr.append(td);tbody.append(tr)}
  for(const p of products){const r=el("tr");addCell(r,productCell(p));addCell(r,p.sku,"table-muted");addCell(r,integer(p.stock_quantity));addCell(r,amount(p.price_pkr));addCell(r,productButton(p));[...r.cells].forEach((cell,i)=>cell.dataset.label=["Product","SKU","Stock","Price (PKR)","Details"][i]);tbody.append(r)}
}
async function searchProducts(event) {
  event.preventDefault();const form=event.currentTarget,button=form.querySelector("button");
  button.disabled=true;text("search-status","Searching through MCP…");$("search-results").replaceChildren();
  try {renderSearch(await request("/api/search",{query:$("search-query").value.trim()}))}
  catch(err){text("search-status",err.message)}
  finally{button.disabled=false}
}
function resultRow(label,value){const row=el("div","result-row");row.append(el("span","",label),el("strong","",value));return row}
async function checkProduct(sku,quantity){
  const box=$("product-result"),button=$("stock-form").querySelector("button");
  if(button.disabled)return;
  box.replaceChildren(el("p","muted","Checking stock through MCP…"));button.disabled=true;
  try{
    const result=await request("/api/product",{sku,quantity});
    if(!result.found){box.replaceChildren(el("p","result-note",result.message));return}
    const p=result.product,a=result.availability;
    const shortage=Math.max(0,quantity-Number(p.stock_quantity));
    const minReorder=Math.max(0,Number(p.reorder_threshold)+1-Number(p.stock_quantity));
    const message=a.can_fulfill===true?"Requested quantity can be fulfilled.":a.can_fulfill===false?"Insufficient stock for the requested quantity.":"See stock details below.";
    box.replaceChildren(el("p","product-title",p.name),el("p","muted",p.sku+" · "+p.category),resultRow("Retail price","PKR "+amount(p.price_pkr)),resultRow("Available",integer(p.stock_quantity)),resultRow("Reorder threshold",integer(p.reorder_threshold)),resultRow("Requested",integer(quantity)),resultRow("Shortfall",integer(shortage)),resultRow("Minimum units to exceed reorder level",integer(minReorder)),stockBadge(p),el("p","result-note",message));
  }catch(err){box.replaceChildren(el("p","result-note",err.message))}
  finally{button.disabled=false}
}
// Sales reports use actual MCP bucket summaries and exact totals.
function dateInputValue(d){
  return [d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
}
function setMonthDates(){
  const today=new Date();
  $("sales-start").value=dateInputValue(new Date(today.getFullYear(),today.getMonth(),1));
  $("sales-end").value=dateInputValue(today);
}
async function loadSales(){
  if(salesBusy)return;
  const start=$("sales-start").value,end=$("sales-end").value;
  const error=$("sales-error");
  error.hidden=true;
  if(!start||!end||start>end){error.textContent="Select a valid start and end date.";error.hidden=false;return}
  salesBusy=true;$("run-sales").disabled=true;$("sales-month").disabled=true;
  $("sales-loading").hidden=false;$("sales-report").hidden=true;$("export-sales").disabled=true;
  try{
    currentReport=await request("/api/sales",{start_date:start,end_date:end});
    displaySales(currentReport);
  }catch(err){error.textContent=err.message;error.hidden=false;currentReport=null}
  finally{salesBusy=false;$("sales-loading").hidden=true;$("run-sales").disabled=false;$("sales-month").disabled=false}
}
function shortDate(value){
  return new Date(value+"T12:00:00").toLocaleDateString("en-GB",{day:"numeric",month:"short"});
}
function bucketLabel(b){return b.start_date===b.end_date?shortDate(b.start_date):shortDate(b.start_date)+" – "+shortDate(b.end_date)}
function displaySales(d){
  const a=d.sales,b=d.previous_sales,m=d.metrics;
  text("report-period",displayDate(d.start_date)+" – "+displayDate(d.end_date));
  text("report-comparison","Compared with "+displayDate(d.previous_start_date)+" – "+displayDate(d.previous_end_date));
  text("report-revenue",amount(a.revenue_pkr));text("report-records",integer(a.sales_count));text("report-units",integer(a.units_sold));
  text("report-average",m.average_sale_pkr===null?"—":amount(m.average_sale_pkr));
  const change=m.revenue_change_pct===null?"No prior revenue":(Number(m.revenue_change_pct)>0?"+":"")+amount(m.revenue_change_pct)+"% vs prior period";
  text("report-change",change);text("report-prior-records",integer(b.sales_count)+" in prior period");text("report-prior-units",integer(b.units_sold)+" in prior period");
  text("compare-current","PKR "+amount(a.revenue_pkr));text("compare-prior","PKR "+amount(b.revenue_pkr));
  text("compare-diff",(Number(m.revenue_difference_pkr)>0?"+":"")+"PKR "+amount(m.revenue_difference_pkr));
  text("compare-explain",change);
  const max=Math.max(Number(a.revenue_pkr),Number(b.revenue_pkr),1);
  $("compare-current-bar").style.width=(Math.max(0,Number(a.revenue_pkr))/max*100)+"%";
  $("compare-prior-bar").style.width=(Math.max(0,Number(b.revenue_pkr))/max*100)+"%";
  text("report-granularity",d.granularity+" revenue · PKR");
  text("report-row-count",d.buckets.length+" periods");
  const tbody=$("report-rows");tbody.replaceChildren();
  for(const bucket of d.buckets){
    const row=el("tr");
    addCell(row,bucketLabel(bucket));addCell(row,integer(bucket.sales_count));addCell(row,integer(bucket.units_sold));addCell(row,amount(bucket.revenue_pkr));tbody.append(row);
  }
  $("sales-report").hidden=false;$("export-sales").disabled=false;requestAnimationFrame(drawReportChart);
}
function drawReportChart(){
  if(!currentReport||page!=="sales")return;
  const canvas=$("report-chart"),rect=canvas.getBoundingClientRect();if(rect.width<60||rect.height<60)return;
  const ratio=window.devicePixelRatio||1;canvas.width=Math.floor(rect.width*ratio);canvas.height=Math.floor(rect.height*ratio);
  const c=canvas.getContext("2d");c.scale(ratio,ratio);
  const palette=chartColors(),w=rect.width,h=rect.height,left=44,right=12,top=13,bottom=30,pw=w-left-right,ph=h-top-bottom;
  const rows=currentReport.buckets,v=rows.map(row=>Math.max(0,Number(row.revenue_pkr)||0));if(!rows.length)return;
  const max=Math.max(1,...v),power=10**Math.floor(Math.log10(max/4)),step=[1,2,2.5,5,10].map(n=>n*power).find(n=>n*4>=max)||max/4,upper=step*4;
  const y=n=>top+ph-n/upper*ph;
  c.font="10px Segoe UI, sans-serif";c.textAlign="right";c.textBaseline="middle";c.fillStyle=palette.label;c.lineWidth=1;
  for(let i=0;i<=4;i++){const value=i*step,yy=y(value);c.strokeStyle=palette.grid;c.beginPath();c.moveTo(left,yy);c.lineTo(w-right,yy);c.stroke();c.fillText(value>=1000?(value/1000).toLocaleString("en-US",{maximumFractionDigits:1})+"k":String(value),left-8,yy)}
  const band=pw/rows.length,bar=Math.min(36,Math.max(2,band*.68));
  c.fillStyle=palette.line;
  v.forEach((value,i)=>{const xx=left+i*band+(band-bar)/2;if(value>0)c.fillRect(xx,y(value),bar,y(0)-y(value))});
  c.fillStyle=palette.label;c.textBaseline="top";c.textAlign="center";
  const count=Math.min(rows.length,w<370?3:5),indices=new Set();
  for(let i=0;i<count;i++)indices.add(count===1?0:Math.round(i*(rows.length-1)/(count-1)));
  for(const i of indices)c.fillText(shortDate(rows[i].start_date),left+(i+.5)*band,top+ph+10);
}
// Export local CSV without submitting data to another service. Escape formula-like strings.
function csvCell(value){
  let s=String(value??"");
  if(/^[\s]*[=+@-]/.test(s)&&!/^-?\d+(\.\d+)?$/.test(s))s="'"+s;
  return '"'+s.replace(/"/g,'""')+'"';
}
function downloadCSV(name,header,rows){
  const csv=[header,...rows].map(row=>row.map(csvCell).join(",")).join("\r\n");
  const url=URL.createObjectURL(new Blob(["\uFEFF",csv],{type:"text/csv;charset=utf-8;"}));
  const link=el("a");link.href=url;link.download=name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function exportSales(){
  if(!currentReport)return;
  downloadCSV("retail-sales-"+currentReport.start_date+"-to-"+currentReport.end_date+".csv",["Start date","End date","Sales records","Units sold","Revenue (PKR)"],currentReport.buckets.map(b=>[b.start_date,b.end_date,b.sales_count,b.units_sold,b.revenue_pkr]));
}
function exportRestock(){
  if(!snapshot)return;
  downloadCSV("retail-restock.csv",["SKU","Product","Category","Stock","Reorder level","Status","Minimum units to exceed threshold"],snapshot.low_stock.products.map(p=>[p.sku,p.name,p.category,p.stock_quantity,p.reorder_threshold,stockStatus(p)[0],Math.max(0,Number(p.reorder_threshold)+1-Number(p.stock_quantity))]));
}

// Render only a small, safe subset of Markdown. No model/user-supplied HTML is injected.
function inline(parent,value){
  const parts=String(value).split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  for(const p of parts){if(p.startsWith("**")&&p.endsWith("**"))parent.append(el("strong","",p.slice(2,-2)));else if(p.startsWith("`")&&p.endsWith("`"))parent.append(el("code","",p.slice(1,-1)));else parent.append(document.createTextNode(p))}
}
function renderAnswer(node,value){
  const lines=String(value??"").split(/\r?\n/);let i=0;
  while(i<lines.length){
    let line=lines[i].trim();if(!line){i++;continue}
    if(line.startsWith("|") && i+1<lines.length && /^\s*\|?[\s:|\-]+\|?\s*$/.test(lines[i+1])){
      const wrapper=el("div","response-table"),table=el("table"),head=el("thead"),body=el("tbody");
      function rowFrom(s,tag){const r=el("tr");for(const val of s.trim().replace(/^\||\|$/g,"").split("|")){const cell=el(tag);inline(cell,val.trim());r.append(cell)}return r}
      head.append(rowFrom(line,"th"));i+=2;
      while(i<lines.length&&lines[i].trim().startsWith("|"))body.append(rowFrom(lines[i++],"td"));
      table.append(head,body);wrapper.append(table);node.append(wrapper);continue;
    }
    if(/^[-*]\s+/.test(line)||/^\d+\.\s+/.test(line)){
      const list=el(/^\d+\.\s+/.test(line)?"ol":"ul");
      while(i<lines.length&&/^\s*([-*]|\d+\.)\s+/.test(lines[i])){
        const li=el("li");inline(li,lines[i++].trim().replace(/^([-*]|\d+\.)\s+/,""));list.append(li);
      }
      node.append(list);continue;
    }
    if(line.startsWith("```")){const code=[];i++;while(i<lines.length&&!lines[i].trim().startsWith("```"))code.push(lines[i++]);i++;node.append(el("pre","",code.join("\n")));continue}
    const p=el(/^#+\s/.test(line)?"h3":"p");inline(p,line.replace(/^#+\s+/,""));node.append(p);i++;
  }
}
function scrollChat(){requestAnimationFrame(()=>{$("message-scroll").scrollTop=$("chat-welcome").hidden?$("message-scroll").scrollHeight:0})}
function showTrace(trace,open=true){
  lastTrace=Array.isArray(trace)?trace:[];text("activity-count",lastTrace.length);
  const panel=$("trace-content");panel.replaceChildren();
  if(!lastTrace.length)panel.append(el("p","muted","No MCP tool calls recorded for this reply."));
  for(const [index,event] of lastTrace.entries()){
    const item=el("div","trace-item"),heading=el("div","trace-state "+(event.status==="error"?"error":""),event.status==="error"?"● Tool error":"● Completed");
    item.append(heading,el("h3","",(index+1)+". "+event.tool));
    for(const [label,data] of [["Arguments",event.arguments],["Returned data",event.result]]){
      const details=el("details"),summary=el("summary","",label);details.append(summary,el("pre","",JSON.stringify(data??null,null,2)));item.append(details);
    }panel.append(item);
  }
  if(open){$("trace-panel").hidden=false;$("toggle-trace").setAttribute("aria-expanded","true")}
}
function setTraceOpen(open){$("trace-panel").hidden=!open;$("toggle-trace").setAttribute("aria-expanded",String(open))}
async function ask(question){
  const q=String(question).trim();if(!q||asking||q.length>3000)return;
  setPage("assistant");asking=true;$("send").disabled=true;$("clear-chat").disabled=true;
  $("chat-welcome").hidden=true;document.querySelector(".conversation").classList.remove("is-empty");$("question").value="";$("question").style.height="";
  const pair=el("div","message-pair"),user=el("div","user-message",q),answer=el("div","assistant-message"),body=el("div","response-body"),pending=el("p","thinking","Checking business data…");
  body.append(pending);answer.append(ledgerAvatar(),body);pair.append(user,answer);$("messages").append(pair);scrollChat();
  try{
    const response=await request("/api/chat",{question:q,history:contextForRequest()});
    const reply=String(response.answer??"").trim();
    if(!reply)throw new Error("The assistant returned an empty reply. Please retry.");
    body.replaceChildren();renderAnswer(body,reply);
    chatHistory.push({question:q,answer:reply});
    chatHistory=chatHistory.slice(-MAX_CONTEXT_TURNS);
    const trace=Array.isArray(response.trace)?response.trace:[];
    const label=trace.length?trace.length+" MCP tool call"+(trace.length===1?"":"s"):"No MCP tool calls";
    const b=el("button","response-tools","↳  "+label+"  ↗");b.type="button";b.addEventListener("click",()=>showTrace(trace,true));body.append(b);
    showTrace(trace,false);
  }catch(err){body.replaceChildren(el("p","result-note",err.message));showTrace([],false)}
  finally{asking=false;$("send").disabled=false;$("clear-chat").disabled=false;scrollChat();$("question").focus()}
}
document.addEventListener("click",e=>{
  const b=e.target.closest("button");if(!b||b.disabled)return;
  if(b.dataset.page)setPage(b.dataset.page);
  if(b.dataset.prompt)ask(b.dataset.prompt);
  if(b.dataset.sku){setPage("inventory");$("sku-input").value=b.dataset.sku;$("quantity-input").value="1";checkProduct(b.dataset.sku,1)}
});
$("refresh").addEventListener("click",()=>{refreshDashboard();if(page==="sales")loadSales()});
$("theme-toggle").addEventListener("click",()=>applyTheme(!prefersDark()));
$("rail-toggle").addEventListener("click",()=>setRail(document.documentElement.dataset.rail!=="compact"));
$("sales-form").addEventListener("submit",e=>{e.preventDefault();loadSales()});
$("sales-month").addEventListener("click",()=>{setMonthDates();loadSales()});
$("export-sales").addEventListener("click",exportSales);
$("export-restock").addEventListener("click",exportRestock);
$("ask-sales").addEventListener("click",()=>{if(currentReport)ask("Analyze sales from "+currentReport.start_date+" through "+currentReport.end_date+" and compare them with the previous equal-length period ("+currentReport.previous_start_date+" through "+currentReport.previous_end_date+"). Use MCP summaries and explain any limitations.")});
$("search-form").addEventListener("submit",searchProducts);
$("stock-form").addEventListener("submit",e=>{e.preventDefault();checkProduct($("sku-input").value.trim(),Number($("quantity-input").value))});
$("chat-form").addEventListener("submit",e=>{e.preventDefault();ask($("question").value)});
$("question").addEventListener("input",e=>{e.target.style.height="auto";e.target.style.height=Math.min(e.target.scrollHeight,145)+"px"});
$("question").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(e.target.value)}});
$("clear-chat").addEventListener("click",()=>{chatHistory=[];$("messages").replaceChildren();$("chat-welcome").hidden=false;document.querySelector(".conversation").classList.add("is-empty");showTrace([],false);setTraceOpen(false);$("question").value="";$("question").focus()});
$("toggle-trace").addEventListener("click",()=>setTraceOpen($("trace-panel").hidden));
$("close-trace").addEventListener("click",()=>setTraceOpen(false));
window.addEventListener("hashchange",()=>setPage(location.hash.slice(1)));
new ResizeObserver(drawChart).observe($("sales-chart"));
new ResizeObserver(drawReportChart).observe($("report-chart"));
initialTheme();
initialRail();
setPage(location.hash.slice(1)||"overview");
refreshDashboard();
