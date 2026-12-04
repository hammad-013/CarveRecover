export function formatBytes(n) {
  if (n === 0) return '0 B';
  const units = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];
  const i = Math.min(Math.floor(Math.log2(n) / 10), units.length - 1);
  const value = n / Math.pow(1024, i);
  return i === 0 ? `${n} B` : `${value.toFixed(1)} ${units[i]}`;
}

export function formatOffset(n) {
  const hex = n.toString(16).toUpperCase().padStart(8, '0');
  return `0x${hex} (${n})`;
}

export function formatOffsetHex(n) {
  return `0x${n.toString(16).toUpperCase().padStart(8, '0')}`;
}

export function hexToRows(hexString, startOffset = 0) {
  if (!hexString || hexString.length === 0) return [];

  const clean = hexString.replace(/\s/g, '').toLowerCase();

  const byteStrings = [];
  for (let i = 0; i + 1 <= clean.length; i += 2) {
    byteStrings.push(clean.slice(i, i + 2));
  }

  const rows = [];
  const ROW = 16;

  for (let rowStart = 0; rowStart < byteStrings.length; rowStart += ROW) {
    const slice = byteStrings.slice(rowStart, rowStart + ROW);

    const bytes = slice.concat(Array(ROW - slice.length).fill(''));

    const ascii = slice.map(b => {
      const code = parseInt(b, 16);
      return code >= 0x20 && code <= 0x7e ? String.fromCharCode(code) : '.';
    }).join('');

    rows.push({
      offset: startOffset + rowStart,
      bytes,
      ascii,
    });
  }

  return rows;
}
