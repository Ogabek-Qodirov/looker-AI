from django.conf import settings
from django.http import HttpResponse, JsonResponse

DEMO_HTML = """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LookerAI — Virtual Try-On Studio</title>
  <script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js"></script>
  <style>
    :root {
      --bg: #f8fafc;
      --surface: #ffffff;
      --surface-muted: #f1f5f9;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --accent: #4f46e5;
      --accent-hover: #4338ca;
      --accent-soft: #eef2ff;
      --ok: #10b981;
      --ok-soft: #ecfdf5;
      --err: #ef4444;
      --err-soft: #fef2f2;
      --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.05);
      --shadow-md: 0 10px 30px -8px rgba(15, 23, 42, 0.08);
      --radius: 16px;
    }
    * { box-sizing: border-box; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); line-height: 1.5; }
    .container { max-width: 1280px; margin: 0 auto; padding: 20px 24px 48px; }

    /* Top Header */
    .topbar {
      display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
      background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
      padding: 14px 20px; margin-bottom: 24px; box-shadow: var(--shadow-sm);
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .brand-logo {
      width: 38px; height: 38px; border-radius: 11px;
      background: linear-gradient(135deg, #4f46e5, #7c3aed); color: #fff;
      display: grid; place-items: center; font-weight: 800; font-size: 17px; letter-spacing: -0.02em;
    }
    .brand h1 { margin: 0; font-size: 18px; font-weight: 700; letter-spacing: -0.01em; }
    .brand-sub { font-size: 12px; color: var(--muted); }
    .top-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .nav-link {
      color: var(--muted); text-decoration: none; font-size: 13px; font-weight: 500;
      padding: 7px 11px; border-radius: 10px; transition: background 0.15s, color 0.15s;
    }
    .nav-link:hover { background: var(--surface-muted); color: var(--text); }
    .pill {
      display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 999px;
      font-size: 12px; font-weight: 600; background: var(--surface-muted); color: var(--muted);
    }
    .pill.ok { background: var(--ok-soft); color: #047857; }
    .pill.err { background: var(--err-soft); color: #b91c1c; }
    .dot { width: 7px; height: 7px; border-radius: 50%; background: currentColor; }

    /* Buttons & Inputs */
    button, .btn-link {
      display: inline-flex; align-items: center; justify-content: center; gap: 8px;
      border: 1px solid transparent; border-radius: 11px; padding: 10px 16px;
      font-size: 13px; font-weight: 600; cursor: pointer; text-decoration: none;
      transition: all 0.15s ease;
    }
    button.primary { background: var(--accent); color: #fff; box-shadow: 0 4px 12px rgba(79, 70, 229, 0.22); }
    button.primary:hover:not(:disabled) { background: var(--accent-hover); transform: translateY(-1px); }
    button.primary.lg { width: 100%; padding: 13px 18px; font-size: 14px; }
    button.secondary, .btn-link.secondary {
      background: var(--surface); color: var(--text); border-color: var(--border);
    }
    button.secondary:hover:not(:disabled), .btn-link.secondary:hover { background: var(--surface-muted); }
    button.soft { background: var(--accent-soft); color: var(--accent); }
    button.soft:hover:not(:disabled) { background: #e0e7ff; }
    button:disabled { opacity: 0.55; cursor: not-allowed; transform: none; }
    label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin: 12px 0 5px; }
    input {
      width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border);
      background: var(--surface); color: var(--text); font-size: 13px; outline: none;
      transition: border-color 0.15s, box-shadow 0.15s;
    }
    input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12); }

    /* Main Grid & Cards */
    .studio-grid { display: grid; grid-template-columns: minmax(340px, 0.95fr) minmax(380px, 1.05fr); gap: 24px; align-items: start; }
    @media (max-width: 960px) { .studio-grid { grid-template-columns: 1fr; } }
    .card {
      background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
      padding: 20px; margin-bottom: 20px; box-shadow: var(--shadow-md);
    }
    .card-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 14px; }
    .card-title { margin: 0; font-size: 16px; font-weight: 700; display: flex; align-items: center; gap: 8px; }
    .step-num {
      width: 24px; height: 24px; border-radius: 8px; background: var(--accent-soft); color: var(--accent);
      font-size: 12px; font-weight: 700; display: inline-grid; place-items: center;
    }

    /* Drag & Drop Upload */
    .dropzone {
      position: relative; border: 2px dashed #cbd5e1; border-radius: 14px; padding: 22px 16px;
      text-align: center; background: #f8fafc; cursor: pointer; transition: all 0.18s ease;
    }
    .dropzone:hover, .dropzone.dragover { border-color: var(--accent); background: var(--accent-soft); }
    .dropzone input[type="file"] { display: none; }
    .drop-icon {
      width: 44px; height: 44px; margin: 0 auto 10px; border-radius: 12px;
      background: var(--surface); border: 1px solid var(--border);
      display: grid; place-items: center; color: var(--accent);
    }
    .drop-title { font-size: 14px; font-weight: 600; color: var(--text); }
    .drop-sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
    .photo-preview-wrap {
      display: none; align-items: center; gap: 14px; margin-top: 12px; padding: 10px;
      background: var(--surface-muted); border-radius: 12px; border: 1px solid var(--border);
    }
    .photo-preview-wrap.visible { display: flex; }
    .photo-preview-wrap img { width: 58px; height: 72px; object-fit: cover; border-radius: 8px; border: 1px solid var(--border); }

    /* Garment Cards Grid */
    .garment-grid {
      display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px; max-height: 540px; overflow-y: auto; padding: 4px;
    }
    @media (max-width: 560px) { .garment-grid { grid-template-columns: 1fr; } }
    .garment-card {
      position: relative; display: flex; flex-direction: column; gap: 10px;
      border: 1.5px solid var(--border); border-radius: 14px; padding: 12px;
      background: var(--surface); cursor: pointer; text-align: left;
      transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
    }
    .garment-card:hover { border-color: #a5b4fc; transform: translateY(-2px); box-shadow: var(--shadow-sm); }
    .garment-card.selected { border-color: var(--accent); box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.14); background: #fafbff; }
    .garment-thumb {
      position: relative; width: 100%; aspect-ratio: 4 / 3; border-radius: 10px;
      background: var(--surface-muted); display: grid; place-items: center; overflow: hidden;
    }
    .garment-thumb img { width: 100%; height: 100%; object-fit: cover; }
    .garment-body { display: flex; flex-direction: column; align-items: flex-start; gap: 6px; flex: 1; width: 100%; }
    .garment-cat {
      display: inline-block; font-size: 10px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.04em; padding: 3px 8px; border-radius: 999px;
      background: var(--surface-muted); color: var(--muted);
    }
    .garment-card.selected .garment-cat { background: var(--accent-soft); color: var(--accent); }
    .garment-name {
      font-size: 14px; font-weight: 600; color: var(--text);
      line-height: 1.35; word-break: break-word;
    }
    .garment-price { font-size: 13px; font-weight: 700; color: var(--accent); margin-top: auto; padding-top: 2px; }
    .garment-check {
      position: absolute; top: 8px; right: 8px; width: 24px; height: 24px; border-radius: 50%;
      background: var(--accent); color: #fff; font-size: 13px; font-weight: 700;
      display: none; place-items: center; box-shadow: 0 2px 6px rgba(79, 70, 229, 0.35);
      z-index: 2;
    }
    .garment-card.selected .garment-check { display: grid; }

    /* Loading Spinner & Steps */
    .loader-box {
      display: none; border: 1px solid var(--border); background: #f8fafc;
      border-radius: 14px; padding: 16px; margin-bottom: 14px;
    }
    .loader-box.active { display: block; }
    .loader-head { display: flex; align-items: center; gap: 12px; font-size: 13px; font-weight: 600; color: var(--text); }
    .spinner {
      width: 20px; height: 20px; border: 2.5px solid #e2e8f0; border-top-color: var(--accent);
      border-radius: 50%; animation: spin 0.75s linear infinite; flex-shrink: 0;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .progress-steps { list-style: none; padding: 0; margin: 12px 0 0; display: grid; gap: 6px; }
    .progress-steps li { font-size: 12px; color: var(--muted); display: flex; align-items: center; gap: 8px; }
    .progress-steps li.active { color: var(--accent); font-weight: 600; }
    .progress-steps li.done { color: #059669; font-weight: 500; }
    .step-dot { width: 8px; height: 8px; border-radius: 50%; background: #cbd5e1; flex-shrink: 0; }
    .progress-steps li.active .step-dot { background: var(--accent); box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.2); }
    .progress-steps li.done .step-dot { background: var(--ok); }

    /* Before / After Comparison Slider */
    .empty-stage {
      border: 1px dashed var(--border); border-radius: 14px; padding: 48px 20px;
      text-align: center; color: var(--muted); font-size: 13px; background: #f8fafc;
    }
    .compare-wrap { display: none; }
    .compare-wrap.active { display: block; }
    .compare-stage {
      position: relative; width: 100%; aspect-ratio: 3 / 4; max-height: 460px;
      border-radius: 14px; overflow: hidden; border: 1px solid var(--border);
      background: var(--surface-muted); user-select: none;
    }
    .compare-stage img {
      position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain;
      background: #f1f5f9; pointer-events: none;
    }
    .compare-after { clip-path: inset(0 calc(100% - var(--pos, 50%)) 0 0); }
    .compare-divider {
      position: absolute; top: 0; bottom: 0; left: var(--pos, 50%); width: 2px;
      background: #fff; box-shadow: 0 0 8px rgba(15, 23, 42, 0.35); pointer-events: none;
    }
    .compare-handle {
      position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
      width: 34px; height: 34px; border-radius: 50%; background: #fff; color: var(--text);
      border: 1px solid var(--border); box-shadow: 0 4px 12px rgba(15, 23, 42, 0.18);
      display: grid; place-items: center; font-size: 12px; font-weight: 700;
    }
    .compare-tag {
      position: absolute; top: 12px; padding: 4px 10px; border-radius: 999px; font-size: 11px;
      font-weight: 700; background: rgba(15, 23, 42, 0.72); color: #fff; pointer-events: none;
    }
    .compare-tag.before { left: 12px; }
    .compare-tag.after { right: 12px; background: rgba(79, 70, 229, 0.88); }
    .compare-range {
      position: absolute; inset: 0; width: 100%; height: 100%; margin: 0;
      opacity: 0; cursor: ew-resize; z-index: 4;
    }
    .result-actions { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 14px; }

    /* 3D Viewer Panel */
    .viewer-wrap {
      background: radial-gradient(circle at 50% 35%, #ffffff 0%, #e2e8f0 100%);
      border: 1px solid var(--border); border-radius: 14px; overflow: hidden;
    }
    model-viewer { width: 100%; height: 360px; display: block; --poster-color: transparent; }
    .viewer-controls {
      display: flex; justify-content: space-between; align-items: center;
      flex-wrap: wrap; gap: 10px; margin-top: 12px;
    }
    .viewer-label { font-size: 12px; font-weight: 600; color: var(--muted); margin-right: 8px; }
    .size-pills { display: inline-flex; gap: 6px; }
    .size-btn {
      padding: 6px 12px; background: var(--surface); border: 1px solid var(--border);
      color: var(--text); font-size: 12px; border-radius: 8px;
    }
    .size-btn.active { background: var(--accent); border-color: var(--accent); color: #fff; }

    .status { font-size: 12px; margin-top: 8px; color: var(--muted); }
    .status.ok { color: #059669; font-weight: 500; }
    .status.err { color: var(--err); font-weight: 500; }

    /* Developer Mode Drawer */
    .backdrop {
      position: fixed; inset: 0; background: rgba(15, 23, 42, 0.35); backdrop-filter: blur(2px);
      display: none; z-index: 40;
    }
    .backdrop.open { display: block; }
    .drawer {
      position: fixed; top: 0; right: 0; bottom: 0; width: min(460px, 100vw);
      background: var(--surface); border-left: 1px solid var(--border);
      box-shadow: -12px 0 36px rgba(15, 23, 42, 0.14);
      transform: translateX(100%); transition: transform 0.22s ease;
      z-index: 50; display: flex; flex-direction: column;
    }
    .drawer.open { transform: translateX(0); }
    .drawer-head {
      display: flex; justify-content: space-between; align-items: center;
      padding: 16px 20px; border-bottom: 1px solid var(--border);
    }
    .drawer-body { padding: 18px 20px; overflow-y: auto; flex: 1; }
    .dev-section {
      background: #f8fafc; border: 1px solid var(--border); border-radius: 12px;
      padding: 14px; margin-bottom: 14px;
    }
    .dev-section h3 { margin: 0 0 8px; font-size: 13px; font-weight: 700; }
    .row { display: flex; gap: 8px; align-items: center; }
    .row > .grow { flex: 1; }
    pre {
      background: #0f172a; color: #e2e8f0; border-radius: 10px; padding: 12px;
      overflow: auto; font-size: 11.5px; max-height: 290px; margin: 8px 0 0;
    }

    /* Add Product Modal */
    .modal {
      position: fixed; inset: 0; display: none; place-items: center; padding: 16px; z-index: 60;
    }
    .modal.open { display: grid; }
    .modal-card {
      width: min(520px, 100%); max-height: 90vh; overflow-y: auto;
      background: var(--surface); border: 1px solid var(--border); border-radius: 18px;
      padding: 20px 22px; box-shadow: 0 24px 48px rgba(15, 23, 42, 0.2);
    }
    .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    @media (max-width: 560px) { .grid-2 { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
<div class="container">
  <header class="topbar">
    <div class="brand">
      <div class="brand-logo">L</div>
      <div>
        <h1>LookerAI Studio</h1>
        <div class="brand-sub">Virtual Try-On &amp; 3D Kiyim Ko‘rish</div>
      </div>
    </div>
    <div class="top-actions">
      <span id="connPill" class="pill"><span class="dot"></span> Ulanmoqda...</span>
      <a class="nav-link" href="/docs/">API Hujjatlari</a>
      <a class="nav-link" href="/health/">Health</a>
      <a class="nav-link" href="/admin/">Admin</a>
      <button type="button" class="secondary" onclick="toggleDevDrawer(true)">Developer Mode / API</button>
    </div>
  </header>

  <main class="studio-grid">
    <!-- Left Column: Upload & Garment Catalog -->
    <div>
      <section class="card">
        <div class="card-head">
          <h2 class="card-title"><span class="step-num">1</span> Rasmingizni yuklang</h2>
          <span id="avatarBadge" class="pill">Rasm tanlanmagan</span>
        </div>
        <div id="dropZone" class="dropzone" onclick="document.getElementById('photoFile').click()">
          <input id="photoFile" type="file" accept="image/png,image/jpeg,image/webp" onchange="handleUserPhotoFile(this.files[0])" />
          <div class="drop-icon">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
          </div>
          <div class="drop-title">Rasmni bu yerga tashlang yoki tanlang</div>
          <div class="drop-sub">JPEG, PNG yoki WEBP · Old tomondan tushilgan aniq rasm tavsiya etiladi</div>
        </div>
        <div id="photoPreviewWrap" class="photo-preview-wrap">
          <img id="userPhotoPreview" alt="Yuklangan rasm" />
          <div style="flex:1">
            <div id="photoFileName" style="font-size:13px; font-weight:600;"></div>
            <div id="avatarStatus" class="status" style="margin-top:2px;">Avatar yaratilmoqda...</div>
          </div>
          <button type="button" class="secondary" style="padding:7px 11px; font-size:12px;" onclick="document.getElementById('photoFile').click()">Almashtirish</button>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h2 class="card-title"><span class="step-num">2</span> Kiyimni tanlang</h2>
          <div style="display:flex; gap:8px;">
            <button type="button" class="secondary" style="padding:7px 11px; font-size:12px;" onclick="loadProducts()">Yangilash</button>
            <button type="button" class="soft" style="padding:7px 12px; font-size:12px;" onclick="toggleProductModal(true)">+ Mahsulot qo‘shish</button>
          </div>
        </div>
        <div id="garmentGrid" class="garment-grid">
          <div class="empty-stage" style="grid-column: 1 / -1; padding: 28px 16px;">Katalog yuklanmoqda...</div>
        </div>
      </section>

      <button id="runTryOnBtn" type="button" class="primary lg" onclick="runTryOn()">Virtual kiyintirishni boshlash</button>
      <div id="tryonStatus" class="status" style="text-align:center;"></div>
    </div>

    <!-- Right Column: 2D Before/After Try-On Result & 3D Viewer -->
    <div>
      <section class="card">
        <div class="card-head">
          <h2 class="card-title"><span class="step-num">3</span> Virtual Try-On Natijasi</h2>
          <span id="tryonResultBadge" class="pill">Kutilmoqda</span>
        </div>

        <div id="tryonLoader" class="loader-box">
          <div class="loader-head">
            <div class="spinner"></div>
            <span id="tryonLoaderText">AI virtual kiyintirish ishlamoqda...</span>
          </div>
          <ul id="tryonSteps" class="progress-steps">
            <li data-step="0"><span class="step-dot"></span>Rasm va kiyim tahlil qilinmoqda</li>
            <li data-step="1"><span class="step-dot"></span>IDM-VTON kiyimni moslashtirmoqda (20–60 soniya)</li>
            <li data-step="2"><span class="step-dot"></span>Yakuniy natija tayyorlanmoqda</li>
          </ul>
        </div>

        <div id="tryonEmpty" class="empty-stage">
          Chap tomonda rasmingizni yuklang, kiyimni tanlang va <strong>Virtual kiyintirishni boshlash</strong> tugmasini bosing.
        </div>

        <div id="compareWrap" class="compare-wrap">
          <div id="compareStage" class="compare-stage">
            <img id="compareBeforeImg" alt="Oldin (Asl rasm)" />
            <img id="compareAfterImg" class="compare-after" alt="Keyin (Try-On natijasi)" />
            <span class="compare-tag before">Oldin</span>
            <span class="compare-tag after">Keyin</span>
            <div class="compare-divider"><div class="compare-handle">&#8596;</div></div>
            <input id="compareRange" class="compare-range" type="range" min="0" max="100" value="50" oninput="updateCompareSlider(this.value)" />
          </div>
          <div class="result-actions">
            <button id="downloadTryonBtn" type="button" class="secondary" onclick="downloadTryOnResult()">Natijani yuklab olish</button>
            <button id="to3dBtn" type="button" class="primary" onclick="convertTryOnTo3D()" style="display:none;">3D modelga aylantirish</button>
          </div>
        </div>

        <div id="tryon3dLoader" class="loader-box" style="margin-top:14px; margin-bottom:0;">
          <div class="loader-head">
            <div class="spinner"></div>
            <span>2D natijadan 3D model yaratilmoqda...</span>
          </div>
          <ul id="tryon3dSteps" class="progress-steps">
            <li data-step="0"><span class="step-dot"></span>Orqa fon tozalanmoqda</li>
            <li data-step="1"><span class="step-dot"></span>Ko‘p rakursli 3D geometriya qurilmoqda (InstantMesh)</li>
            <li data-step="2"><span class="step-dot"></span>.glb fayl 360° ko‘ruvchiga yuklanmoqda</li>
          </ul>
        </div>
        <div id="tryon3dStatus" class="status"></div>
      </section>

      <section class="card">
        <div class="card-head">
          <h2 class="card-title">3D Kiyim Ko‘rish (360°)</h2>
          <span id="viewerSourceBadge" class="pill">Namuna 3D model</span>
        </div>
        <div class="viewer-wrap">
          <model-viewer
            id="garment3dViewer"
            src="/media/demo/default_male.glb"
            alt="3D kiyim modeli"
            camera-controls
            auto-rotate
            shadow-intensity="1"
            exposure="1"
            touch-action="pan-y"
          ></model-viewer>
        </div>
        <div class="viewer-controls">
          <div>
            <span class="viewer-label">O‘lcham (3D masshtab):</span>
            <div class="size-pills" id="sizePills">
              <button type="button" class="size-btn" data-size="S" onclick="setModelSize('S')">S</button>
              <button type="button" class="size-btn active" data-size="M" onclick="setModelSize('M')">M</button>
              <button type="button" class="size-btn" data-size="L" onclick="setModelSize('L')">L</button>
              <button type="button" class="size-btn" data-size="XL" onclick="setModelSize('XL')">XL</button>
            </div>
          </div>
          <button type="button" class="secondary" style="padding:7px 12px; font-size:12px;" onclick="reset3dCamera()">Kamerani tiklash</button>
        </div>
        <div id="viewerStatus" class="status">360° aylantirish va yaqinlashtirish uchun sichqoncha bilan suring · O‘lcham: M (1.00x)</div>
      </section>
    </div>
  </main>
</div>

<!-- Collapsible Developer Mode / API Drawer -->
<div id="devBackdrop" class="backdrop" onclick="toggleDevDrawer(false)"></div>
<aside id="devDrawer" class="drawer" aria-hidden="true">
  <div class="drawer-head">
    <div>
      <div style="font-size:15px; font-weight:700;">Developer Mode / API</div>
      <div style="font-size:12px; color:var(--muted);">Tenant auth, foydalanuvchi ID va jonli JSON inspektor</div>
    </div>
    <button type="button" class="secondary" style="padding:6px 11px;" onclick="toggleDevDrawer(false)">&#10005;</button>
  </div>
  <div class="drawer-body">
    <div class="dev-section">
      <h3>Hamkor autentifikatsiyasi (Tenant API Key)</h3>
      <label>Bearer API kalit (lk_...)</label>
      <div class="row">
        <div class="grow"><input id="apiKey" type="password" placeholder="lk_xxxxxxxx_..." /></div>
        <button type="button" class="primary" onclick="checkPartner()">Ulash</button>
      </div>
      <div style="margin-top:8px;">
        <button type="button" class="soft" style="width:100%;" onclick="autoConnectDemo()">Demo bilan qayta ulash</button>
      </div>
      <div id="partnerStatus" class="status"></div>
    </div>

    <div class="dev-section">
      <h3>Hamkor foydalanuvchisi (EndUser)</h3>
      <label>Tashqi foydalanuvchi ID (external_user_id)</label>
      <div class="row">
        <div class="grow"><input id="extUserId" value="buyer_001" /></div>
        <button type="button" class="secondary" onclick="identifyUser()">Bog‘lash</button>
      </div>
      <div id="userStatus" class="status"></div>
    </div>

    <div class="dev-section">
      <h3>Jonli API Inspektor</h3>
      <div style="font-size:12px; color:var(--muted);">Backend'ga yuborilayotgan real REST so‘rovlar va JSON javoblar</div>
      <pre id="apiLog">// Boshlanishda demo sessiya avtomatik ulanadi.</pre>
    </div>
  </div>
</aside>

<!-- Add Product Modal -->
<div id="productModalBackdrop" class="backdrop" onclick="toggleProductModal(false)"></div>
<div id="addProductModal" class="modal" aria-hidden="true">
  <div class="modal-card" onclick="event.stopPropagation()">
    <div class="card-head" style="margin-bottom:8px;">
      <h2 class="card-title">Yangi mahsulot qo‘shish</h2>
      <button type="button" class="secondary" style="padding:6px 11px;" onclick="toggleProductModal(false)">&#10005;</button>
    </div>
    <div class="grid-2">
      <div><label>Tashqi mahsulot ID</label><input id="extProdId" value="sku-demo-1" /></div>
      <div><label>Mahsulot nomi</label><input id="prodName" value="Oq paxtali futbolka" /></div>
    </div>
    <div class="grid-2">
      <div><label>Kategoriya (футболка, Tee, Jeans)</label><input id="prodCat" value="футболка" /></div>
      <div><label>Narxi (UZS)</label><input id="prodPrice" value="199000" /></div>
    </div>
    <label>Kiyim rasmi fayli</label>
    <input id="garmentFile" type="file" accept="image/png,image/jpeg,image/webp" />
    <label>Yoki kiyim rasmi URL (ixtiyoriy)</label>
    <input id="garmentUrl" placeholder="https://.../shirt.jpg" />
    <label>3D model URL (.glb / .gltf, ixtiyoriy)</label>
    <input id="prodModel3dUrl" placeholder="https://.../garment.glb" />
    <div id="modalProductStatus" class="status"></div>
    <div class="row" style="justify-content:flex-end; margin-top:16px;">
      <button type="button" class="secondary" onclick="toggleProductModal(false)">Bekor qilish</button>
      <button id="saveProductBtn" type="button" class="primary" onclick="createProduct()">Saqlash</button>
    </div>
  </div>
</div>

<script>
  const SAMPLE_GLB_URL = "/media/demo/default_male.glb";
  const SIZE_SCALES = { S: 0.92, M: 1.0, L: 1.08, XL: 1.16 };
  const state = {
    userId: null,
    avatarId: null,
    products: [],
    selectedProductId: null,
    selectedSize: "M",
    lastTryOnJobId: null,
    lastTryOnImageUrl: "",
    userPhotoPreviewUrl: "",
    active3DModelUrl: SAMPLE_GLB_URL,
    active3DSourceKind: "sample"
  };

  function escHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function toggleDevDrawer(open) {
    document.getElementById("devDrawer").classList.toggle("open", open);
    document.getElementById("devBackdrop").classList.toggle("open", open);
    document.getElementById("devDrawer").setAttribute("aria-hidden", open ? "false" : "true");
  }

  function toggleProductModal(open) {
    document.getElementById("addProductModal").classList.toggle("open", open);
    document.getElementById("productModalBackdrop").classList.toggle("open", open);
    document.getElementById("addProductModal").setAttribute("aria-hidden", open ? "false" : "true");
    document.getElementById("modalProductStatus").textContent = "";
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      toggleDevDrawer(false);
      toggleProductModal(false);
    }
  });

  function setConnPill(kind, label) {
    const pill = document.getElementById("connPill");
    pill.className = "pill" + (kind ? " " + kind : "");
    pill.innerHTML = `<span class="dot"></span> ${escHtml(label)}`;
  }

  function headers(json = true) {
    const key = document.getElementById("apiKey").value.trim();
    const h = { "Authorization": "Bearer " + key };
    if (json) h["Content-Type"] = "application/json";
    return h;
  }

  function logApi(method, path, status, data) {
    const el = document.getElementById("apiLog");
    el.textContent = `${method} ${path} -> HTTP ${status}\\n\\n` + JSON.stringify(data, null, 2);
  }

  async function api(method, path, body = null, isJson = true) {
    const key = document.getElementById("apiKey").value.trim();
    if (!key) throw new Error("API kalit topilmadi. Developer Mode orqali kalit kiriting.");
    const opts = { method, headers: headers(isJson) };
    if (body) opts.body = isJson ? JSON.stringify(body) : body;
    const res = await fetch(path, opts);
    const data = await res.json().catch(() => ({}));
    logApi(method, path, res.status, data);
    if (!res.ok) throw new Error(data.detail || JSON.stringify(data));
    return data;
  }

  async function autoConnectDemo() {
    const el = document.getElementById("partnerStatus");
    setConnPill("", "Demo ulanmoqda...");
    try {
      const res = await fetch("/demo/bootstrap/");
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Demo bootstrap xatosi");
      document.getElementById("apiKey").value = data.api_key;
      await checkPartner();
      if (!state.userId) {
        await identifyUser();
      }
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
      setConnPill("err", "API kalit kerak");
    }
  }

  async function checkPartner() {
    const el = document.getElementById("partnerStatus");
    try {
      const data = await api("GET", "/v1/partners/me");
      el.className = "status ok";
      el.textContent = `Ulandi: ${data.name} (${data.slug})`;
      setConnPill("ok", `${data.name} · Tayyor`);
      await loadProducts();
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
      setConnPill("err", "Ulanish xatosi");
    }
  }

  async function identifyUser() {
    const el = document.getElementById("userStatus");
    try {
      const extId = document.getElementById("extUserId").value.trim() || "buyer_001";
      const data = await api("POST", "/v1/users/identify", {
        external_user_id: extId,
        consents: ["virtual_tryon"]
      });
      state.userId = data.user_id;
      el.className = "status ok";
      el.textContent = `Foydalanuvchi ID: ${data.user_id}`;
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
    }
  }

  async function ensureSessionReady() {
    if (!document.getElementById("apiKey").value.trim()) {
      await autoConnectDemo();
    }
    if (!state.userId) {
      await identifyUser();
    }
    if (!state.userId) {
      throw new Error("Foydalanuvchi sessiyasini ulab bo‘lmadi.");
    }
  }

  function setupDropZone() {
    const dz = document.getElementById("dropZone");
    ["dragenter", "dragover"].forEach((evt) => {
      dz.addEventListener(evt, (e) => {
        e.preventDefault();
        dz.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((evt) => {
      dz.addEventListener(evt, (e) => {
        e.preventDefault();
        dz.classList.remove("dragover");
      });
    });
    dz.addEventListener("drop", (e) => {
      const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (file) {
        const dt = new DataTransfer();
        dt.items.add(file);
        document.getElementById("photoFile").files = dt.files;
        handleUserPhotoFile(file);
      }
    });
  }

  async function handleUserPhotoFile(file) {
    if (!file) return;
    if (state.userPhotoPreviewUrl) URL.revokeObjectURL(state.userPhotoPreviewUrl);
    state.userPhotoPreviewUrl = URL.createObjectURL(file);
    state.avatarId = null;

    document.getElementById("userPhotoPreview").src = state.userPhotoPreviewUrl;
    document.getElementById("photoFileName").textContent = file.name;
    document.getElementById("photoPreviewWrap").classList.add("visible");

    const badge = document.getElementById("avatarBadge");
    const statusEl = document.getElementById("avatarStatus");
    badge.className = "pill";
    badge.textContent = "Yuklanmoqda...";
    statusEl.className = "status";
    statusEl.textContent = "Rasm serverga yuklanmoqda va avatar yaratilmoqda...";

    try {
      await ensureSessionReady();
      const fd = new FormData();
      fd.append("file", file);
      fd.append("purpose", "avatar");
      const media = await api("POST", "/v1/media/upload", fd, false);
      const avatar = await api("POST", "/v1/avatars", {
        user_id: state.userId,
        avatar_type: "photo",
        storage_key: media.storage_key
      });
      state.avatarId = avatar.id;
      badge.className = "pill ok";
      badge.textContent = "Rasm tayyor";
      statusEl.className = "status ok";
      statusEl.textContent = "Avatar tayyor — endi kiyimni tanlab sinab ko‘rishingiz mumkin.";
    } catch (e) {
      badge.className = "pill err";
      badge.textContent = "Xato";
      statusEl.className = "status err";
      statusEl.textContent = e.message;
    }
  }

  async function createProduct() {
    const statusEl = document.getElementById("modalProductStatus");
    const btn = document.getElementById("saveProductBtn");
    btn.disabled = true;
    statusEl.className = "status";
    statusEl.textContent = "Mahsulot saqlanmoqda...";
    try {
      await ensureSessionReady();
      const images = [];
      const gFile = document.getElementById("garmentFile").files[0];
      const gUrl = document.getElementById("garmentUrl").value.trim();
      if (gFile) {
        const fd = new FormData();
        fd.append("file", gFile);
        fd.append("purpose", "product");
        const media = await api("POST", "/v1/media/upload", fd, false);
        images.push({ image_type: "front", storage_key: media.storage_key });
      } else if (gUrl) {
        images.push({ image_type: "front", source_url: gUrl });
      }
      const created = await api("POST", "/v1/products", {
        external_product_id: document.getElementById("extProdId").value.trim(),
        name: document.getElementById("prodName").value.trim(),
        category: document.getElementById("prodCat").value.trim(),
        price: document.getElementById("prodPrice").value.trim(),
        model_3d_url: document.getElementById("prodModel3dUrl").value.trim(),
        variants: [{ sku: document.getElementById("extProdId").value.trim() + "-M", size: "M", stock_quantity: 10 }],
        images
      });
      state.selectedProductId = created.id;
      await loadProducts();
      toggleProductModal(false);
    } catch (e) {
      statusEl.className = "status err";
      statusEl.textContent = e.message;
    } finally {
      btn.disabled = false;
    }
  }

  async function loadProducts() {
    const data = await api("GET", "/v1/products");
    state.products = data.results || [];
    if (!state.selectedProductId || !state.products.some((p) => String(p.id) === String(state.selectedProductId))) {
      state.selectedProductId = state.products.length ? state.products[0].id : null;
    }
    renderGarmentCards();
    sync3dViewerFromProduct();
  }

  function renderGarmentCards() {
    const grid = document.getElementById("garmentGrid");
    if (!state.products.length) {
      grid.innerHTML = `<div class="empty-stage" style="grid-column: 1 / -1; padding: 28px 16px;">Hozircha mahsulotlar yo‘q. "+ Mahsulot qo‘shish" tugmasini bosing.</div>`;
      return;
    }
    grid.innerHTML = state.products.map((p) => {
      const selected = String(p.id) === String(state.selectedProductId);
      const imgUrl = (p.images && p.images[0] && (p.images[0].url || p.images[0].source_url)) || "";
      const catCode = (p.category && p.category.code) || p.raw_category || "KIYIM";
      const priceText = `${Number(p.price || 0).toLocaleString("uz-UZ")} ${escHtml(p.currency || "UZS")}`;
      const thumbHtml = imgUrl
        ? `<img src="${escHtml(imgUrl)}" alt="${escHtml(p.name)}" />`
        : `<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#94a3b8" stroke-width="1.6"><path d="M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"/></svg>`;
      return `
        <button type="button" class="garment-card ${selected ? "selected" : ""}" onclick="selectProduct('${escHtml(p.id)}')">
          <div class="garment-thumb">
            <span class="garment-check">&#10003;</span>
            ${thumbHtml}
          </div>
          <div class="garment-body">
            <span class="garment-cat">${escHtml(catCode)}</span>
            <div class="garment-name">${escHtml(p.name)}</div>
            <div class="garment-price">${priceText}</div>
          </div>
        </button>
      `;
    }).join("");
  }

  function selectProduct(productId) {
    state.selectedProductId = productId;
    renderGarmentCards();
    sync3dViewerFromProduct();
  }

  function resolve3dModelUrl(product) {
    if (!product) return { url: SAMPLE_GLB_URL, isSample: true };
    const sizeMatch = (product.variants || []).find(
      (v) => (v.size || "").toUpperCase() === state.selectedSize && v.model_3d_url
    );
    const url = (sizeMatch && sizeMatch.model_3d_url) || product.model_3d_url || "";
    if (url) return { url, isSample: false };
    return { url: SAMPLE_GLB_URL, isSample: true };
  }

  function update3dStatus() {
    const scale = SIZE_SCALES[state.selectedSize] || 1.0;
    const badge = document.getElementById("viewerSourceBadge");
    let prefix = "Mahsulotda 3D model yo‘q — namuna 3D model ko‘rsatilmoqda";
    if (state.active3DSourceKind === "tryon") {
      badge.className = "pill ok";
      badge.textContent = "Try-On 3D modeli";
      prefix = "Try-On natijasidan 3D model yuklandi";
    } else if (state.active3DSourceKind === "product") {
      badge.className = "pill ok";
      badge.textContent = "Mahsulot 3D modeli";
      prefix = "Mahsulotning 3D modeli yuklandi";
    } else {
      badge.className = "pill";
      badge.textContent = "Namuna 3D model";
    }
    document.getElementById("viewerStatus").textContent =
      `${prefix} · O‘lcham: ${state.selectedSize} (${scale.toFixed(2)}x)`;
  }

  function setActive3DModel(url, sourceKind) {
    const viewer = document.getElementById("garment3dViewer");
    state.active3DModelUrl = url;
    state.active3DSourceKind = sourceKind;
    if (viewer.getAttribute("src") !== url) {
      viewer.setAttribute("src", url);
    }
    update3dStatus();
  }

  function sync3dViewerFromProduct() {
    const product = state.products.find((p) => String(p.id) === String(state.selectedProductId));
    const { url, isSample } = resolve3dModelUrl(product);
    setActive3DModel(url, isSample ? "sample" : "product");
  }

  function setModelSize(size) {
    state.selectedSize = size;
    const scale = SIZE_SCALES[size] || 1.0;
    const scaleStr = `${scale} ${scale} ${scale}`;
    const viewer = document.getElementById("garment3dViewer");
    viewer.scale = scaleStr;
    viewer.setAttribute("scale", scaleStr);
    document.querySelectorAll("#sizePills .size-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.size === size);
    });
    update3dStatus();
  }

  function reset3dCamera() {
    const viewer = document.getElementById("garment3dViewer");
    viewer.cameraOrbit = "auto auto auto";
    viewer.fieldOfView = "auto";
  }

  document.getElementById("garment3dViewer").addEventListener("error", () => {
    if (state.active3DModelUrl !== SAMPLE_GLB_URL) {
      setActive3DModel(SAMPLE_GLB_URL, "sample");
      document.getElementById("viewerStatus").textContent =
        "3D model yuklanmadi — namuna 3D modelga qaytildi.";
    }
  });

  function startStepLoader(boxId, listId, intervalMs = 4500) {
    const box = document.getElementById(boxId);
    const items = Array.from(document.querySelectorAll(`#${listId} li`));
    let step = 0;
    const paint = () => {
      items.forEach((li, idx) => {
        li.className = idx < step ? "done" : (idx === step ? "active" : "");
      });
    };
    paint();
    box.classList.add("active");
    const timer = setInterval(() => {
      if (step < items.length - 1) {
        step += 1;
        paint();
      }
    }, intervalMs);
    return (success) => {
      clearInterval(timer);
      if (success) {
        items.forEach((li) => { li.className = "done"; });
      }
      setTimeout(() => box.classList.remove("active"), success ? 450 : 0);
    };
  }

  function updateCompareSlider(val) {
    document.getElementById("compareStage").style.setProperty("--pos", val + "%");
  }

  async function runTryOn() {
    const statusEl = document.getElementById("tryonStatus");
    const badge = document.getElementById("tryonResultBadge");
    const btn = document.getElementById("runTryOnBtn");
    const to3dBtn = document.getElementById("to3dBtn");
    const status3d = document.getElementById("tryon3dStatus");

    if (!state.avatarId) {
      statusEl.className = "status err";
      statusEl.textContent = "Avval 1-bosqichda rasmingizni yuklang.";
      return;
    }
    if (!state.selectedProductId) {
      statusEl.className = "status err";
      statusEl.textContent = "Avval 2-bosqichda kiyimni tanlang.";
      return;
    }

    btn.disabled = true;
    to3dBtn.style.display = "none";
    status3d.textContent = "";
    state.lastTryOnJobId = null;
    state.lastTryOnImageUrl = "";
    statusEl.className = "status";
    statusEl.textContent = "";
    badge.className = "pill";
    badge.textContent = "Generatsiya...";
    document.getElementById("tryonEmpty").style.display = "none";

    const stopLoader = startStepLoader("tryonLoader", "tryonSteps", 5000);
    try {
      const job = await api("POST", "/v1/try-on/jobs", {
        user_id: state.userId,
        avatar_id: state.avatarId,
        product_id: state.selectedProductId
      });
      if (job.status !== "completed" || !job.result || !job.result.image_url) {
        throw new Error(job.error_message || `Vazifa holati: ${job.status}`);
      }
      stopLoader(true);
      state.lastTryOnJobId = job.id;
      state.lastTryOnImageUrl = job.result.image_url;

      document.getElementById("compareBeforeImg").src = state.userPhotoPreviewUrl || job.result.image_url;
      document.getElementById("compareAfterImg").src = job.result.image_url;
      document.getElementById("compareRange").value = 50;
      updateCompareSlider(50);
      document.getElementById("compareWrap").classList.add("active");

      badge.className = "pill ok";
      badge.textContent = "Tayyor";
      statusEl.className = "status ok";
      statusEl.textContent = `Virtual try-on muvaffaqiyatli yakunlandi (${job.id.slice(0, 8)})`;
      to3dBtn.style.display = "inline-flex";
    } catch (e) {
      stopLoader(false);
      badge.className = "pill err";
      badge.textContent = "Xato";
      statusEl.className = "status err";
      statusEl.textContent = e.message;
      if (!state.lastTryOnImageUrl) {
        document.getElementById("tryonEmpty").style.display = "block";
      }
    } finally {
      btn.disabled = false;
    }
  }

  async function downloadTryOnResult() {
    if (!state.lastTryOnImageUrl) return;
    try {
      const res = await fetch(state.lastTryOnImageUrl);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `lookerai-tryon-${(state.lastTryOnJobId || "result").slice(0, 8)}.png`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (_e) {
      window.open(state.lastTryOnImageUrl, "_blank");
    }
  }

  async function convertTryOnTo3D() {
    const statusEl = document.getElementById("tryon3dStatus");
    const btn = document.getElementById("to3dBtn");
    if (!state.lastTryOnJobId) {
      statusEl.className = "status err";
      statusEl.textContent = "Avval 2D Virtual Try-On natijasini oling.";
      return;
    }
    btn.disabled = true;
    statusEl.className = "status";
    statusEl.textContent = "";
    const stopLoader = startStepLoader("tryon3dLoader", "tryon3dSteps", 7000);
    try {
      const data = await api("POST", `/v1/try-on/jobs/${state.lastTryOnJobId}/to-3d`, {});
      if (!data.model_3d_url) {
        throw new Error("Server 3D model URL qaytarmadi.");
      }
      stopLoader(true);
      setActive3DModel(data.model_3d_url, "tryon");
      statusEl.className = "status ok";
      statusEl.textContent = "3D model tayyor va 360° ko‘ruvchiga yuklandi!";
    } catch (e) {
      stopLoader(false);
      statusEl.className = "status err";
      statusEl.textContent = e.message;
    } finally {
      btn.disabled = false;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    setupDropZone();
    autoConnectDemo();
  });
</script>
</body>
</html>
"""

