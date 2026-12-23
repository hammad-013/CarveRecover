import {
  fileTypes,
  mockImage,
  mockCandidates,
  mockEntropy,
  mockHex,
  STRESS_IMAGE,
  getStressCandidates,
  getStressEntropy,
  stressHexAt,
} from './mock/mockData.js';

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';
const STRESS   = USE_MOCK && import.meta.env.VITE_STRESS === 'true';
const BASE     = '/api/v1';

const scanStartTimes = new Map();
const MOCK_SCAN_DURATION_MS = 6000;

function mockProgress(scanId) {
  if (!scanStartTimes.has(scanId)) scanStartTimes.set(scanId, Date.now());
  const elapsed = Date.now() - scanStartTimes.get(scanId);
  return Math.min(elapsed / MOCK_SCAN_DURATION_MS, 1);
}

async function apiFetch(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    credentials: 'include',
    ...options,
  });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body && body.detail) detail = body.detail;
    } catch {
      detail = res.statusText || detail;
    }
    throw { detail, status: res.status };
  }

  if (res.status === 204) return null;
  return res.json();
}

function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function hashFake(seed, length) {
  let s = seed * 0xdeadbeef;
  let result = '';
  while (result.length < length) {
    s = (s * 1664525 + 1013904223) & 0xffffffff;
    result += (s >>> 0).toString(16).padStart(8, '0');
  }
  return result.slice(0, length);
}

// Mock-mode image / candidates / entropy pickers (stress switches fixtures).
const mockImageNow    = () => (STRESS ? STRESS_IMAGE : mockImage);
const mockCandsNow   = () => (STRESS ? getStressCandidates() : mockCandidates);
const mockEntropyNow = () => (STRESS ? getStressEntropy() : mockEntropy);

// Endpoints

export async function uploadImage(file) {
  if (USE_MOCK) {
    await delay(600);
    return {
      ...mockImageNow(),
      filename:     file.name,
      size_bytes:   file.size || mockImageNow().size_bytes,
      uploaded_at:  new Date().toISOString(),
      sha256_after: null,
    };
  }

  const form = new FormData();
  form.append('file', file);
  return apiFetch('/images', { method: 'POST', body: form });
}

export async function getImage(id) {
  if (USE_MOCK) return { ...mockImageNow(), id };
  return apiFetch(`/images/${id}`);
}

export async function getHex(imageId, offset = 0, length = 256) {
  if (USE_MOCK) {
    await delay(80);
    // Deterministic bytes for any offset so paging shows fresh data.
    const hex = STRESS
      ? stressHexAt(offset, length)
      : offset === 0
        ? mockHex.replace(/\s/g, '').padEnd(length * 2, '0').slice(0, length * 2)
        : stressHexAt(offset, length);
    return { offset, length: hex.length / 2, hex };
  }
  return apiFetch(`/images/${imageId}/hex?offset=${offset}&length=${length}`);
}

export async function startScan(imageId, { types, sector_aligned, max_file_size }) {
  if (USE_MOCK) {
    await delay(300);
    const scanId = 1;
    scanStartTimes.set(scanId, Date.now());
    return { scan_id: scanId, status: 'running' };
  }
  return apiFetch(`/images/${imageId}/scans`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ types, sector_aligned, max_file_size }),
  });
}

export async function getScan(id) {
  if (USE_MOCK) {
    const progress     = mockProgress(id);
    const image        = mockImageNow();
    const bytesScanned = Math.round(progress * image.size_bytes);
    const finished     = progress >= 1;
    return {
      id,
      image_id:     image.id,
      status:       finished ? 'finished' : 'running',
      progress,
      bytes_scanned: bytesScanned,
      total_bytes:   image.size_bytes,
      duration_ms:   finished ? MOCK_SCAN_DURATION_MS : null,
      // Rejected candidates are stored only as a capped sample; the mock
      // reports the true total so the UI can show "showing N of M".
      rejected_total: STRESS ? 5000 : 1596,
      limit_reached: finished && STRESS,
    };
  }
  return apiFetch(`/scans/${id}`);
}

export async function getCandidates(scanId) {
  if (USE_MOCK) {
    const progress  = mockProgress(scanId);
    const all       = mockCandsNow();
    const revealed  = Math.ceil(progress * all.length);
    return all.slice(0, revealed);
  }
  return apiFetch(`/scans/${scanId}/candidates`);
}

export async function getEntropy(scanId) {
  if (USE_MOCK) {
    const progress = mockProgress(scanId);
    const ent      = mockEntropyNow();
    const revealed = Math.ceil(progress * ent.values.length);
    return { block_size: ent.block_size, values: ent.values.slice(0, revealed) };
  }
  return apiFetch(`/scans/${scanId}/entropy`);
}

