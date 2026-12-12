const F = n => `#adminBody .editing .it-field:has([data-name="${n}"])`;
export default { role: 'supervisor', title: ['لوحة الإدارة', 'شرح تبويب العيادات'],
 setup: async h => { await h.login(); },
 steps: [
  { say: 'هذا شرح تبويب العيادات، ومنه تضبط أسماء العيادات وترتيبها.' },
  { say: 'اضغط لوحة الإدارة، وبعدين تبويب العيادات.', act: async h => {
      await h.ring('#adminBtn'); await h.sleep(500); await h.unring(); await h.tap('#adminBtn'); await h.sleep(700);
      await h.tap('#adminTabs .tab[data-tab="clinics"]'); } },
  { say: 'هنا تشوف كل العيادات بالترتيب، باسمها العربي والإنجليزي، ورقمها الحالي.', act: async h => {
      await h.show('#adminBody .it-row[data-id="C1"]'); await h.sleep(1500); await h.ring('#adminBody .it-row[data-id="C1"] .it-num'); } },
  { say: 'ومن مربع البحث توصل لأي عيادة بسرعة.', act: async h => {
      await h.ring('#adminBody .it-search'); await h.type('#adminBody .it-search', 'العظام'); await h.sleep(1200); await h.page.locator('#adminBody .it-search').fill('');
      await h.page.locator('#adminBody .it-search').dispatchEvent('input'); } },
  { say: 'المفتاح يوقف العيادة أو يشغّلها، والعيادة الموقوفة تختفي من الشاشات.', act: async h => {
      const t = '#adminBody .it-row[data-id="C2"] [data-act="toggle"]';
      await h.ring(t); await h.sleep(500); await h.tap(t); await h.sleep(1300); await h.tap(t); } },
  { say: 'زر القلم يفتح لك تعديل العيادة.', act: async h => {
      const e = '#adminBody .it-row[data-id="C1"] [data-act="edit"]'; await h.ring(e); await h.sleep(500); await h.unring(); await h.tap(e); } },
  { say: 'تكتب اسم العيادة بالعربي، وبعدها اسمها بالإنجليزي.', act: async h => {
      await h.show(F('name')); await h.sleep(1200); await h.ring(F('name_en')); } },
  { say: 'وخانة الأيقونة تحط فيها إيموجي أو رابط صورة يطلع في الكرت.', act: async h => { await h.show(F('icon_url')); } },
  { say: 'خانة الترتيب تحدد مكان العيادة، والرقم الأصغر يطلع أول.', act: async h => {
      await h.show(F('order')); await h.sleep(400); await h.type(F('order') + ' input', '2'); } },
  { say: 'وأيام العمل، العيادة تطلع في الشاشات بس في الأيام اللي تختارها.', act: async h => {
      await h.show(F('work_days')); await h.sleep(600); await h.tap(F('work_days') + ' [data-v="5"]'); await h.sleep(500); await h.tap(F('work_days') + ' [data-v="6"]'); } },
  { say: 'ومن هنا تختار أو ترفع صوت اسم العيادة للنداء.', act: async h => { await h.show('#adminBody .editing .cv-box .opd-img-actions'); } },
  { say: 'وبعدها اضغط حفظ التعديلات.', act: async h => {
      await h.show('#adminBody .editing [data-act="save"]'); await h.sleep(500); await h.unring(); await h.tap('#adminBody .editing [data-act="save"]'); } },
  { say: 'ولو تبي تضيف عيادة جديدة، اضغط إضافة جديد، وعبّ بياناتها بنفس الطريقة.', act: async h => {
      await h.ring('#adminAddBtn'); await h.sleep(500); await h.unring(); await h.tap('#adminAddBtn'); await h.sleep(600);
      await h.type('#adminBody .editing [data-name="name"]', 'عيادة الأنف والأذن'); } },
  { say: 'وبس، هذا شرح تبويب العيادات.', act: async h => { await h.unring(); } }
] };
