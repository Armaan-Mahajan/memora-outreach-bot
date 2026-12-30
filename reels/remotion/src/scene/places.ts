// The places a shot can be set in. Light and panoramas are real ones (public/places/CREDITS.md), made by tools/make_places.py,
// which also printed where each place's light comes from. The camera's az 90 looks at a place's best side.
import * as THREE from 'three';
import type { V3 } from './math.ts';
import type { Loader } from './materials.ts';
import * as sky from './sky.ts';

/** az, el, strength, colour of a light */
type Light = [number, number, number, string];
export type PlaceDef = {
  /** in one line, for whoever plans a reel */ about: string;
  ground: 'wood' | 'white' | 'photo' | 'sea' | 'mirror' | 'none';
  /** the light of the panorama: how strong, how much of its colour is kept, a tint, its brightest point */ env: number; cast: [number, V3, number]; light?: string;
  key: Light; fill: [Light, Light];
  /** the picture behind: gain and how blurred it is far away */ gain?: V3; blur?: number; width?: number;
  /** photo: how high up the photo was taken, in units: 6 makes a person about 6.5 units tall */ eye?: number;
  /** how dark the sun's shadow is on a photo */ shade?: number; dust?: string; wall?: [string, string, string]; /** a painted sky instead of a picture: straight up, half way, horizon */ dome?: [string, string, string] };

