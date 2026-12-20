const Api = {
  baseUrl: window.VAKYA_API_BASE_URL || localStorage.getItem('vakya_api_base_url') || 'http://127.0.0.1:8000',

  async request(path, options = {}) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 8000);

    try {
      const response = await fetch(`${this.baseUrl}${path}`, {
        ...options,
        signal: controller.signal,
      });

      const contentType = response.headers.get('content-type') || '';
      const body = contentType.includes('application/json')
        ? await response.json()
        : await response.text();

      if (!response.ok) {
        const detail = typeof body === 'object' && body.detail ? body.detail : `HTTP ${response.status}`;
        throw new Error(detail);
      }

      return body;
    } catch (error) {
      if (error.name === 'AbortError') throw new Error('API request timed out');
      if (error instanceof TypeError) throw new Error(`Cannot reach API at ${this.baseUrl}`);
      throw error;
    } finally {
      clearTimeout(timeoutId);
    }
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
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  },
};