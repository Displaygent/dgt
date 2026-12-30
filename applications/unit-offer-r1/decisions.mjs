// Local policies over a trusted, atomic batch reader. No decision is an authorization.
export function assess(readMany, queries, purpose) {
  if (!['checkout', 'delivery_free', 'money_only'].includes(purpose)) throw Error('purpose');
  const rows = readMany(queries);
  if (!Array.isArray(rows) || rows.length !== queries.length || !rows.length || rows.length > 24) {
    throw Error('batch mismatch');
  }
  return rows.map((row, i) => {
    const [sku, variant, cap] = queries[i];
    if (row.slice(0, 3).some((value, k) => value !== rows[0][k]) ||
        row[3] !== sku || row[8][1] !== variant || row[11] !== 0) throw Error('scope');
    const [, , , p, f] = row[8];
    if (purpose === 'money_only') {
      // A known lower bound can rule out an offer even when the full price is unknown.
      if ((Number.isInteger(p) && p > cap) || (Number.isInteger(f) && f > cap)) return 'no';
      if (row[9] === '?') return 'hold';
      return row[9] <= cap ? 'yes' : 'no';
    }
    if (purpose === 'delivery_free' && Number.isInteger(f) && f > 0) return 'no';
    return row[10];
  });
}
