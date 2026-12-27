// writes resolved.json for the smoke scene: a second a shot
import fs from 'fs'; import path from 'path'; import url from 'url';
const here = path.dirname(url.fileURLToPath(import.meta.url)), ids = ['desk', 'lab', 'studio', 'bay', 'field', 'stadium', 'rooftop', 'night', 'hall', 'desert', 'city', 'desk-dark', 'hall-dark', 'bay-dark', 'space', 'planets', 'deep', 'mats', 'shapes', 'props', 'street', 'boats'], place = { planets: 'space', mats: 'studio', shapes: 'lab', props: 'desk', street: 'field', boats: 'bay' };
fs.writeFileSync(path.join(here, 'resolved.json'), JSON.stringify({ slug: 'smoke', kind: 'line', dur: ids.length, bpm: 120, end_card: ids.length, lines: [], shots: ids.map((id, i) => ({ id, place: place[id] ?? id.replace('-dark', ''), at: i, end: i + 1 })) }, null, 1));
