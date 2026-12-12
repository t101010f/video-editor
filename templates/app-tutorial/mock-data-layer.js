// طبقة بيانات وهمية في الذاكرة لتسجيل فيديوهات الشرح (لا اتصال بأي قاعدة بيانات)
(function () {
  const ROLE = (new URLSearchParams(location.search).get('role')) || 'user';
  const clinics = [
    { id: 'C1', name: 'عيادة الباطنية', name_en: 'Internal Medicine', currentNumber: 12, order: 1, is_active: true },
    { id: 'C2', name: 'عيادة العظام', name_en: 'Orthopedics', currentNumber: 7, order: 2, is_active: true },
    { id: 'C3', name: 'عيادة الأطفال', name_en: 'Pediatrics', currentNumber: 21, order: 3, is_active: true },
    { id: 'C4', name: 'عيادة الجلدية', name_en: 'Dermatology', currentNumber: 4, order: 4, is_active: true },
    { id: 'C5', name: 'عيادة العيون', name_en: 'Ophthalmology', currentNumber: 15, order: 5, is_active: true },
    { id: 'C6', name: 'عيادة الأسنان', name_en: 'Dental', currentNumber: 9, order: 6, is_active: true }
  ];
  const counters = { C1: 18, C2: 11, C3: 26, C4: 6, C5: 19, C6: 13 };
  const users = [
    { username: 'nurse1', name: 'نورة', role: 'user', active: true, assigned_clinics: ['C1'], view_clinics: [] },
    { username: 'nurse2', name: 'سارة', role: 'user', active: true, assigned_clinics: ['C2'], view_clinics: [] },
    { username: 'nurse3', name: 'خالد', role: 'user', active: true, assigned_clinics: ['C3', 'C4'], view_clinics: [] },
    { username: 'nurse4', name: 'منى', role: 'user', active: false, assigned_clinics: ['C5'], view_clinics: [] }
  ];
  const ACCOUNTS = {
    user: { username: 'nurse1', name: 'نورة', role: 'user', assigned_clinics: ['C1'], view_clinics: [],
      perms: { clinics: false, ads: false, awareness: false, tips: false, settings: false, display: false, adhan: false, users: false, reset: false, counter: false, voice: false } },
    supervisor: { username: 'manager', name: 'مدير العيادات', role: 'supervisor', assigned_clinics: ['C1','C2','C3','C4','C5','C6'], view_clinics: [],
      perms: { clinics: true, ads: false, awareness: false, tips: false, settings: false, display: false, adhan: false, users: true, reset: true, counter: true, voice: false } }
  };
  let me = null, version = 1;
  const bump = () => { version++; };
  const ok = o => Promise.resolve(Object.assign({ ok: true }, o || {}));
  const settings = { hospital_name: 'مستشفى المدينة', hospital_name_en: 'City Hospital' };
  const clinicRow = d => ({ clinic_id: d.id, name: d.name, name_en: d.name_en, phonetic_name: d.name, current_number: d.currentNumber,
    icon_url: '', order: d.order, is_active: String(d.is_active), voice_v: 0, work_days: '' });
  const userRow = d => ({ username: d.username, name: d.name, role: d.role, active: String(d.active),
    assigned_clinics: d.assigned_clinics.join(','), view_clinics: d.view_clinics.join(',') });
  const logs = [];
  const log = (a, d) => logs.unshift({ at: Date.now(), action: a, details: d, username: me ? me.username : '' });

  function bundle() {
    return { clinics: clinics.filter(c => c.is_active).sort((a, b) => a.order - b.order).map(c => ({
      id: c.id, name: c.name, name_en: c.name_en, phonetic_name: c.name, icon: '', number: c.currentNumber, recall: c.recall || 0, voice_v: 0 })),
      ads: [], awareness: [], tips: [{ id: 'T1', text: 'نرجو الالتزام بالدور والهدوء في صالة الانتظار' }],
      settings: Object.assign({}, settings, { voice_numbers: '', voice_name: '' }), version: 'mock-' + version, serverTime: Date.now() };
  }

  async function call(action, p) {
    p = p || {};
    await new Promise(r => setTimeout(r, 120));
    switch (action) {
      case 'getData': { const b = bundle(); if (p.v && p.v === b.version) return { ok: true, unchanged: true, version: b.version }; return { ok: true, data: b }; }
      case 'login': {
        if (!p.username || !p.password) return { ok: false, error: 'الرجاء إدخال اسم المستخدم وكلمة المرور' };
        me = JSON.parse(JSON.stringify(ACCOUNTS[ROLE])); log('LOGIN', me.username);
        return ok({ token: 'mock-' + ROLE, user: me });
      }
      case 'logout': me = null; return ok();
      case 'verifySession': if (!me) me = JSON.parse(JSON.stringify(ACCOUNTS[ROLE])); return ok({ user: me });
      case 'incrementClinic': case 'decrementClinic': case 'resetClinic': {
        const c = clinics.find(x => x.id === String(p.clinic_id)); if (!c) return { ok: false, error: 'العيادة غير موجودة' };
        let recall = c.recall || 0;
        if (action === 'incrementClinic') c.currentNumber++;
        else if (action === 'decrementClinic') c.currentNumber = Math.max(0, c.currentNumber - 1);
        else c.currentNumber = 0;
        c.recall = recall; bump();
        return ok({ clinic: { id: c.id, number: c.currentNumber, recall: recall } });
      }
      case 'crudClinic': {
        const op = String(p.op || 'list');
        if (op === 'list') return ok({ rows: clinics.slice().sort((a, b) => a.order - b.order).map(clinicRow) });
        if (op === 'create') { const r = p.row || {}; const c = { id: r.clinic_id || ('CLI_' + Math.random().toString(36).slice(2, 8).toUpperCase()), name: r.name || '', name_en: r.name_en || '', currentNumber: 0, order: +r.order || clinics.length + 1, is_active: String(r.is_active ?? 'true') !== 'false' }; clinics.push(c); bump(); return ok({ row: clinicRow(c) }); }
        if (op === 'update') { const id = String(p.id ?? (p.row && p.row.clinic_id)); const c = clinics.find(x => x.id === id); if (!c) return { ok: false, error: 'العنصر غير موجود' };
          const r = p.row || {}; if (r.name !== undefined) c.name = r.name; if (r.name_en !== undefined) c.name_en = r.name_en; if (r.order !== undefined) c.order = +r.order; if (r.is_active !== undefined) c.is_active = String(r.is_active) !== 'false'; bump(); return ok({ row: clinicRow(c) }); }
        if (op === 'delete') { const i = clinics.findIndex(x => x.id === String(p.id)); if (i >= 0) clinics.splice(i, 1); bump(); return ok(); }
        return { ok: false, error: 'عملية غير مدعومة' };
      }
      case 'crudAd': case 'crudAwareness': case 'crudTip': return ok({ rows: [] });
      case 'crudSetting': case 'crudAdhan': return ok({ rows: [] });
      case 'crudUser': {
        const op = String(p.op || 'list');
        if (op === 'list') return ok({ rows: users.map(userRow) });
        const r = p.row || {};
        if (op === 'create') { const u = { username: r.username, name: r.name || '', role: 'user', active: String(r.active ?? 'true') !== 'false', assigned_clinics: String(r.assigned_clinics || '').split(',').filter(Boolean), view_clinics: String(r.view_clinics || '').split(',').filter(Boolean) }; users.push(u); return ok({ row: userRow(u) }); }
        if (op === 'update') { const id = String(p.id ?? r.username); const u = users.find(x => x.username === id); if (!u) return { ok: false, error: 'غير موجود' };
          if (r.name !== undefined) u.name = r.name; if (r.active !== undefined) u.active = String(r.active) !== 'false';
          if (r.assigned_clinics !== undefined) u.assigned_clinics = String(r.assigned_clinics).split(',').filter(Boolean);
          if (r.view_clinics !== undefined) u.view_clinics = String(r.view_clinics).split(',').filter(Boolean); return ok({ row: userRow(u) }); }
        if (op === 'delete') { const i = users.findIndex(x => x.username === String(p.id)); if (i >= 0) users.splice(i, 1); return ok(); }
        return { ok: false, error: 'عملية غير مدعومة' };
      }
      case 'getPermissions': return ok({ permissions: [], users: [] });
      case 'getLogs': return ok({ rows: logs });
      case 'resetAllClinics': clinics.forEach(c => c.currentNumber = 0); bump(); return ok({ reset: true, count: clinics.length });
      case 'resetClinics': { const ids = (p.clinic_ids || []).map(String); if (!ids.length) return { ok: false, error: 'حدّد عيادة واحدة على الأقل' }; clinics.forEach(c => { if (ids.includes(c.id)) c.currentNumber = 0; }); bump(); return ok({ reset: true, count: ids.length }); }
      case 'getAllClinics': return ok({ clinics: clinics.slice().sort((a, b) => a.order - b.order).map(c => ({ id: c.id, name: c.name, name_en: c.name_en, number: c.currentNumber, active: c.is_active, today: true })) });
      case 'getAutoReset': return ok({ config: { enabled: false, time: '06:00', clinics: [], last_date: '', last_at: 0, last_count: 0, last_error: '', heartbeat: 0 } });
      case 'setAutoReset': return ok();
      case 'getCounters': return ok({ date: new Date().toISOString().slice(0, 10), rows: clinics.filter(c => c.is_active).map(c => ({ name: c.name, clinic_id: c.id, issued: counters[c.id] || 0, next: (counters[c.id] || 0) + 1, at: Date.now(), by: 'manager' })) });
      case 'counterOp': { const id = String(p.clinic_id); const prev = counters[id] || 0; let n = prev;
        if (p.op === 'give') n++; else if (p.op === 'undo') n = Math.max(0, n - 1); else if (p.op === 'reset') n = 0; else if (p.op === 'set') n = parseInt(p.value, 10) || 0;
        counters[id] = n; return ok({ counter: { clinic_id: id, issued: n, next: n + 1, prev: prev } }); }
      case 'counterResetAll': Object.keys(counters).forEach(k => counters[k] = 0); return ok({ count: clinics.length });
      case 'changeOwnPassword': if (String(p.next || '').length < 6) return { ok: false, error: 'كلمة المرور الجديدة 6 أحرف على الأقل' }; return ok();
      case 'getVoiceNumbers': return ok({ numbers: {} });
      case 'listVoiceLibrary': return ok({ rows: [] });
      default: return ok({ rows: [] });
    }
  }
  window.OPD_DATA = { call, online: true, imageUrl: r => Promise.resolve(String(r || '')), videoUrl: r => Promise.resolve(String(r || '')),
    uploadVideo: () => Promise.resolve({ ok: false }), audioUrl: r => Promise.resolve(String(r || '')) };
  if (window.__opdDataReady) window.__opdDataReady();
})();
