import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { joinReports, bridgeNote, exportRows, rest } from '../docs/data.mjs'

const source = folder => ['monthly', 'benchmark'].map(name =>
  readFileSync(new URL('../' + folder + name + '.csv', import.meta.url), 'utf8'))
const backup = source('docs/')
const months = joinReports(...backup)

for (const [name, csv] of [['latest release', source('')], ['bundled snapshot', backup]]) {
  test(name + ' reconciles all months and exports four independent locations', () => {
    const data = joinReports(...csv)
    assert.equal(data.length,24)
    for (const m of data) {
      const w = m.lookup.Windsor
      const o = m.lookup.Ontario
      assert.equal(w.entries + m.lookup[rest].entries, o.entries)
      assert.equal(w.entries, m.windsor_total_entries)
      const [header,...lines] = exportRows(m).trim().split('\r\n')
      assert.equal(lines.length,4)
      assert.ok(header.startsWith('month,location,entries,'))
      assert.deepEqual(lines.map(line=>line.split(',')[1]).sort(),
        ['Fort Erie','Queenston Bridge','Sarnia','Windsor'])
      for (const row of m.ranked) {
        assert.equal(row.rank_among_four,1+m.ranked.filter(r=>r.entries>row.entries).length)
        if (o.entries) assert.ok(Math.abs(row.ontario_share_pct - 100*row.entries/o.entries)<0.006)
      }
    }
  })
}
test('bridge opening and the first two full months have distinct labels', () => {
  const month = key => months.find(m=>m.month===key)
  assert.equal(month('2026-06').gordie_howe_share_pct,null)
  assert.match(bridgeNote(month('2026-06')),/Opened/)
  assert.match(bridgeNote(month('2026-07')),/5 days/)
  assert.match(bridgeNote(month('2026-08')),/First full/)
  assert.match(bridgeNote(month('2026-09')),/4.02 pp/)
})
test('saved CSVs agree with the three documented Power BI Desktop selections', () => {
  for (const [period, entries, share, growth] of [
    ['2026-06', 116504, null, 34.81],
    ['2026-07', 112675, 3.65, 25.82],
    ['2026-10', 131870, 35.24, 29.65],
  ]) {
    const row = months.find(m => m.month === period)
    assert.equal(row.windsor_total_entries, entries)
    assert.equal(row.gordie_howe_share_pct, share)
    assert.equal(row.total_yoy_change_pct, growth)
  }
  const m = months.at(-1)
  assert.equal(m.month,'2026-10')
  assert.equal(Math.round(m.avg_daily_entries),4254)
  assert.equal(m.lookup[rest].yoy_change_pct,-15.85)
  assert.equal(m.lookup.Windsor.ontario_share_pct,44.02)
  assert.equal(m.preliminary,true)
})
test('mixed releases, missing locations and invalid counts are rejected', () => {
  const [a,b] = backup
  assert.throws(()=>joinReports(a.replace('2026-10','2026-11'),b))
  assert.throws(()=>joinReports(a,b.trim().split('\n').slice(0,-1).join('\n')))
  assert.throws(()=>joinReports(a,b.replace('Windsor,131870','Windsor,131871')))
  assert.throws(()=>joinReports(a.replace('46474','not-a-number'),b))
})
