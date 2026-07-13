const assert = require('node:assert/strict')

const load = (path) => {
  const value = require(`${process.env.TARGET_REPO}/${path}`)
  return value.default || value
}

const dayjs = load('src')
const duration = load('src/plugin/duration')

dayjs.extend(duration)

const value = dayjs.duration('P1M2D')
assert.strictEqual(dayjs('2023-01-30').add(value).format('YYYY-MM-DD'), '2023-03-02')
assert.strictEqual(dayjs('2023-03-31').subtract(value).format('YYYY-MM-DD'), '2023-02-26')
