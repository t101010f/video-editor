const F = n => `#adminBody .editing .it-field:has([data-name="${n}"])`;
export default { role: 'supervisor', title: ['لوحة الإدارة', 'شرح تبويب المستخدمين'],
 setup: async h => { await h.login(); },
 steps: [
  { say: 'هذا شرح تبويب المستخدمين.' },
  { say: 'اضغط لوحة الإدارة، وبعدين تبويب المستخدمين.', act: async h => {
      await h.ring('#adminBtn'); await h.sleep(500); await h.unring(); await h.tap('#adminBtn'); await h.sleep(700);
      await h.tap('#adminTabs .tab[data-tab="users"]'); } },
  { say: 'هنا تشوف حسابات الموظفين، بالاسم واسم المستخدم والدور.', act: async h => {
      await h.show('#adminBody .it-row'); } },
  { say: 'ومن مربع البحث توصل لأي موظف بسرعة.', act: async h => {
      await h.ring('#adminBody .it-search'); await h.type('#adminBody .it-search', 'سارة'); await h.sleep(1100);
      await h.page.locator('#adminBody .it-search').fill(''); await h.page.locator('#adminBody .it-search').dispatchEvent('input'); } },
  { say: 'المفتاح يوقف الحساب أو يشغّله، والحساب الموقوف ما يقدر يدخل.', act: async h => {
      const t = '#adminBody .it-row:nth-of-type(2) [data-act="toggle"]';
      const sel = (await h.page.locator('#adminBody .it-row [data-act="toggle"]').count()) ? '#adminBody .it-row >> nth=1' : null;
      const tg = h.page.locator('#adminBody .it-row [data-act="toggle"]').nth(1);
      await tg.evaluate(e => e.id = 'vtg'); await h.ring('#vtg'); await h.sleep(500); await h.tap('#vtg'); await h.sleep(1200); await h.tap('#vtg'); } },
  { say: 'زر القلم يفتح لك تعديل الحساب.', act: async h => {
      const e = h.page.locator('#adminBody .it-row [data-act="edit"]').first(); await e.evaluate(x => x.id = 'ved');
      await h.ring('#ved'); await h.sleep(500); await h.unring(); await h.tap('#ved'); } },
  { say: 'تعدّل الاسم الكامل، وتقدر تكتب كلمة مرور جديدة، أو تخليها فاضية.', act: async h => {
      await h.show(F('name')); await h.sleep(1600); await h.ring(F('password')); } },
  { say: 'عيادات للتحكم، هي العيادات اللي يشوفها الموظف ويتحكم بأرقامها.', act: async h => {
      await h.show(F('assigned_clinics')); await h.sleep(800); await h.tap(F('assigned_clinics') + ' .it-chip >> nth=1'); } },
  { say: 'وعيادات للعرض فقط، يشوفها على شاشته بدون أي تحكم، وتناسب أجهزة العرض.', act: async h => {
      await h.show(F('view_clinics')); } },
  { say: 'وبعدها اضغط حفظ التعديلات.', act: async h => {
      await h.show('#adminBody .editing [data-act="save"]'); await h.sleep(500); await h.unring(); await h.tap('#adminBody .editing [data-act="save"]'); } },
  { say: 'ولو تبي تضيف موظف جديد، اضغط إضافة جديد، واكتب اسم المستخدم وكلمة المرور، واختر عياداته.', act: async h => {
      await h.ring('#adminAddBtn'); await h.sleep(500); await h.unring(); await h.tap('#adminAddBtn'); await h.sleep(600);
      await h.type('#adminBody .editing [data-name="username"]', 'nurse5'); await h.type('#adminBody .editing [data-name="name"]', 'ريم'); } },
  { say: 'وبس، هذا شرح تبويب المستخدمين.', act: async h => { await h.unring(); } }
] };
