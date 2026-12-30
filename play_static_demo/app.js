const RECEIPT = {"input_digest":"72dec177a6a80d5e8b00a28c69cfc6f7df3ce5deb07409d85e9345ab397e14a9","merkle_proofs":[{"leaf_digest":"79fa11be71322ec2c72ce9a751320b255a07517e84777c3e491c2ad10710d555","proof":[{"sibling":"ad8a0dae89d32cd508f2acd4202bd8ad9c0c4724580e9b7255906a4e2fe904e8","side":"right"},{"sibling":"e818ba5320fcb102c91bd5750ee23d52bf2802d7c616c1b99d71686edabbd7b2","side":"right"}],"provider_id":"worker-0"},{"leaf_digest":"a067d7886d72a600da3c3cfa8897f6173490cb590237593fddc1064be7a39043","proof":[{"sibling":"f32d654b2813caab559d0ea774fcb9b7c392df4aac13ff1e28db936adf07c9de","side":"left"},{"sibling":"e818ba5320fcb102c91bd5750ee23d52bf2802d7c616c1b99d71686edabbd7b2","side":"right"}],"provider_id":"worker-1"},{"leaf_digest":"442feaa14b2f64e85d0ad0351b2bd0a4764f9fc604419ea5f65d58cbd67cc2db","proof":[{"sibling":"70d4de5b3df02077deb02aab94181cf6cf3efdd54cd0f74c2586596248e4862c","side":"right"},{"sibling":"e3d02c5e7a93d1d316a385e6671cbaa0ddb556afe32d9632281efffdb77ec797","side":"left"}],"provider_id":"worker-2"}],"model_digest":"8aeb6865f77ea15d23186023aeb6803b0b2d145967891a0dcd1767ffec15e2cb","observation_digests":["79fa11be71322ec2c72ce9a751320b255a07517e84777c3e491c2ad10710d555","a067d7886d72a600da3c3cfa8897f6173490cb590237593fddc1064be7a39043","442feaa14b2f64e85d0ad0351b2bd0a4764f9fc604419ea5f65d58cbd67cc2db"],"observations":[{"commitment":"97a10f82d25cfe6ee8b4589f3e175edd88e53982255a8e4f1b2338dd3ad8cfee","epoch":7,"model_digest":"8aeb6865f77ea15d23186023aeb6803b0b2d145967891a0dcd1767ffec15e2cb","nonce":"nonce-0","output_digest":"1c34f88707b55e6104c4eb20e71ffa3d33e414b71ef689a15fad0640d0ac58cb","provider_id":"worker-0","request_digest":"72dec177a6a80d5e8b00a28c69cfc6f7df3ce5deb07409d85e9345ab397e14a9","request_id":"demo-001","score":0.91},{"commitment":"1eb19e9efb03c06610e4f0868cd5402227a366690cc79484ee452fab567c1d90","epoch":7,"model_digest":"8aeb6865f77ea15d23186023aeb6803b0b2d145967891a0dcd1767ffec15e2cb","nonce":"nonce-1","output_digest":"1c34f88707b55e6104c4eb20e71ffa3d33e414b71ef689a15fad0640d0ac58cb","provider_id":"worker-1","request_digest":"72dec177a6a80d5e8b00a28c69cfc6f7df3ce5deb07409d85e9345ab397e14a9","request_id":"demo-001","score":0.91},{"commitment":"5ca63ae8316661975a4d8e5dd08abfdeb7d3753a16412bdd5a70b59e1b41c8fb","epoch":7,"model_digest":"8aeb6865f77ea15d23186023aeb6803b0b2d145967891a0dcd1767ffec15e2cb","nonce":"nonce-2","output_digest":"1c34f88707b55e6104c4eb20e71ffa3d33e414b71ef689a15fad0640d0ac58cb","provider_id":"worker-2","request_digest":"72dec177a6a80d5e8b00a28c69cfc6f7df3ce5deb07409d85e9345ab397e14a9","request_id":"demo-001","score":0.91}],"observations_leaf_count":3,"observations_root":"f1386cf73a9cc2ccb6bb2ce67180282c945957d8d34a02723693117a11910982","output_digest":"1c34f88707b55e6104c4eb20e71ffa3d33e414b71ef689a15fad0640d0ac58cb","providers":["worker-0","worker-1","worker-2"],"quorum":2,"receipt_digest":"2d138a11c55814afb922ad711f2749e08d97872cf0c2e4270c6b105c3b940e88","redaction":"request payload and raw model outputs are excluded; only digests and public metadata remain","request_digest":"72dec177a6a80d5e8b00a28c69cfc6f7df3ce5deb07409d85e9345ab397e14a9","request_id":"demo-001","schema":"tracemesh.receipt.v2","score":0.91};
const BENCHMARK = {"benchmark":"TraceMesh v2 commit-reveal and quorum verification","schema":"tracemesh.benchmark.v2","python":"3.12.16","platform":"macOS-27.0-arm64-arm-64bit","requests_per_case":1000,"protocol":{"providers":3,"quorum":2,"score_tolerance":1e-09,"commitment":"request_digest + model_digest + epoch + nonce + output_digest"},"rows":[{"case":"honest_3_of_3","requests":1000,"corrupt_providers":0,"quorum":2,"accepted":1000,"unavailable":0,"false_accept":0,"false_accept_rate":0.0,"availability":1.0,"median_ms":0.02425,"p95_ms":0.025083,"throughput_per_second":40908.683309846296},{"case":"one_byzantine_2_of_3","requests":1000,"corrupt_providers":1,"quorum":2,"accepted":1000,"unavailable":0,"false_accept":0,"false_accept_rate":0.0,"availability":1.0,"median_ms":0.024708,"p95_ms":0.025208,"throughput_per_second":40431.10555785384},{"case":"two_colluding_byzantine_2_of_3","requests":1000,"corrupt_providers":2,"quorum":2,"accepted":1000,"unavailable":0,"false_accept":1000,"false_accept_rate":1.0,"availability":1.0,"median_ms":0.024167,"p95_ms":0.024917,"throughput_per_second":40991.92590233887}],"end_to_end":{"iterations":100,"valid":100,"median_ms":0.076625,"p95_ms":0.079625,"path":"build_receipt + verify_receipt + all Merkle proofs"},"timing_scope":"Each scenario includes observation construction, SHA-256 commitments, reveal verification, exact-digest grouping, quorum calculation, and score aggregation. The end_to_end sample also builds a redacted receipt and verifies every Merkle proof.","limitations":["The two-colluding-provider case demonstrates that quorum cannot defeat collusion without an independent trust or stake layer.","All timings are local Python measurements and exclude GPU inference, network transfer, provider scheduling, and Arweave settlement."]};

