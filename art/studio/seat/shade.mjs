// The shadow of his hands on what lies under them: pads, keys, desk. Those surfaces get the desk lamp from a light map or from a runtime lamp without shadows, so nothing there grows darker
// by itself. Here every point works out how much of the lamp the hands hide from it. A hand is a few tapered pieces between the joints that seat.mjs gives in `now.solid`. NOTES.md has the use.
import * as THREE from 'three'

/** L_desk in scene.json. Give createShade() that entry, so that a moved lamp moves the shadow. `size`: radius of the bulb's light in metres, from the lamp's own model. */
const LAMP = { position: [1.4019, 1.3575, -0.7998], target: [1.0908, 0.4918, -0.4076], color: [1, 0.7, 0.42], intensity: 3.82, angle: 1.0908, penumbra: 0.55, size: 0.022 }
/** What is left of a place at the darkest: under a fingertip that touches, and where only the lamp is hidden. The hand's own skin gives a little light back. */
const LEAST = { touch: 0.3, lamp: 0.05 }
/** Balls of one hand in `now.solid`: tip, middle joint and knuckle of thumb to little finger; wrist, elbow. */
const N = 17

const PARS = /* glsl */`
uniform float seatOn; uniform vec4 seatBall[${N * 2}]; uniform vec4 seatHand[2]; uniform vec3 seatLamp; uniform vec3 seatWay; uniform vec3 seatGlow; uniform vec2 seatCone; uniform float seatSize;
// How much of the lamp one piece of a hand hides from p. u: the way to the lamp, far: how far that is
float seatHide( vec3 p, vec3 u, float far, vec4 a, vec4 b ) {
  vec3 v = b.xyz - a.xyz, w = p - a.xyz; float c = dot( v, v ), k = dot( u, v ), e = dot( v, w ), s = clamp( ( e - k * dot( u, w ) ) / max( c - k * k, 1e-7 ), 0.0, 1.0 );
  vec3 q = a.xyz + v * s - p; float t = dot( q, u ), r = mix( a.w, b.w, s ); if ( t < - r ) return 0.0;
  float miss = length( q - u * max( t, 0.0 ) ), soft = 0.0011 + seatSize * max( t, 0.0 ) / far;      // the bulb seen past an edge: the further the edge, the wider the soft rim
  return ( 1.0 - smoothstep( r - soft, r + soft, miss ) ) * min( 1.0, 1.25 * r / soft ) * smoothstep( - r, r * 0.4, t );
}
// x: how much of the lamp the hands hide; y: how much of all other light still gets there, less close under a fingertip or the palm
vec2 seatShade( vec3 p, vec3 n ) {
  vec2 o = vec2( 0.0, 1.0 ); if ( seatOn < 0.5 ) return o;
  vec3 u = seatLamp - p; float far = length( u ); u /= far; float lit = 1.0;
  for ( int h = 0; h < 2; h ++ ) {
    vec4 all = seatHand[ h ]; vec3 q = all.xyz - p; float t = dot( q, u ), d2 = dot( q, q ), R = all.w; if ( R <= 0.0 ) continue;
    int at = h * ${N};
    if ( dot( n, u ) > 0.0 && t > - R && d2 - t * t < R * R ) {
      vec4 wrist = seatBall[ at + 15 ]; vec4 root = vec4( wrist.xyz, 0.024 );
      for ( int f = 0; f < 5; f ++ ) { int i = at + f * 3; vec4 a = seatBall[ i ], b = seatBall[ i + 1 ], c = seatBall[ i + 2 ]; lit *= 1.0 - max( max( seatHide( p, u, far, a, b ), seatHide( p, u, far, b, c ) ), seatHide( p, u, far, c, root ) ); }
      lit *= 1.0 - seatHide( p, u, far, wrist, seatBall[ at + 16 ] );
    }
    float near = 1.0 - smoothstep( 0.6, 1.0, sqrt( d2 ) / ( R + 0.03 ) ); if ( near > 0.0 ) for ( int i = 0; i < 16; i ++ ) { vec4 b = seatBall[ at + i ]; vec3 g = b.xyz - p; float l2 = max( dot( g, g ), b.w * b.w * 0.8 ); o.y *= 1.0 - 0.8 * near * min( 1.0, max( 0.0, dot( n, g ) ) * b.w * b.w / ( l2 * sqrt( l2 ) ) ); }
  }
  o.x = 1.0 - lit; o.y = max( o.y, ${LEAST.touch.toFixed(2)} ); return o;
}
// Light from a map without the hidden part of the lamp. What the map holds is the sum of all lamps; the desk lamp's share follows from where it hangs. At most that share goes, and at least
// a little stays; where something already stands in the lamp's way the map is that dark by itself and nothing is taken twice
vec3 seatDim( vec3 map, vec3 p, vec3 n, float hidden ) {
  if ( hidden <= 0.0 ) return map;
  const vec3 even = vec3( 0.2126, 0.7152, 0.0722 );
  vec3 u = seatLamp - p; float far = length( u ); u /= far; vec3 own = seatGlow * ( max( 0.0, dot( n, u ) ) * smoothstep( seatCone.x, seatCone.y, dot( - u, seatWay ) ) / ( far * far ) );
  float m = max( dot( map, even ), 1e-5 ), o = dot( own, even ), left = max( m - o, min( m, o * ${LEAST.lamp.toFixed(3)} ) );
  // without the warm lamp the rest is cooler, but the skin above sends some warmth down
  vec3 cool = max( map - own, 0.0 ); cool *= left / max( dot( cool, even ), 1e-5 ); vec3 warm = map * left / m;
  return mix( map, mix( warm, min( cool, warm * 1.6 ), 0.25 ), hidden );
}
`
const swap = (src, from, to) => { if (!src.includes(from)) throw new Error(`shade.mjs: the material's shader has changed: ${from.slice(0, 50)}`); return src.replace(from, to) }
/** The shader with one three.js part written out, if nobody has done so yet. */
const open = (src, part) => src.replace(`#include <${part}>`, () => THREE.ShaderChunk[part])

