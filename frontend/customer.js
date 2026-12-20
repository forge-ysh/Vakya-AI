const seedCustomers = [
 {id:'VAK-1024',name:'Priya Sharma',phone:'+91 98765 43120',email:'priya.sharma@email.com',language:'Hindi',amount:24500,due:'2026-12-18',status:'Overdue',lastCall:'Today, 10:42 AM'},
 {id:'VAK-1025',name:'Ramesh Kumar',phone:'+91 98450 77219',email:'ramesh@email.com',language:'Kannada',amount:12800,due:'2026-12-24',status:'Promise to Pay',lastCall:'Yesterday, 4:15 PM'},
 {id:'VAK-1026',name:'Sneha Iyer',phone:'+91 99876 11203',email:'sneha@email.com',language:'English',amount:36200,due:'2026-12-29',status:'Pending',lastCall:'18 Dec, 11:30 AM'},
 {id:'VAK-1027',name:'Vikram Patel',phone:'+91 99250 24618',email:'vikram@email.com',language:'Hindi',amount:8750,due:'2026-12-16',status:'Paid',lastCall:'17 Dec, 2:22 PM'},
 {id:'VAK-1028',name:'Ananya Rao',phone:'+91 99007 31892',email:'ananya@email.com',language:'Kannada',amount:19400,due:'2026-12-22',status:'Pending',lastCall:'16 Dec, 3:40 PM'}
];

function customers(){ return JSON.parse(localStorage.getItem('vakya_customers') || JSON.stringify(seedCustomers)); }
function saveCustomers(data){ localStorage.setItem('vakya_customers',JSON.stringify(data)); }
function formatMoney(n){ return new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(n); }
function badge(value){ return `<span class="badge ${value.toLowerCase().replaceAll(' ','-')}">${value}</span>`; }

function mapLangCode(lang) {
  if (lang === 'Marathi') return 'mr';
  if (lang === 'English') return 'en';
  if (lang === 'Hindi') return 'hi';
  if (lang === 'Kannada') return 'hi';
  if (lang === 'Tamil') return 'hi';
  return 'hi';
}

function renderCallModal(callId, turn, upiText = 'Not generated yet') {
  const canSendUpi = upiText === 'Not generated yet';
  openModal(`
    <h2>AI Call Simulated (Dry Run)</h2>
    <p class="modal-sub">${callId} · State: ${turn?.state || 'unknown'}</p>
    <p><b>Note:</b> No real phone call was placed because <code>DRY_RUN=true</code>.</p>
    <p><b>Bot reply:</b> ${turn?.reply_text || ''}</p>
    <p><b>UPI link:</b> <span id="upiLinkText" style="word-break:break-all">${upiText}</span></p>
    <div class="modal-actions">
      ${canSendUpi ? '<button class="primary" id="sendUpiBtn">Send UPI Link</button>' : ''}
      <button class="secondary" onclick="closeModal()">Close</button>
    </div>
  `);
  return document.getElementById('sendUpiBtn');
}

async function startAICall(customer) {
  try {
    toast(`Simulating AI call for ${customer.name}...`);
    const initRes = await Api.initiateCall({
      customer_id: customer.id,
      customer_name: customer.name,
      phone_e164: customer.phone.replace(/\s+/g, ''),
      language: mapLangCode(customer.language),
      due_amount_inr: Number(customer.amount),
    });
    const callId = initRes.call.call_id;

    await Api.sendWebhookEvent({
      event_id: `evt_verify_${Date.now()}`,
      call_id: callId,
      event: 'turn_transcript',
      transcript: '1998',
      duration_sec: 15,
    });

    const turnRes = await Api.sendWebhookEvent({
      event_id: `evt_due_${Date.now()}`,
      call_id: callId,
      event: 'turn_transcript',
      transcript: 'हाँ लिंक भेज दो',
      duration_sec: 30,
    });

    const sendUpiBtn = renderCallModal(callId, turnRes.turn);
    if (sendUpiBtn) {
      sendUpiBtn.onclick = async () => {
        sendUpiBtn.disabled = true;
        const finalRes = await Api.sendWebhookEvent({
          event_id: `evt_upi_${Date.now()}`,
          call_id: callId,
          event: 'turn_transcript',
          transcript: 'हाँ बिल्कुल, अभी भेज दीजिए',
          duration_sec: 45,
        });
        const reminder = finalRes.turn?.payment_reminder;
        const upi = reminder?.upi_uri || finalRes.turn?.upi_uri || 'Generated (check backend log)';
        renderCallModal(callId, finalRes.turn, upi);
      };
    }
  } catch (err) {
    toast(`Backend offline: ${err.message}`);
  }
}

