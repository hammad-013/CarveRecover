export const fileTypes = [
  // Images
  { id: 'jpeg',  label: 'JPEG',  group: 'Images' },
  { id: 'png',   label: 'PNG',   group: 'Images' },
  { id: 'gif',   label: 'GIF',   group: 'Images' },
  { id: 'bmp',   label: 'BMP',   group: 'Images' },
  { id: 'tiff',  label: 'TIFF',  group: 'Images' },
  { id: 'webp',  label: 'WebP',  group: 'Images' },
  { id: 'ico',   label: 'ICO',   group: 'Images' },
  { id: 'heic',  label: 'HEIC',  group: 'Images' },
  // Documents
  { id: 'pdf',   label: 'PDF',   group: 'Documents' },
  { id: 'docx',  label: 'DOCX',  group: 'Documents' },
  { id: 'xlsx',  label: 'XLSX',  group: 'Documents' },
  { id: 'pptx',  label: 'PPTX',  group: 'Documents' },
  { id: 'odt',   label: 'ODT',   group: 'Documents' },
  { id: 'rtf',   label: 'RTF',  group: 'Documents' },
  { id: 'epub',  label: 'EPUB',  group: 'Documents' },
  // Archives
  { id: 'zip',   label: 'ZIP',   group: 'Archives' },
  { id: 'gz',    label: 'GZ',    group: 'Archives' },
  { id: 'bz2',   label: 'BZ2',   group: 'Archives' },
  { id: 'xz',    label: 'XZ',    group: 'Archives' },
  { id: 'rar',   label: 'RAR',   group: 'Archives' },
  { id: '7z',    label: '7Z',    group: 'Archives' },
  // Audio and video
  { id: 'mp3',   label: 'MP3',   group: 'Audio and video' },
  { id: 'mp4',   label: 'MP4',   group: 'Audio and video' },
  { id: 'wav',   label: 'WAV',   group: 'Audio and video' },
  { id: 'flac',  label: 'FLAC',  group: 'Audio and video' },
  { id: 'avi',   label: 'AVI',   group: 'Audio and video' },
  // Other
  { id: 'sqlite', label: 'SQLite', group: 'Other' },
  { id: 'xml',    label: 'XML',    group: 'Other' },
  { id: 'json',   label: 'JSON',   group: 'Other' },
];

export const mockImage = {
  id:            1,
  filename:      'usb.dd',
  size_bytes:    20_971_520,
  sha256_before: 'a3f1e2c4b5d6071829e3f4a5b6c7d8e90f1a2b3c4d5e6f708192a3b4c5d6e7f8',
  sha256_after:  'a3f1e2c4b5d6071829e3f4a5b6c7d8e90f1a2b3c4d5e6f708192a3b4c5d6e7f8',
  uploaded_at:   '2026-12-04T10:15:00Z',
};

// Shared per-candidate shape used by both the normal and stress fixtures.
function cand(id, type, startSector, sectorCount, status, note, headerLength) {
  return {
    id,
    file_type:     type,
    start_offset:   startSector * 512,
    end_offset:     (startSector + sectorCount) * 512,
    size_bytes:     sectorCount * 512,
    status,
    note,
    header_length: headerLength,
    sha256: null, sha512: null, recovered_id: null,
  }
}

export const mockCandidates = [
  cand(1,  'jpeg',   2,     110, 'valid',        '', 3),
  cand(2,  'png',    160,   320, 'valid',        '', 4),
  cand(3,  'pdf',    600,   1200, 'valid',       '', 4),
  cand(4,  'zip',    2048,  2048, 'valid',       '', 4),
  cand(5,  'mp3',    4608,  1536, 'valid',       '', 3),
  cand(6,  'docx',   6400,   768, 'valid',       '', 4),
  cand(7,  'sqlite', 8192,  2048, 'valid',       '', 4),
  cand(8,  'gif',    10752,  512, 'valid',       '', 4),
  cand(9,  'jpeg',   12288,  512, 'corrupt',     'Footer marker missing; file appears truncated mid-stream', 3),
  cand(10, 'mp4',    14336, 6144, 'corrupt',     'moov atom not found; container structure invalid', 4),
  cand(11, 'png',    22016,  512, 'truncated',   'IEND chunk absent; image likely spans a bad sector', 4),
  cand(12, 'zip',    24064, 2048, 'size_guessed', 'Central directory missing; size estimated from local headers', 4),
  cand(13, 'bmp',    28160, 1024, 'size_guessed', 'BMP header declares size 0; size inferred from image dimensions', 2),
  cand(14, 'xml',    30720,  256, 'rejected',    'Header matched but content failed XML well-formedness check', 2),
]

