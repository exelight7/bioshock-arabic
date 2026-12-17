// اختبار الواجهة في المتصفح فقط (?mock). لا يُشحن مع التطبيق ولا يلمس القرص.
// الحالات: ?mock&scenario=a,b (تُجمع بفواصل). الأقدم يعمل أيضاً: ?mock=bad|installed|none|fail|upgrade
//   not_found            لا لعبة (candidates فارغة)
//   incompat             نسخة غير مطابقة مع can_force=true
//   incompat_noforce     نسخة غير مطابقة بلا can_force
//   installed | upgrade  حالة التثبيت الابتدائية
//   multi                ثلاثة مرشحين
//   err_validate_steam | err_force | err_close_game | err_run_admin | err_free_space | err_retry | err_none
//                        خطأ من المحرك في منتصف التثبيت (مرة واحدة، والمحاولة التالية تنجح)
//   update               تحديث التعريب متاح      installer  إصدار جديد من البرنامج
//   update_fail          التحديث يفشل مرة واحدة   offline    check_update يفشل (شبكة)
const Q = new URLSearchParams(location.search), mode = Q.get('mock') || 'ok';
const sc = new Set((Q.get('scenario') || '').split(',').filter(Boolean));
if (mode === 'bad') sc.add('incompat'); if (mode === 'none') sc.add('not_found'); if (mode === 'installed') sc.add('installed');
if (mode === 'upgrade') sc.add('upgrade'); if (mode === 'fail') sc.add('err_none');
if (sc.has('update_fail')) sc.add('update');

const FILES = ['Localizedint.lbf', 'fonts.swf', 'PlasmidVortexTrapTraining.bik', 'PlasmidTelekinesisTraining.bik', 'PlaneSequence.bik', 'WouldYouKindly.bik', 'AddContent1.bik'];
const GAME = '/home/user/.local/share/Steam/steamapps/common/BioShock Remastered';
const CANDS = sc.has('not_found') ? [] : sc.has('multi')
  ? [{path: GAME, label: 'Steam — /home/user/.local/share/Steam'}, {path: 'D:\\SteamLibrary\\steamapps\\common\\BioShock Remastered', label: 'Steam — D:\\SteamLibrary'}, {path: 'E:\\Games\\BioShock Remastered', label: 'مسح الأقراص'}]
  : [{path: GAME, label: 'Steam — /home/user/.local/share/Steam'}];
const MM = [['ContentBaked/pc/Localizedint.lbf', 'different'], ['ContentBaked/pc/fonts.swf', 'different'], ['ContentBaked/pc/Movies/PlaneSequence.bik', 'missing'], ['ContentBaked/pc/Movies/WouldYouKindly.bik', 'different'],
  ['ContentBaked/pc/Movies/PlasmidTelekinesisTraining.bik', 'different'], ['ContentBaked/pc/Movies/PlasmidVortexTrapTraining.bik', 'different'], ['ContentBaked/pc/Movies/AddContent1.bik', 'missing']]
  .map(([file, reason]) => ({file, reason, explain: reason === 'missing' ? 'هذا الملف غير موجود في مجلد اللعبة: ربما حُذف أو لم يُنزَّل كاملاً' : 'هذا الملف تغيّر عن الأصل: ربما تحديث للعبة أو تعريب سابق'}));
const ERR = {
  validate_steam: {code: 'incompatible', msg: 'ملفات اللعبة لا تطابق التعريب، فلم نكمل التثبيت.', detail: ['ContentBaked/pc/Localizedint.lbf'], fix: 'validate_steam'},
  force: {code: 'incompatible', msg: 'ملف في اللعبة تغيّر عن الأصل. يمكنك المتابعة على مسؤوليتك.', detail: [], fix: 'force'},
  close_game: {code: 'locked', msg: 'لا نستطيع الكتابة فوق ملف لأن اللعبة تستخدمه الآن.', detail: ['PlaneSequence.bik'], fix: 'close_game'},
  run_admin: {code: 'permission', msg: 'ليست لدى البرنامج صلاحية الكتابة في مجلد اللعبة.', detail: ['Access is denied (os error 5)'], fix: 'run_admin'},
  free_space: {code: 'no_space', msg: 'لا توجد مساحة كافية على القرص لإكمال العملية.', detail: [], fix: 'free_space'},
  retry: {code: 'verify', msg: 'فشل التحقق من أحد الملفات بعد نسخه. لم يتغير شيء في لعبتك.', detail: ['fonts.swf'], fix: 'retry'},
  none: {code: 'io', msg: 'تعذّرت القراءة أو الكتابة. أغلق اللعبة وتأكد من المساحة والصلاحيات.', detail: ['PlaneSequence.bik'], fix: null},
};
const instErr = (() => { const k = [...sc].find(s => s.startsWith('err_')); return k ? ERR[k.slice(4)] : null; })();
const updErr = {code: 'update_verify', msg: 'الملف المنزَّل لا يطابق ما نتوقعه، فتجاهلناه ولم يتغير شيء. أعد المحاولة.', detail: ['WouldYouKindly.bik'], fix: 'retry'};

let status = sc.has('not_found') ? 'not_found' : sc.has('incompat') || sc.has('incompat_noforce') ? 'incompatible' : sc.has('installed') ? 'installed' : sc.has('upgrade') ? 'upgrade' : 'ready';
let gameDir = status === 'not_found' ? null : GAME, manual = false, steamed = false, payloadNew = sc.has('update'), patchVer = '1.0.1';
let job = null, instErrLeft = instErr, updErrLeft = sc.has('update_fail') ? updErr : null;

