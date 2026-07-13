const assert = require('node:assert/strict')

const load = (path) => {
  const value = require(`${process.env.TARGET_REPO}/${path}`)
  return value.default || value
}

const dayjs = load('src')

const value = dayjs('2024-01-02')
assert.strictEqual(value.$isDayjsObject, true)
assert.strictEqual(dayjs.isDayjs({ ...value }), true)
