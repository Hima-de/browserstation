/**
 * BrowserStation JavaScript SDK
 * Client-side library for BrowserStation remote browser API
 */

class BrowserStationClient {
  constructor(options = {}) {
    this.apiKey = options.apiKey || localStorage.getItem('browserstation_api_key');
    this.baseUrl = options.baseUrl || options.apiUrl || 'http://localhost:8050';
    this.projectId = options.projectId || null;
    this.contextId = options.contextId || null;
    
    this.headers = {
      'Content-Type': 'application/json',
    };
    if (this.apiKey) {
      this.headers['X-API-Key'] = this.apiKey;
    }
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const config = {
      ...options,
      headers: {
        ...this.headers,
        ...options.headers,
      },
    };

    const response = await fetch(url, config);
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }
    return response.json();
  }

  // Health
  async health() {
    return this.request('/');
  }

  // Browser Sessions
  async createBrowser(config = {}) {
    if (this.projectId) config.project_id = this.projectId;
    if (this.contextId) config.context_id = this.contextId;
    
    const response = await this.request('/browsers', {
      method: 'POST',
      body: JSON.stringify(config),
    });
    
    return new BrowserSession(response.browser_id, this);
  }

  async listBrowsers(options = {}) {
    const params = new URLSearchParams();
    if (options.page) params.append('page', options.page);
    if (options.pageSize) params.append('page_size', options.pageSize);
    if (options.state) params.append('state', options.state);
    
    return this.request(`/browsers?${params}`);
  }

  async getBrowser(browserId) {
    return this.request(`/browsers/${browserId}`);
  }

  async deleteBrowser(browserId) {
    return this.request(`/browsers/${browserId}`, { method: 'DELETE' });
  }

  async extendTimeout(browserId, seconds = 300) {
    return this.request(`/browsers/${browserId}/extend?seconds=${seconds}`, { method: 'POST' });
  }

  // Recording
  async startRecording(browserId) {
    return this.request(`/browsers/${browserId}/recordings/start`, { method: 'POST' });
  }

  async stopRecording(browserId) {
    return this.request(`/browsers/${browserId}/recordings/stop`, { method: 'POST' });
  }

  // Contexts (Session Persistence)
  async createContext(name = null, projectId = null) {
    const params = new URLSearchParams();
    if (name) params.append('name', name);
    if (projectId) params.append('project_id', projectId);
    
    return this.request(`/contexts?${params}`, { method: 'POST' });
  }

  async getContext(contextId) {
    return this.request(`/contexts/${contextId}`);
  }

  async updateContext(contextId, browserId) {
    return this.request(`/contexts/${contextId}?browser_id=${browserId}`, { method: 'PUT' });
  }

  async listContexts(projectId = null) {
    const params = projectId ? `?project_id=${projectId}` : '';
    return this.request(`/contexts${params}`);
  }

  async deleteContext(contextId) {
    return this.request(`/contexts/${contextId}`, { method: 'DELETE' });
  }

  // Projects
  async createProject(name, defaultStealth = 'basic') {
    return this.request(`/projects?name=${encodeURIComponent(name)}&default_stealth=${defaultStealth}`, {
      method: 'POST',
    });
  }

  async getProject(projectId) {
    return this.request(`/projects/${projectId}`);
  }

  async updateProject(projectId, updates) {
    // Convert updates to query params or PATCH body
    return this.request(`/projects/${projectId}`, { 
      method: 'PATCH',
      body: JSON.stringify(updates),
    });
  }

  async listProjects() {
    return this.request('/projects');
  }

  async deleteProject(projectId) {
    return this.request(`/projects/${projectId}`, { method: 'DELETE' });
  }

  // Usage
  async getBrowserUsage(browserId) {
    return this.request(`/usage/browsers/${browserId}`);
  }

  async getUserUsage() {
    return this.request('/usage/user');
  }

  // Helpers
  getWebSocketUrl(browserId, path = 'devtools/browser') {
    const wsProtocol = this.baseUrl.startsWith('https') ? 'wss' : 'ws';
    const baseUrl = this.baseUrl.replace(/^https?/, wsProtocol);
    return `${baseUrl}/ws/browsers/${browserId}/${path}`;
  }
}

class BrowserSession {
  constructor(browserId, client) {
    this.browserId = browserId;
    this.client = client;
    this._ws = null;
    this._listeners = new Map();
  }

  get websocketUrl() {
    return this.client.getWebSocketUrl(this.browserId);
  }

