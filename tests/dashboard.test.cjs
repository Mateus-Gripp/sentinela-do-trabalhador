const test = require('node:test');
const assert = require('node:assert/strict');
const {monitoringEvent} = require('../static/monitoring-state.js');

const bad = {total: 1, ok: 0, non_compliant: 1, unknown: 0};
const pending = {total: 1, ok: 0, non_compliant: 0, unknown: 1};
const good = {total: 1, ok: 1, non_compliant: 0, unknown: 0};

test('perder visibilidade de um EPI ausente não anuncia conformidade', () => {
  const event = monitoringEvent(pending, bad);
  assert.equal(event.state, 'pending');
  assert.equal(event.title, 'Avaliação inconclusiva');
});

test('resolver avaliação pendente anuncia conformidade', () => {
  const event = monitoringEvent(good, pending);
  assert.equal(event.state, 'ok');
  assert.equal(event.title, 'Conformidade restabelecida');
});

test('não repete eventos e não confunde cena vazia com conformidade', () => {
  assert.equal(monitoringEvent(bad, {...bad}), null);
  assert.equal(monitoringEvent({total: 0, ok: 0, non_compliant: 0, unknown: 0}, bad), null);
  assert.equal(monitoringEvent(good, null), null);
});

test('ausência provável prevalece sobre outra avaliação pendente', () => {
  const event = monitoringEvent({total: 2, ok: 0, non_compliant: 1, unknown: 1}, pending);
  assert.equal(event.state, 'bad');
});
