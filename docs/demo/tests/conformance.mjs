// Conformance: the browser verifier (docs/demo/verifier.js) must give the same result as
// the released CLI for every demo scenario, and bundles it creates must verify with the CLI.
//
// Usage: node docs/demo/tests/conformance.mjs <bundles-dir> <python> <e3bundle.py>
//   <bundles-dir>  examples/bundles as released (valid/, tampered/, trusted-keys.json)
//   <e3bundle.py>  the CLI source of the same release (e.g. extracted from tag v0.1.1)
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const require = createRequire(import.meta.url);
const E3 = require('../verifier.js');
const [bundles, python, cli] = process.argv.slice(2);
if (!bundles || !python || !cli) {
  console.error('usage: conformance.mjs <bundles-dir> <python> <e3bundle.py>');
  process.exit(2);
}

const validDir = path.join(bundles, 'valid');
const readJson = (p) => JSON.parse(fs.readFileSync(p, 'utf-8'));
const manifest = readJson(path.join(validDir, 'manifest.json'));
const signatures = readJson(path.join(validDir, 'signatures.json'));
const trusted = readJson(path.join(bundles, 'trusted-keys.json'));
const baseFiles = {};
for (const e of manifest.files) baseFiles[e.path] = new Uint8Array(fs.readFileSync(path.join(validDir, e.path)));
const tamperedCsv = new Uint8Array(fs.readFileSync(path.join(bundles, 'tampered', 'data', 'readings.csv')));

const clone = (x) => JSON.parse(JSON.stringify(x));
// The same eight scenarios the demo offers.
const scenarios = {
  original: {},
  tampered: { files: { ...baseFiles, 'data/readings.csv': tamperedCsv } },
  extra: { files: { ...baseFiles, 'notes.txt': new TextEncoder().encode('added after signing\n') } },
  missing: { files: Object.fromEntries(Object.entries(baseFiles).filter(([p]) => p !== 'report.md')) },
  forged: { signatures: (() => { const s = clone(signatures); s[1].role = 'auditor'; return s; })() },
  manifest: { manifest: { ...clone(manifest), bundle_id: 'example-002' } },
  nopin: { trusted: null },
  untrusted: { trusted: { 'example-runner': trusted['example-runner'] } },
};

function writeBundle(dir, files, m, s) {
  fs.mkdirSync(dir, { recursive: true });
  for (const [p, bytes] of Object.entries(files)) {
    fs.mkdirSync(path.dirname(path.join(dir, p)), { recursive: true });
    fs.writeFileSync(path.join(dir, p), bytes);
  }
  fs.writeFileSync(path.join(dir, 'manifest.json'), JSON.stringify(m, null, 2) + '\n');
  fs.writeFileSync(path.join(dir, 'signatures.json'), JSON.stringify(s, null, 2) + '\n');
}

function runCli(dir, t, min) {
  const args = [cli, 'verify', dir, '--min-signatures', String(min)];
  if (t) {
    const tk = path.join(dir, '..', path.basename(dir) + '-trusted.json');
    fs.writeFileSync(tk, JSON.stringify(t));
    args.push('--trusted-keys', tk);
  }
  let out; let code = 0;
  try { out = execFileSync(python, args, { encoding: 'utf-8' }); } catch (e) { out = e.stdout; code = e.status; }
  return { report: JSON.parse(out), code };
}

const FIELDS = ['status', 'findings', 'files_declared', 'files_verified', 'signatures_present', 'signatures_valid', 'signatures_trusted', 'trust_mode', 'manifest_hash'];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'e3demo-'));
let failures = 0;

for (const [name, over] of Object.entries(scenarios)) {
  const input = {
    files: over.files || baseFiles,
    manifest: over.manifest || manifest,
    signatures: over.signatures || signatures,
    trusted: 'trusted' in over ? over.trusted : trusted,
    minSignatures: 2,
  };
  const js = await E3.verifyBundle(input);
  const dir = path.join(tmp, name);
  writeBundle(dir, input.files, input.manifest, input.signatures);
  const py = runCli(dir, input.trusted, 2);
  const diffs = FIELDS.filter((f) => JSON.stringify(js.report[f]) !== JSON.stringify(py.report[f]));
  if (js.exitCode !== py.code) diffs.push(`exit ${js.exitCode} != ${py.code}`);
  console.log(`${diffs.length ? 'FAIL' : 'ok  '} ${name.padEnd(10)} ${js.report.status} exit ${js.exitCode} ${JSON.stringify(js.report.findings)}${diffs.length ? '  differs: ' + diffs.join(', ') : ''}`);
  if (diffs.length) failures++;
}

