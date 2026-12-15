import assert from "node:assert/strict";
import { ENEMIES } from "../src/enemies.js";
import { ENEMY_ATTACKS } from "../src/attacks.js";
import { ATTACK_PROFILES } from "../src/attack-profiles.js";

const enemyIds = new Set(ENEMIES.map(({ id }) => id));
const profileIds = new Set(Object.keys(ATTACK_PROFILES));
const attackIds = new Set(Object.keys(ENEMY_ATTACKS));
const knownMotions = new Set([
  "accelerate", "age", "bounce", "crawl", "detonate", "drift", "fold", "freeze",
  "gravity", "homing", "phase", "predict", "pull", "shrink", "skip", "slide",
  "sine", "spiral", "split", "time-stop", "zigzag",
]);
const knownVisuals = new Set([
  "air", "armor", "baby-face", "balloon", "bomb", "bubble", "bullet", "card",
  "chain", "chip", "clay", "clock", "crystal", "cursed", "debris", "electric",
  "emerald", "erase", "fishing", "flame", "flesh", "footprint", "goo", "hair",
  "ice", "iron", "knife", "lock", "magnet", "mask", "micro", "mirror", "mist",
  "mold", "mud", "nightmare", "needle", "page", "paper", "photo", "puppet", "rapier",
  "razor", "shadow", "solar", "soldier", "steel", "stinger", "swarm", "sword", "tire",
  "time-erase", "tiny", "token", "tongue", "tower", "vine", "void", "water", "waterblade",
  "zipper",
]);
const abilityStyles = new Map();

assert.equal(ENEMIES.length, 68, "the Part 3, Part 4, and Part 5 roster should contain 68 enemies");
assert.equal(ENEMIES.filter(({ part }) => part === 3).length, 30, "Part 3 should contain 30 enemies");
assert.equal(ENEMIES.filter(({ part }) => part === 4).length, 19, "Part 4 should contain 19 enemies");
assert.equal(ENEMIES.filter(({ part }) => part === 5).length, 19, "Part 5 should contain 19 enemies");
assert.deepEqual([...profileIds].sort(), [...enemyIds].sort(), "every enemy needs exactly one attack profile");
assert.deepEqual([...attackIds].sort(), [...enemyIds].sort(), "every enemy needs exactly one attack set");

for (const enemy of ENEMIES) {
  const moves = ENEMY_ATTACKS[enemy.id];
  const profile = ATTACK_PROFILES[enemy.id];
  assert.equal(moves.length, 5, `${enemy.name} needs five attacks`);
  assert.equal(new Set(moves.map(({ name }) => name)).size, 5, `${enemy.name} needs five distinct attack names`);
  assert.equal(new Set(moves.map(({ description }) => description)).size, 5, `${enemy.name} needs five distinct attack descriptions`);
  assert.equal(new Set(moves.map(({ pattern }) => pattern)).size, 5, `${enemy.name} needs five distinct attack formations`);
  assert.ok(knownVisuals.has(profile.visual), `${enemy.name} has an unsupported projectile style: ${profile.visual}`);
  assert.ok(knownMotions.has(profile.motion), `${enemy.name} has an unsupported attack motion: ${profile.motion}`);
  assert.ok(profile.speed > 0 && profile.radius > 0 && profile.bend >= 0, `${enemy.name} has invalid attack tuning`);
  const style = `${profile.visual}/${profile.motion}`;
  assert.ok(!abilityStyles.has(style), `${enemy.name} shares the same visual and movement profile as ${abilityStyles.get(style)}`);
  abilityStyles.set(style, enemy.name);
}

console.log(`Validated five unique attacks and a distinct ability-based style for all ${ENEMIES.length} enemies.`);
