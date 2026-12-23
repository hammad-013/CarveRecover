// Pure formatting helpers shared by every component.

export function formatBytes(n) {
  if (!Number.isFinite(n) || n <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0;
  let value = n;
  while (value >= 1024 && i < units.length - 1) {
    value /= 1024;
    i += 1;
  }
  return i === 0 ? `${Math.round(value)} B` : `${value.toFixed(1)} ${units[i]}`;
}

export function formatOffset(n) {
  const num = Number(n) || 0;
  return `0x${num.toString(16).padStart(8, '0')}`;
}

// Accepts decimal or hex ("0x1f", "0X1F", " 256 "), returns null when invalid.
export function parseOffset(text) {
  if (typeof text !== 'string') return null;
  const raw = text.trim();
  if (raw === '') return null;
  const hex = /^0[xX][0-9a-fA-F]+$/;
  const dec = /^[0-9]+$/;
  if (hex.test(raw)) return parseInt(raw.slice(2), 16);
  if (dec.test(raw)) {
    const n = parseInt(raw, 10);
    return Number.isSafeInteger(n) && n >= 0 ? n : null;
  }
  return null;
}

// Turns a lowercase hex string into rows of 16 bytes.
// Throws Error("invalid hex") for odd length or non-hex input.
export function hexToRows(hexString, startOffset = 0) {
  const clean = typeof hexString === 'string' ? hexString.replace(/\s/g, '').toLowerCase() : '';
  if (clean.length === 0 || clean.length % 2 !== 0 || !/^[0-9a-f]*$/.test(clean)) {
    throw new Error('invalid hex');
  }

  const bytes = [];
  for (let i = 0; i < clean.length; i += 2) {
    bytes.push(parseInt(clean.slice(i, i + 2), 16));
  }

  const rows = [];
  for (let i = 0; i < bytes.length; i += 16) {
    const slice = bytes.slice(i, i + 16);
    const ascii = slice
      .map(b => (b >= 0x20 && b <= 0x7e ? String.fromCharCode(b) : '.'))
      .join('');
    rows.push({ offset: startOffset + i, bytes: slice, ascii });
  }
  return rows;
}