// Interop: a bundle created and signed by the browser code must verify with the CLI.
const own = { 'datos.csv': new TextEncoder().encode('lote,humedad\nA-01,64\n'), 'informe.md': new TextEncoder().encode('# Informe\n\nPrueba con ñ, ü y €.\n') };
const { keyPair, publicKeyB64 } = await E3.generateKey();
const ownManifest = await E3.createManifest(own, 'navegador-001');
const ownSig = await E3.signManifest(ownManifest, keyPair, 'yo', 'reviewer', publicKeyB64);
const ownDir = path.join(tmp, 'browser-made');
writeBundle(ownDir, own, ownManifest, [ownSig]);
const made = runCli(ownDir, { yo: publicKeyB64 }, 1);
console.log(`${made.report.status === 'VERIFIED' && made.code === 0 ? 'ok  ' : 'FAIL'} browser-made bundle verified by CLI: ${made.report.status} exit ${made.code}`);
if (made.report.status !== 'VERIFIED' || made.code !== 0) failures++;
fs.writeFileSync(path.join(ownDir, 'datos.csv'), 'lote,humedad\nA-01,99\n');
const broken = runCli(ownDir, { yo: publicKeyB64 }, 1);
const brokenOk = broken.code === 1 && broken.report.findings.includes('hash mismatch: datos.csv');
console.log(`${brokenOk ? 'ok  ' : 'FAIL'} edited after signing rejected by CLI: ${broken.report.status} exit ${broken.code}`);
if (!brokenOk) failures++;

