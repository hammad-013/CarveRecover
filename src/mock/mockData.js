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
  { id: 'rtf',   label: 'RTF',   group: 'Documents' },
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

export const mockCandidates = [
  {
    id: 1,
    file_type:    'jpeg',
    start_offset: 512 * 2,          
    end_offset:   512 * 112,        
    size_bytes:   512 * 110,        
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 3,
    recovered_id: null,
  },
  {
    id: 2,
    file_type:    'png',
    start_offset: 512 * 160,        
    end_offset:   512 * 480,        
    size_bytes:   512 * 320,        
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 3,
    file_type:    'pdf',
    start_offset: 512 * 600,        
    end_offset:   512 * 1800,       
    size_bytes:   512 * 1200,       
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 4,
    file_type:    'zip',
    start_offset: 512 * 2048,       
    end_offset:   512 * 4096,       
    size_bytes:   512 * 2048,       
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 5,
    file_type:    'mp3',
    start_offset: 512 * 4608,       
    end_offset:   512 * 6144,       
    size_bytes:   512 * 1536,       
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 3,
    recovered_id: null,
  },
  {
    id: 6,
    file_type:    'docx',
    start_offset: 512 * 6400,       
    end_offset:   512 * 7168,       
    size_bytes:   512 * 768,        
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 7,
    file_type:    'sqlite',
    start_offset: 512 * 8192,       
    end_offset:   512 * 10240,      
    size_bytes:   512 * 2048,       
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 8,
    file_type:    'gif',
    start_offset: 512 * 10752,      
    end_offset:   512 * 11264,      
    size_bytes:   512 * 512,        
    status:       'valid',
    note:         '',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 9,
    file_type:    'jpeg',
    start_offset: 512 * 12288,      
    end_offset:   512 * 12800,      
    size_bytes:   512 * 512,        
    status:       'corrupt',
    note:         'Footer marker missing; file appears truncated mid-stream',
    sha256:       null,
    sha512:       null,
    header_length: 3,
    recovered_id: null,
  },
  {
    id: 10,
    file_type:    'mp4',
    start_offset: 512 * 14336,      
    end_offset:   512 * 20480,      
    size_bytes:   512 * 6144,       
    status:       'corrupt',
    note:         'moov atom not found; container structure invalid',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 11,
    file_type:    'png',
    start_offset: 512 * 22016,      
    end_offset:   512 * 22528,      
    size_bytes:   512 * 512,        
    status:       'truncated',
    note:         'IEND chunk absent; image likely spans a bad sector',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 12,
    file_type:    'zip',
    start_offset: 512 * 24064,      
    end_offset:   512 * 26112,      
    size_bytes:   512 * 2048,       
    status:       'size_guessed',
    note:         'Central directory missing; size estimated from local headers',
    sha256:       null,
    sha512:       null,
    header_length: 4,
    recovered_id: null,
  },
  {
    id: 13,
    file_type:    'bmp',
    start_offset: 512 * 28160,      
    end_offset:   512 * 29184,      
    size_bytes:   512 * 1024,       
    status:       'size_guessed',
    note:         'BMP header declares size 0; size inferred from image dimensions',
    sha256:       null,
    sha512:       null,
    header_length: 2,
    recovered_id: null,
  },
  {
    id: 14,
    file_type:    'xml',
    start_offset: 512 * 30720,      
    end_offset:   512 * 30976,      
    size_bytes:   512 * 256,        
    status:       'rejected',
    note:         'Header matched but content failed XML well-formedness check',
    sha256:       null,
    sha512:       null,
    header_length: 2,
    recovered_id: null,
  },
];

// Entropy 
// 1000 values, 0–8 bits/byte.
// Regions of interest:
//   0–49    : near-zero  (empty / zeroed sectors)
//   50–99   : low (0.3–1.5)
//   100–199 : normal filesystem (3–5)
//   200–249 : high entropy — compressed / encrypted (7.5–8)
//   250–299 : near-zero again (more empty space)
//   300–549 : normal filesystem (3–5)
//   550–649 : high entropy (7.5–8)  — large archive / mp4 region
//   650–699 : low (0.5–2)
//   700–999 : normal-high mix (4–7)
function makeEntropy() {
  const values = [];
  let seed = 0x1a2b3c4d;
  function lcg() {
    seed = (seed * 1664525 + 1013904223) & 0xffffffff;
    return (seed >>> 0) / 0x100000000;
  }

  function push(min, max) {
    const v = min + lcg() * (max - min);
    values.push(Math.round(v * 100) / 100);
  }

  for (let i = 0; i < 50; i++)  push(0, 0.08);       // zeroed sectors
  for (let i = 0; i < 50; i++)  push(0.3, 1.5);       // low
  for (let i = 0; i < 100; i++) push(3.0, 5.2);       // normal FS
  for (let i = 0; i < 50; i++)  push(7.5, 8.0);       // compressed
  for (let i = 0; i < 50; i++)  push(0, 0.05);        // empty
  for (let i = 0; i < 250; i++) push(2.8, 5.5);       // normal FS
  for (let i = 0; i < 100; i++) push(7.6, 8.0);       // archive / video
  for (let i = 0; i < 50; i++)  push(0.5, 2.0);       // low
  for (let i = 0; i < 300; i++) push(3.5, 7.2);       // normal-high mix

  return values;  
}

export const mockEntropy = {
  block_size: 4096,
  values:     makeEntropy(),
};

// Hex data 
// 256 bytes that look like the start of a USB MBR / small FAT image.
// First 2 bytes: EB 58 (x86 JMP short), then OEM signature "MSDOS5.0",
// followed by BPB fields and the rest filled with plausible values.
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
  '0000000000000000000000000055aa';

export const mockHexPadded = mockHex.replace(/\s/g, '').padEnd(512, '00').slice(0, 512);
