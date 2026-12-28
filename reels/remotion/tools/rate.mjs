/** how many bits a second a reel of this length may take, and the buffer: 9 Mbit up to about 40 s, less for a longer one, so that no file passes 48 MB (one may have 50) */
export const rate = dur => { const max = Math.min(9000, Math.floor((48e6 * 8 / 1000 - 192 * dur) / (dur + 2))); return [`${max}K`, `${max * 2}K`]; };
