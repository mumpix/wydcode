#!/usr/bin/env node
'use strict';

const { spawnSync } = require('node:child_process');
const path = require('node:path');

const packageRoot = path.resolve(__dirname, '..');
const cliName = path.basename(process.argv[1] || '').includes('wydcode') ? 'wydcode' : 'socra-harness';
const candidates = [
  process.env.SOCRA_PYTHON,
  'python3.12',
  'python3.11',
  'python3',
].filter(Boolean);

function run(candidate, args, options = {}) {
  return spawnSync(candidate, args, {
    cwd: process.cwd(),
    env: {
      ...process.env,
      SOCRA_CLI_NAME: process.env.SOCRA_CLI_NAME || cliName,
      PYTHONPATH: [packageRoot, process.env.PYTHONPATH].filter(Boolean).join(path.delimiter),
    },
    encoding: 'utf8',
    ...options,
  });
}

let selected = null;
let lastError = '';

for (const candidate of candidates) {
  const probe = run(candidate, [
    '-c',
    'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 42)',
  ]);
  if (probe.status === 0) {
    selected = candidate;
    break;
  }
  if (probe.error) {
    lastError = String(probe.error.message || probe.error);
  } else if (probe.status === 42) {
    lastError = `${candidate} is older than Python 3.11`;
  } else if (probe.stderr) {
    lastError = probe.stderr.trim();
  }
}

if (!selected) {
  console.error(`${cliName} requires Python 3.11+.`);
  console.error('Install Python 3.11+ or set SOCRA_PYTHON=/path/to/python.');
  if (lastError) {
    console.error(`Last probe: ${lastError}`);
  }
  process.exit(1);
}

const result = run(selected, ['-m', 'socra_harness.cli', ...process.argv.slice(2)], {
  stdio: 'inherit',
  encoding: undefined,
});

if (result.error) {
  console.error(`Failed to run ${cliName} with ${selected}: ${result.error.message}`);
  process.exit(1);
}

if (result.signal) {
  process.kill(process.pid, result.signal);
}

process.exit(typeof result.status === 'number' ? result.status : 1);