export const PLACES: Record<string, PlaceDef> = {
  desk: { about: 'a wooden workbench in a carpenter\'s shop, warm lamp light: models, geometry, things you could build or hold', ground: 'wood', env: .62, cast: [.45, [1, .97, .95], 14], key: [221, 50, 4.2, '#ffdfb0'], fill: [[29, 26, .62, '#8fa6ff'], [79, 16, .85, '#ffd2a0']], gain: [.62, .54, .60], blur: 2.2, dust: '#ffdfae' },
  lab: { about: 'a white table in an old physics lab, cool daylight: experiments, chemistry, measuring', ground: 'white', env: .85, cast: [.35, [.97, 1, 1.03], 10], key: [205, 52, 3.3, '#fff4e2'], fill: [[40, 25, .7, '#a9c4ff'], [100, 20, .6, '#ffffff']], gain: [.78, .80, .82], blur: 2.4 },
  studio: { about: 'a dark studio with a polished floor and violet light: shapes, numbers, atoms, anything that should shine', ground: 'mirror', env: .55, cast: [.6, [.95, .95, 1.1], 30], key: [130, 48, 3.4, '#fff3e6'], fill: [[262, 22, 3.2, '#7a55f0'], [330, 18, 1.5, '#ff8a4a']], wall: ['#0a0c22', '#12153a', '#4a35b8'] },
  bay: { about: 'the open sea at sunset, mirror-calm: towers, bridges, ships, waves, big things against the sky', ground: 'sea', env: .95, cast: [.95, [1, 1, 1], 60], key: [316, 11, 3.0, '#ff9a4a'], fill: [[70, 34, 1.0, '#a9b0ff'], [130, 20, .5, '#ffb8a0']], gain: [.92, .90, .95] },
  field: { about: 'a green valley under mountains, clear sun: throwing, falling, plants, animals, weather', ground: 'photo', env: .8, cast: [.55, [1, 1, 1], 30], key: [18, 42, 4.6, '#fff1da'], fill: [[150, 30, .5, '#a9c8ff'], [270, 25, .5, '#ffffff']], width: 6144, eye: 6, blur: .8, shade: .55 },
  stadium: { about: 'the grass of an empty football stadium: sport, running, crowds, distances', ground: 'photo', env: .72, cast: [.5, [1, 1, 1], 20], key: [40, 50, 2.6, '#fff6e6'], fill: [[150, 30, .4, '#cfe0ff'], [270, 25, .6, '#ffffff']], gain: [.92, .92, .92], width: 6144, eye: 6, blur: .7, shade: .42 },
  rooftop: { about: 'a city roof under a purple evening sky, wet concrete, lamps: light, sound, electricity, the everyday', ground: 'photo', env: .95, cast: [.8, [1, 1, 1], 12], key: [225, 38, 2.6, '#ffd9ae'], fill: [[60, 30, .9, '#a08bff'], [330, 20, .9, '#ff9a7a']], width: 6144, eye: 6, blur: .5, shade: .5 },
  night: { about: 'a rocky desert at night under the Milky Way: stars, light, sound, big questions', ground: 'photo', env: 1.25, cast: [.6, [.92, .97, 1.15], 8], key: [140, 40, 2.2, '#b9c6ff'], fill: [[270, 14, 1.6, '#ffb070'], [30, 20, .5, '#8f9cff']], gain: [.76, .85, 1.18], width: 6144, eye: 6, blur: .3, shade: .5 },
  hall: { about: 'an old aircraft hangar, sun through tall windows onto concrete: machines, engines, swinging and crashing things', ground: 'photo', env: .85, cast: [.6, [1, .98, .95], 16], key: [248, 34, 3.6, '#ffe6bd'], fill: [[70, 30, .7, '#c9d6ff'], [150, 20, .5, '#ffe0c0']], width: 6144, eye: 6, blur: .6, shade: .55, dust: '#ffe9c4' },
  desert: { about: 'sand and rock under a deep blue sky, hard sun: heat, geology, planets, history', ground: 'photo', env: .55, cast: [.6, [1, 1, 1], 24], key: [352, 47, 4.8, '#fff0d8'], fill: [[120, 25, .5, '#9fbcff'], [230, 25, .5, '#ffe2bd']], gain: [.9, .88, .88], width: 6144, eye: 6, blur: .7, shade: .6 },
  city: { about: 'a cobbled quay among modern buildings, blue sky and white clouds: cars, crowds, houses, money, maps', ground: 'photo', env: .85, cast: [.5, [1, 1, 1.02], 14], key: [38, 48, 2.9, '#fff6e4'], fill: [[150, 30, .5, '#cfe0ff'], [265, 25, .6, '#ffffff']], gain: [1.02, 1, .98], width: 6144, eye: 6, blur: .6, shade: .45 },
  // built by hand: nothing but light and a painted sky; the scene brings its own ground, water and houses
  day: { about: 'a bright morning with nothing in it: for sets a scene builds itself', ground: 'none', light: 'city', env: .42, cast: [.35, [1, 1.01, 1.04], 10], key: [48, 42, 3.1, '#ffe9c4'], fill: [[150, 28, .55, '#a9d2ff'], [262, 24, .6, '#ffe2c4']], dome: ['#2f9be8', '#7ccbf5', '#e3f5f7'] },
  inside: { about: 'a room a scene builds itself, soft lamp light', ground: 'none', light: 'city', env: .42, cast: [.3, [1.03, 1, .96], 8], key: [62, 52, 2.4, '#ffe4b8'], fill: [[140, 20, .7, '#bfe0ff'], [30, 15, .5, '#ffd9b0']], dome: ['#2f9be8', '#7ccbf5', '#e3f5f7'] },
  cut: { about: 'a plain pale wall: models cut open, side views', ground: 'none', light: 'city', env: .42, cast: [.3, [1, 1, 1.02], 9], key: [68, 46, 2.7, '#fff0d6'], fill: [[130, 25, .8, '#cfe6ff'], [40, 10, .5, '#ffffff']], dome: ['#ffd98a', '#ffe3a6', '#fff0cd'] },
  space: { about: 'space, with the real Milky Way: planets, orbits, gravity, light', ground: 'none', light: 'studio', env: .06, cast: [0, [.8, .9, 1.3], 8], key: [134, 16, 5, '#fff6e8'], fill: [[330, 10, .5, '#7f8cff'], [250, -10, .2, '#ffffff']] },
  deep: { about: 'under water, or inside a living thing: cells, molecules, pressure, the ocean', ground: 'none', light: 'studio', env: .75, cast: [.2, [.55, .85, 1.25], 14], key: [120, 72, 3, '#d9f1ff'], fill: [[250, 10, 1.6, '#5f7bff'], [20, -5, 1.1, '#ff8fb8']] } };

