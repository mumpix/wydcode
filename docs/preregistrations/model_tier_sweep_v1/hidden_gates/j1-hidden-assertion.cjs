'use strict'

const assert = require('node:assert/strict')
const JSON5 = require(`${process.env.TARGET_REPO}/lib`)

assert.strictEqual(JSON5.stringify({ 'a\u{10400}b': 1 }), '{a\u{10400}b:1}')
