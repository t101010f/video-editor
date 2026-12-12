const C = '#adminBody .ct-card[data-id="C1"]';
export default { role: 'supervisor', title: ['لوحة الإدارة', 'شرح تبويب عداد الانتظار'],
 setup: async h => { await h.login(); },
 steps: [
  { say: 'هذا شرح تبويب عداد الانتظار.' },
  { say: 'اضغط لوحة الإدارة، وبعدين تبويب عداد الانتظار.', act: async h => {
      await h.ring('#adminBtn'); await h.sleep(500); await h.unring(); await h.tap('#adminBtn'); await h.sleep(700);
      await h.tap('#adminTabs .tab[data-tab="counter"]'); } },
  { say: 'العداد تعطي منه المريض رقم انتظار أول ما يوصل، وهو منفصل تماماً عن أرقام النداء.', act: async h => { await h.show('#adminBody .kv-note'); } },
  { say: 'لكل عيادة كرت، والرقم الكبير هو آخر رقم انعطى لمريض.', act: async h => {
      await h.show(C); await h.sleep(1300); await h.ring(C + ' .ct-next'); } },
  { say: 'اضغط إعطاء رقم، ويزيد العداد رقم واحد.', act: async h => {
      await h.ring(C + ' .ct-give'); await h.sleep(500); await h.unring(); await h.tap(C + ' .ct-give'); } },
  { say: 'ويطلع رقم المريض بخط كبير عشان تكتبه له، واضغط عليه يتسكّر.', act: async h => {
      await h.sleep(2600); await h.tap('.ct-flash .ct-flash-box'); await h.sleep(300); await h.show(C + ' .ct-next'); } },
  { say: 'زر تراجع يرجّع الرقم خطوة، لو ضغطت بالغلط.', act: async h => {
      const b = C + ' [data-op="undo"]'; await h.ring(b); await h.sleep(500); await h.tap(b, { click: false }); await h.unring();
      await h.fakeConfirm('تراجع عن الرقم 19 في «عيادة الباطنية»؟'); await h.page.locator(b).click(); } },
  { say: 'وزر تعديل تكتب فيه الرقم اللي تبيه على طول.', act: async h => {
      const b = C + ' [data-op="set"]'; await h.ring(b); await h.sleep(500); await h.tap(b, { click: false }); await h.unring();
      await h.page.evaluate(() => window.__promptVal = '25');
      await h.page.evaluate(() => __v.fake('اكتب الرقم الجديد لعيادة الباطنية:<div style="margin-top:10px;border:1px solid #c9d2e3;border-radius:8px;padding:6px 10px;direction:ltr;text-align:left">25</div>'));
      await h.sleep(1300); await h.page.evaluate(() => __v.unfake()); await h.page.locator(b).click(); } },
  { say: 'وزر تصفير يرجّع عداد العيادة صفر.', act: async h => {
      const b = C + ' [data-op="reset"]'; await h.ring(b); await h.sleep(500); await h.tap(b, { click: false }); await h.unring();
      await h.fakeConfirm('تصفير عدّاد «عيادة الباطنية»؟ (يرجع إلى 0)'); await h.page.locator(b).click(); } },
  { say: 'والعداد يبدأ من صفر تلقائياً كل يوم، ويطلع على طول عند كل الموظفين.', act: async h => { await h.show(C); } },
  { say: 'وبس، هذا شرح تبويب عداد الانتظار.', act: async h => { await h.unring(); } }
] };
