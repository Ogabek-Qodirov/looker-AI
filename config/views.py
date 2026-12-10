from django.conf import settings
from django.http import HttpResponse, JsonResponse

DEMO_HTML = """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LookerAI — B2B Virtual Try-On MVP Konsoli</title>
  <style>
    :root { --bg: #0f172a; --card: #1e293b; --border: #334155; --text: #f8fafc; --muted: #94a3b8; --accent: #6366f1; --ok: #22c55e; --err: #ef4444; }
    * { box-sizing: border-box; font-family: Inter, system-ui, -apple-system, sans-serif; }
    body { margin: 0; background: var(--bg); color: var(--text); padding: 24px; }
    .container { max-width: 1200px; margin: 0 auto; }
    header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; border-bottom: 1px solid var(--border); padding-bottom: 16px; }
    h1 { margin: 0; font-size: 22px; }
    .badge { background: #312e81; color: #c7d2fe; padding: 4px 10px; border-radius: 999px; font-size: 12px; }
    .nav a { color: #a5b4fc; text-decoration: none; margin-left: 16px; font-size: 14px; }
    .grid { display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 20px; }
    .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 16px; }
    .card h2 { margin: 0 0 12px; font-size: 16px; color: #e2e8f0; }
    label { display: block; font-size: 12px; color: var(--muted); margin: 10px 0 4px; }
    input, select { width: 100%; padding: 9px 11px; border-radius: 8px; border: 1px solid var(--border); background: #0f172a; color: var(--text); font-size: 14px; }
    button { margin-top: 12px; background: var(--accent); color: white; border: none; padding: 9px 14px; border-radius: 8px; cursor: pointer; font-weight: 600; font-size: 13px; }
    button:hover { opacity: 0.92; }
    button.secondary { background: #334155; }
    .row { display: flex; gap: 10px; }
    .row > div { flex: 1; }
    pre { background: #020617; border: 1px solid var(--border); border-radius: 8px; padding: 12px; overflow: auto; font-size: 12px; max-height: 360px; color: #cbd5e1; }
    .status { font-size: 13px; margin-top: 8px; }
    .ok { color: var(--ok); }
    .err { color: var(--err); }
    .preview { margin-top: 12px; display: flex; gap: 12px; flex-wrap: wrap; }
    .preview img { max-width: 180px; max-height: 220px; border-radius: 8px; border: 1px solid var(--border); object-fit: cover; }
  </style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>LookerAI <span class="badge">MVP v1 · Multi-Tenant API</span></h1>
      <div style="color: var(--muted); font-size: 13px; margin-top: 4px;">Marketplace va retail tarmoqlari uchun Virtual Try-On va Katalog platformasi</div>
    </div>
    <div class="nav">
      <a href="/docs/">API Hujjatlari</a>
      <a href="/health/">Holat (Health)</a>
      <a href="/admin/">Admin</a>
    </div>
  </header>

  <div class="grid">
    <div>
      <div class="card">
        <h2>0. Hamkor autentifikatsiyasi (Tenant API Key)</h2>
        <label>Bearer API kalit (lk_...)</label>
        <div class="row">
          <div><input id="apiKey" type="password" placeholder="lk_xxxxxxxx_..." /></div>
          <div style="flex:0"><button style="margin-top:0" onclick="checkPartner()">Ulash</button></div>
          <div style="flex:0"><button style="margin-top:0; background:#16a34a" onclick="autoConnectDemo()">Demo bilan ulash</button></div>
        </div>
        <div id="partnerStatus" class="status"></div>
      </div>

      <div class="card">
        <h2>1. Hamkor foydalanuvchisini aniqlash va rozilik</h2>
        <label>Tashqi foydalanuvchi ID (hamkor tizimidagi ID)</label>
        <div class="row">
          <div><input id="extUserId" value="buyer_001" /></div>
          <div style="flex:0"><button style="margin-top:0" onclick="identifyUser()">Bog‘lash</button></div>
        </div>
        <div id="userStatus" class="status"></div>
      </div>

      <div class="card">
        <h2>2. Foydalanuvchi rasmini yuklash va Avatar yaratish</h2>
        <label>Foydalanuvchi rasmini tanlang (JPEG / PNG / WEBP)</label>
        <input id="photoFile" type="file" accept="image/png,image/jpeg,image/webp" />
        <button onclick="uploadAndCreateAvatar()">Rasm yuklash va Avatar yaratish</button>
        <div id="avatarStatus" class="status"></div>
      </div>

      <div class="card">
        <h2>3. Mahsulotlar katalogi (Normallashtirilgan)</h2>
        <div class="row">
          <div><label>Tashqi mahsulot ID</label><input id="extProdId" value="sku-demo-1" /></div>
          <div><label>Mahsulot nomi</label><input id="prodName" value="Oq paxtali futbolka" /></div>
        </div>
        <div class="row">
          <div><label>Kategoriya (masalan: футболка, Tee, Jeans)</label><input id="prodCat" value="футболка" /></div>
          <div><label>Narxi (so‘m / UZS)</label><input id="prodPrice" value="199000" /></div>
        </div>
        <label>Kiyim rasmi fayli (yoki URL pastda)</label>
        <div class="row">
          <div><input id="garmentFile" type="file" accept="image/png,image/jpeg,image/webp" /></div>
          <div><input id="garmentUrl" placeholder="https://.../shirt.jpg (ixtiyoriy)" /></div>
        </div>
        <div class="row">
          <div><button onclick="createProduct()">Mahsulot qo‘shish / yangilash</button></div>
          <div><button class="secondary" onclick="loadProducts()">Katalogni yuklash</button></div>
        </div>
        <label>Virtual kiyintirish uchun mahsulotni tanlang</label>
        <select id="productSelect"></select>
      </div>

      <div class="card">
        <h2>4. Virtual Try-On ishga tushirish</h2>
        <button onclick="runTryOn()">Virtual kiyintirishni boshlash</button>
        <div id="tryonStatus" class="status"></div>
        <div id="tryonPreview" class="preview"></div>
      </div>
    </div>

    <div>
      <div class="card" style="position: sticky; top: 20px;">
        <h2>Jonli API Inspektor</h2>
        <div style="font-size: 12px; color: var(--muted); margin-bottom: 8px;">LookerAI backend'iga yuborilayotgan real REST so‘rovlar va JSON javoblar</div>
        <pre id="apiLog">// Boshlash uchun lk_... API kalitingizni kiriting va "Ulash" tugmasini bosing.</pre>
      </div>
    </div>
  </div>
</div>

<script>
  const state = { userId: null, avatarId: null, products: [] };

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
    if (!key) throw new Error("Avval 0-bosqichda API kalitni kiriting yoki 'Demo bilan ulash' tugmasini bosing.");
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
    try {
      const res = await fetch("/demo/bootstrap/");
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Demo bootstrap xatosi");
      document.getElementById("apiKey").value = data.api_key;
      await checkPartner();
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
    }
  }

  async function checkPartner() {
    const el = document.getElementById("partnerStatus");
    try {
      const data = await api("GET", "/v1/partners/me");
      el.className = "status ok";
      el.textContent = `Ulandi: ${data.name} (${data.slug}) — holat: ${data.status}`;
      await loadProducts();
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
    }
  }

  async function identifyUser() {
    const el = document.getElementById("userStatus");
    try {
      const extId = document.getElementById("extUserId").value.trim();
      const data = await api("POST", "/v1/users/identify", {
        external_user_id: extId,
        consents: ["virtual_tryon"]
      });
      state.userId = data.user_id;
      el.className = "status ok";
      el.textContent = `Foydalanuvchi ID: ${data.user_id} (rozilik: virtual_tryon)`;
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
    }
  }

  async function uploadAndCreateAvatar() {
    const el = document.getElementById("avatarStatus");
    const file = document.getElementById("photoFile").files[0];
    if (!file) { el.className = "status err"; el.textContent = "Avval rasm faylini tanlang."; return; }
    if (!state.userId) { el.className = "status err"; el.textContent = "Avval 1-bosqichda foydalanuvchini bog‘lang."; return; }
    try {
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
      el.className = "status ok";
      el.textContent = `Avatar tayyor: ${avatar.id}`;
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
    }
  }

  async function createProduct() {
    try {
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
      await api("POST", "/v1/products", {
        external_product_id: document.getElementById("extProdId").value.trim(),
        name: document.getElementById("prodName").value.trim(),
        category: document.getElementById("prodCat").value.trim(),
        price: document.getElementById("prodPrice").value.trim(),
        variants: [{ sku: document.getElementById("extProdId").value.trim() + "-M", size: "M", stock_quantity: 10 }],
        images
      });
      await loadProducts();
    } catch (e) { alert(e.message); }
  }

  async function loadProducts() {
    const data = await api("GET", "/v1/products");
    state.products = data.results || [];
    const sel = document.getElementById("productSelect");
    sel.innerHTML = "";
    for (const p of state.products) {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = `${p.name} [${p.category ? p.category.code : "KATEGORIYASIZ"}] — ${p.price} ${p.currency}`;
      sel.appendChild(opt);
    }
  }

  async function runTryOn() {
    const el = document.getElementById("tryonStatus");
    const prev = document.getElementById("tryonPreview");
    const productId = document.getElementById("productSelect").value;
    if (!state.userId || !state.avatarId || !productId) {
      el.className = "status err";
      el.textContent = "Avval 1, 2 va 3-bosqichlarni bajaring.";
      return;
    }
    try {
      el.className = "status";
      el.textContent = "AI rasmni generatsiya qilmoqda (20–60 soniya kutishingiz mumkin)...";
      const job = await api("POST", "/v1/try-on/jobs", {
        user_id: state.userId,
        avatar_id: state.avatarId,
        product_id: productId
      });
      el.className = "status ok";
      el.textContent = `Vazifa ${job.id} — holat: ${job.status}`;
      prev.innerHTML = job.result ? `<img src="${job.result.image_url}" alt="Try-on natijasi" />` : "";
    } catch (e) {
      el.className = "status err";
      el.textContent = e.message;
    }
  }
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