const state = () => ({
  version: patchVer, app_version: '1.0.2', supported_build: '27327739', manual, can_launch: true, patch_error: null, total: 19, scanning: false,
  game_dir: gameDir, candidates: CANDS, status,
  mismatches: status === 'incompatible' ? MM : [], can_force: status === 'incompatible' && !sc.has('incompat_noforce'),
  backup_exists: status === 'installed', patched: status === 'installed' ? 19 : 0, build: status === 'incompatible' ? '27001234' : status === 'not_found' ? null : '27327739',
});
const wait = ms => new Promise(r => setTimeout(r, ms));
const frozen = +(Q.get('at') || 0); // لقطات: نسبة ثابتة
function progress() {
  if (!job) return {op: null, running: false, phase: 'idle', current_file: '', done: 0, total: 19, percent: 0, error: null};
  const upd = job.op === 'update', total = upd ? 4 : 19;
  const p = frozen || Math.min(100, Math.floor((performance.now() - job.t0) / job.ms * 100));
  const phase = upd ? (p >= 100 ? 'done' : p >= 95 ? 'verify' : 'download') : job.op === 'uninstall' ? (p >= 100 ? 'done' : 'films') : p >= 100 ? 'done' : p >= 90 ? 'verify' : p >= 32 ? 'films' : p >= 18 ? 'texts' : 'backup';
  const error = job.err && p > 40 ? job.err : null;
  if (phase === 'done' && !frozen && !error && !job.fin) {
    job.fin = 1;
    if (job.op === 'install') status = 'installed'; else if (job.op === 'uninstall') status = 'ready';
    else { payloadNew = false; patchVer = '1.0.2'; if (status === 'installed') status = 'upgrade'; }
  }
  const done = Math.min(total, 1 + Math.floor(p / 100 * total));
  return {op: job.op, running: phase !== 'done' && !error, phase: error ? 'error' : phase, current_file: FILES[done % FILES.length], done, total, percent: p, error};
}
const bad = e => { throw e; };
export async function invoke(cmd, args) {
  await wait(60);
  switch (cmd) {
    case 'get_state': return state();
    case 'detect': await wait(300); if (steamed && status === 'incompatible') status = 'ready'; return state();
    case 'set_dir':
      if (!/bioshock/i.test(args.path)) bad({code: 'not_game', msg: 'لم نجد BioShock Remastered في هذا المسار. اختر مجلد اللعبة، أو أي مجلد يحويها، أو ملف BioshockHD.exe.', detail: [], fix: null});
      gameDir = args.path.replace(/[\\/]BioshockHD\.exe$/i, ''); manual = !CANDS.some(c => c.path === gameDir); if (status === 'not_found') status = 'ready'; return state();
    case 'install':
      if (status === 'incompatible' && !args.force) bad(ERR.validate_steam);
      job = {op: 'install', t0: performance.now(), ms: 12000, err: instErrLeft}; instErrLeft = null; return;
    case 'uninstall': job = {op: 'uninstall', t0: performance.now(), ms: 2500}; return;
    case 'validate_steam': steamed = true; return;
    case 'check_update': {
      await wait(800);
      const inst = {current: '1.0.2', latest: sc.has('installer') ? '1.0.3' : '1.0.2', newer: sc.has('installer'), page_url: 'https://github.com/exelight7/bioshock-arabic/releases/latest'};
      if (sc.has('offline')) return {checked: false, error: 'net', installer: {...inst, newer: false}, payload: {local: patchVer, remote: patchVer, newer: false, files: 0, bytes: 0}};
      return {checked: true, error: null, installer: inst, payload: {local: patchVer, remote: payloadNew ? '1.0.2' : patchVer, newer: payloadNew, files: payloadNew ? 4 : 0, bytes: payloadNew ? 38.6 * 1048576 : 0}};
    }
    case 'apply_update': job = {op: 'update', t0: performance.now(), ms: 8000, err: updErrLeft}; updErrLeft = null; return;
    case 'open_release_page': return;
    case 'get_progress': return progress();
    case 'launch_game': return;
  }
  throw {msg: 'أمر غير معروف: ' + cmd};
}

// لقطات الشاشة: ?go=خطوة1,خطوة2 تضغط الأزرار تلقائياً بعد التحميل (check wait install update force forceok steam more confirm dir)
const click = sel => document.querySelector(sel)?.click();
const clickText = t => [...document.querySelectorAll('button')].find(b => b.offsetParent && b.textContent.trim() === t)?.click();
const go = (Q.get('go') || '').replace(/^ok$/, 'check,wait,install').split(',').filter(Boolean);
if (go.length) setTimeout(async () => {
  for (const s of go) {
    if (s === 'check') click('#btnInstallHome'); else if (s === 'wait') await wait(2400); else if (s === 'install') clickText('ثبّت التعريب');
    else if (s === 'update') click('#btnUpd'); else if (s === 'force') click('[data-act="force"]'); else if (s === 'forceok') click('#btnForceOk');
    else if (s === 'steam') click('[data-act="steam"]'); else if (s === 'more') click('[data-act="more"]'); else if (s === 'confirm') click('[data-act="askRemove"]');
    else if (s === 'dir') click('[data-act="change"]'); else if (s === 'sleep') await wait(1500);
    await wait(200);
  }
}, 1200);
