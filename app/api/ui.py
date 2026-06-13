"""Minimal single-page UI served at GET /."""

INDEX_HTML = """<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>StickerForge</title>
<style>
  :root { color-scheme: light dark; }
  body { font-family: system-ui, sans-serif; max-width: 640px; margin: 2rem auto;
         padding: 0 1rem; line-height: 1.6; }
  h1 { font-weight: 600; }
  .card { border: 1px solid #8884; border-radius: 12px; padding: 1.2rem; margin: 1rem 0; }
  label { display: block; margin: .6rem 0 .2rem; font-size: .9rem; opacity: .8; }
  input, select { width: 100%; padding: .55rem; border-radius: 8px;
                  border: 1px solid #8886; background: transparent; color: inherit; }
  .row { display: flex; gap: .6rem; margin-top: 1rem; }
  button { flex: 1; padding: .7rem; border-radius: 8px; border: 0; cursor: pointer;
           font-size: 1rem; background: #4f46e5; color: #fff; }
  button.secondary { background: #0f766e; }
  #status { margin-top: 1rem; font-size: .9rem; opacity: .85; min-height: 1.2em; }
  small { opacity: .65; }
</style>
</head>
<body>
  <h1>StickerForge</h1>
  <p>Convertis n'importe quelle image / GIF / video en sticker pret pour WhatsApp ou Telegram.</p>
  <div class="card">
    <label for="target">Cible</label>
    <select id="target">
      <option value="whatsapp">WhatsApp (512px, .webp + pack)</option>
      <option value="telegram">Telegram (512px, .webp)</option>
    </select>

    <label for="file">Fichier (image, GIF, WebP, MP4...)</label>
    <input id="file" type="file" accept="image/*,video/*">

    <label for="url">...ou lien GIPHY / Tenor / media direct</label>
    <input id="url" type="text" placeholder="https://media.giphy.com/.../giphy.gif">

    <div class="row">
      <button onclick="go('/convert')">Convertir le sticker</button>
      <button class="secondary" onclick="go('/pack')">Pack WhatsApp (.zip)</button>
    </div>
    <div id="status"></div>
    <small>Pour WhatsApp, le pack .zip s'installe via l'appli compagnon Android.</small>
  </div>

<script>
const $ = (id) => document.getElementById(id);
async function go(endpoint) {
  const status = $('status');
  const fd = new FormData();
  fd.append('target', $('target').value);
  if ($('file').files[0]) fd.append('file', $('file').files[0]);
  if ($('url').value) fd.append('url', $('url').value);
  if (!$('file').files[0] && !$('url').value) {
    status.textContent = 'Choisis un fichier ou colle un lien.'; return;
  }
  status.textContent = 'Conversion...';
  try {
    const r = await fetch(endpoint, { method: 'POST', body: fd });
    if (!r.ok) { status.textContent = 'Erreur: ' + await r.text(); return; }
    const blob = await r.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = endpoint === '/pack' ? 'whatsapp_pack.zip' : 'sticker.webp';
    a.click();
    status.textContent = 'OK - ' + blob.size + ' octets telecharges.';
  } catch (e) { status.textContent = 'Erreur: ' + e; }
}
</script>
</body>
</html>"""
