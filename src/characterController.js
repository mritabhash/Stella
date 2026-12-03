export const poses = Object.freeze((
  'idle greeting listening thinking processing reading calculating retrieving_knowledge ' +
  'explaining showing_chart panjika muhurta palm_analysis tarot_reading writing_notes generating_report ' +
  'speaking laughing delighted surprised concerned reassuring empathising giving_advice celebrating ' +
  'festival_ritual travel_direction weather_timing remembering typing voice_mode goodbye'
).split(' '));

export const actions = Object.freeze({
  'conversation.started': 'greeting',
  'speech.capture.started': 'listening',
  'speech.processing.started': 'processing',
  'response.generation.started': 'thinking',
  'knowledge.retrieval.started': 'retrieving_knowledge',
  'astrology.calculation.started': 'calculating',
  'astrology.chart.ready': 'showing_chart',
  'panjika.calculation.started': 'panjika',
  'panjika.result.ready': 'panjika',
  'muhurta.search.started': 'muhurta',
  'palm.segmentation.started': 'palm_analysis',
  'tarot.interpretation.started': 'tarot_reading',
  'report.generation.started': 'generating_report',
  'memory.retrieval.started': 'remembering',
  'image.analysis.started': 'reading',
  'voice.playback.started': 'speaking',
  'conversation.closed': 'goodbye',
});

const terminal = new Set(['response.cancelled','response.failed','response.completed',
  'voice.playback.ended','voice.playback.interrupted','speech.capture.ended']);
const expressions = new Set(['explaining','laughing','delighted','surprised','concerned',
  'reassuring','empathising','giving_advice']);
export function allowedExpression(hint) {
  return expressions.has(hint?.expression) && Number.isFinite(hint.intensity)
    && hint.intensity > 0 && hint.intensity <= 1 ? hint.expression : null;
}
export function choosePose({status, event, staticMode, expression, reaction, idle, preview}) {
  if (staticMode || status === 'interrupted' || status === 'error') return 'idle';
  if (poses.includes(preview)) return preview;
  if (status === 'speaking') return 'speaking';
  if (status === 'listening') return 'listening';
  if (terminal.has(event)) return 'idle';
  if (Object.hasOwn(actions, event)) return actions[event];
  if (status === 'thinking') return 'thinking';
  if (status === 'responding') return allowedExpression(expression) || 'explaining';
  return reaction || idle || 'idle';
}
export function isImmediate(pose, event, staticMode) {
  return staticMode || terminal.has(event) || ['speaking','listening'].includes(pose);
}
