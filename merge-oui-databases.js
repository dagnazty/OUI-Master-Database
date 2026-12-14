#!/usr/bin/env node
// Preserve the former Node entry point. The builder uses Python's CSV, XML and SQLite libraries.
const {spawnSync} = require('node:child_process')
const windows = process.platform === 'win32'
const cmd = process.argv[2] || 'build'
const args = cmd === 'test' ? ['-m','unittest','discover','-s','tests','-v'] : ['scripts/registry.py',cmd]
const result = spawnSync(windows ? 'py' : 'python3', windows ? ['-3',...args] : args,
  {cwd:__dirname,stdio:'inherit'})
if (result.error) console.error('Install Python 3.10 or newer.', result.error.message)
process.exitCode = result.status ?? 1