// Entropy: 1000 values with zeroed, low, normal and near-8 regions.
function makeEntropy(count) {
  const values = []
  let seed = 0x1a2b3c4d
  const lcg = () => {
    seed = (seed * 1664525 + 1013904223) & 0xffffffff
    return (seed >>> 0) / 0x100000000
  }
  const push = (n, min, max) => {
    for (let i = 0; i < n; i++) values.push(Math.round((min + lcg() * (max - min)) * 100) / 100)
  }
  if (count >= 25600) {
    push(3200, 0, 0.08)    // zeroed
    push(3200, 0.3, 1.5)   // low
    push(6400, 3.0, 5.2)   // normal filesystem
    push(3200, 7.5, 8.0)   // compressed / encrypted
    push(3200, 0, 0.05)    // empty
    push(3200, 2.8, 5.5)   // normal
    push(1600, 7.6, 8.0)   // archive region
    push(1600, 0.5, 2.0)   // low
    push(3200, 3.5, 7.2)   // mixed
  } else {
    push(50, 0, 0.08)
    push(50, 0.3, 1.5)
    push(100, 3.0, 5.2)
    push(50, 7.5, 8.0)
    push(50, 0, 0.05)
    push(250, 2.8, 5.5)
    push(100, 7.6, 8.0)
    push(50, 0.5, 2.0)
    push(300, 3.5, 7.2)
  }
  while (values.length > count) values.pop()
  return values
}

export const mockEntropy = {
  block_size: 4096,
  values: makeEntropy(1000),
}

// 256 bytes that look like the start of a USB MBR / FAT image.
export const mockHex =
  'eb58904d53444f53352e302000020880' +
  'f80002000000000000a00001000c0200' +
  '00000000000000000000290f1234ab56' +
  '4e4f204e414d452020202046415433322' +
  '0202000000000000000000000000000' +
  '00000000000000000000000000000000' +
  '00000000000000000000000000000000' +
  '00000000000000000000000000000000' +
  'fa31c08ed0bc007cfb5007501f0e1f88' +
  '16247c8b0e187c884e02a00b7cb4088e' +
  'f083c61073068b0e0d7cebd68a16247c' +
  'b1068bf1b4078ac28af2cd13721af4a0' +
  'b57c8bd0860df0b40bcd1372c9a04f7c' +
  'b4088af0cd1372bfa0b57c8800b80102' +
  'cd1372a2a0b57c8a0024ff7430cd1372' +
  '1fa0b57c8800b8010bcd13720de83e00' +
  '0000000000000000000000000055aa'

// ---------------------------------------------------------------------------
// Stress fixtures (VITE_STRESS=true): 100 MB image, 5000 candidates,
// 25,600 entropy values. Built lazily and cached on first use.
// ---------------------------------------------------------------------------

export const STRESS_IMAGE = {
  ...mockImage,
  filename:   'stress-100mb.dd',
  size_bytes: 104_857_600,
}

let stressCandidates = null
export function getStressCandidates() {
  if (stressCandidates) return stressCandidates
  const statuses = ['valid', 'valid', 'valid', 'corrupt', 'truncated', 'size_guessed', 'rejected']
  const types = ['jpeg', 'png', 'pdf', 'zip', 'mp3', 'mp4', 'docx', 'sqlite', 'gif', 'bmp']
  stressCandidates = []
  for (let i = 0; i < 5000; i++) {
    const status = statuses[i % statuses.length]
    const type = types[i % types.length]
    const start = Math.floor((i / 5000) * STRESS_IMAGE.size_bytes / 512) * 512
    stressCandidates.push(cand(i + 1, type, start / 512, 64, status, '', 4))
  }
  return stressCandidates
}

let stressEntropy = null
export function getStressEntropy() {
  if (!stressEntropy) {
    stressEntropy = {
      block_size: 4096,
      values: makeEntropy(25600),
    }
  }
  return stressEntropy
}

// Deterministic byte generator so any hex window of the stress image is
// stable across page reloads and navigation.
export function stressHexAt(offset, length) {
  let seed = (offset >>> 0) ^ 0x9e3779b9
  let hex = ''
  for (let i = 0; i < length; i++) {
    seed = (seed * 1664525 + 1013904223) & 0xffffffff
    hex += ((seed >>> 24) & 0xff).toString(16).padStart(2, '0')
  }
  return hex
}
