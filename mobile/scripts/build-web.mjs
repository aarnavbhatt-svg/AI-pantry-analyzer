import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const repositoryRoot = fileURLToPath(new URL('../../', import.meta.url));
const outputDirectory = path.join(repositoryRoot, 'mobile', 'www');
const apiBase = 'https://ai-pantry-analyzer.onrender.com';

await mkdir(outputDirectory, {recursive: true});

let html = await readFile(path.join(repositoryRoot, 'templates', 'index.html'), 'utf8');
const kitchenAssets = ['kitchen.css', 'kitchen.js', 'alpaka.png'];
for (const file of kitchenAssets) {
  html = html.replaceAll('/static/' + file, './' + file);
}
html = html
  .replace(/<link rel="icon"[^>]*>/, '')
  .replace(/<link rel="manifest"[^>]*>/, '')
  .replace(
    '<link rel="stylesheet" href="/static/auth.css">',
    '<link rel="stylesheet" href="./auth.css"><link rel="stylesheet" href="./mobile.css">'
  )
  .replace(
    'data-url="{{ supabase_url|e }}" data-key="{{ supabase_anon_key|e }}"',
    'data-url="" data-key=""'
  )
  .replace(
    '<label for="pantry_image">Choose a photo</label><input type="file" id="pantry_image" accept="image/jpeg,image/png,image/webp">',
    '<span class="field-label">Add a photo</span><div class="mobile-photo-actions"><button class="button" id="mobile-take-photo" type="button">Take photo</button><button class="button" id="mobile-choose-photo" type="button">Choose from library</button></div><input class="mobile-photo-input" type="file" id="pantry_image" accept="image/jpeg,image/png,image/webp">'
  )
  .replaceAll("fetch('/api/pantry'", `fetch('${apiBase}/api/pantry'`)
  .replaceAll("fetch('/api/swap-meal'", `fetch('${apiBase}/api/swap-meal'`)
  .replaceAll('href="/privacy"', `href="${apiBase}/privacy" target="_blank" rel="noopener"`)
  .replaceAll('href="/terms"', `href="${apiBase}/terms" target="_blank" rel="noopener"`)
  .replaceAll('href="/support"', `href="${apiBase}/support" target="_blank" rel="noopener"`)
  .replace(
    '<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.57.4/dist/umd/supabase.min.js" crossorigin="anonymous"></script>',
    '<script src="./supabase.js"></script>'
  )
  .replace(
    '<script src="/static/auth.js"></script>',
    '<script src="./mobile-bootstrap.js"></script>'
  );

if (html.includes('{{') || html.includes('{%')) {
  throw new Error('The packaged interface still contains an unresolved server template value.');
}
if (!html.includes(`${apiBase}/api/pantry`)) {
  throw new Error('The packaged interface is not configured to use the production meal API.');
}

await Promise.all([
  ...kitchenAssets.map(async file => writeFile(path.join(outputDirectory, file),
    await readFile(path.join(repositoryRoot, 'api', 'static', file)))),
  writeFile(path.join(outputDirectory, 'index.html'), html),
  readFile(path.join(repositoryRoot, 'api', 'static', 'auth.js'))
    .then(contents => writeFile(path.join(outputDirectory, 'auth.js'), contents)),
  readFile(path.join(repositoryRoot, 'api', 'static', 'auth.css'))
    .then(contents => writeFile(path.join(outputDirectory, 'auth.css'), contents)),
  readFile(path.join(repositoryRoot, 'mobile', 'node_modules', '@supabase', 'supabase-js', 'dist', 'umd', 'supabase.js'))
    .then(contents => writeFile(path.join(outputDirectory, 'supabase.js'), contents)),
]);

console.log('Built the packaged Alpaka interface.');
