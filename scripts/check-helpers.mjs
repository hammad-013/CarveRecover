// Dependency-free check for the pure helpers. Run with: npm run check-helpers
import assert from 'node:assert/strict';

import {
  formatBytes, formatOffset, parseOffset, hexToRows,
} from '../src/lib/format.js';
import {
  entropyToGray, summarizeEntropy, bucketCandidates,
} from '../src/lib/visual.js';

let failures = 0;
function check(name, fn) {
  try {
    fn();
    console.log(`ok   ${name}`);
  } catch (err) {
    failures += 1;
    console.log(`FAIL ${name}: ${err.message}`);
  }
}

check('formatBytes basics', () => {
  assert.equal(formatBytes(0), '0 B');
  assert.equal(formatBytes(1023), '1023 B');
  assert.equal(formatBytes(1024), '1.0 KB');
  assert.equal(formatBytes(55296), '54.0 KB');
  assert.equal(formatBytes(20971520), '20.0 MB');
});

check('formatBytes edge values', () => {
  assert.equal(formatBytes(-5), '0 B');
  assert.equal(formatBytes(NaN), '0 B');
  assert.equal(formatBytes(1073741824), '1.0 GB');
});

check('formatOffset', () => {
  assert.equal(formatOffset(0), '0x00000000');
  assert.equal(formatOffset(1048576), '0x00100000');
  assert.equal(formatOffset(255), '0x000000ff');
});

check('parseOffset accepts decimal and hex', () => {
  assert.equal(parseOffset('0x100'), 256);
  assert.equal(parseOffset('256'), 256);
  assert.equal(parseOffset('  0X1F '), 31);
  assert.equal(parseOffset('0'), 0);
});

check('parseOffset rejects junk', () => {
  for (const bad of ['abc', '-5', '', '1e3', '0x', '12 34', null]) {
    assert.equal(parseOffset(bad), null, `expected null for ${JSON.stringify(bad)}`);
  }
});

check('hexToRows makes rows of 16 with ascii dots', () => {
  const hex = '41'.repeat(40) + '0001ff7f80';  // 45 bytes -> rows of 16, 16, 13
  const rows = hexToRows(hex, 100);
  assert.equal(rows.length, 3);
  assert.deepEqual(rows[0].bytes, Array(16).fill(0x41));
  assert.equal(rows[0].offset, 100);
  assert.equal(rows[0].ascii, 'AAAAAAAAAAAAAAAA');
  assert.equal(rows[2].bytes.length, 13);
  assert.equal(rows[2].ascii, 'AAAAAAAA.....'); // 8 A's then five non-printables
});

check('hexToRows throws on invalid hex', () => {
  assert.throws(() => hexToRows('abc', 0), /invalid hex/);   // odd length
  assert.throws(() => hexToRows('zz', 0), /invalid hex/);    // non-hex chars
});

check('entropyToGray maps and clamps', () => {
  assert.equal(entropyToGray(0), 255);
  assert.equal(entropyToGray(8), 26);
  assert.equal(entropyToGray(4), 141);
  assert.equal(entropyToGray(-1), 255);
  assert.equal(entropyToGray(9), 26);
});

check('summarizeEntropy percentages', () => {
  assert.deepEqual(summarizeEntropy([0, 0, 8, 4]), { nearEmptyPct: 50, highPct: 25 });
  assert.deepEqual(summarizeEntropy([]), { nearEmptyPct: 0, highPct: 0 });
  assert.deepEqual(summarizeEntropy([8, 8, 8, 8]), { nearEmptyPct: 0, highPct: 100 });
});

const CANDS = [
  { id: 'a', start_offset: 0, end_offset: 5, status: 'valid' },
  { id: 'b', start_offset: 5, end_offset: 10, status: 'rejected' },
  { id: 'c', start_offset: 500, end_offset: 600, status: 'corrupt' },
];

check('bucketCandidates merges touching candidates', () => {
  const buckets = bucketCandidates(CANDS, 1000, 100);
  assert.equal(buckets.length, 2);
  assert.equal(buckets[0].px, 0);
  assert.equal(buckets[0].width, 2);
  assert.equal(buckets[0].count, 2);
  assert.deepEqual(buckets[0].ids, ['a', 'b']);
  assert.equal(buckets[1].px, 50);
  assert.equal(buckets[1].width, 10);
  assert.equal(buckets[1].count, 1);
});

check('bucketCandidates worst status precedence', () => {
  const cands = [
    { id: 'v', start_offset: 0, end_offset: 4, status: 'valid' },
    { id: 'c', start_offset: 2, end_offset: 6, status: 'corrupt' },
  ];
  const buckets = bucketCandidates(cands, 1000, 100);
  assert.equal(buckets.length, 1);
  assert.equal(buckets[0].worstStatus, 'corrupt');
});

check('bucketCandidates edge conditions', () => {
  assert.deepEqual(bucketCandidates([], 1000, 100), []);          // empty list
  assert.deepEqual(bucketCandidates(CANDS, 0, 100), []);          // zero image size
  assert.deepEqual(bucketCandidates(CANDS, 1000, 0).length, 1);   // zero width collapses
  // candidate at the very end of the image stays inside the bar
  const tail = [{ id: 't', start_offset: 990, end_offset: 1000, status: 'valid' }];
  const [b] = bucketCandidates(tail, 1000, 100);
  assert.equal(b.px, 99);
  assert.ok(b.px + b.width <= 102);
});

check('bucketCandidates bounds merge count for stress', () => {
  const many = Array.from({ length: 5000 }, (_, i) => ({
    id: i, start_offset: i * 2, end_offset: i * 2 + 1, status: 'valid',
  }));
  const buckets = bucketCandidates(many, 100000, 1000);
  assert.ok(buckets.length <= 600, `too many buckets: ${buckets.length}`);
  let total = 0;
  for (const b of buckets) total += b.count;
  assert.equal(total, 5000);
});

if (failures > 0) {
  console.log(`${failures} check(s) failed`);
  process.exit(1);
}
console.log('all helper checks passed');