/** `lamp`: scene.json's L_desk. */
export function createShade(lamp = LAMP) {
  const L = { ...LAMP, ...lamp }, V = (a) => new THREE.Vector3(...a), at = V(L.position), ball = Array.from({ length: N * 2 }, () => new THREE.Vector4()), hand = [new THREE.Vector4(), new THREE.Vector4()]
  const uniforms = {
    seatOn: { value: 0 }, seatBall: { value: ball }, seatHand: { value: hand }, seatLamp: { value: at }, seatWay: { value: V(L.target).sub(at).normalize() }, seatGlow: { value: V(L.color).multiplyScalar(L.intensity) },
    seatCone: { value: new THREE.Vector2(Math.cos(L.angle), Math.cos(L.angle * (1 - L.penumbra))) }, seatSize: { value: typeof L.size === 'number' ? L.size : LAMP.size },
  }
  const done = new WeakSet()
  return {
    uniforms,
    /** After seat.advance(), with seat.now. null: no hands, no shadow and next to no work. */
    set(now) {
      let any = 0
      for (const [h, side] of ['left', 'right'].entries()) {
        const s = now?.solid?.[side]; if (!s) { hand[h].w = 0; continue } any = 1
        for (let i = 0; i < N; i++) ball[h * N + i].fromArray(s, i * 4)
        // one ball round all of it: from the middle of its box
        const lo = [9, 9, 9], hi = [-9, -9, -9]; for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], s[i * 4 + c]); hi[c] = Math.max(hi[c], s[i * 4 + c]) }
        const m = lo.map((v, c) => (v + hi[c]) / 2); let R = 0; for (let i = 0; i < N; i++) R = Math.max(R, Math.hypot(s[i * 4] - m[0], s[i * 4 + 1] - m[1], s[i * 4 + 2] - m[2]) + s[i * 4 + 3]); hand[h].set(m[0], m[1], m[2], R + 0.012)
      }
      uniforms.seatOn.value = any
    },
    /** Adds the shadow to a standard or physical material, on top of whatever already changes its shader: call it last. A clone does not take it over and is patched itself. */
    patch(material) {
      if (done.has(material)) return material; done.add(material)
      const before = material.onBeforeCompile, key = material.customProgramCacheKey, plain = key === THREE.Material.prototype.customProgramCacheKey
      material.onBeforeCompile = function (s, gl) {
        before.call(this, s, gl); Object.assign(s.uniforms, uniforms)
        let f = open(s.fragmentShader, 'lights_fragment_begin'); f = open(f, 'lights_fragment_maps')
        f = swap(f, 'IncidentLight directLight;', `IncidentLight directLight;
          vec3 seatAt = cameraPosition - ( vec4( vViewPosition, 0.0 ) * viewMatrix ).xyz, seatN = inverseTransformDirection( nonPerturbedNormal, viewMatrix ), seatView = ( viewMatrix * vec4( seatLamp, 1.0 ) ).xyz; vec2 seatNow = seatShade( seatAt, seatN );`)
        // a runtime lamp that hangs where the desk lamp does is the desk lamp
        f = swap(f, 'getSpotLightInfo( spotLight, geometryPosition, directLight );', 'getSpotLightInfo( spotLight, geometryPosition, directLight );\n\t\tif ( distance( spotLight.position, seatView ) < 0.03 ) directLight.color *= 1.0 - seatNow.x;')
        f = swap(f, 'vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;', 'vec3 lightMapIrradiance = seatDim( lightMapTexel.rgb * lightMapIntensity, seatAt, seatN, seatNow.x );')
        // close to the hand most of what is left has come off his skin
        f = swap(f, '#include <aomap_fragment>', '#include <aomap_fragment>\n\treflectedLight.indirectDiffuse *= seatNow.y * mix( vec3( 1.0 ), vec3( 0.95, 0.7, 0.62 ), seatNow.x * smoothstep( 0.0, 0.45, 1.0 - seatNow.y ) ); reflectedLight.indirectSpecular *= seatNow.y; reflectedLight.directDiffuse *= mix( 1.0, seatNow.y, 0.6 );')
        s.fragmentShader = PARS + f
      }
      material.customProgramCacheKey = function () { return `${plain ? before.toString() : key.call(this)}+seat-shade` }
      material.needsUpdate = true; return material
    },
  }
}
