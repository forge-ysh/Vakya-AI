const Api = {
  baseUrl: 'http://127.0.0.1:8000',
  webhookSecret: 'replace_with_local_secret',

  async request(path, options = {}) {
    const response = await fetch(`${this.baseUrl}${path}`, options);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
  },

  health() {
    return this.request('/health');
  },

  initiateCall(payload) {
    return this.request('/call/initiate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },

  sendWebhookEvent(payload) {
    return this.request('/webhook/telephony', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-webhook-secret': this.webhookSecret,
      },
      body: JSON.stringify(payload),
    });
  },
};