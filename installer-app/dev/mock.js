// اختبار الواجهة في المتصفح فقط (?mock أو ?mock=bad|installed|none|fail). لا يُشحن مع التطبيق ولا يلمس القرص.
const mode = new URLSearchParams(location.search).get('mock') || 'ok';
const FILES = ['Localizedint.lbf', 'fonts.swf', 'PlasmidVortexTrapTraining.bik', 'PlasmidTelekinesisTraining.bik', 'PlaneSequence.bik', 'WouldYouKindly.bik', 'AddContent1.bik'];
let status = mode === 'installed' ? 'installed' : mode === 'bad' ? 'incompatible' : mode === 'none' ? 'not_found' : mode === 'upgrade' ? 'upgrade' : 'ready';
let job = null;
const state = () => ({
  version: '1.0.1', supported_build: '27327739', manual: false, can_launch: true, patch_error: null, total: 19,
  game_dir: status === 'not_found' ? null : '/home/user/.local/share/Steam/steamapps/common/BioShock Remastered',
  candidates: ['/home/user/.local/share/Steam/steamapps/common/BioShock Remastered'],
  status, mismatches: status === 'incompatible' ? [{file: 'ContentBaked/pc/Localizedint.lbf', reason: 'different'}] : [],
  backup_exists: status === 'installed', patched: status === 'installed' ? 19 : 0, build: status === 'incompatible' ? '27001234' : status === 'not_found' ? null : '27327739',
});
const wait = ms => new Promise(r => setTimeout(r, ms));
const frozen = +(new URLSearchParams(location.search).get('at') || 0); // لقطات: نسبة ثابتة
function progress() {
  if (!job) return {op: null, running: false, phase: 'idle', current_file: '', done: 0, total: 19, percent: 0, error: null};
  const p = frozen || Math.min(100, Math.floor((performance.now() - job.t0) / job.ms * 100));
  const phase = job.op === 'uninstall' ? (p >= 100 ? 'done' : 'films') : p >= 100 ? 'done' : p >= 90 ? 'verify' : p >= 32 ? 'films' : p >= 18 ? 'texts' : 'backup';
  if (phase === 'done' && !frozen) { status = job.op === 'install' ? 'installed' : 'ready'; }
  const done = Math.min(19, 1 + Math.floor(p / 100 * 19));
  const error = mode === 'fail' && p > 40 ? {code: 'io', msg: 'تعذّرت القراءة أو الكتابة (أغلق اللعبة وتأكد من المساحة والصلاحيات): Permission denied', detail: ['PlaneSequence.bik']} : null;
  return {op: job.op, running: phase !== 'done' && !error, phase: error ? 'error' : phase, current_file: FILES[done % FILES.length], done, total: 19, percent: p, error};
}
export async function invoke(cmd, args) {
  await wait(60);
  switch (cmd) {
    case 'get_state': return state();
    case 'detect': await wait(300); return state();
    case 'set_dir': if (!args.path.includes('BioShock')) throw {code: 'not_game', msg: 'ليس مجلد BioShock Remastered: لا نجد فيه ContentBaked/pc/Localizedint.lbf', detail: []}; status = 'ready'; return state();
    case 'install': job = {op: 'install', t0: performance.now(), ms: 12000}; return;
    case 'uninstall': job = {op: 'uninstall', t0: performance.now(), ms: 2500}; return;
    case 'get_progress': return progress();
    case 'launch_game': return;
  }
  throw {msg: 'أمر غير معروف: ' + cmd};
}

// لقطات الشاشة: ?go=check|ok|confirm|dir يضغط الأزرار تلقائياً بعد التحميل
const go = new URLSearchParams(location.search).get('go');
const click = sel => document.querySelector(sel)?.click();
const clickText = t => [...document.querySelectorAll('button')].find(b => b.offsetParent && b.textContent.trim() === t)?.click();
if (go) setTimeout(async () => {
  if (go === 'check' || go === 'ok') click('#btnInstallHome');
  if (go === 'ok') { await wait(2400); clickText('ثبّت التعريب'); }
  if (go === 'confirm') click('[data-act="askRemove"]');
  if (go === 'dir') click('[data-act="change"]');
}, 900);
