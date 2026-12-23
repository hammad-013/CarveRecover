// Pure visual helpers: bucketing and entropy colouring.

export function entropyToGray(v) {
  const clamped = Math.max(0, Math.min(8, Number(v) || 0));
  let gray = Math.round(255 - (clamped / 8) * (255 - 26));
  if (gray > 255) gray = 255;
  if (gray < 26) gray = 26;
  return gray;
}

export function summarizeEntropy(values) {
  const list = Array.isArray(values) ? values : [];
  if (list.length === 0) return { nearEmptyPct: 0, highPct: 0 };
  let nearEmpty = 0;
  let high = 0;
  for (const v of list) {
    if (v < 0.5) nearEmpty += 1;
    if (v > 7.5) high += 1;
  }
  return {
    nearEmptyPct: Math.round((nearEmpty / list.length) * 100),
    highPct: Math.round((high / list.length) * 100),
  };
}

// Worst status wins in this order when a bucket merges several candidates.
const STATUS_RANK = ['corrupt', 'truncated', 'size_guessed', 'valid', 'rejected'];

function worstStatus(statuses) {
  for (const s of STATUS_RANK) {
    if (statuses.includes(s)) return s;
  }
  return 'rejected';
}

// Converts candidates to pixel space and merges overlapping/touching buckets
// so the disk map draws a bounded number of elements even for 5000 candidates.
export function bucketCandidates(candidates, imageSize, widthPx) {
  const list = Array.isArray(candidates) ? candidates.slice() : [];
  if (list.length === 0 || !imageSize || imageSize <= 0) return [];
  const width = Math.max(0, Number(widthPx) || 0);

  list.sort((a, b) => (a.start_offset ?? 0) - (b.start_offset ?? 0));

  const buckets = [];
  for (const c of list) {
    const start = Math.max(0, Number(c.start_offset) || 0);
    const end = Math.max(start, Number(c.end_offset) || start);
    let px = Math.floor((start / imageSize) * width);
    if (px > width) px = width;
    let pxEnd = Math.ceil((end / imageSize) * width);
    if (pxEnd < px + 2) pxEnd = px + 2;

    const last = buckets[buckets.length - 1];
    if (last && px <= last.px + last.width) {
      // Merge into the current bucket: extend its extent, keep ids in order.
      const newEnd = Math.max(last.px + last.width, pxEnd);
      last.ids.push(c.id);
      last.count += 1;
      last.statuses.push(c.status);
      last.endOffset = Math.max(last.endOffset, end);
      last.px = Math.min(last.px, px);
      last.width = newEnd - last.px;
      last.worstStatus = worstStatus(last.statuses);
    } else {
      buckets.push({
        px,
        width: pxEnd - px,
        ids: [c.id],
        count: 1,
        statuses: [c.status],
        worstStatus: c.status,
        firstStart: start,
        endOffset: end,
      });
    }
  }

  for (const b of buckets) {
    delete b.statuses;
  }
  return buckets;
}
