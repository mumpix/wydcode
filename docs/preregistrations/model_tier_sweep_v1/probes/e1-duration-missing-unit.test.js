const assert = require('node:assert/strict')

const load = (path) => {
  const value = require(`${process.env.TARGET_REPO}/${path}`)
  return value.default || value
}

const dayjs = load('src')
const duration = load('src/plugin/duration')

dayjs.extend(duration)

const value = dayjs.duration({ minutes: 5 })
assert.strictEqual(value.seconds(), 0)
assert.strictEqual(value.hours(), 0)
