// Zone loading checks in a real browser. usage: node zones.mjs <url or port> [part of a test's name]
import { chromium } from 'playwright-core'
import { baseUrl } from './target.mjs'
const lab = baseUrl(process.argv[2]) + '/after-hours/lab'
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
const results = [], must = (ok, msg) => { if (!ok) throw new Error(msg) }
const jobs = []
const only = process.argv[3] // optional: part of a test's name
const test = (name, ...a) => { if (!only || name.includes(only)) jobs.push(() => run(name, ...a)) }
async function run(name, fn) {
  const c = await b.newContext({ viewport: { width: 1000, height: 640 } }), p = await c.newPage(), errs = []
  p.on('pageerror', (e) => errs.push(e.message))
  try { const note = await fn(p); results.push([true, name, note ?? '', errs]) } catch (e) { results.push([false, name, e.message.split('\n')[0], errs]) }
  await c.close()
}
const ready = (p) => p.waitForSelector('[data-ready=true]', { timeout: 45000 })
const states = (p) => p.evaluate(() => window.__afterHoursZones.states())
// Counts change when a frame is drawn, so wait for drawn frames and a settled count, not for a fixed time: a busy machine draws slowly.
const memory = (p) => p.evaluate(async () => {
  const read = () => { const { geometries, textures } = window.__afterHoursZones.memory(); return `${geometries} geometries, ${textures} textures` }
  const t0 = performance.now(); let last = read(), same = 0
  while (same < 12 || performance.now() - t0 < 400) { await new Promise(requestAnimationFrame); const m = read(); same = m === last ? same + 1 : 0; last = m }
  return last
})
const act = (p, how, id) => p.evaluate(([h, i]) => window.__afterHoursZones[h](i), [how, id])

