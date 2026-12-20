import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const mobileRoot = fileURLToPath(new URL('../', import.meta.url));
const repositoryRoot = path.resolve(mobileRoot, '..');
const readText = relativePath => readFile(path.join(repositoryRoot, relativePath), 'utf8');
const failures = [];
const warnings = [];

function requireText(contents, expected, label) {
  if (!contents.includes(expected)) failures.push(`${label}: missing ${JSON.stringify(expected)}`);
}

function rejectText(contents, unexpected, label) {
  if (contents.includes(unexpected)) failures.push(`${label}: still contains ${JSON.stringify(unexpected)}`);
}

const [configText, info, project, privacy, html, mobileCss, bridge, metadata] = await Promise.all([
  readText('mobile/capacitor.config.json'),
  readText('mobile/ios/App/App/Info.plist'),
  readText('mobile/ios/App/App.xcodeproj/project.pbxproj'),
  readText('mobile/ios/App/App/PrivacyInfo.xcprivacy'),
  readText('mobile/www/index.html'),
  readText('mobile/www/mobile.css'),
  readText('mobile/www/mobile-bootstrap.js'),
  readText('mobile/APP_STORE_SUBMISSION.md'),
]);

const config = JSON.parse(configText);
if (config.appName !== 'Alpaka') failures.push(`Capacitor appName is ${JSON.stringify(config.appName)}, expected "Alpaka"`);
if (config.appId !== 'com.aarnavbhatt.nutricraft') failures.push(`Unexpected bundle identifier ${JSON.stringify(config.appId)}`);

requireText(info, '<string>Alpaka</string>', 'Info.plist');
requireText(info, '<key>NSCameraUsageDescription</key>', 'Info.plist');
requireText(info, '<key>NSPhotoLibraryUsageDescription</key>', 'Info.plist');
requireText(info, '<key>ITSAppUsesNonExemptEncryption</key>', 'Info.plist');
requireText(project, 'PrivacyInfo.xcprivacy in Resources', 'Xcode project');
requireText(project, 'MARKETING_VERSION = 1.0;', 'Xcode project');
requireText(project, 'CURRENT_PROJECT_VERSION = 1;', 'Xcode project');
requireText(project, 'PRODUCT_BUNDLE_IDENTIFIER = com.aarnavbhatt.nutricraft;', 'Xcode project');
requireText(project, 'TARGETED_DEVICE_FAMILY = "1,2";', 'Xcode project');
requireText(project, 'public.app-category.food-drink', 'Xcode project');

requireText(privacy, '<key>NSPrivacyTracking</key>', 'Privacy manifest');
requireText(privacy, '<false/>', 'Privacy manifest');
requireText(privacy, 'NSPrivacyCollectedDataTypeEmailAddress', 'Privacy manifest');
requireText(privacy, 'NSPrivacyCollectedDataTypeUserID', 'Privacy manifest');
requireText(privacy, 'NSPrivacyCollectedDataTypeOtherUserContent', 'Privacy manifest');
requireText(privacy, 'NSPrivacyCollectedDataTypePhotosorVideos', 'Privacy manifest');

requireText(html, 'Alpaka', 'Packaged app');
rejectText(html, '>NutriCraft<', 'Packaged app');
rejectText(html, 'Your NutriCraft account', 'Packaged app');
rejectText(html, '{{', 'Packaged app');
rejectText(html, '{%', 'Packaged app');
requireText(html, 'https://ai-pantry-analyzer.onrender.com/api/pantry', 'Packaged app');
requireText(html, 'https://ai-pantry-analyzer.onrender.com/privacy', 'Packaged app');
requireText(html, 'https://ai-pantry-analyzer.onrender.com/terms', 'Packaged app');
requireText(mobileCss, 'html.mobile-app #auth-google', 'Mobile CSS');
requireText(mobileCss, 'display: none', 'Mobile CSS');
requireText(bridge, 'window.NutriCraft', 'Native photo bridge');
requireText(bridge, 'Check Alpaka camera permission', 'Native photo bridge');
requireText(bridge, 'Check Alpaka photo permission', 'Native photo bridge');

requireText(metadata, '- **Name:** Alpaka', 'Submission metadata');
requireText(metadata, '- **Privacy policy URL:** `https://ai-pantry-analyzer.onrender.com/privacy`', 'Submission metadata');
requireText(metadata, '- **Support URL:** `https://ai-pantry-analyzer.onrender.com/support`', 'Submission metadata');

const iconPath = path.join(repositoryRoot, 'mobile/ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png');
const icon = await readFile(iconPath);
const pngSignature = '89504e470d0a1a0a';
if (icon.subarray(0, 8).toString('hex') !== pngSignature) {
  failures.push('App icon is not a PNG file');
} else {
  const width = icon.readUInt32BE(16);
  const height = icon.readUInt32BE(20);
  const colorType = icon[25];
  if (width !== 1024 || height !== 1024) failures.push(`App icon is ${width}x${height}; expected 1024x1024`);
  if (colorType === 4 || colorType === 6) warnings.push('App icon PNG has an alpha channel; the final App Store icon must not contain transparency.');
}

warnings.push('Confirm the placeholder icon has been replaced with the final Alpaka artwork before upload.');
warnings.push('A paid Apple team and physical-device tests are still required before TestFlight distribution.');

if (failures.length) {
  console.error('TestFlight preflight failed:');
  for (const failure of failures) console.error(`  - ${failure}`);
  process.exitCode = 1;
} else {
  console.log('TestFlight preflight passed.');
}
for (const warning of warnings) console.warn(`Warning: ${warning}`);
