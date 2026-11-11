import {Config} from '@remotion/cli/config';
// نستخدم متصفح Chromium الموجود في البيئة بدل تحميل واحد جديد (التحميل محجوب).
Config.setBrowserExecutable(process.env.REMOTION_CHROME || '/opt/pw-browsers/chromium-1243/chrome-linux64/chrome');
Config.setConcurrency(2);
