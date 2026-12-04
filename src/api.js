import {
  fileTypes,
  mockImage,
  mockCandidates,
  mockEntropy,
  mockHexPadded,
} from './mock/mockData.js';

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';
const BASE     = '/api/v1';

const scanStartTimes = new Map();  // scanId --> timestamp (ms)

const MOCK_SCAN_DURATION_MS = 6000;

function mockProgress(scanId) {
  if (!scanStartTimes.has(scanId)) {
    scanStartTimes.set(scanId, Date.now());
  }
  const elapsed = Date.now() - scanStartTimes.get(scanId);
  return Math.min(elapsed / MOCK_SCAN_DURATION_MS, 1);
}

async function apiFetch(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, options);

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

// Endpoints

export async function uploadImage(file) {
  if (USE_MOCK) {
    await delay(600);
    return {
      ...mockImage,
      filename:    file.name,
      size_bytes:  file.size || mockImage.size_bytes,
      uploaded_at: new Date().toISOString(),
      sha256_after: null, 
    };
  }

  const form = new FormData();
  form.append('file', file);
  return apiFetch('/images', { method: 'POST', body: form });
}

export async function getImage(id) {
  if (USE_MOCK) {
    return { ...mockImage, id };
  }
  return apiFetch(`/images/${id}`);
}

export async function getHex(imageId, offset = 0, length = 256) {
  if (USE_MOCK) {
    await delay(80);
    const totalBytes = mockHexPadded.length / 2;  // 256 bytes
    const safeOffset = offset % totalBytes;
    const start = safeOffset * 2;
    const end   = start + length * 2;
    const hex   = mockHexPadded.slice(start, end).padEnd(length * 2, '00');
    return { offset, length, hex };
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
    const totalBytes   = mockImage.size_bytes;
    const bytesScanned = Math.round(progress * totalBytes);
    const finished     = progress >= 1;
    return {
      id,
      image_id:     mockImage.id,
      status:       finished ? 'finished' : 'running',
      progress,
      bytes_scanned: bytesScanned,
      total_bytes:   totalBytes,
      duration_ms:   finished ? MOCK_SCAN_DURATION_MS : null,
    };
  }
  return apiFetch(`/scans/${id}`);
}

export async function getCandidates(scanId) {
  if (USE_MOCK) {
    const progress = mockProgress(scanId);
    const total    = mockCandidates.length;
    const revealed = Math.ceil(progress * total);
    return mockCandidates.slice(0, revealed);
  }
  return apiFetch(`/scans/${scanId}/candidates`);
}

export async function getEntropy(scanId) {
  if (USE_MOCK) {
    const progress = mockProgress(scanId);
    const total    = mockEntropy.values.length;
    const revealed = Math.ceil(progress * total);
    return {
      block_size: mockEntropy.block_size,
      values:     mockEntropy.values.slice(0, revealed),
    };
  }
  return apiFetch(`/scans/${scanId}/entropy`);
}

export async function recoverCandidate(candidateId) {
  if (USE_MOCK) {
    await delay(500);
    const candidate = mockCandidates.find(c => c.id === candidateId);
    if (!candidate) {
      throw { detail: 'Candidate not found', status: 404 };
    }
    if (candidate.recovered_id !== null) {
      throw { detail: 'Candidate already recovered', status: 409 };
    }
    const recoveredId = 100 + candidateId;
    candidate.recovered_id = recoveredId;
    const sha256 = hashFake(candidateId, 64);
    const sha512 = hashFake(candidateId, 128);
    candidate.sha256 = sha256;
    candidate.sha512 = sha512;
    return { recovered_id: recoveredId, sha256, sha512 };
  }
  return apiFetch(`/candidates/${candidateId}/recover`, { method: 'POST' });
}

export function buildDownloadUrl(recoveredId) {
  if (USE_MOCK) {
    return `data:text/plain;charset=utf-8,Mock%20recovered%20file%20${recoveredId}`;
  }
  return `${BASE}/recovered/${recoveredId}/download`;
}

export function buildReportUrl(scanId, format) {
  if (USE_MOCK) {
    const content = format === 'html'
      ? `<html><body><h1>CarveRecover Report</h1><p>Scan ${scanId} mock report.</p></body></html>`
      : JSON.stringify({ scan_id: scanId, candidates: mockCandidates }, null, 2);
    const mime = format === 'html' ? 'text/html' : 'application/json';
    return `data:${mime};charset=utf-8,${encodeURIComponent(content)}`;
  }
  return `${BASE}/scans/${scanId}/report?format=${format}`;
}

export async function getFileTypes() {
  if (USE_MOCK) {
    return fileTypes;
  }
  return apiFetch('/file-types');
}

// Internal helpers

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