function renderCustomers(){
  let data=customers(), query=customerSearch.value.toLowerCase(), lang=languageFilter.value, status=statusFilter.value;
  data=data.filter(c=>(!query||Object.values(c).join(' ').toLowerCase().includes(query))&&(!lang||c.language===lang)&&(!status||c.status===status));
  if(window.sortAmounts) data.sort((a,b)=>window.sortAmounts*(a.amount-b.amount));
  customersTable.innerHTML=data.length?data.map(c=>`<tr><td><b>${c.name}</b><small>${c.id}</small></td><td>${c.phone}</td><td>${c.language}</td><td><b>${formatMoney(c.amount)}</b></td><td>${new Date(c.due).toLocaleDateString('en-IN',{day:'numeric',month:'short'})}</td><td>${badge(c.status)}</td><td>${c.lastCall}</td><td><button class="row-action" onclick="openCustomer('${c.id}')">•••</button></td></tr>`).join(''):`<tr><td colspan="8" class="empty">No customers match these filters.</td></tr>`;
  renderDashboardMetrics();
}

function customerForm(customer={}){
  const edit=!!customer.id;
  return `<h2>${edit?'Edit customer':'Add a customer'}</h2><p class="modal-sub">${edit?'Update account details and reminder preferences.':'Create an account ready for AI payment reminders.'}</p><form id="customerForm" class="form-grid"><label>Full name<input name="name" required value="${customer.name||''}"></label><label>Phone number<input name="phone" required pattern=".{10,}" value="${customer.phone||''}" placeholder="+91 98765 43210"></label><label>Email<input name="email" type="email" required value="${customer.email||''}"></label><label>Preferred language<select name="language">${['Hindi','Marathi','English','Kannada','Tamil'].map(x=>`<option ${customer.language===x?'selected':''}>${x}</option>`).join('')}</select></label><label>Amount due (₹)<input name="amount" type="number" min="1" required value="${customer.amount||''}"></label><label>Due date<input name="due" type="date" required value="${customer.due||''}"></label><label>Payment status<select name="status">${['Pending','Promise to Pay','Overdue','Paid'].map(x=>`<option ${customer.status===x?'selected':''}>${x}</option>`).join('')}</select></label><button class="primary full" type="submit">${edit?'Save changes':'Add customer'}</button></form>`;
}

function openCustomer(id){
  const c=customers().find(x=>x.id===id);
  openModal(`<h2>${c.name}</h2><p class="modal-sub">${c.id} · ${c.phone}</p><div class="detail-grid"><span>Outstanding<b>${formatMoney(c.amount)}</b></span><span>Language<b>${c.language}</b></span><span>Payment status<b>${badge(c.status)}</b></span><span>Last call<b>${c.lastCall}</b></span></div><div class="modal-actions"><button class="primary" id="callCustomer">Trigger AI Call</button><button class="secondary" id="editCustomer">Edit customer</button><button class="danger" id="deleteCustomer">Delete</button></div>`);
  callCustomer.onclick=()=>startAICall(c);
  editCustomer.onclick=()=>{modalContent.innerHTML=customerForm(c); bindCustomerForm(c.id)};
  deleteCustomer.onclick=()=>{if(confirm(`Delete ${c.name}? This cannot be undone.`)){saveCustomers(customers().filter(x=>x.id!==id));closeModal();renderCustomers();toast('Customer deleted');}};
}

function bindCustomerForm(editId){
  customerForm.onsubmit=e=>{
    e.preventDefault();
    const d=Object.fromEntries(new FormData(e.target));
    d.amount=Number(d.amount);
    let data=customers();
    if(editId){data=data.map(c=>c.id===editId?{...c,...d}:c);toast('Customer updated');}
    else{d.id=`VAK-${1030+data.length}`;d.lastCall='Not called yet';data.unshift(d);toast('Customer added to demo workspace');}
    saveCustomers(data);closeModal();renderCustomers();
  };
}

function initCustomers(){
  ['input','change'].forEach(ev=>[customerSearch,languageFilter,statusFilter].forEach(el=>el.addEventListener(ev,renderCustomers)));
  amountSort.onclick=()=>{window.sortAmounts=window.sortAmounts===1?-1:1;renderCustomers()};
  addCustomerBtn.onclick=()=>{openModal(customerForm());bindCustomerForm()};
  renderCustomers();
}