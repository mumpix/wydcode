const assert = require('node:assert/strict')

const load = (path) => {
  const value = require(`${process.env.TARGET_REPO}/${path}`)
  return value.default || value
}

const dayjs = load('src')
const customParseFormat = load('src/plugin/customParseFormat')
const weekOfYear = load('src/plugin/weekOfYear')
const advancedFormat = load('src/plugin/advancedFormat')

dayjs.extend(customParseFormat)
dayjs.extend(weekOfYear)
dayjs.extend(advancedFormat)

assert.strictEqual(dayjs('2025-Q3', 'YYYY-[Q]Q').format('YYYY-MM-DD'), '2025-07-01')
assert.strictEqual(dayjs('2025-w17', 'YYYY-[w]ww').format('YYYY-[w]w'), '2025-w17')