{
  test('load and dispose three times: memory returns to the same place', async (p) => {
    await p.goto(lab + '?stats=1&quality=high&view=pool'); await ready(p) // the view that loads every zone
    const all = ['entrance', 'beyond', 'bar', 'shelf', 'posters', 'wall', 'games', 'tvcorner', 'lounge', 'pool', 'cornerwalls', 'corner'], full = await memory(p), seen = { corner: [], entrance: [], beyond: [], bar: [], shelf: [], posters: [], wall: [], games: [], tvcorner: [], lounge: [], pool: [], cornerwalls: [], none: [] }
    for (let i = 0; i < 3; i++) {
      for (const id of all) { // one zone at a time, so textures they share must survive
        await act(p, 'dispose', id); seen[id].push(await memory(p)); await act(p, 'load', id)
        const m = await memory(p); must(m === full, `after reloading ${id}: ${m}, was ${full}`)
      }
      for (const id of all) await act(p, 'dispose', id)
      seen.none.push(await memory(p)); await Promise.all(all.map((id) => act(p, 'load', id)))
      const m = await memory(p); must(m === full, `after reloading everything: ${m}, was ${full}`)
    }
    for (const [k, v] of Object.entries(seen)) must(new Set(v).size === 1, `${k} disposed: ${v.join(' then ')}`)
    return `all zones ${full}; without beyond ${seen.beyond[0]}; without corner ${seen.corner[0]}; with none ${seen.none[0]}`
  })
  test('disposed while still loading: nothing arrives later', async (p) => {
    await p.goto(lab + '?stats=1&quality=high'); await ready(p); await act(p, 'dispose', 'beyond'); const without = await memory(p)
    await p.evaluate(() => { const z = window.__afterHoursZones; void z.load('beyond'); z.dispose('beyond') }); await p.waitForTimeout(1500)
    must(!(await states(p)).beyond, 'the zone came back'); const m = await memory(p); must(m === without, `${m}, was ${without}`)
  })
  test('beyond fails: the corner still opens and works', async (p) => {
    await p.route('**/zones/beyond/model.glb', (r) => r.abort()); await p.goto(lab + '?stats=1'); await ready(p)
    const s = await states(p); must(s.corner === 'ready' && s.beyond === 'error', JSON.stringify(s))
    await p.getByRole('button', { name: 'Go to the records' }).click(); await p.getByRole('button', { name: 'Play', exact: true }).click(); await p.waitForSelector('[data-status=playing]')
  })
  test('beyond is slow: the room waits for it instead of showing a gap', async (p) => {
    let arrive; const held = new Promise((f) => { arrive = f }) // beyond cannot arrive until the test says so
    await p.route('**/zones/beyond/model.glb', async (r) => { await held; await r.continue() })
    await p.goto(lab + '?stats=1'); await p.waitForFunction(() => window.__afterHoursZones?.states().corner === 'ready', null, { timeout: 45000 })
    await p.waitForTimeout(500); must((await p.locator('[data-ready=true]').count()) === 0, 'ready before beyond arrived'); must((await states(p)).beyond === 'loading', 'beyond was not held back')
    arrive(); await ready(p); must((await states(p)).beyond === 'ready', 'ready without beyond')
  })
  test('television and balls are not downloaded with the first view', async (p) => {
    const urls = []; let asked = null; p.on('request', (r) => urls.push(r.url())); await p.route('**/zones/bar/model.glb', async (r) => { asked = await states(p); await r.continue() })
    await p.goto(lab + '?stats=1'); await ready(p); await p.waitForFunction(() => window.__afterHoursZones.states().bar, null, { timeout: 15000 }); await p.waitForFunction(() => window.__afterHoursZones.states().bar === 'ready', null, { timeout: 15000 }); must(asked && ['corner', 'entrance', 'beyond', 'shelf', 'posters'].every((z) => asked[z] === 'ready'), `the bar was asked for before the first view was there: ${JSON.stringify(asked)}`); await p.waitForFunction(() => window.__afterHoursZones.states().bar === 'ready', null, { timeout: 15000 })
    must(!urls.some((u) => /zones\/(lounge|wall|games|tvcorner|cornerwalls|pool)\//.test(u)), 'television or balls loaded unasked'); const s = await states(p); must(s.entrance === 'ready' && s.beyond === 'ready' && s.shelf === 'ready' && s.posters === 'ready' && !s.lounge && !s.wall && !s.games && !s.tvcorner && !s.cornerwalls && !s.pool, JSON.stringify(s))
  })
  test('walking freely: the bar is asked for first, and one that comes late fades in without stopping anybody', async (p) => {
    const order = []; let arrive; const held = new Promise((f) => { arrive = f }); p.on('request', (r) => { const m = r.url().match(/zones\/(bar|lounge|pool)\/model/); if (m) order.push(m[1]) }); await p.route('**/zones/bar/model.glb', async (r) => { await held; await r.continue() })
    await p.goto(lab + '?stats=1&move=free'); await ready(p); await p.waitForFunction(() => window.__afterHoursFree && !window.__afterHoursFree.map.gated, null, { timeout: 45000 }); must(order[0] === 'bar', `asked for ${order}`)
    await p.evaluate(() => window.__afterHoursFree.place(0.2, -4.6, 0.6, -0.1)); const op = () => p.evaluate(() => window.__afterHoursOpacity('static_bar')); must((await op()) === null, 'the bar is there already')
    const seeing = p.evaluate(() => new Promise((done) => { const seen = [], t = performance.now(), look = () => { const o = window.__afterHoursOpacity('static_bar'); if (o !== null) seen.push(o); if (o === 1 || performance.now() - t > 20000) done(seen); else requestAnimationFrame(look) }; look() })) // frame by frame, inside the page
    arrive(); const seen = await seeing; must(seen.at(-1) === 1 && seen.some((v) => v > 0 && v < 1), `opacity went ${seen.slice(0, 12)}`)
  })
  test('turning round at once: what stands behind the arrival camera fades in, and stays away from the first view', async (p) => {
    let arrive; const held = new Promise((f) => { arrive = f }); await p.route('**/zones/cornerwalls/model.glb', async (r) => { await held; await r.continue() })
    await p.goto(lab + '?stats=1&move=free'); await ready(p); must((await states(p)).cornerwalls !== 'ready', 'part of the first view'); const op = () => p.evaluate(() => window.__afterHoursOpacity('static_cornerwalls'))
    await p.evaluate(() => { const w = window.__afterHoursFree, h = w.pose(true); w.place(h.x, h.z, Math.PI, -0.08) }); await p.waitForTimeout(300); must((await op()) === null, 'there already')
    const seeing = p.evaluate(() => new Promise((done) => { const seen = [], t = performance.now(), look = () => { const o = window.__afterHoursOpacity('static_cornerwalls'); if (o !== null) seen.push(o); if (o === 1 || performance.now() - t > 20000) done(seen); else requestAnimationFrame(look) }; look() }))
    arrive(); const seen = await seeing; must(seen.at(-1) === 1 && seen.some((v) => v > 0 && v < 1), `opacity went ${seen.slice(0, 12)}`)
  })
  const never = () => {} // a request nobody answers
  test('what stands behind the arrival camera is missing: nothing invisible is left in the way there', async (p) => {
    const way = async () => { await p.evaluate(() => window.__afterHoursFree.place(0.2, 1.9, Math.PI / 2, 0)); await p.waitForTimeout(120); await p.keyboard.down('w'); await p.waitForTimeout(3000); await p.keyboard.up('w'); return p.evaluate(() => window.__afterHoursFree.pose(true).x) } // towards the piano
    await p.goto(lab + '?stats=1&move=free'); await ready(p); await p.waitForFunction(() => window.__afterHoursZones.states().cornerwalls === 'ready', null, { timeout: 30000 }); const there = await way(); must(there > -1.6, `walked into the piano, x ${there}`)
    await p.route('**/zones/cornerwalls/model.glb', (r) => r.fulfill({ status: 404, body: '' })); await p.goto(lab + '?stats=1&move=free'); await ready(p); await p.waitForFunction(() => window.__afterHoursZones.states().cornerwalls === 'error', null, { timeout: 30000 }); const gone = await way(); must(gone < -2, `stopped by nothing at x ${gone}, with the piano ${there}`)
  })
  test('the corner fails while one of its pictures stalls: simple view with a message, at once', async (p) => {
    await p.route('**/zones/corner/lightmap-shell.webp', never); await p.route('**/zones/corner/model.glb', (r) => r.abort())
    await p.goto(lab); await p.waitForSelector('p[role=alert]', { timeout: 15000 }); await p.getByRole('heading', { name: 'Records', exact: true }).waitFor()
  })
  test('the corner stalls: simple view with a message, not endless loading', async (p) => {
    await p.route('**/zones/corner/model.glb', never); await p.goto(lab); await p.waitForSelector('p[role=alert]', { timeout: 60000 })
  })
  test('the reflection picture stalls: simple view with a message', async (p) => {
    await p.route('**/*.hdr', never); await p.goto(lab); await p.waitForSelector('p[role=alert]', { timeout: 60000 })
  })
  test('the back room fails: nothing of it hangs in the air, and pool and television are the flat ones', async (p) => {
    await p.route('**/zones/beyond/model.glb', (r) => r.abort()); await p.goto(lab + '?stats=1&view=pool'); await ready(p); await p.getByLabel('Pool table from above').waitFor({ timeout: 8000 })
    await p.waitForTimeout(1500); const s = await states(p); for (const z of ['pool', 'lounge', 'bar', 'shelf', 'posters']) must(s[z] !== 'ready', `${z} is drawn without its room`)
    await p.getByRole('button', { name: 'Shoot', exact: true }).click(); await p.getByText('Shot in play').waitFor(); await p.getByText('Tap the table to aim').waitFor({ timeout: 40000 })
    await p.getByRole('button', { name: 'Television', exact: true }).click(); await p.getByRole('button', { name: 'Skip walk', exact: true }).click().catch(() => {}); await p.locator('section[aria-label=Television] > div').first().waitFor(); must(await p.evaluate(() => !!document.querySelector('section[aria-label=Television] [class*=screen]')), 'no flat television')
  })
  test('walking freely, the back room fails: nobody gets into the emptiness, and its buttons open the flat ones', async (p) => {
    const button = (n) => p.getByRole('button', { name: n, exact: true }), z = () => p.evaluate(() => window.__afterHoursFree.pose(true).z), warn = p.getByText('Opening the back room')
    await p.route('**/zones/beyond/model.glb', (r) => r.abort()); await p.goto(lab + '?stats=1&move=free'); await ready(p); await p.waitForTimeout(3500); must(await p.evaluate(() => window.__afterHoursFree.map.gated), 'the opening is open')
    await p.evaluate(() => window.__afterHoursFree.place(2.4, 0, 0, 0)); await p.keyboard.down('w'); await p.waitForTimeout(4000); await p.keyboard.up('w'); must((await z()) > -1.8, `walked in, z ${await z()}`)
    await button('Pool table').click(); await p.getByLabel('Pool table from above').waitFor({ timeout: 5000 }); must((await z()) > -1.8 && !(await warn.count()), 'waits for a room that never comes')
    await button('Television').click(); await p.locator('section[aria-label=Television] [class*=screen]').waitFor({ timeout: 5000 }); await button('Back').click(); await p.waitForSelector('[data-mode=free]'); must((await z()) > -1.8, 'left into the emptiness')
    await p.goto(lab + '?stats=1&move=free&view=pool'); await ready(p); await p.getByLabel('Pool table from above').waitFor({ timeout: 8000 }); must((await z()) > -1.8, 'a link leads into the emptiness')
  })
  test('walking freely: bar, what stands behind the arrival camera, wall, games, corner by the television, then the rest, one after the other', async (p) => {
    const order = []; await p.route(/zones\/(cornerwalls|bar|wall|games|tvcorner|lounge|pool)\/model.glb/, async (r) => { order.push(r.request().url().match(/zones\/(\w+)\//)[1]); await r.continue() })
    await p.goto(lab + '?stats=1&move=free'); await ready(p); await p.waitForFunction(() => { const s = window.__afterHoursZones.states(); return ['cornerwalls', 'bar', 'wall', 'games', 'tvcorner', 'lounge', 'pool'].every((z) => s[z] === 'ready') }, null, { timeout: 45000 })
    must(order.slice(0, 5).join() === 'bar,cornerwalls,wall,games,tvcorner' && order.length === 7, `asked for ${order}`)
  })
  test('walking freely: the television corner is never answered: it is given up, and the back room opens', async (p) => {
    await p.route('**/zones/lounge/model.glb', never); await p.goto(lab + '?stats=1&move=free'); await ready(p); await p.waitForFunction(() => window.__afterHoursZones.states().lounge === 'loading', null, { timeout: 15000 }); must(await p.evaluate(() => window.__afterHoursFree.map.gated), 'open too early')
    await p.waitForFunction(() => !window.__afterHoursFree.map.gated, null, { timeout: 45000 }); const s = await states(p); must(s.lounge === 'error' && s.bar === 'ready' && s.pool === 'ready', JSON.stringify(s))
  })
  test('the television corner fails: what stands on it is gone too, the rest of the back room is there', async (p) => {
    await p.route('**/zones/lounge/model.glb', (r) => r.abort()); await p.goto(lab + '?stats=1&view=pool'); await ready(p); await p.waitForFunction(() => Object.values(window.__afterHoursZones.states()).every((s) => s !== 'loading'), null, { timeout: 30000 })
    const s = await states(p); must(s.lounge === 'error' && s.tvcorner === 'error', JSON.stringify(s)); for (const z of ['beyond', 'bar', 'wall', 'games', 'posters', 'pool']) must(s[z] === 'ready', `${z}: ${s[z]}`)
  })
  test('walking freely: the queue waits for the bar, and what is not there is asked for once', async (p) => {
    const at = {}, n = {}; p.on('request', (r) => { const z = r.url().match(/zones\/(\w+)\/model/)?.[1]; if (z) { n[z] = (n[z] ?? 0) + 1; at[z] ??= Date.now() } }); let bar = 0
    await p.route('**/zones/bar/model.glb', async (r) => { await new Promise((f) => setTimeout(f, 1200)); bar = Date.now(); await r.continue() }); await p.route('**/zones/wall/model.glb', (r) => r.fulfill({ status: 404, body: '' }))
    await p.goto(lab + '?stats=1&move=free'); await ready(p); await p.waitForFunction(() => window.__afterHoursZones.states().pool === 'ready', null, { timeout: 45000 }); await p.waitForTimeout(500)
    must(at.wall >= bar, `the wall was asked for ${bar - at.wall} ms before the bar came`); must(n.wall === 1, `the wall was asked for ${n.wall} times`); const s = await states(p); must(s.wall === 'error' && s.games === 'ready', JSON.stringify(s))
  })
  test('a zone ended while one of its pictures is still on the way: what has been decoded is freed at once', async (p) => {
    await p.addInitScript(() => { window.__open = new Set(); const make = window.createImageBitmap, close = ImageBitmap.prototype.close; window.createImageBitmap = async (...a) => { const b = await make(...a); window.__open.add(b); return b }; ImageBitmap.prototype.close = function () { window.__open.delete(this); return close.call(this) } })
    await p.goto(lab + '?stats=1'); await ready(p); await p.waitForFunction(() => window.__afterHoursZones.states().bar === 'ready'); await p.waitForTimeout(500); const open = () => p.evaluate(() => window.__open.size), before = await open()
    await p.route('**/zones/games/lightmap-games.webp', never); await p.evaluate(() => { void window.__afterHoursZones.load('games') }); await p.waitForFunction((n) => window.__open.size > n, before, { timeout: 15000 }); await p.waitForTimeout(800); const during = await open()
    await p.evaluate(() => window.__afterHoursZones.dispose('games')); const after = await open(); must(during > before && after === before, `${before} before, ${during} while loading, ${after} after`)
  })
  test('the balls are slow: Shoot says so and waits, then works', async (p) => {
    let arrive; const held = new Promise((f) => { arrive = f }); await p.route('**/zones/pool/model.glb', async (r) => { await held; await r.continue() })
    await p.goto(lab + '?stats=1'); await ready(p); await p.getByRole('button', { name: 'Pool table', exact: true }).click(); await p.getByRole('button', { name: 'Skip walk', exact: true }).click(); const shoot = p.getByRole('button', { name: 'Shoot', exact: true }); await shoot.waitFor()
    must((await shoot.getAttribute('aria-disabled')) === 'true', 'Shoot offered without balls'); must(await p.getByText('Setting up the balls').isVisible(), 'no word about the wait'); must(await p.getByLabel(/^Power/).isDisabled(), 'the sliders work without balls')
    await shoot.click({ force: true }); must(!(await p.getByText('Shot in play').count()), 'a shot nobody can finish'); arrive()
    await p.waitForFunction(() => window.__afterHoursZones.states().pool === 'ready', null, { timeout: 30000 }); await p.getByText('Tap the table to aim').waitFor(); await shoot.click(); await p.getByText('Shot in play').waitFor(); await p.getByText('Tap the table to aim').waitFor({ timeout: 40000 })
  })
  test('television is slow: the camera waits in the opening, then walks on', async (p) => {
    let arrive; const held = new Promise((f) => { arrive = f }); await p.route('**/zones/lounge/model.glb', async (r) => { await held; await r.continue() })
    await p.goto(lab + '?stats=1'); await ready(p); await p.getByRole('button', { name: 'Television' }).click(); await p.waitForTimeout(6000)
    const at = await p.evaluate(() => window.__afterHoursCamera()); must(at[2] > -2 && at[2] < 1, `waiting at ${at}`); await p.getByText('Opening the television corner').waitFor()
    arrive(); await p.waitForSelector('[data-walking=false]', { timeout: 15000 }); must((await p.evaluate(() => window.__afterHoursCamera()))[2] < -3, 'did not go on'); return `waited at z ${at[2].toFixed(2)}`
  })
  test('television or balls fail: the flat ones take over', async (p) => {
    await p.route(/zones\/(lounge|pool)\/model.glb/, (r) => r.abort()); await p.goto(lab + '?stats=1'); await ready(p)
    await p.getByRole('button', { name: 'Pool table' }).click(); await p.getByLabel('Pool table from above').waitFor(); await p.getByRole('button', { name: 'Shoot' }).click(); await p.getByText('Shot in play').waitFor()
    await p.getByRole('button', { name: 'Television' }).click(); await p.getByRole('button', { name: 'Power' }).click(); await p.locator('section[aria-label=Television] video').waitFor(); await p.waitForSelector('[data-walking=false]', { timeout: 15000 })
  })
  test('corner fails: simple view with a message', async (p) => {
    await p.route('**/zones/corner/model.glb', (r) => r.abort()); await p.goto(lab)
    await p.getByRole('alert').first().waitFor({ timeout: 15000 }); await p.getByRole('button', { name: 'Open the 3D room' }).waitFor()
  })
}
// four rooms at a time: more and Chrome starts to drop graphics contexts
await Promise.all(Array.from({ length: 4 }, async () => { for (let j; (j = jobs.shift()); ) await j() }))
await b.close()
for (const [ok, n, note, errs] of results) console.log(ok ? 'PASS' : 'FAIL', n, note && `\n     ${note}`, errs.length ? '\n     page errors: ' + [...new Set(errs)].join(' | ').slice(0, 400) : '')
process.exit(results.every((r) => r[0]) ? 0 : 1)