  async connect() {
    return new Promise((resolve, reject) => {
      this._ws = new WebSocket(this.websocketUrl);
      
      this._ws.onopen = () => resolve();
      this._ws.onerror = reject;
      this._ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        this._emit('message', data);
      };
      this._ws.onclose = () => {
        this._emit('close');
      };
    });
  }

  disconnect() {
    if (this._ws) {
      this._ws.close();
      this._ws = null;
    }
  }

  send(data) {
    if (this._ws && this._ws.readyState === WebSocket.OPEN) {
      this._ws.send(typeof data === 'string' ? data : JSON.stringify(data));
    }
  }

  on(event, callback) {
    if (!this._listeners.has(event)) {
      this._listeners.set(event, []);
    }
    this._listeners.get(event).push(callback);
  }

  off(event, callback) {
    if (this._listeners.has(event)) {
      const callbacks = this._listeners.get(event);
      const index = callbacks.indexOf(callback);
      if (index > -1) callbacks.splice(index, 1);
    }
  }

  _emit(event, data) {
    if (this._listeners.has(event)) {
      this._listeners.get(event).forEach(cb => cb(data));
    }
  }

  async getInfo() {
    return this.client.getBrowser(this.browserId);
  }

  async delete() {
    return this.client.deleteBrowser(this.browserId);
  }

  async extendTimeout(seconds = 300) {
    return this.client.extendTimeout(this.browserId, seconds);
  }

  async startRecording() {
    return this.client.startRecording(this.browserId);
  }

  async stopRecording() {
    return this.client.stopRecording(this.browserId);
  }

  // CDP Methods
  async evaluate(expression) {
    return this.sendCommand('Runtime.evaluate', { expression, returnByValue: true });
  }

  async navigate(url) {
    return this.sendCommand('Page.navigate', { url });
  }

  async reload() {
    return this.sendCommand('Page.reload');
  }

  async screenshot(options = {}) {
    return this.sendCommand('Page.captureScreenshot', {
      format: options.format || 'png',
      ...options,
    });
  }

  async sendCommand(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = Date.now();
      const handler = (data) => {
        if (data.id === id) {
          this.off('message', handler);
          resolve(data);
        }
      };
      this.on('message', handler);
      this.send({ id, method, params });
      
      // Timeout after 30 seconds
      setTimeout(() => {
        this.off('message', handler);
        reject(new Error('Command timeout'));
      }, 30000);
    });
  }
}

// Browser Configuration Builder
class BrowserConfig {
  constructor() {
    this._config = {
      viewport_width: 1920,
      viewport_height: 1080,
      headless: true,
      stealth: 'basic',
      timeout: 30,
      max_idle_seconds: 300,
    };
  }

  viewport(width, height) {
    this._config.viewport_width = width;
    this._config.viewport_height = height;
    return this;
  }

  headless(enabled = true) {
    this._config.headless = enabled;
    return this;
  }

  stealth(level) {
    this._config.stealth = level;
    return this;
  }

  withProxy(host, port, username = null, password = null, protocol = 'http') {
    this._config.proxy = {
      enabled: true,
      host,
      port,
      username,
      password,
      protocol,
    };
    return this;
  }

  withExtension(crxUrl) {
    this._config.extension = {
      enabled: true,
      crx_url: crxUrl,
    };
    return this;
  }

  withRecording(fps = 30) {
    this._config.recording = {
      enabled: true,
      fps,
    };
    return this;
  }

  withContext(contextId) {
    this._config.context_id = contextId;
    return this;
  }

  withProject(projectId) {
    this._config.project_id = projectId;
    return this;
  }

  locale(locale) {
    this._config.locale = locale;
    return this;
  }

  timezone(timezone, offset) {
    this._config.timezone = timezone;
    this._config.timezone_offset = offset;
    return this;
  }

  userAgent(userAgent) {
    this._config.user_agent = userAgent;
    return this;
  }

  build() {
    return { ...this._config };
  }
}

// Export for different environments
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { BrowserStationClient, BrowserSession, BrowserConfig };
} else if (typeof window !== 'undefined') {
  window.BrowserStation = { BrowserStationClient, BrowserSession, BrowserConfig };
} else if (typeof self !== 'undefined') {
  self.BrowserStation = { BrowserStationClient, BrowserSession, BrowserConfig };
}

export { BrowserStationClient, BrowserSession, BrowserConfig };
export default BrowserStationClient;