DOCS_HTML = """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <title>LookerAI API v1 Hujjatlari</title>
  <style>
    body { font-family: Inter, system-ui, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 32px; }
    .wrap { max-width: 960px; margin: 0 auto; }
    h1 { margin-top: 0; }
    a { color: #a5b4fc; }
    .ep { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px 18px; margin-bottom: 12px; }
    .m { display: inline-block; padding: 2px 8px; border-radius: 6px; font-weight: 700; font-size: 12px; margin-right: 8px; }
    .GET { background: #065f46; color: #6ee7b7; }
    .POST { background: #1e40af; color: #93c5fd; }
    .PATCH { background: #92400e; color: #fcd34d; }
    .DELETE { background: #7f1d1d; color: #fca5a5; }
    code { color: #e2e8f0; font-size: 14px; }
    p { color: #94a3b8; margin: 6px 0 0; font-size: 13px; }
  </style>
</head>
<body>
<div class="wrap">
  <h1>LookerAI REST API v1</h1>
  <p style="margin-bottom:20px;">Barcha <code>/v1/*</code> endpointlar <code>Authorization: Bearer lk_&lt;prefix&gt;_&lt;secret&gt;</code> sarlavhasi bilan himoyalangan · <a href="/">Demo Konsolga qaytish</a></p>
  <div class="ep"><span class="m GET">GET</span><code>/health/</code><p>Tizim holatini tekshirish (ochiq endpoint).</p></div>
  <div class="ep"><span class="m GET">GET</span><span class="m PATCH">PATCH</span><code>/v1/partners/me</code><p>Autentifikatsiyadan o‘tgan hamkor ma'lumotlarini ko‘rish yoki yangilash.</p></div>
  <div class="ep"><span class="m POST">POST</span><code>/v1/users/identify</code><p>Hamkorning <code>external_user_id</code> identifikatorini bog‘lash va maxfiylik roziliklarini saqlash.</p></div>
  <div class="ep"><span class="m POST">POST</span><code>/v1/media/upload</code><p>JPEG/PNG/WEBP rasmlarni tekshirish va yuklash (multipart form-data).</p></div>
  <div class="ep"><span class="m GET">GET</span><span class="m POST">POST</span><code>/v1/products</code><p>Mahsulotlar ro‘yxatini olish yoki normallashtirilgan kategoriya va variantlar bilan qo‘shish.</p></div>
  <div class="ep"><span class="m GET">GET</span><span class="m PATCH">PATCH</span><span class="m DELETE">DELETE</span><code>/v1/products/{id}</code><p>Hamkorga tegishli bitta mahsulotni olish, tahrirlash yoki o‘chirish.</p></div>
  <div class="ep"><span class="m POST">POST</span><code>/v1/products/bulk</code> &amp; <code>/v1/products/sync</code><p>Katalogni ommaviy yuklash yoki sinxronlash (100 tagacha mahsulot).</p></div>
  <div class="ep"><span class="m GET">GET</span><span class="m POST">POST</span><code>/v1/avatars</code><p>Foydalanuvchi avatarlarini yaratish va ko‘rish.</p></div>
  <div class="ep"><span class="m GET">GET</span><span class="m POST">POST</span><code>/v1/try-on/jobs</code><p>AI Gateway orqali Virtual Try-On vazifasini yaratish.</p></div>
  <div class="ep"><span class="m GET">GET</span><code>/v1/try-on/jobs/{id}</code> &amp; <code>/v1/try-on/jobs/{id}/result</code><p>Vazifa holatini va generatsiya qilingan rasm URL manzilini olish.</p></div>
  <div class="ep"><span class="m POST">POST</span><code>/v1/try-on/jobs/{id}/cancel</code><p>Navbatdagi yoki kutilayotgan try-on vazifasini bekor qilish.</p></div>
  <div class="ep"><span class="m POST">POST</span><code>/v1/try-on/jobs/{id}/to-3d</code><p>Tayyor 2D try-on natija rasmini Image-to-3D orqali <code>.glb</code> 3D modelga aylantirish.</p></div>
</div>
</body>
</html>
"""


def demo_console(_request):
    return HttpResponse(DEMO_HTML)


def api_docs(_request):
    return HttpResponse(DOCS_HTML)


def demo_bootstrap(_request):
    """DEBUG-only helper that returns a ready Demo Marketplace API key & seeded products."""
    if not settings.DEBUG:
        return JsonResponse({"detail": "Not available."}, status=404)
    from apps.catalog.management.commands.seed_demo import DEMO_PRODUCTS
    from apps.catalog.services import upsert_product
    from apps.tenants.models import Tenant, TenantAPIKey

    tenant, _ = Tenant.objects.get_or_create(
        slug="demo-marketplace",
        defaults={"name": "Demo Marketplace", "status": Tenant.Status.ACTIVE},
    )
    if tenant.status != Tenant.Status.ACTIVE:
        tenant.status = Tenant.Status.ACTIVE
        tenant.save(update_fields=["status", "updated_at"])

    _, raw_key = TenantAPIKey.issue(tenant, name="demo-auto")
    for item in DEMO_PRODUCTS:
        upsert_product(tenant, dict(item))
    return JsonResponse({"api_key": raw_key, "tenant": tenant.slug})
