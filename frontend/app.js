function openModal(content){modalContent.innerHTML=content;modalBackdrop.classList.add('show')}function closeModal(){modalBackdrop.classList.remove('show')}function toast(message){const t=document.getElementById('toast');t.textContent=message;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2600)}
function showPage(page){document.querySelectorAll('.page').forEach(x=>x.classList.toggle('active',x.id===page));document.querySelectorAll('.nav-link[data-page]').forEach(x=>x.classList.toggle('active',x.dataset.page===page));location.hash=page;sidebar.classList.remove('open');window.scrollTo(0,0)}
async function checkApiHealth(){
  const status=document.getElementById('apiStatus');
  status.className='api-status checking';
  status.title=`Checking ${Api.baseUrl}`;
  status.querySelector('span').textContent='API checking';
  try{
    const health=await Api.health();
    status.className='api-status online';
    status.title=`${health.service||'VAKYA API'} is available`;
    status.querySelector('span').textContent=health.dry_run
      ?(health.gemini_configured?'API online · Gemini dry run':'API online · local dry run')
      :'API online';
  }catch(error){
    status.className='api-status offline';
    status.title=error.message;
    status.querySelector('span').textContent='API offline';
  }
}
let activeAgentCallId=null;

function escapeAgentHtml(value){
  return String(value).replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[char]));
}

function addAgentMessage(role,text){
  const conversation=document.getElementById('agentConversation');
  const empty=conversation.querySelector('.agent-empty');
  if(empty) empty.remove();
  const message=document.createElement('div');
  message.className=`agent-message ${role}`;
  message.innerHTML=`<b>${role==='agent'?'VAKYA AI':'Customer'}</b><p>${escapeAgentHtml(text||'')}</p>`;
  conversation.appendChild(message);
  conversation.scrollTop=conversation.scrollHeight;
}

async function sendAgentTurn(transcript){
  if(!activeAgentCallId) return;
  addAgentMessage('customer',transcript);
  try{
    const duration=document.querySelectorAll('.agent-message').length*15;
    const result=await Api.sendWebhookEvent({
      event_id:`evt_agent_${Date.now()}_${Math.random().toString(36).slice(2,7)}`,
      call_id:activeAgentCallId,
      event:'turn_transcript',
      transcript,
      duration_sec:duration,
    });
    const turn=result.turn||{};
    addAgentMessage('agent',turn.reply_text||result.action||'Call event processed');
    document.getElementById('agentCallStatus').textContent=`Call ${activeAgentCallId} · ${turn.state||'in_progress'}`;
    if(turn.upi_uri) addAgentMessage('agent',`UPI link: ${turn.upi_uri}`);
  }catch(error){
    toast(error.message);
    addAgentMessage('agent',`Error: ${error.message}`);
  }
}

function initCallAgent(){
  const form=document.getElementById('callAgentForm');
  const controls=document.getElementById('agentControls');

  form.onsubmit=async event=>{
    event.preventDefault();
    const data=Object.fromEntries(new FormData(form));
    const button=document.getElementById('startCallAgent');
    button.disabled=true;
    button.textContent='Starting...';
    document.getElementById('agentConversation').innerHTML='';
    try{
      const result=await Api.initiateCall({
        customer_id:data.customer_id,
        customer_name:data.customer_name,
        phone_e164:data.phone_e164.replace(/\s+/g,''),
        language:data.language,
        due_amount_inr:Number(data.due_amount_inr),
      });
      activeAgentCallId=result.call.call_id;
      document.getElementById('agentCallStatus').textContent=`Call ${activeAgentCallId} · queued dry run`;
      controls.hidden=false;
      addAgentMessage('agent',`Namaste ${data.customer_name}. I am calling regarding the ₹${Number(data.due_amount_inr).toLocaleString('en-IN')} outstanding amount.`);
      toast('Dry-run call started');
    }catch(error){
      toast(error.message);
      document.getElementById('agentCallStatus').textContent='Call could not be started';
      activeAgentCallId=null;
    }finally{
      button.disabled=false;
      button.textContent='Start AI call';
    }
  };

  document.getElementById('resetCallAgent').onclick=()=>{
    form.reset();
    activeAgentCallId=null;
    controls.hidden=true;
    document.getElementById('agentCallStatus').textContent='Waiting to start a call';
    document.getElementById('agentConversation').innerHTML='<div class="agent-empty"><b>✦</b><p>Enter customer details and start a dry-run call.</p></div>';
  };

  controls.querySelectorAll('[data-agent-turn]').forEach(button=>{
    button.onclick=()=>sendAgentTurn(button.dataset.agentTurn);
  });

  Api.health().then(health=>{
    const status=document.getElementById('agentApiStatus');
    status.className='api-status online';
    status.querySelector('span').textContent=health.gemini_configured?'Gemini ready · dry run':'Local dry run';
  }).catch(()=>{
    const status=document.getElementById('agentApiStatus');
    status.className='api-status offline';
    status.querySelector('span').textContent='API offline';
  });
}

document.addEventListener('DOMContentLoaded',()=>{today.textContent=new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'});document.querySelectorAll('[data-page]').forEach(x=>x.addEventListener('click',()=>showPage(x.dataset.page)));document.querySelectorAll('[data-goto]').forEach(x=>x.addEventListener('click',()=>showPage(x.dataset.goto)));menuBtn.onclick=()=>sidebar.classList.toggle('open');notificationBtn.onclick=()=>notificationDrop.classList.toggle('show');profileBtn.onclick=()=>profileDrop.classList.toggle('show');closeModal.onclick=closeModal;modalBackdrop.onclick=e=>{if(e.target===modalBackdrop)closeModal()};logoutBtn.onclick=()=>toast('Demo session remains active');globalSearch.addEventListener('input',e=>{if(e.target.value.length>1){showPage('customers');customerSearch.value=e.target.value;renderCustomers()}});settingsForm.onsubmit=e=>{e.preventDefault();toast('Settings saved')};initCustomers();initCalls();renderPayments();initFollowups();initAnalytics();initCallAgent();checkApiHealth();setInterval(checkApiHealth,30000);const hash=location.hash.slice(1);if(hash&&document.getElementById(hash))showPage(hash)});
