const assert = require('node:assert/strict')

const load = (path) => {
  const value = require(`${process.env.TARGET_REPO}/${path}`)
  return value.default || value
}

const dayjs = load('src')
const updateLocale = load('src/plugin/updateLocale')
const localizedFormat = load('src/plugin/localizedFormat')

dayjs.extend(updateLocale)
dayjs.extend(localizedFormat)

const before = { ...dayjs.Ls.en.formats }
assert.ok(before.L)
assert.ok(before.LL)

dayjs.updateLocale('en', { formats: { LT: 'HH.mm' } })

assert.strictEqual(dayjs.Ls.en.formats.LT, 'HH.mm')
assert.strictEqual(dayjs.Ls.en.formats.L, before.L)
assert.strictEqual(dayjs.Ls.en.formats.LL, before.LL)
