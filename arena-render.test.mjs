// 渲染层冒烟测试：假 Canvas 上下文跑帧，抓画笔调用错误与空场崩溃
import test from 'node:test';
import assert from 'node:assert/strict';
import { Arena, WORLD } from './arena-engine.mjs';
import { ArenaRender, fitOf, project, tierOf } from './arena-render.mjs';
import { t } from './arena-i18n.mjs';

const ptBR = (key, values) => t('pt-BR', key, values);

const METHODS = ['clearRect', 'save', 'restore', 'setTransform', 'fillRect', 'strokeRect', 'beginPath',
  'closePath', 'moveTo', 'lineTo', 'arc', 'ellipse', 'roundRect', 'fill', 'stroke', 'clip',
  'fillText', 'drawImage', 'translate', 'scale', 'rotate'];

function stubCanvas() {
  const calls = [];
  const ctx = new Proxy({}, {
    get(_t, prop) {
      if (prop === 'measureText') return (text) => ({ width: String(text).length * 7 });
      if (prop === 'createLinearGradient' || prop === 'createRadialGradient') return () => ({ addColorStop() {} });
      if (typeof prop === 'string' && METHODS.includes(prop)) return (...args) => { calls.push([prop, args]); };
      return undefined;
    },
    set() { return true; }
  });
  return { canvas: { width: 0, height: 0, style: {}, getContext: () => ctx }, calls };
}

test('世界等比缩放居中', () => {
  const f = fitOf(1000, 1000);
  assert.ok(f.s > 0);
  const a = project(0, 0, 1000, 1000);
  const b = project(WORLD.w, WORLD.h, 1000, 1000);
  assert.ok(a.sx >= 0 && a.sy >= 0);
  assert.ok(b.sx <= 1000 && b.sy <= 1000);
  assert.ok(Math.abs((b.sx - a.sx) / (b.sy - a.sy) - WORLD.w / WORLD.h) < 0.01);
});

test('as categorias visuais evoluem com o tamanho', () => {
  assert.equal(tierOf(100).label, 'Iniciante');
  assert.equal(tierOf(200).label, 'Forte');
  assert.equal(tierOf(400).label, 'Grandão');
  assert.equal(tierOf(1200).label, 'Lenda');
});

test('90 quadros são renderizados sem erro e exibem avatares e textos', () => {
  const arena = new Arena({ seed: 3, smarts: 0 });
  for (const n of ['甲', '乙', '丙', '丁']) arena.feed({ type: 'like', name: n, count: 2 });
  arena.feed({ type: 'gift', name: '甲', raw: 'Foguete', gift: 'other', count: 1 });
  const { canvas, calls } = stubCanvas();
  const view = new ArenaRender(canvas, { t: ptBR });
  view.resize(1280, 720, 1);
  view.toast('👋 Pessoa entrou na LIVE', 'join', 4);
  for (let i = 0; i < 90; i++) {
    arena.tick(1 / 60);
    view.spawnEffects(arena.takeEffects());
    view.frame(1 / 60, arena.snapshot());
  }
  assert.ok(calls.length > 400, `Poucas operações de desenho: ${calls.length}`);
  assert.ok(calls.some(([n]) => n === 'fillText'), 'O texto não foi desenhado.');
  assert.ok(calls.some(([n]) => n === 'arc'), 'O avatar não foi desenhado.');
});

test('arena vazia e instantâneo vazio exibem uma orientação sem erros', () => {
  const { canvas, calls } = stubCanvas();
  const view = new ArenaRender(canvas, { t: ptBR });
  view.resize(800, 450, 2);
  view.frame(1 / 60, null);
  const empty = new Arena({ seed: 1 }).snapshot();
  calls.length = 0;
  view.frame(1 / 60, empty);
  const texts = calls.filter(([n]) => n === 'fillText').map(([, a]) => a[0]);
  assert.ok(texts.some((text) => String(text).toLowerCase().includes('vazia')));
});
