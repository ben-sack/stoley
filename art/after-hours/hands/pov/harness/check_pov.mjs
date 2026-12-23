// Every frame as the browser really skins it, for measure.py. node check_pov.mjs <port> <new folder> [frames per second]        From the harness folder.
import fs from 'fs'
import { open } from './pov_browser.mjs'
const [port, out, fps = 60] = process.argv.slice(2); fs.mkdirSync(out)
const s = await open({ base: `http://localhost:${port}`, w: 640, h: 400 }), files = { left: fs.openSync(`${out}/left.f32`, 'w'), right: fs.openSync(`${out}/right.f32`, 'w') }, frames = []
for (let i = 0; i <= Math.round(s.duration * fps); i++) {
  await s.seek(i / fps)
  const r = await s.page.evaluate(() => {
    const { rig, st, THREE } = window.__pov, f = st.frame, o = {}, b64 = (a) => { const u = new Uint8Array(a.buffer); let t = ''; for (let k = 0; k < u.length; k += 32768) t += String.fromCharCode(...u.subarray(k, k + 32768)); return btoa(t) }
    rig.root.updateMatrixWorld(true)
    // the record where the scene has it, not where the movement says it should be
    const p = new THREE.Vector3(), q = new THREE.Quaternion(); st.disc.updateWorldMatrix(true, false); st.disc.matrixWorld.decompose(p, q, new THREE.Vector3())
    for (const s of ['left', 'right']) {
      const m = rig[s].mesh, n = m.geometry.attributes.position.count, a = new Float32Array(n * 3), v = new THREE.Vector3(); m.skeleton.update()
      for (let k = 0; k < n; k++) { m.getVertexPosition(k, v); m.localToWorld(v); v.toArray(a, k * 3) }
      o[s] = b64(a)
    }
    const per = (fn) => ({ left: fn(f.left), right: fn(f.right) })
    return { ...o, info: { t: f.time, held: f.held, landed: f.landed, record: { p: p.toArray(), q: q.toArray() }, angles: per((x) => x.angles), wrist: per((x) => x.bones.hand.p.toArray()), elbow: per((x) => x.bones.fore.p.toArray()), open: per((x) => x.open), bones: per((x) => Object.fromEntries(Object.entries(x.bones).map(([k, b]) => [k, b.q.toArray()]))) } }
  })
  for (const k of ['left', 'right']) fs.writeSync(files[k], Buffer.from(r[k], 'base64'))
  frames.push(r.info)
}
await s.browser.close(); fs.writeFileSync(`${out}/frames.json`, JSON.stringify({ fps: +fps, source: 'the browser, skinned vertices and the record as drawn', frames })); console.log(frames.length, 'frames; console:', [...new Set(s.log)])
