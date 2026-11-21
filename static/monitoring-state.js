/* Eventos descrevem as leituras atuais, sem tratar avaliação pendente como OK. */
function monitoringEvent(current, previous) {
  if (current.total <= 0) return null;
  const unchanged = previous && ['total', 'ok', 'non_compliant', 'unknown']
    .every(key => current[key] === previous[key]);
  if (unchanged) return null;
  if (current.non_compliant > 0) {
    return {
      state: 'bad', title: 'Atenção ao uso de EPI',
      detail: `${current.non_compliant} pessoa(s) com ausência provável de EPI na cena.`,
    };
  }
  if (current.unknown > 0 || current.ok !== current.total) {
    return {
      state: 'pending', title: 'Avaliação inconclusiva',
      detail: 'Sem ausências identificadas; ainda há pessoas com avaliação pendente.',
    };
  }
  if (!previous) return null;
  return {
    state: 'ok',
    title: previous.non_compliant > 0 || previous.unknown > 0
      ? 'Conformidade restabelecida' : 'Conformidade verificada',
    detail: 'EPIs exigidos identificados em todas as pessoas avaliadas.',
  };
}

if (typeof module !== 'undefined') module.exports = {monitoringEvent};