const D = Math.PI / 180;
export const from = (l: Light): V3 => [Math.cos(l[1] * D) * Math.cos(l[0] * D), Math.sin(l[1] * D), Math.cos(l[1] * D) * Math.sin(l[0] * D)];

/** a table top: sharp under the subject, going out of focus and away with distance */
const table = async (L: Loader, white: boolean) => {
  const maps = white ? null : await Promise.all([L.tex('mat/table.jpg', { repeat: true }), L.tex('mat/table-n.jpg', { srgb: false, repeat: true }), L.tex('mat/table-r.jpg', { srgb: false, repeat: true })]); maps?.forEach(t => t.repeat.set(3.4, 3.4));
  const m = new THREE.MeshStandardMaterial(maps ? { map: maps[0], normalMap: maps[1], roughnessMap: maps[2], roughness: .95, normalScale: new THREE.Vector2(.7, .7), transparent: true, envMapIntensity: .8 } : { color: '#c9ced6', roughness: .34, transparent: true, envMapIntensity: .75 });
  m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <map_fragment>', `float far=length(vW.xz); ${maps ? 'float bl=clamp((far-4.6)*.62,0.,5.5); diffuseColor*=texture2D(map,vMapUv,bl); diffuseColor.rgb*=vec3(1.35,1.30,1.36);' : ''} diffuseColor.a*=smoothstep(20.,9.5,far);`); }; m.customProgramCacheKey = () => 'table' + white;
  const o = new THREE.Mesh(new THREE.PlaneGeometry(70, 70), m); o.rotation.x = -Math.PI / 2; o.receiveShadow = true; o.renderOrder = -6; return o; };

export type Built = { def: PlaceDef; env: THREE.Texture; around: THREE.Group; ground: THREE.Object3D | null; photo: THREE.ShaderMaterial | null };
export const buildPlace = async (name: string, r: THREE.WebGLRenderer, L: Loader, mirror: THREE.Texture, res: THREE.Vector2, dpr: number): Promise<Built> => {
  const def = PLACES[name]; if (!def) throw new Error(`scene: there is no place "${name}". Places: ${Object.keys(PLACES).join(', ')}`);
  const around = new THREE.Group(); let ground: THREE.Object3D | null = null, photo: THREE.ShaderMaterial | null = null; const pic = () => L.tex(`places/${name}.jpg`, { repeat: true });
  const env = L.light(r, `places/${def.light ?? name}.hdr`, def.cast);
  if (def.ground === 'wood' || def.ground === 'white') { const [t, g] = await Promise.all([pic(), table(L, def.ground === 'white')]); around.add(sky.room(t, def.blur ?? 2), ground = g); }
  else if (def.ground === 'photo') { const o = sky.photo(await pic(), def.width!, def.blur ?? .8); photo = o.material as THREE.ShaderMaterial; around.add(o); }
  else if (def.ground === 'sea') { const t = await pic(); around.add(sky.room(t, 0), ground = sky.sea(t, mirror, res)); }
  else if (def.ground === 'mirror') around.add(sky.backdrop(...def.wall!), ground = sky.mirrorFloor(mirror, res, def.wall![0], def.wall![2]));
  else if (def.dome) around.add(sky.dome(...def.dome));
  else if (name === 'space') around.add(sky.stars(await L.tex('planets/milkyway.jpg', { repeat: true }), dpr));
  else around.add(sky.deep(dpr));
  if (def.dust) around.add(sky.dust(def.dust, dpr));
  return { def, env: await env, around, ground, photo }; };