function canonicalize(value) {
  if (Array.isArray(value)) return '[' + value.map(canonicalize).join(',') + ']';
  if (value && typeof value === 'object') {
    return '{' + Object.keys(value).sort().map(key => JSON.stringify(key) + ':' + canonicalize(value[key])).join(',') + '}';
  }
  return JSON.stringify(value);
}
function bytesToHex(bytes) { return Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join(''); }
function hexToBytes(hex) { const out = new Uint8Array(hex.length / 2); for (let i = 0; i < out.length; i++) out[i] = parseInt(hex.slice(i * 2, i * 2 + 2), 16); return out; }
async function sha256Bytes(bytes) { return new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)); }
async function sha256Text(text) { return bytesToHex(await sha256Bytes(new TextEncoder().encode(text))); }
async function sha256Prefixed(prefix, hexA, hexB = null) {
  const prefixBytes = new TextEncoder().encode(prefix);
  const a = hexToBytes(hexA);
  const b = hexB === null ? new Uint8Array() : hexToBytes(hexB);
  const all = new Uint8Array(prefixBytes.length + a.length + b.length);
  all.set(prefixBytes, 0); all.set(a, prefixBytes.length); all.set(b, prefixBytes.length + a.length);
  return bytesToHex(await sha256Bytes(all));
}
async function commitmentFor(observation) {
  const payload = {
    epoch: Number(observation.epoch),
    model_digest: observation.model_digest,
    nonce: observation.nonce,
    output_digest: observation.output_digest,
    provider_id: observation.provider_id,
    request_digest: observation.request_digest,
    schema: 'tracemesh.commitment.v2'
  };
  return sha256Text(canonicalize(payload));
}
async function leafHash(digest) { return sha256Text('tracemesh-leaf-v2\u0000' + digest); }
async function nodeHash(left, right) { return sha256Prefixed('tracemesh-node-v2\u0000', left, right); }
async function verifyProof(leaf, steps, root) {
  let current = await leafHash(leaf);
  for (const step of steps) {
    if (step.side === 'left') current = await nodeHash(step.sibling, current);
    else if (step.side === 'right') current = await nodeHash(current, step.sibling);
    else return false;
  }
  return current === root;
}
async function verifyReceipt(value) {
  const errors = [];
  const observations = value.observations || [];
  if (value.schema !== 'tracemesh.receipt.v2') errors.push('schema');
  if (value.observations_leaf_count !== observations.length) errors.push('leaf count');
  if (observations.length < 3 || value.quorum < 2) errors.push('2-of-3 threshold');
  const digests = [];
  const outputs = [];
  for (let i = 0; i < observations.length; i++) {
    const item = observations[i];
    const expectedCommitment = await commitmentFor(item);
    if (expectedCommitment !== item.commitment) errors.push('commitment ' + i);
    const publicItem = {
      commitment: item.commitment, epoch: item.epoch, model_digest: item.model_digest,
      nonce: item.nonce, output_digest: item.output_digest, provider_id: item.provider_id,
      request_digest: item.request_digest, request_id: item.request_id, score: item.score
    };
    const digest = await sha256Text(canonicalize(publicItem));
    digests.push(digest);
    outputs.push(item.output_digest);
    if (digest !== value.observation_digests[i]) errors.push('leaf digest ' + i);
    if (item.request_digest !== value.request_digest || item.model_digest !== value.model_digest || item.request_id !== value.request_id) errors.push('binding ' + i);
    if (!await verifyProof(digest, value.merkle_proofs[i].proof, value.observations_root)) errors.push('Merkle proof ' + i);
  }
  const counts = {}; outputs.forEach(output => counts[output] = (counts[output] || 0) + 1);
  const winner = Object.entries(counts).sort((a,b) => b[1] - a[1])[0];
  if (!winner || winner[1] < value.quorum || winner[0] !== value.output_digest) errors.push('quorum output');
  return { valid: errors.length === 0, errors, checked: observations.length, root: value.observations_root };
}
function setStatus(id, result) {
  const node = document.getElementById(id);
  node.className = 'status ' + (result.valid ? 'ok' : 'bad');
  node.textContent = result.valid ? 'PASS · ' + result.message : 'FAIL · ' + result.message;
}
async function doVerify() {
  const result = await verifyReceipt(RECEIPT);
  setStatus('receiptStatus', {valid: result.valid, message: result.valid ? 'all commitments and Merkle proofs verify locally' : result.errors.join(', ')});
  document.getElementById('receiptSummary').textContent = JSON.stringify(result, null, 2);
}
async function doTamper() {
  const copy = JSON.parse(JSON.stringify(RECEIPT));
  copy.merkle_proofs[0].proof[0].sibling = '0'.repeat(64);
  const result = await verifyReceipt(copy);
  setStatus('receiptStatus', {valid: !result.valid, message: !result.valid ? 'tampered sibling was rejected' : 'tamper was not rejected'});
  document.getElementById('receiptSummary').textContent = JSON.stringify(result, null, 2);
}
async function doCommitment() {
  const observation = {
    provider_id: document.getElementById('provider').value,
    request_digest: document.getElementById('requestDigest').value,
    model_digest: document.getElementById('modelDigest').value,
    epoch: Number(document.getElementById('epoch').value),
    nonce: document.getElementById('nonce').value,
    output_digest: document.getElementById('outputDigest').value
  };
  const commitment = await commitmentFor(observation);
  setStatus('commitStatus', {valid: true, message: commitment});
}
function render() {
  const rows = document.getElementById('benchmarkRows');
  const labels = {honest_3_of_3:'Honest 3/3', one_byzantine_2_of_3:'One Byzantine', two_colluding_byzantine_2_of_3:'Two colluding'};
  BENCHMARK.rows.forEach(row => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${labels[row.case] || row.case}</td><td>${row.accepted}/${row.requests}</td><td>${(row.availability * 100).toFixed(0)}%</td><td>${row.false_accept}</td><td>${row.median_ms.toFixed(4)} ms</td>`;
    rows.appendChild(tr);
  });
  document.getElementById('e2eSummary').textContent = 'End-to-end build_receipt + verify_receipt median: ' + BENCHMARK.end_to_end.median_ms.toFixed(4) + ' ms; p95: ' + BENCHMARK.end_to_end.p95_ms.toFixed(4) + ' ms; iterations: ' + BENCHMARK.end_to_end.iterations;
  const first = RECEIPT.observations[0];
  document.getElementById('requestDigest').value = first.request_digest;
  document.getElementById('modelDigest').value = first.model_digest;
  document.getElementById('outputDigest').value = first.output_digest;
}
document.getElementById('verifyReceipt').addEventListener('click', doVerify);
document.getElementById('tamperReceipt').addEventListener('click', doTamper);
document.getElementById('computeCommitment').addEventListener('click', doCommitment);
render();
doVerify();