export async function recoverCandidate(candidateId) {
  if (USE_MOCK) {
    await delay(500);
    const candidate = mockCandsNow().find(c => c.id === candidateId);
    if (!candidate) throw { detail: 'Candidate not found', status: 404 };
    if (candidate.recovered_id !== null) throw { detail: 'Candidate already recovered', status: 409 };
    const recoveredId = 100 + candidateId;
    const sha256 = hashFake(candidateId, 64);
    const sha512 = hashFake(candidateId, 128);
    candidate.recovered_id = recoveredId;
    candidate.sha256 = sha256;
    candidate.sha512 = sha512;
    return { recovered_id: recoveredId, sha256, sha512 };
  }
  return apiFetch(`/candidates/${candidateId}/recover`, { method: 'POST' });
}

// Mock mode keeps the real API path so the link shape matches production.
export function buildDownloadUrl(recoveredId) {
  return `${BASE}/recovered/${recoveredId}/download`;
}

export function buildReportUrl(scanId, format) {
  return `${BASE}/scans/${scanId}/report?format=${format}`;
}

export async function getFileTypes() {
  if (USE_MOCK) return fileTypes;
  return apiFetch('/file-types');
}

// Auth endpoints

let mockUser = { id: 1, username: 'demo', email: 'demo@example.com', role: 'analyst', created_at: new Date().toISOString() };

export async function getMe() {
  if (USE_MOCK) return mockUser;
  return apiFetch('/auth/me');
}

export async function login(identifier, password) {
  if (USE_MOCK) {
    await delay(250);
    if (!identifier || !password) throw { detail: 'invalid credentials', status: 401 };
    mockUser = { id: 1, username: identifier.split('@')[0], email: identifier, role: 'analyst', created_at: new Date().toISOString() };
    return mockUser;
  }
  return apiFetch('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ identifier, password }),
  });
}

export async function signup(username, email, password) {
  if (USE_MOCK) {
    await delay(250);
    mockUser = { id: 1, username, email, role: 'analyst', created_at: new Date().toISOString() };
    return mockUser;
  }
  return apiFetch('/auth/signup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, email, password }),
  });
}

export async function logout() {
  if (USE_MOCK) {
    mockUser = null;
    return { status: 'ok' };
  }
  return apiFetch('/auth/logout', { method: 'POST' });
}

export async function logoutAll() {
  if (USE_MOCK) {
    mockUser = null;
    return { status: 'ok', revoked: 1 };
  }
  return apiFetch('/auth/logout-all', { method: 'POST' });
}

export async function changePassword(current_password, new_password) {
  if (USE_MOCK) {
    await delay(250);
    return { status: 'ok', revoked_other_sessions: 0 };
  }
  return apiFetch('/auth/change-password', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ current_password, new_password }),
  });
}

export async function getActivity() {
  if (USE_MOCK) {
    return [
      { id: 1, event: 'login_success', entity: 'user', entity_id: 1, detail: 'username demo', created_at: new Date().toISOString() },
      { id: 2, event: 'scan_finish', entity: 'scan', entity_id: 1, detail: 'candidates 4', created_at: new Date().toISOString() },
    ];
  }
  return apiFetch('/auth/activity');
}

export async function listImages() {
  if (USE_MOCK) {
    const img = mockImageNow();
    return [{ ...img, scan_count: 1, recovered_count: 1 }];
  }
  return apiFetch('/images');
}

export async function deleteImage(id) {
  if (USE_MOCK) return { status: 'deleted', id };
  return apiFetch(`/images/${id}`, { method: 'DELETE' });
}

export async function listScans() {
  if (USE_MOCK) {
    const img = mockImageNow();
    return [{
      id: 1,
      image_id: img.id,
      image_filename: img.filename,
      image_size_bytes: img.size_bytes,
      integrity: 'match',
      status: 'finished',
      types: ['jpeg', 'png', 'pdf', 'zip'],
      sector_aligned: true,
      max_file_size: 10 * 1024 * 1024,
      progress: 1,
      bytes_scanned: img.size_bytes,
      rejected_total: 0,
      counts: { valid: 3, corrupt: 1, truncated: 1, size_guessed: 0, rejected: 0 },
      recovered_count: 1,
      started_at: new Date().toISOString(),
      finished_at: new Date().toISOString(),
      duration_ms: 6000,
    }];
  }
  return apiFetch('/scans');
}

export async function deleteScan(id) {
  if (USE_MOCK) return { status: 'deleted', id };
  return apiFetch(`/scans/${id}`, { method: 'DELETE' });
}
