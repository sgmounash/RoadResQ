(() => {
  const STORAGE_KEY = "roadresq-demo-v1";
  const seed = {
    incidents: [
      {id:"RSQ-2841",type:"Vehicle collision",location:"Central Ave & 8th Street",priority:"Critical",status:"Open",responder:"Unassigned",people:2,notes:"Two vehicles involved. Cross traffic is moving slowly.",minutes:4,position:[57,42]},
      {id:"RSQ-2838",type:"Road hazard",location:"West End, near the bridge",priority:"High",status:"Assigned",responder:"Jordan Davis",people:0,notes:"Debris blocking the right lane.",minutes:12,position:[34,61]},
      {id:"RSQ-2835",type:"Medical emergency",location:"South Gate, Market Road",priority:"Critical",status:"Open",responder:"Unassigned",people:1,notes:"Medical response requested.",minutes:19,position:[73,68]}
    ],
    responders: [
      {name:"Jordan Davis",initials:"JD",team:"Field unit · North",status:"On assignment",color:"orange"},
      {name:"Mina Kim",initials:"MK",team:"First response · Central",status:"Available",color:"lilac"},
      {name:"Aarav Singh",initials:"AS",team:"Medical · Central",status:"Available",color:"teal"},
      {name:"Riley Lee",initials:"RL",team:"Field unit · South",status:"On assignment",color:"rose"},
      {name:"Sam Patel",initials:"SP",team:"Medical · West",status:"Available",color:"blue"},
      {name:"Taylor Morgan",initials:"TM",team:"Field unit · East",status:"Available",color:"gold"}
    ],
    activity: [
      {icon:"!",kind:"red",html:"<strong>New critical incident</strong> reported near Central Ave",age:"4 min ago"},
      {icon:"✚",kind:"blue",html:"<strong>Jordan Davis</strong> assigned to RSQ-2838",age:"12 min ago"},
      {icon:"✓",kind:"green",html:"<strong>RSQ-2832</strong> marked as resolved",age:"28 min ago"},
      {icon:"✚",kind:"blue",html:"<strong>Mina Kim</strong> checked in as available",age:"41 min ago"}
    ],
    nextId:2842,
    resolvedToday:18
  };
  let state = load();
  let activeTab = "all";
  let toastTimer;
  const $ = (selector, root=document) => root.querySelector(selector);
  const $$ = (selector, root=document) => [...root.querySelectorAll(selector)];
  const safeText = value => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));

  function load(){
    try { const saved=JSON.parse(localStorage.getItem(STORAGE_KEY)); if(saved && Array.isArray(saved.incidents)) return {...structuredClone(seed),...saved}; }
    catch(_error) { /* Start with a clean demo when stored data is unavailable. */ }
    return structuredClone(seed);
  }
  function save(){ localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }
  function ageText(minutes){ return minutes < 1 ? "just now" : minutes === 1 ? "1 min ago" : `${minutes} min ago`; }
  function priorityClass(priority){ return priority.toLowerCase().replace(/\s+/g,"-"); }
  function stateLabel(status){ return status === "Resolved" ? "resolved" : status === "Assigned" ? "assigned" : "open"; }
  function shortLocation(location){ return location.length > 29 ? `${location.slice(0,27)}…` : location; }

  function render(){
    const active=state.incidents.filter(item=>item.status!=="Resolved");
    const unassigned=active.filter(item=>item.status==="Open").length;
    $("#activeStat").textContent=String(active.length).padStart(2,"0");
    $("#resolvedStat").textContent=state.resolvedToday;
    $("#onlineStat").innerHTML=`${Math.min(16,state.responders.length)}<span class="value-denom"> / 16</span>`;
    $("#navCount").textContent=String(active.length);
    $(".pill-red").innerHTML=`<i></i> ${unassigned} need dispatch`;
    renderPriority(active);
    renderMap(active);
    renderIncidentRows();
    renderResponders();
    renderActivity();
    $("#allCount").textContent=state.incidents.length;
    $("#activeCount").textContent=active.length;
  }
  function renderPriority(active){
    const list=$("#priorityList");
    const sorted=[...active].sort((a,b)=>({Critical:0,High:1,Standard:2}[a.priority]-({Critical:0,High:1,Standard:2}[b.priority]))).slice(0,4);
    list.innerHTML=sorted.length?sorted.map(item=>`<div class="incident-row" data-open-incident="${safeText(item.id)}"><div class="incident-priority ${priorityClass(item.priority)}">${item.priority==="Critical"?"!":"⌖"}</div><div class="incident-main"><strong>${safeText(item.type)}</strong><div class="incident-meta">${safeText(shortLocation(item.location))} · ${safeText(item.id)}</div></div><div class="incident-side"><span class="incident-time">${ageText(item.minutes)}</span><span class="state-label ${item.status==="Assigned"?"assigned":""}">${item.status==="Open"?"Needs dispatch":safeText(item.status)}</span></div></div>`).join(""):"<div class=\"empty-state\">No active incidents right now.</div>";
  }
  function renderMap(active){
    const canvas=$("#mapCanvas");
    $$(".map-pin",canvas).forEach(pin=>pin.remove());
    active.slice(0,8).forEach(item=>{
      const pos=item.position||[50,50];
      const pin=document.createElement("button");
      pin.type="button";pin.className=`map-pin ${item.priority==="Critical"?"pin-red":"pin-amber"}`;pin.style.left=`${pos[0]}%`;pin.style.top=`${pos[1]}%`;pin.setAttribute("aria-label",`${item.priority} incident ${item.id}`);pin.title=`${item.id} · ${item.location}`;pin.innerHTML=`<span>${item.priority==="Critical"?"!":"⌖"}</span>`;pin.addEventListener("click",()=>openIncidents(item.id));canvas.append(pin);
    });
  }
  function renderIncidentRows(){
    const query=$("#incidentSearch").value.trim().toLowerCase();
    const rows=state.incidents.filter(item=>{
      const matchesTab=activeTab==="all"||(activeTab==="active"&&item.status!=="Resolved")||(activeTab==="resolved"&&item.status==="Resolved");
      const matchesQuery=!query||[item.id,item.type,item.location,item.priority,item.status,item.responder].some(value=>String(value).toLowerCase().includes(query));
      return matchesTab&&matchesQuery;
    });
    $("#incidentRows").innerHTML=rows.map(item=>`<tr><td>${safeText(item.id)}</td><td>${safeText(item.location)}</td><td><span class="table-priority ${priorityClass(item.priority)}">${safeText(item.priority)}</span></td><td><span class="table-state ${stateLabel(item.status)}">${safeText(item.status)}</span></td><td>${safeText(item.responder)}</td><td>${ageText(item.minutes)}</td><td><button class="row-action" data-action="${safeText(item.id)}" title="${item.status==="Open"?"Assign responder":item.status==="Assigned"?"Resolve incident":"Reopen incident"}">${item.status==="Open"?"＋":item.status==="Assigned"?"✓":"↺"}</button></td></tr>`).join("");
    $("#emptyState").classList.toggle("hidden",rows.length>0);
  }
  function renderResponders(){
    $("#responderCards").innerHTML=state.responders.map(person=>`<article class="responder-card"><div class="responder-card-head"><div class="avatar avatar-${safeText(person.color)}">${safeText(person.initials)}</div><div><strong>${safeText(person.name)}</strong><small>${safeText(person.team)}</small></div><span class="online-tag">${safeText(person.status)}</span></div><div class="responder-card-foot"><span>Response network</span><span>${person.status==="Available"?"Ready for dispatch":"Active assignment"}</span></div></article>`).join("");
  }
  function activityMarkup(item){return `<div class="activity-item"><div class="activity-track"></div><div class="activity-icon ${safeText(item.kind)}">${safeText(item.icon)}</div><div class="activity-copy">${item.html}<small>${safeText(item.age)}</small></div></div>`;}
  function renderActivity(){
    const items=state.activity.slice(0,8);
    $("#activityList").innerHTML=items.slice(0,4).map(activityMarkup).join("");
    $("#fullActivityList").innerHTML=items.map(activityMarkup).join("")||"<div class=\"empty-state\">No activity yet.</div>";
  }
  function addActivity(icon,kind,html){state.activity.unshift({icon,kind,html,age:"just now"});state.activity=state.activity.slice(0,20);}
  function showToast(message){const toast=$("#toast");$("#toastText").textContent=message;toast.classList.remove("hidden");clearTimeout(toastTimer);toastTimer=setTimeout(()=>toast.classList.add("hidden"),3600);}
  function navigate(page){
    const valid=["overview","incidents","responders","activity"].includes(page)?page:"overview";
    $$(".page").forEach(section=>section.classList.toggle("hidden",section.id!==`page-${valid}`));
    $$(".nav-link").forEach(link=>link.classList.toggle("active",link.dataset.page===valid));
    $("#crumbCurrent").textContent=valid.charAt(0).toUpperCase()+valid.slice(1);
    $(".sidebar").classList.remove("open");
    history.replaceState(null,"",`#${valid}`);
  }
  function openIncidents(id){navigate("incidents");if(id){$("#incidentSearch").value=id;renderIncidentRows();}}
  function cycleStatus(id){
    const item=state.incidents.find(row=>row.id===id);if(!item)return;
    if(item.status==="Open"){
      const person=state.responders.find(r=>r.status==="Available");
      item.status="Assigned";item.responder=person?.name||"Response team";
      if(person)person.status="On assignment";
      addActivity("✚","blue",`<strong>${safeText(item.responder)}</strong> assigned to ${safeText(item.id)}`);
      showToast(`${item.id} assigned to ${item.responder}`);
    }else if(item.status==="Assigned"){
      item.status="Resolved";state.resolvedToday+=1;
      const person=state.responders.find(r=>r.name===item.responder);if(person)person.status="Available";
      addActivity("✓","green",`<strong>${safeText(item.id)}</strong> marked as resolved`);
      showToast(`${item.id} marked as resolved`);
    }else{
      item.status="Open";item.responder="Unassigned";state.resolvedToday=Math.max(0,state.resolvedToday-1);
      addActivity("!","red",`<strong>${safeText(item.id)}</strong> reopened for response`);
      showToast(`${item.id} reopened`);
    }
    save();render();
  }

  function openModal(){$("#reportModal").classList.remove("hidden");document.body.style.overflow="hidden";$("#incidentForm [name=location]").focus();}
  function closeModal(){$("#reportModal").classList.add("hidden");document.body.style.overflow="";$("#incidentForm").reset();}
  $("#reportBtn").addEventListener("click",openModal);$("#reportBtn2").addEventListener("click",openModal);$("#closeModal").addEventListener("click",closeModal);$("#cancelModal").addEventListener("click",closeModal);
  $("#reportModal").addEventListener("click",event=>{if(event.target===$("#reportModal"))closeModal();});
  document.addEventListener("keydown",event=>{if(event.key==="Escape")closeModal();});
  $("#incidentForm").addEventListener("submit",event=>{
    event.preventDefault();const data=new FormData(event.currentTarget);const id=`RSQ-${state.nextId++}`;
    const incident={id,type:data.get("type"),location:data.get("location").trim(),priority:data.get("priority"),status:"Open",responder:"Unassigned",people:Number(data.get("people"))||1,notes:data.get("notes").trim(),minutes:0,position:[28+Math.round(Math.random()*48),31+Math.round(Math.random()*40)]};
    state.incidents.unshift(incident);addActivity("!","red",`<strong>New ${safeText(incident.priority.toLowerCase())} incident</strong> reported: ${safeText(incident.id)}`);save();closeModal();render();showToast(`${incident.id} reported. Team notified in this demo.`);
  });
  $$(".nav-link").forEach(link=>link.addEventListener("click",event=>{event.preventDefault();navigate(link.dataset.page);}));
  $$('[data-nav]').forEach(button=>button.addEventListener("click",()=>navigate(button.dataset.nav)));
  $$(".table-tab").forEach(button=>button.addEventListener("click",()=>{$$(".table-tab").forEach(tab=>tab.classList.remove("selected"));button.classList.add("selected");activeTab=button.dataset.status;renderIncidentRows();}));
  $("#incidentSearch").addEventListener("input",renderIncidentRows);
  $("#incidentRows").addEventListener("click",event=>{const button=event.target.closest("[data-action]");if(button)cycleStatus(button.dataset.action);});
  $("#priorityList").addEventListener("click",event=>{const row=event.target.closest("[data-open-incident]");if(row)openIncidents(row.dataset.openIncident);});
  $("#addResponder").addEventListener("click",()=>{
    const name=prompt("Responder name");if(!name?.trim())return;const clean=name.trim();const initials=clean.split(/\s+/).slice(0,2).map(part=>part[0]).join("").toUpperCase();
    state.responders.push({name:clean,initials,team:"Response network · New",status:"Available",color:"blue"});addActivity("✚","blue",`<strong>${safeText(clean)}</strong> joined the response network`);save();render();showToast(`${clean} added to responders`);
  });
  $("#mobileMenu").addEventListener("click",()=>$(".sidebar").classList.toggle("open"));
  $("#dismissToast").addEventListener("click",()=>$("#toast").classList.add("hidden"));
  $("#mapFilter").addEventListener("click",()=>{const active=state.incidents.filter(i=>i.status!=="Resolved");const assigned=active.filter(i=>i.status==="Assigned");renderMap($("#mapFilter").dataset.mode==="assigned"?active:assigned);const onlyAssigned=$("#mapFilter").dataset.mode!=="assigned";$("#mapFilter").dataset.mode=onlyAssigned?"assigned":"all";$("#mapFilter").innerHTML=`${onlyAssigned?"Assigned only":"All incidents"} <span>⌄</span>`;});
  $$(".map-zoom button").forEach(button=>button.addEventListener("click",()=>{$(".map-art").style.transform=button.textContent==="＋"?"scale(1.08)":"scale(1)";$(".map-art").style.transition="transform .2s";}));
  const date=new Date();$(".eyebrow").textContent=date.toLocaleDateString(undefined,{weekday:"long",month:"long",day:"numeric",year:"numeric"}).toUpperCase()+" · "+date.toLocaleTimeString(undefined,{hour:"numeric",minute:"2-digit"});
  render();navigate(location.hash.slice(1)||"overview");
})();