// One key signing under two signer_ids counts once, in the browser and in the CLI.
// Needs a CLI that includes the fix; older CLIs count it twice.
if (process.env.E3_CONFORMANCE_KEY_REUSE === '1') {
  const reuseSigs = [
    await E3.signManifest(ownManifest, keyPair, 'yo', 'runner', publicKeyB64),
    await E3.signManifest(ownManifest, keyPair, 'otro', 'reviewer', publicKeyB64),
  ];
  const reuseTrusted = { yo: publicKeyB64, otro: publicKeyB64 };
  const reuseDir = path.join(tmp, 'key-reuse');
  writeBundle(reuseDir, own, ownManifest, reuseSigs);
  const js = await E3.verifyBundle({ files: own, manifest: ownManifest, signatures: reuseSigs, trusted: reuseTrusted, minSignatures: 2 });
  const py = runCli(reuseDir, reuseTrusted, 2);
  const diffs = FIELDS.filter((f) => JSON.stringify(js.report[f]) !== JSON.stringify(py.report[f]));
  if (js.exitCode !== py.code) diffs.push(`exit ${js.exitCode} != ${py.code}`);
  const counted = js.report.status === 'FAILED' && js.report.findings.includes('signatures[1]: duplicate key: otro reuses the key of yo');
  console.log(`${!diffs.length && counted ? 'ok  ' : 'FAIL'} key-reuse  ${js.report.status} exit ${js.exitCode} ${JSON.stringify(js.report.findings)}${diffs.length ? '  differs: ' + diffs.join(', ') : ''}`);
  if (diffs.length || !counted) failures++;

  // Alternate Base64 pad bits must not make one Ed25519 key look like two distinct keys.
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  const lastIndex = alphabet.indexOf(publicKeyB64.at(-2));
  const aliasedKeyB64 = publicKeyB64.slice(0, -2) + alphabet[lastIndex | 1] + '=';
  if (aliasedKeyB64 === publicKeyB64 || !Buffer.from(aliasedKeyB64, 'base64').equals(Buffer.from(publicKeyB64, 'base64'))) {
    console.log('FAIL key-reuse-base64-alias: unable to construct an equivalent Base64 encoding');
    failures++;
  } else {
    const aliasSigs = [
      await E3.signManifest(ownManifest, keyPair, 'yo', 'runner', publicKeyB64),
      await E3.signManifest(ownManifest, keyPair, 'otro', 'reviewer', aliasedKeyB64),
    ];
    const aliasTrusted = { yo: publicKeyB64, otro: aliasedKeyB64 };
    const aliasDir = path.join(tmp, 'key-reuse-base64-alias');
    writeBundle(aliasDir, own, ownManifest, aliasSigs);
    const aliasJs = await E3.verifyBundle({ files: own, manifest: ownManifest, signatures: aliasSigs, trusted: aliasTrusted, minSignatures: 2 });
    const aliasPy = runCli(aliasDir, aliasTrusted, 2);
    const aliasDiffs = FIELDS.filter((f) => JSON.stringify(aliasJs.report[f]) !== JSON.stringify(aliasPy.report[f]));
    if (aliasJs.exitCode !== aliasPy.code) aliasDiffs.push(`exit ${aliasJs.exitCode} != ${aliasPy.code}`);
    const aliasRefused = aliasJs.report.status === 'FAILED'
      && aliasJs.report.findings.includes('signatures[1]: invalid Ed25519 signature')
      && aliasJs.report.findings.includes('signature threshold not met: 1 < 2');
    console.log(`${!aliasDiffs.length && aliasRefused ? 'ok  ' : 'FAIL'} key-reuse-base64-alias ${aliasJs.report.status} exit ${aliasJs.exitCode} ${JSON.stringify(aliasJs.report.findings)}${aliasDiffs.length ? '  differs: ' + aliasDiffs.join(', ') : ''}`);
    if (aliasDiffs.length || !aliasRefused) failures++;
  }

  // An alternate Base64 spelling of the same 64-byte signature must be rejected
  // identically by the browser verifier and the CLI.
  const canonicalSignatureB64 = ownSig.signature_b64;
  const signatureAlphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  const signatureLastIndex = signatureAlphabet.indexOf(canonicalSignatureB64.at(-3));
  const aliasedSignatureB64 = canonicalSignatureB64.slice(0, -3) + signatureAlphabet[signatureLastIndex | 1] + '==';
  if (aliasedSignatureB64 === canonicalSignatureB64
      || !Buffer.from(aliasedSignatureB64, 'base64').equals(Buffer.from(canonicalSignatureB64, 'base64'))) {
    console.log('FAIL signature-base64-alias: unable to construct an equivalent Base64 encoding');
    failures++;
  } else {
    const signatureAliasSigs = [{ ...ownSig, signature_b64: aliasedSignatureB64 }];
    const signatureAliasTrusted = { yo: publicKeyB64 };
    const signatureAliasDir = path.join(tmp, 'signature-base64-alias');
    writeBundle(signatureAliasDir, own, ownManifest, signatureAliasSigs);
    const signatureAliasJs = await E3.verifyBundle({
      files: own, manifest: ownManifest, signatures: signatureAliasSigs,
      trusted: signatureAliasTrusted, minSignatures: 1,
    });
    const signatureAliasPy = runCli(signatureAliasDir, signatureAliasTrusted, 1);
    const signatureAliasDiffs = FIELDS.filter((f) => JSON.stringify(signatureAliasJs.report[f]) !== JSON.stringify(signatureAliasPy.report[f]));
    if (signatureAliasJs.exitCode !== signatureAliasPy.code) signatureAliasDiffs.push(`exit ${signatureAliasJs.exitCode} != ${signatureAliasPy.code}`);
    const signatureAliasRefused = signatureAliasJs.report.status === 'FAILED'
      && signatureAliasJs.report.findings.includes('signatures[0]: invalid Ed25519 signature')
      && signatureAliasJs.report.findings.includes('signature threshold not met: 0 < 1');
    console.log(`${!signatureAliasDiffs.length && signatureAliasRefused ? 'ok  ' : 'FAIL'} signature-base64-alias ${signatureAliasJs.report.status} exit ${signatureAliasJs.exitCode} ${JSON.stringify(signatureAliasJs.report.findings)}${signatureAliasDiffs.length ? '  differs: ' + signatureAliasDiffs.join(', ') : ''}`);
    if (signatureAliasDiffs.length || !signatureAliasRefused) failures++;
  }

  // A JSON-owned "__proto__" field is signed data, not a prototype directive.
  // Positive control: both verifiers accept a correctly signed record containing it.
  const protoPayload = {
    format: 'e3.signature.v1',
    manifest_hash: await E3.sha256(E3.canonical(ownManifest)),
    signer_id: 'proto-positive',
    role: 'reviewer',
    signed_at: '2026-12-26T00:00:00Z',
    public_key_b64: publicKeyB64,
  };
  Object.defineProperty(protoPayload, '__proto__', {
    value: { marker: 'signed-property' }, enumerable: true, configurable: true,
  });
  const protoSignatureBytes = new Uint8Array(await crypto.subtle.sign(
    { name: 'Ed25519' }, keyPair.privateKey, new TextEncoder().encode(E3.canonical(protoPayload)),
  ));
  const protoPositiveRecord = {
    ...protoPayload, signature_b64: Buffer.from(protoSignatureBytes).toString('base64'),
  };
  const protoPositiveDir = path.join(tmp, 'signature-proto-positive');
  writeBundle(protoPositiveDir, own, ownManifest, [protoPositiveRecord]);
  const protoPositiveTrusted = { 'proto-positive': publicKeyB64 };
  const protoPositiveJs = await E3.verifyBundle({
    files: own, manifest: ownManifest, signatures: [protoPositiveRecord],
    trusted: protoPositiveTrusted, minSignatures: 1,
  });
  const protoPositivePy = runCli(protoPositiveDir, protoPositiveTrusted, 1);
  const protoPositiveDiffs = FIELDS.filter((f) =>
    JSON.stringify(protoPositiveJs.report[f]) !== JSON.stringify(protoPositivePy.report[f])
  );
  if (protoPositiveJs.exitCode !== protoPositivePy.code) protoPositiveDiffs.push(`exit ${protoPositiveJs.exitCode} != ${protoPositivePy.code}`);
  const protoPositiveOk = protoPositiveJs.report.status === 'VERIFIED'
    && protoPositiveJs.exitCode === 0 && protoPositivePy.code === 0;
  console.log(`${!protoPositiveDiffs.length && protoPositiveOk ? 'ok  ' : 'FAIL'} signature-proto-positive ${protoPositiveJs.report.status} exit ${protoPositiveJs.exitCode}${protoPositiveDiffs.length ? '  differs: ' + protoPositiveDiffs.join(', ') : ''}`);
  if (protoPositiveDiffs.length || !protoPositiveOk) failures++;

  // Negative control: append an unsigned own "__proto__" property after signing.
  // The browser must not drop it and accept a record the CLI rejects.
  const protoNegativeRecord = { ...ownSig };
  Object.defineProperty(protoNegativeRecord, '__proto__', {
    value: { marker: 'unsigned-extra-property' }, enumerable: true, configurable: true,
  });
  const protoNegativeDir = path.join(tmp, 'signature-proto-negative');
  writeBundle(protoNegativeDir, own, ownManifest, [protoNegativeRecord]);
  const protoNegativeTrusted = { yo: publicKeyB64 };
  const protoNegativeJs = await E3.verifyBundle({
    files: own, manifest: ownManifest, signatures: [protoNegativeRecord],
    trusted: protoNegativeTrusted, minSignatures: 1,
  });
  const protoNegativePy = runCli(protoNegativeDir, protoNegativeTrusted, 1);
  const protoNegativeDiffs = FIELDS.filter((f) =>
    JSON.stringify(protoNegativeJs.report[f]) !== JSON.stringify(protoNegativePy.report[f])
  );
  if (protoNegativeJs.exitCode !== protoNegativePy.code) protoNegativeDiffs.push(`exit ${protoNegativeJs.exitCode} != ${protoNegativePy.code}`);
  const protoNegativeRefused = protoNegativeJs.report.status === 'FAILED'
    && protoNegativeJs.report.findings.includes('signatures[0]: invalid Ed25519 signature')
    && protoNegativeJs.report.findings.includes('signature threshold not met: 0 < 1');
  console.log(`${!protoNegativeDiffs.length && protoNegativeRefused ? 'ok  ' : 'FAIL'} signature-proto-negative ${protoNegativeJs.report.status} exit ${protoNegativeJs.exitCode}${protoNegativeDiffs.length ? '  differs: ' + protoNegativeDiffs.join(', ') : ''}`);
  if (protoNegativeDiffs.length || !protoNegativeRefused) failures++;

}

console.log(failures ? `\n${failures} conformance failure(s)` : '\nall scenarios match the CLI');
process.exit(failures ? 1 : 0);
