/* Future FastAPI adapter. Swap local methods for fetch calls when the API is live. */
const Api = {
  baseUrl: '/api',
  async request(path, options = {}) { const response = await fetch(`${this.baseUrl}${path}`, options); if (!response.ok) throw new Error('Request failed'); return response.json(); },
  customers: { list: () => Api.request('/customers'), create: data => Api.request('/customers',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}), update: (id,data) => Api.request(`/customers/${id}`,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}), remove: id => Api.request(`/customers/${id}`,{method:'DELETE'}) },
  calls: { list: () => Api.request('/calls'), outcome: data => Api.request('/calls/outcome',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}) },
  payments: () => Api.request('/payments'), followups: () => Api.request('/followups'), dashboard: () => Api.request('/analytics/dashboard'), costs: () => Api.request('/analytics/costs')
};
