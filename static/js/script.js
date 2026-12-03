/* ====================
   Aromoda - JS Coleccion SS27
==================== */

// CONFIG
const PRODUCTS_API_URL = '/api/productos/';
const BACKUP_SHEET_API = 'https://script.google.com/macros/s/AKfycby5vd7lQwtP7Gk__p7YO-Pe8XS-IIR0G6FyvmMBexX7LBqaNIeEPWRd1ak_gAqdlakJ/exec';
const WHATSAPP_NUMBER = '5492325590916';

// CSRF HELPER (Django)
function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

function getCsrfHeaders(extra = {}) {
  const token = getCookie('csrftoken');
  const headers = { ...extra };
  if (token) headers['X-CSRFToken'] = token;
  return headers;
}

// Sin productos hardcodeados: el catalogo proviene exclusivamente de Django
const HERO_SS27_PRODUCTS = [];

// ELEMENTOS DOM
const promoItems = document.querySelectorAll('.promo-item');
let promoIndex = 0;

const productSlider = document.getElementById('product-slider');
const productGrid = document.getElementById('product-grid');
const noResults = document.getElementById('no-results');
const resetFiltersBtn = document.getElementById('reset-filters');
const searchInput = document.getElementById('search');
const categoryButtons = document.querySelectorAll('.category-btn');
const cartButton = document.getElementById('cart-button');
const cartCount = document.getElementById('cart-count');
const sliderPrev = document.getElementById('slider-prev');
const sliderNext = document.getElementById('slider-next');
const viewCarouselBtn = document.getElementById('view-carousel');
const viewGridBtn = document.getElementById('view-grid');

// MODAL
const productModal = document.getElementById('product-modal');
const modalCloseBtn = document.getElementById('modal-close');
const modalImage = document.getElementById('modal-image');
const modalImageStage = document.getElementById('modal-image-stage') || document.querySelector('.modal-image-stage');
const modalTitle = document.getElementById('modal-title');
const modalCategory = document.getElementById('modal-category');
const modalDescription = document.getElementById('modal-description');
const modalPrice = document.getElementById('modal-price');
const modalTaxSubtext = document.getElementById('modal-tax-subtext');
const modalInstallments = document.getElementById('modal-installments');
const modalSizesContainer = document.getElementById('modal-sizes-container');
const modalColorsContainer = document.getElementById('modal-colors-container');
const modalSizeSelect = document.getElementById('modal-size-select');
const modalColorSelect = document.getElementById('modal-color-select');
const modalQuantity = document.getElementById('modal-quantity');
const qtyMinus = document.getElementById('qty-minus');
const qtyPlus = document.getElementById('qty-plus');
const modalStockInfo = document.getElementById('modal-stock-info');
const modalStockWarning = document.getElementById('modal-stock-warning');
const modalCP = document.getElementById('modal-cp');
const modalCalcShipping = document.getElementById('modal-calc-shipping');
const modalShippingResult = document.getElementById('modal-shipping-result');
const addToCartBtn = document.getElementById('add-to-cart-btn');
const buyNowBtn = document.getElementById('buy-now-btn');
const defaultAddToCartHtml = addToCartBtn ? addToCartBtn.innerHTML : 'Agregar al carrito';
const defaultBuyNowText = buyNowBtn ? buyNowBtn.textContent.trim() : 'Comprar ahora';
const btnShareWhatsapp = document.getElementById('btn-share-whatsapp');
const prevImageBtn = document.getElementById('prev-image');
const nextImageBtn = document.getElementById('next-image');
const similarGrid = document.querySelector('.similar-grid');
const modalThumbs = document.getElementById('modal-thumbs');

// NEWSLETTER & CLUB AROMODA
const newsletterPopup = document.getElementById('newsletter-popup');
const newsletterClose = document.getElementById('newsletter-close');
const newsletterForm = document.getElementById('newsletter-form');
const newsletterEmail = document.getElementById('newsletter-email');
const newsletterMsg = document.getElementById('newsletter-msg');

// CLUB AROMODA: ELEMENTOS Y ESTADO
let clienteActual = null;

function getDescuentoClub(subtotal) {
  if (!clienteActual || !clienteActual.descuento_primera_compra_disponible) return 0;
  return Math.round(Number(subtotal || 0) * 0.10);
}

const accountButton = document.getElementById('account-button');
const accountButtonLabel = document.getElementById('account-button-label');
const clubAuthView = document.getElementById('club-auth-view');
const clubAccountView = document.getElementById('club-account-view');
const clubTabs = document.querySelectorAll('.club-tab');
const clubRegisterForm = document.getElementById('club-register-form');
const clubLoginForm = document.getElementById('club-login-form');
const regNombre = document.getElementById('reg-nombre');
const regEmail = document.getElementById('reg-email');
const regPassword = document.getElementById('reg-password');
const regTelefono = document.getElementById('reg-telefono');
const regCumple = document.getElementById('reg-cumple');
const regCp = document.getElementById('reg-cp');
const regEdad = document.getElementById('reg-edad');
const loginEmail = document.getElementById('login-email');
const loginPassword = document.getElementById('login-password');
const accountName = document.getElementById('account-name');
const accountBenefit = document.getElementById('account-benefit');
const accountEmail = document.getElementById('account-email');
const accountBirthday = document.getElementById('account-birthday');
const accountAge = document.getElementById('account-age');
const accountCp = document.getElementById('account-cp');
const accountOrders = document.getElementById('account-orders');
const accountLogoutBtn = document.getElementById('account-logout');

// PAGINA INSTITUCIONAL AISLADA
const infoPageView = document.getElementById('info-page-view');
const infoArticles = infoPageView ? infoPageView.querySelectorAll('.info-article') : [];
const INFO_PAGE_KEYS = ['sobre-nosotros', 'nuestra-historia', 'consejos-cuidado', 'guia-talle', 'politicas-devolucion'];

// CARRITO Y CHECKOUT
const cartDrawer = document.getElementById('cart-drawer');
const cartOverlay = document.getElementById('cart-overlay');
const closeCartButton = document.getElementById('close-cart');
const cartItemsContainer = document.getElementById('cart-items');
const cartTotalElement = document.getElementById('cart-total');
const cartSubtotalElement = document.getElementById('cart-subtotal');
const cartDrawerCount = document.getElementById('cart-drawer-count');
const cartDrawerInstallments = document.getElementById('cart-drawer-installments');
const drawerFreeShippingMsg = document.getElementById('drawer-free-shipping-msg');
const btnGoToCart = document.getElementById('btn-go-to-cart');
const drawerContinueShopping = document.getElementById('drawer-continue-shopping');
const shippingBarFill = document.getElementById('shipping-bar-fill');
const shippingProgressText = document.getElementById('shipping-progress-text');

// VISTA CARRITO COMPLETO (#full-cart-view)
const fullCartView = document.getElementById('full-cart-view');
const fullCartTableBody = document.getElementById('full-cart-table-body');
const fullCartEmptyMsg = document.getElementById('full-cart-empty-msg');
const couponCodeInput = document.getElementById('coupon-code-input');
const btnApplyCoupon = document.getElementById('btn-apply-coupon');
const couponFeedback = document.getElementById('coupon-feedback');
const fullCartSubtotal = document.getElementById('full-cart-subtotal');
const fullCartDiscountRow = document.getElementById('full-cart-discount-row');
const fullCartDiscountLabel = document.getElementById('full-cart-discount-label');
const fullCartDiscountVal = document.getElementById('full-cart-discount-val');
const fullCartShippingVal = document.getElementById('full-cart-shipping-val');
const fullCartTotalVal = document.getElementById('full-cart-total-val');
const fullCartFreeShippingBox = document.getElementById('full-cart-free-shipping-box');
const btnGoToCheckout = document.getElementById('btn-go-to-checkout');

// VISTA CHECKOUT (#checkout-view)
const checkoutView = document.getElementById('checkout-view');

const cart = JSON.parse(localStorage.getItem('aromoda_cart') || '[]');

let products = [];
let filteredProducts = [];
let currentCategory = 'all';
let currentSearch = '';
let modalProduct = null;
let modalImageIndex = 0;
let selectedSize = '';
let selectedColor = '';

// === ROTADOR DE BARRA SUPERIOR ===
function rotatePromo() {
  if (!promoItems.length) return;
  promoItems.forEach((el, i) => {
    el.classList.toggle('active', i === promoIndex);
  });
  promoIndex = (promoIndex + 1) % promoItems.length;
}
setInterval(rotatePromo, 4000);
rotatePromo();

// === FORMATO DE MONEDA ARGENTINA ===
function formatNumber(num) {
  return Number(num || 0).toLocaleString('es-AR', {
    maximumFractionDigits: 0
  });
}

// === CARGA DE PRODUCTOS ===
async function fetchProducts() {
  try {
    const res = await fetch(PRODUCTS_API_URL);
    if (!res.ok) throw new Error('API local error');
    const data = await res.json();
    processProducts(data);
  } catch (e) {
    console.warn('No se pudo cargar el catalogo desde Django:', e);
    processProducts([]);
  }
}

function processProducts(apiData) {
  if (!Array.isArray(apiData)) apiData = Array.isArray(apiData && apiData.productos) ? apiData.productos : [];
  const mappedApi = (apiData || []).map(p => {
    const price = Number(p.precio) || 0;
    const oldPrice = p.precio_ant ? Number(p.precio_ant) : null;
    let badge = p.badge ? p.badge.toUpperCase() : '';
    if (!badge && oldPrice && oldPrice > price) {
      const discountPct = Math.round((1 - price / oldPrice) * 100);
      badge = `${discountPct}% OFF`;
    }
    const sizes = p.talles
      ? (typeof p.talles === 'string' ? p.talles.split(',').map(s => s.trim()) : p.talles)
      : ['S', 'M', 'L'];
    const colors = p.colores
      ? (typeof p.colores === 'string' ? p.colores.split(',').map(c => c.trim()) : p.colores)
      : ['Unico'];

    const catName = String(p.cat || p.categoria_nombre || 'remeras');
    const catSlug = String(p.cat_slug || p.categoria_slug || p.cat || '').toLowerCase().trim();
    const catId = p.categoria_id != null ? String(p.categoria_id) : '';

    return {
      id: Number(p.id),
      name: String(p.nombre || '').toUpperCase(),
      cat: catName.toLowerCase(),
      catDisplay: catName,
      catSlug: catSlug,
      categoryId: catId,
      price: price,
      oldPrice: oldPrice,
      badge: badge || '25% OFF',
      taxPrice: Math.round(price / 1.21),
      description: p.descripcion || 'Prenda femenina de confeccion premium y diseno contemporaneo.',
      sizes: sizes,
      colors: colors,
      images: [p.imagen1, p.imagen2 || p.imagen1],
      stock: (p.stock !== undefined && p.stock !== null && p.stock !== '') ? Math.max(0, Number(p.stock)) : 0,
      stockMinimo: (p.stock_minimo !== undefined && p.stock_minimo !== null) ? Number(p.stock_minimo) : 5,
      enAlerta: Boolean(p.en_alerta),
      sold: p.vendidos ? Number(p.vendidos) : 0
    };
  });

  // Reemplazo total: solo lo que devuelve Django, sin merge con datos previos
  products = mappedApi;

  if (modalProduct) {
    const refreshed = products.find(pr => pr.id === modalProduct.id);
    if (refreshed) {
      modalProduct = refreshed;
      syncModalStockUI(false);
    }
  }
  renderCart();

  filteredProducts = [...products];
  if (productSlider) productSlider.innerHTML = '';
  renderSlider(filteredProducts);

  const initialHash = window.location.hash.replace('#', '');
  if (initialHash.startsWith('producto-')) {
    const pId = Number(initialHash.replace('producto-', ''));
    if (pId) openModalProduct(pId, false);
  }
}

// === RENDER DEL CATALOGO (ESTILO EXACTO REFERENCIA) ===
function renderSlider(list) {
  if (!productSlider) return;

  if (list.length === 0) {
    productSlider.innerHTML = '';
    if (noResults) noResults.hidden = false;
    return;
  }
  if (noResults) noResults.hidden = true;

  productSlider.innerHTML = '';

  list.forEach(p => {
    const card = document.createElement('article');
    card.className = 'product-card';
    card.dataset.id = p.id;

    const altImg = p.images[1] ? p.images[1] : p.images[0];
    const badgeText = p.badge || '25% OFF';
    const isSoldOut = p.stock === 0;

    card.innerHTML = `
      <div class="product-img-wrap" data-id="${p.id}">
        <span class="card-badge-blue ${isSoldOut ? 'sold-out' : ''}">
          ${isSoldOut ? 'AGOTADO' : badgeText}
        </span>
        <img src="${p.images[0]}" alt="${p.name}" class="main-image" loading="lazy" />
        <img src="${altImg}" alt="${p.name} vista 2" class="hover-image" loading="lazy" />
      </div>
      <div class="product-details-ref" data-id="${p.id}">
        <h3 class="product-ref-title">${p.name}</h3>
        <div class="product-ref-pricing">
          ${p.oldPrice ? `<span class="product-ref-oldprice">$${formatNumber(p.oldPrice)}</span>` : ''}
          <span class="product-ref-newprice">$${formatNumber(p.price)}</span>
        </div>
        <p class="product-ref-tax">Precio sin impuestos nacionales $${formatNumber(p.taxPrice || Math.round(p.price / 1.21))}</p>
        <p class="product-ref-installments">3 y 6 cuotas sin interes</p>
      </div>
    `;

    productSlider.appendChild(card);
  });
}

// === CONTROLES DE NAVEGACION DEL SLIDER (< y >) ===
if (sliderPrev && productSlider) {
  sliderPrev.addEventListener('click', () => {
    const cardWidth = productSlider.querySelector('.product-card')?.offsetWidth || 280;
    productSlider.scrollBy({ left: -(cardWidth * 2), behavior: 'smooth' });
  });
}

if (sliderNext && productSlider) {
  sliderNext.addEventListener('click', () => {
    const cardWidth = productSlider.querySelector('.product-card')?.offsetWidth || 280;
    productSlider.scrollBy({ left: cardWidth * 2, behavior: 'smooth' });
  });
}

// === SWITCHER DE VISTA: CARRUSEL / GRILLA ===
if (viewCarouselBtn && viewGridBtn && productSlider) {
  viewCarouselBtn.addEventListener('click', () => {
    viewCarouselBtn.classList.add('active');
    viewGridBtn.classList.remove('active');
    productSlider.classList.remove('grid-mode');
  });

  viewGridBtn.addEventListener('click', () => {
    viewGridBtn.classList.add('active');
    viewCarouselBtn.classList.remove('active');
    productSlider.classList.add('grid-mode');
  });
}

// === FILTRADO POR CATEGORIAS Y BUSQUEDA ===
function getCategoryButtonValue(btn) {
  return (btn.dataset.category || btn.dataset.cat || 'all').toLowerCase().trim();
}

// Delegación de eventos para categorías (soporta renderizado dinámico de Django)
const categoryListContainer = document.querySelector('.category-list');
if (categoryListContainer) {
  categoryListContainer.addEventListener('click', e => {
    const btn = e.target.closest('.category-btn');
    if (!btn) return;
    categoryListContainer.querySelectorAll('.category-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentCategory = getCategoryButtonValue(btn);
    applyFilters();
  });
} else {
  categoryButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.category-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      currentCategory = getCategoryButtonValue(btn);
      applyFilters();
    });
  });
}

if (searchInput) {
  searchInput.addEventListener('input', () => {
    currentSearch = searchInput.value.trim().toLowerCase();
    applyFilters();
  });
}

if (resetFiltersBtn) {
  resetFiltersBtn.addEventListener('click', () => {
    if (searchInput) searchInput.value = '';
    currentSearch = '';
    currentCategory = 'all';
    document.querySelectorAll('.category-btn').forEach(b => {
      b.classList.toggle('active', getCategoryButtonValue(b) === 'all');
    });
    applyFilters();
  });
}

function applyFilters() {
  filteredProducts = products.filter(p => {
    const targetCat = currentCategory.toLowerCase();
    const catMatch = targetCat === 'all' ||
      p.cat === targetCat ||
      p.catSlug === targetCat ||
      (p.categoryId && p.categoryId === targetCat);
    const searchMatch = p.name.toLowerCase().includes(currentSearch) ||
      p.description.toLowerCase().includes(currentSearch);
    return catMatch && searchMatch;
  });
  renderSlider(filteredProducts);
  if (productSlider) productSlider.scrollTo({ left: 0, behavior: 'smooth' });
}

// === APERTURA DE MODAL AL HACER CLICK EN TARJETA ===
document.addEventListener('click', e => {
  const card = e.target.closest('.product-card');
  if (card && (e.target.closest('.product-img-wrap') || e.target.closest('.product-details-ref'))) {
    const id = Number(card.dataset.id);
    openModalProduct(id);
  }
});

// VISTA AISLADA DE PRODUCTO (pagina completa, sin modal)
let catalogScrollY = 0;

function openModalProduct(id, pushHistory = true) {
  const found = products.find(p => p.id === id);
  if (!found) return;

  modalProduct = found;
  modalImageIndex = 0;
  updateModalContent();

  const wasProductView = document.body.classList.contains('product-view-active');
  if (!wasProductView && !document.body.classList.contains('info-view-active')) {
    catalogScrollY = window.scrollY || window.pageYOffset || 0;
  }

  // Oculta cualquier otra vista y libera el scroll del documento
  closeCart();
  document.body.classList.remove('info-view-active');
  if (infoPageView) {
    infoPageView.hidden = true;
    infoPageView.classList.add('hidden');
  }
  document.querySelectorAll('.info-page').forEach(page => {
    page.hidden = true;
    page.classList.add('hidden');
  });
  document.querySelectorAll('.info-article').forEach(art => {
    art.hidden = true;
  });

  document.body.classList.add('product-view-active');
  document.documentElement.style.overflow = '';
  document.body.style.overflow = '';

  if (productModal) productModal.classList.remove('hidden');
  window.scrollTo({ top: 0, behavior: 'smooth' });

  if (pushHistory) {
    try {
      const state = { productId: id };
      if (wasProductView) history.replaceState(state, '', `#producto-${id}`);
      else history.pushState(state, '', `#producto-${id}`);
    } catch (err) { /* noop */ }
  }
}

function hideProductView(updateUrl = true, restoreScroll = true) {
  const wasActive = document.body.classList.contains('product-view-active');
  document.body.classList.remove('product-view-active');
  if (productModal) productModal.classList.add('hidden');
  modalProduct = null;
  document.documentElement.style.overflow = '';
  document.body.style.overflow = '';

  if (updateUrl && wasActive) {
    try { history.replaceState(null, '', window.location.pathname + window.location.search); } catch (err) { /* noop */ }
  }
  if (restoreScroll && catalogScrollY) {
    window.scrollTo({ top: catalogScrollY, behavior: 'smooth' });
  } else {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
}

// EFECTO ZOOM INTERACTIVO TIPO LUPA EN LA IMAGEN PRINCIPAL
function resetImageZoom() {
  if (!modalImage) return;
  modalImage.style.transformOrigin = 'center center';
  modalImage.style.transform = 'scale(1)';
  if (modalImageStage) modalImageStage.classList.remove('is-zoomed');
}

function updateImageZoom(e) {
  if (!modalImage || !modalImageStage) return;
  const rect = modalImageStage.getBoundingClientRect();
  if (rect.width === 0 || rect.height === 0) return;

  const clientX = e.clientX !== undefined ? e.clientX : (e.touches && e.touches[0] ? e.touches[0].clientX : rect.left + rect.width / 2);
  const clientY = e.clientY !== undefined ? e.clientY : (e.touches && e.touches[0] ? e.touches[0].clientY : rect.top + rect.height / 2);

  const x = ((clientX - rect.left) / rect.width) * 100;
  const y = ((clientY - rect.top) / rect.height) * 100;

  const clampedX = Math.max(0, Math.min(100, x));
  const clampedY = Math.max(0, Math.min(100, y));

  modalImage.style.transformOrigin = `${clampedX.toFixed(2)}% ${clampedY.toFixed(2)}%`;
  modalImage.style.transform = 'scale(2)';
  modalImageStage.classList.add('is-zoomed');
}

function renderModalThumbs() {
  if (!modalThumbs || !modalProduct) return;
  const imgs = modalProduct.images.filter(Boolean);
  const unique = imgs.filter((src, i) => imgs.indexOf(src) === i);
  const multiple = unique.length > 1;

  modalThumbs.hidden = !multiple;
  if (prevImageBtn) prevImageBtn.hidden = !multiple;
  if (nextImageBtn) nextImageBtn.hidden = !multiple;
  modalThumbs.innerHTML = '';
  if (!multiple) return;

  unique.forEach((src, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `product-thumb ${idx === modalImageIndex ? 'active' : ''}`;
    btn.dataset.src = src;
    btn.setAttribute('aria-label', `Ver foto ${idx + 1} de la prenda`);
    btn.innerHTML = `<img src="${src}" alt="Miniatura ${idx + 1}" loading="lazy" />`;

    // Al hacer clic o pasar el mouse sobre la miniatura cambia de inmediato
    btn.addEventListener('click', () => setModalImage(modalProduct.images.indexOf(src)));
    btn.addEventListener('mouseenter', () => setModalImage(modalProduct.images.indexOf(src)));
    modalThumbs.appendChild(btn);
  });
  setModalImage(modalImageIndex);
}

function setModalImage(index) {
  if (!modalProduct) return;
  const len = modalProduct.images.length;
  modalImageIndex = (index + len) % len;
  const src = modalProduct.images[modalImageIndex];
  if (modalImage) {
    modalImage.src = src;
    resetImageZoom();
  }
  if (modalThumbs) {
    modalThumbs.querySelectorAll('.product-thumb, .product-thumb-item').forEach(b => {
      b.classList.toggle('active', b.dataset.src === src);
    });
  }
}

function updateModalContent() {
  if (!modalProduct) return;

  if (modalTitle) modalTitle.textContent = modalProduct.name;
  if (modalCategory) modalCategory.textContent = `AROMODA \u00b7 ${modalProduct.cat.toUpperCase()}`;
  if (modalDescription) modalDescription.textContent = modalProduct.description;
  if (modalImage) {
    modalImage.src = modalProduct.images[modalImageIndex];
    resetImageZoom();
  }

  // Precios
  if (modalPrice) {
    modalPrice.innerHTML = `
      ${modalProduct.oldPrice ? `<span style="text-decoration:line-through; color:#777; font-size:1.1rem; margin-right:8px;">$${formatNumber(modalProduct.oldPrice)}</span>` : ''}
      <span style="color:#1e7e34; font-weight:800; font-size:1.6rem;">$${formatNumber(modalProduct.price)}</span>
    `;
  }
  if (modalTaxSubtext) {
    modalTaxSubtext.textContent = `Precio sin impuestos nacionales $${formatNumber(modalProduct.taxPrice || Math.round(modalProduct.price / 1.21))}`;
  }
  if (modalInstallments) {
    const cuota = Math.round(modalProduct.price / 3);
    modalInstallments.textContent = `3 cuotas sin interes de $${formatNumber(cuota)} (o 6 fijas)`;
  }

  // Talles en formato Chips/Pills
  selectedSize = modalProduct.sizes[0] || 'Unico';
  if (modalSizesContainer) {
    modalSizesContainer.innerHTML = modalProduct.sizes.map((s, idx) => `
      <button type="button" class="selector-pill ${idx === 0 ? 'active' : ''}" data-size="${s}">
        ${s}
      </button>
    `).join('');

    modalSizesContainer.querySelectorAll('.selector-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        modalSizesContainer.querySelectorAll('.selector-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        selectedSize = btn.dataset.size;
        if (modalSizeSelect) modalSizeSelect.value = selectedSize;
      });
    });
  }

  // Colores en formato Chips/Pills
  selectedColor = modalProduct.colors[0] || 'Unico';
  if (modalColorsContainer) {
    modalColorsContainer.innerHTML = modalProduct.colors.map((c, idx) => `
      <button type="button" class="selector-pill ${idx === 0 ? 'active' : ''}" data-color="${c}">
        ${c}
      </button>
    `).join('');

    modalColorsContainer.querySelectorAll('.selector-pill').forEach(btn => {
      btn.addEventListener('click', () => {
        modalColorsContainer.querySelectorAll('.selector-pill').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        selectedColor = btn.dataset.color;
        if (modalColorSelect) modalColorSelect.value = selectedColor;
      });
    });
  }

  // Reset inputs y sincronización con stock real
  if (modalQuantity) modalQuantity.value = 1;
  syncModalStockUI(false);
  if (modalCP) modalCP.value = (clienteActual && clienteActual.codigo_postal) || '';
  if (modalShippingResult) modalShippingResult.textContent = '';

  renderModalThumbs();
  renderSimilarProducts();
}

// Navegacion de imagenes dentro del modal
if (prevImageBtn) {
  prevImageBtn.addEventListener('click', e => {
    e.stopPropagation();
    if (!modalProduct) return;
    setModalImage(modalImageIndex - 1);
  });
}
if (nextImageBtn) {
  nextImageBtn.addEventListener('click', e => {
    e.stopPropagation();
    if (!modalProduct) return;
    setModalImage(modalImageIndex + 1);
  });
}

// Eventos interactivos de Zoom en el visor de imagen principal
let isZoomClicked = false;
if (modalImageStage) {
  modalImageStage.addEventListener('mouseenter', e => {
    updateImageZoom(e);
  });

  modalImageStage.addEventListener('mousemove', e => {
    updateImageZoom(e);
  });

  modalImageStage.addEventListener('mouseleave', () => {
    isZoomClicked = false;
    resetImageZoom();
  });

  modalImageStage.addEventListener('click', e => {
    if (e.target.closest('.gallery-arrow')) return;
    isZoomClicked = !isZoomClicked;
    if (isZoomClicked) {
      updateImageZoom(e);
    } else {
      resetImageZoom();
    }
  });
}

// === CONTROL DE STOCK REAL EN MODAL Y CARRITO ===
let cartOverflowNoticeProductId = null;

function getCartQtyForProduct(productId) {
  const pid = Number(productId);
  return cart.reduce((sum, item) => (Number(item.id) === pid ? sum + Number(item.qty || 0) : sum), 0);
}

function getRealStockForProduct(productId, fallbackStock) {
  const found = products.find(p => p.id === Number(productId));
  if (found && found.stock !== undefined && found.stock !== null) {
    return Math.max(0, Number(found.stock));
  }
  if (fallbackStock !== undefined && fallbackStock !== null) {
    return Math.max(0, Number(fallbackStock));
  }
  return Infinity;
}

function syncModalStockUI(attemptedOverflow = false) {
  if (!modalProduct) return;

  const totalStock = Math.max(0, Number(modalProduct.stock || 0));
  const inCartQty = getCartQtyForProduct(modalProduct.id);
  const remainingStock = Math.max(0, totalStock - inCartQty);
  const lowThreshold = Math.max(1, Number(modalProduct.stockMinimo || 5));

  // Caso 1: Producto agotado (stock === 0)
  if (totalStock === 0) {
    if (modalQuantity) {
      modalQuantity.value = 0;
      modalQuantity.min = 0;
      modalQuantity.max = 0;
      modalQuantity.disabled = true;
    }
    if (qtyMinus) qtyMinus.disabled = true;
    if (qtyPlus) {
      qtyPlus.disabled = true;
      qtyPlus.classList.remove('at-limit');
    }
    if (modalStockInfo) {
      modalStockInfo.className = 'modal-stock-info is-out';
      modalStockInfo.textContent = 'Sin stock disponible';
    }
    if (modalStockWarning) {
      modalStockWarning.hidden = true;
      modalStockWarning.textContent = '';
    }
    if (addToCartBtn) {
      addToCartBtn.disabled = true;
      addToCartBtn.textContent = 'Sin stock';
    }
    if (buyNowBtn) {
      buyNowBtn.disabled = true;
      buyNowBtn.textContent = 'Sin stock';
    }
    return;
  }

  // Caso 2: Ya alcanzó todo el stock disponible dentro del carrito
  if (remainingStock === 0) {
    if (modalQuantity) {
      modalQuantity.value = 0;
      modalQuantity.min = 0;
      modalQuantity.max = 0;
      modalQuantity.disabled = true;
    }
    if (qtyMinus) qtyMinus.disabled = true;
    if (qtyPlus) {
      qtyPlus.disabled = true;
      qtyPlus.classList.remove('at-limit');
    }
    if (modalStockInfo) {
      modalStockInfo.className = 'modal-stock-info is-low';
      const u = totalStock === 1 ? 'unidad' : 'unidades';
      modalStockInfo.textContent = `Stock total: ${totalStock} ${u} · Ya tenés ${inCartQty} en tu carrito (0 disponibles para sumar)`;
    }
    if (modalStockWarning) {
      modalStockWarning.hidden = false;
      const disp = totalStock === 1 ? 'disponible' : 'disponibles';
      modalStockWarning.textContent = `Stock máximo alcanzado en tu carrito (${totalStock} ${disp}).`;
    }
    if (addToCartBtn) {
      addToCartBtn.disabled = true;
      addToCartBtn.textContent = 'Stock máximo en carrito';
    }
    if (buyNowBtn) {
      buyNowBtn.disabled = true;
      buyNowBtn.textContent = defaultBuyNowText;
    }
    return;
  }

  // Caso 3: Hay unidades disponibles para agregar (1..remainingStock)
  let overflow = Boolean(attemptedOverflow);
  let val = 1;
  if (modalQuantity) {
    modalQuantity.disabled = false;
    modalQuantity.min = 1;
    modalQuantity.max = remainingStock;
    const parsed = parseInt(modalQuantity.value, 10);
    if (isNaN(parsed) || parsed < 1) {
      val = 1;
    } else if (parsed > remainingStock) {
      val = remainingStock;
      overflow = true;
    } else {
      val = parsed;
    }
    modalQuantity.value = val;
  }

  if (qtyMinus) qtyMinus.disabled = val <= 1;
  if (qtyPlus) {
    qtyPlus.disabled = false;
    qtyPlus.classList.toggle('at-limit', val >= remainingStock);
  }

  const isLow = Boolean(modalProduct.enAlerta) || totalStock <= lowThreshold;
  const u = totalStock === 1 ? 'unidad' : 'unidades';
  if (modalStockInfo) {
    modalStockInfo.className = isLow ? 'modal-stock-info is-low' : 'modal-stock-info';
    if (inCartQty > 0) {
      const prefix = isLow ? '¡Últimas unidades! ' : '';
      modalStockInfo.textContent = `${prefix}Stock disponible: ${totalStock} ${u} · Ya tenés ${inCartQty} en el carrito (podés sumar hasta ${remainingStock})`;
    } else {
      modalStockInfo.textContent = isLow
        ? `¡Últimas unidades! Stock disponible: ${totalStock} ${u}`
        : `Stock disponible: ${totalStock} ${u}`;
    }
  }

  if (modalStockWarning) {
    if (overflow) {
      modalStockWarning.hidden = false;
      const disp = totalStock === 1 ? 'disponible' : 'disponibles';
      modalStockWarning.textContent = inCartQty > 0
        ? `Stock máximo alcanzado (${remainingStock} disponibles para sumar · ${inCartQty} ya en tu carrito).`
        : `Stock máximo alcanzado (${totalStock} ${disp}).`;
    } else {
      modalStockWarning.hidden = true;
      modalStockWarning.textContent = '';
    }
  }

  if (addToCartBtn) {
    addToCartBtn.disabled = false;
    addToCartBtn.innerHTML = defaultAddToCartHtml;
  }
  if (buyNowBtn) {
    buyNowBtn.disabled = false;
    buyNowBtn.textContent = defaultBuyNowText;
  }
}

// Cantidad Stepper (enlazado al stock real de BD)
if (qtyMinus && modalQuantity) {
  qtyMinus.addEventListener('click', () => {
    if (!modalProduct || modalQuantity.disabled) return;
    const val = parseInt(modalQuantity.value, 10) || 1;
    if (val > 1) {
      modalQuantity.value = val - 1;
    }
    syncModalStockUI(false);
  });
}

if (qtyPlus && modalQuantity) {
  qtyPlus.addEventListener('click', () => {
    if (!modalProduct || modalQuantity.disabled) return;
    const totalStock = Math.max(0, Number(modalProduct.stock || 0));
    const remaining = Math.max(0, totalStock - getCartQtyForProduct(modalProduct.id));
    const val = parseInt(modalQuantity.value, 10) || 1;
    if (val >= remaining) {
      modalQuantity.value = remaining;
      syncModalStockUI(true);
    } else {
      modalQuantity.value = val + 1;
      syncModalStockUI(false);
    }
  });
}

if (modalQuantity) {
  modalQuantity.addEventListener('input', () => {
    if (!modalProduct || modalQuantity.disabled) return;
    const raw = modalQuantity.value.trim();
    if (raw === '') return; // Permite borrar mientras escribe; se normaliza en blur/change
    const totalStock = Math.max(0, Number(modalProduct.stock || 0));
    const remaining = Math.max(0, totalStock - getCartQtyForProduct(modalProduct.id));
    const num = parseInt(raw, 10);
    if (!isNaN(num) && num > remaining) {
      modalQuantity.value = remaining;
      syncModalStockUI(true);
    } else if (!isNaN(num) && num >= 1) {
      syncModalStockUI(false);
    }
  });

  modalQuantity.addEventListener('change', () => {
    if (!modalProduct || modalQuantity.disabled) return;
    syncModalStockUI(false);
  });
}

// Calculador de Envios
let selectedShipping = null; // { id, nombre, precio, cp, plazo }
try { selectedShipping = JSON.parse(localStorage.getItem('aromoda_shipping') || 'null'); } catch (e) { selectedShipping = null; }
let lastShippingQuote = null;

function persistShipping() {
  if (selectedShipping) localStorage.setItem('aromoda_shipping', JSON.stringify(selectedShipping));
  else localStorage.removeItem('aromoda_shipping');
}

function getQuoteBasis() {
  if (cart.length > 0) {
    return {
      qty: cart.reduce((s, i) => s + Number(i.qty), 0),
      subtotal: cart.reduce((s, i) => s + Number(i.price) * Number(i.qty), 0)
    };
  }
  const q = parseInt(modalQuantity?.value || '1', 10) || 1;
  return { qty: q, subtotal: modalProduct ? Number(modalProduct.price) * q : 0 };
}

async function fetchShippingQuote(cp) {
  const basis = getQuoteBasis();
  const params = new URLSearchParams({
    cp_destino: cp,
    cantidad_prendas: basis.qty,
    subtotal_carrito: basis.subtotal
  });
  const res = await fetch(`/api/cotizar-envio/?${params.toString()}`);
  const data = await res.json();
  if (!res.ok || data.status !== 'ok') throw new Error(data.message || 'Error al cotizar');
  return data;
}

function plazoText(o) {
  if (o.plazo_min && o.plazo_max) return `${o.plazo_min} a ${o.plazo_max} dias habiles`;
  if (o.plazo_max) return `hasta ${o.plazo_max} dias habiles`;
  return '';
}

function renderShippingOptions(data) {
  lastShippingQuote = data;
  const keep = selectedShipping && selectedShipping.cp === data.cp_destino
    ? data.opciones.find(o => o.id === selectedShipping.id) : null;
  if (keep) {
    selectedShipping = { id: keep.id, nombre: keep.nombre, precio: keep.precio, cp: data.cp_destino, plazo: plazoText(keep) };
    persistShipping();
  }
  modalShippingResult.style.color = '#222';
  const destinoLabel = data.destino_texto || [data.localidad, data.provincia].filter(Boolean).join(', ') || `CP ${data.cp_destino}`;
  const zonaInfo = data.zona_nombre ? ` · ${data.zona_nombre}` : '';
  const georefBadge = data.georef_validado
    ? '<span style="margin-left:6px;padding:1px 6px;border-radius:10px;background:#e8f5e9;color:#1b5e20;font-size:0.7rem;font-weight:600;">Georef ✓</span>'
    : '';
  const destinoBanner = `
    <div style="font-size:0.8rem;color:#444;background:#f8f7f5;border:1px solid #e5e2dc;border-radius:6px;padding:6px 10px;margin-top:6px;">
      Destino: <strong>${destinoLabel}</strong>${zonaInfo}${georefBadge}
    </div>
  `;
  modalShippingResult.innerHTML = destinoBanner + data.opciones.map(o => `
    <label style="display:flex; gap:8px; align-items:center; padding:8px 10px; border:1px solid #ddd; border-radius:6px; margin-top:6px; cursor:pointer;">
      <input type="radio" name="shipping-option" value="${o.id}" ${keep && keep.id === o.id ? 'checked' : ''} />
      <span style="flex:1; font-size:0.85rem;"><strong>${o.nombre}</strong>${plazoText(o) ? `<br><small style="color:#666;">${plazoText(o)}</small>` : ''}</span>
      <strong style="color:#1e7e34;">${o.precio === 0 ? 'GRATIS' : '$' + formatNumber(o.precio)}</strong>
    </label>
  `).join('');

  modalShippingResult.querySelectorAll('input[name="shipping-option"]').forEach(input => {
    input.addEventListener('change', () => {
      const o = data.opciones.find(x => x.id === input.value);
      if (!o) return;
      selectedShipping = { id: o.id, nombre: o.nombre, precio: o.precio, cp: data.cp_destino, plazo: plazoText(o) };
      persistShipping();
      renderCart();
    });
  });
}

if (modalCalcShipping && modalCP && modalShippingResult) {
  modalCalcShipping.addEventListener('click', async () => {
    const cp = modalCP.value.trim();
    if (!cp) {
      modalShippingResult.textContent = 'Ingresa un codigo postal para calcular.';
      modalShippingResult.style.color = '#b33939';
      return;
    }
    modalShippingResult.style.color = '#555';
    modalShippingResult.textContent = 'Cotizando con Correo Argentino...';
    modalCalcShipping.disabled = true;
    try {
      renderShippingOptions(await fetchShippingQuote(cp));
    } catch (err) {
      modalShippingResult.style.color = '#b33939';
      modalShippingResult.textContent = err.message || 'No pudimos cotizar el envio. Intenta nuevamente.';
    } finally {
      modalCalcShipping.disabled = false;
    }
  });
}

// Re-cotiza en silencio cuando cambia el carrito (puede cambiar peso / envio gratis)
let requoteTimer = null;
function requoteShipping() {
  if (!selectedShipping || cart.length === 0) return;
  clearTimeout(requoteTimer);
  requoteTimer = setTimeout(async () => {
    try {
      const data = await fetchShippingQuote(selectedShipping.cp);
      const o = data.opciones.find(x => x.id === selectedShipping.id);
      if (o) {
        selectedShipping = { id: o.id, nombre: o.nombre, precio: o.precio, cp: data.cp_destino, plazo: plazoText(o) };
      } else {
        selectedShipping = null;
      }
      persistShipping();
      renderCart();
    } catch (e) { /* mantiene la ultima cotizacion */ }
  }, 300);
}

// Volver al catalogo
document.querySelectorAll('.product-back-btn, #modal-close').forEach(btn => {
  btn.addEventListener('click', e => {
    e.preventDefault();
    hideProductView();
  });
});

// Productos similares
function renderSimilarProducts() {
  if (!similarGrid || !modalProduct) return;
  similarGrid.innerHTML = '';
  const similars = products
    .filter(p => p.cat === modalProduct.cat && p.id !== modalProduct.id)
    .slice(0, 4);

  similars.forEach(p => {
    const div = document.createElement('div');
    div.className = 'product-card';
    div.style.flex = '0 0 140px';
    div.innerHTML = `
      <div class="product-img-wrap" style="aspect-ratio:3/4;">
        <img src="${p.images[0]}" alt="${p.name}" />
      </div>
      <h4 style="font-size:0.78rem; text-transform:uppercase; margin-top:6px; font-weight:700;">${p.name}</h4>
      <strong style="font-size:0.85rem; color:#1e7e34;">$${formatNumber(p.price)}</strong>
    `;
    div.addEventListener('click', () => openModalProduct(p.id));
    similarGrid.appendChild(div);
  });
}

// === CARRITO DE COMPRAS ===
function saveCart() {
  localStorage.setItem('aromoda_cart', JSON.stringify(cart));
  updateCartCount();
  renderCart();
  if (modalProduct) syncModalStockUI(false);
  if (typeof requoteShipping === 'function') requoteShipping();
}

function updateCartCount() {
  const totalItems = cart.reduce((sum, item) => sum + Number(item.qty), 0);
  if (cartCount) cartCount.textContent = totalItems;
  if (cartDrawerCount) cartDrawerCount.textContent = `${totalItems} ${totalItems === 1 ? 'prenda' : 'prendas'}`;
}

// === ESTADO GLOBAL DE CARRITO Y CHECKOUT ===
let appliedCoupon = null; // { code: 'AROMODA10', discountPct: 0.10 }

function getDescuentoTotal(subtotal) {
  const clubDisc = getDescuentoClub(subtotal);
  if (clubDisc > 0) return clubDisc;
  if (appliedCoupon && appliedCoupon.discountPct) {
    return Math.round(Number(subtotal || 0) * appliedCoupon.discountPct);
  }
  return 0;
}

let checkoutData = {
  step: 1,
  isGuest: false,
  guestEmail: '',
  name: '',
  phone: '',
  email: '',
  cp: '',
  city: '',
  address: '',
  notes: '',
  shippingMethod: 'Retiro GRATIS en San Andrés de Giles',
  shippingCost: 0,
  shippingTime: 'Coordinación inmediata por WhatsApp',
  paymentMethod: 'transferencia',
  paymentDiscountPct: 0.10,
  lastOrder: null
};

// === CARRITO DE COMPRAS ===
function saveCart() {
  localStorage.setItem('aromoda_cart', JSON.stringify(cart));
  updateCartCount();
  renderCart();
  if (modalProduct) syncModalStockUI(false);
  if (typeof requoteShipping === 'function') requoteShipping();
}

function updateCartCount() {
  const totalItems = cart.reduce((sum, item) => sum + Number(item.qty), 0);
  if (cartCount) cartCount.textContent = totalItems;
  if (cartDrawerCount) cartDrawerCount.textContent = `${totalItems} ${totalItems === 1 ? 'prenda' : 'prendas'}`;
}

function openCart() {
  if (!cartDrawer || !cartOverlay) return;
  cartDrawer.classList.add('open');
  cartOverlay.classList.add('open');
  document.body.style.overflow = 'hidden';
  renderCart();
}

function closeCart() {
  if (!cartDrawer || !cartOverlay) return;
  cartDrawer.classList.remove('open');
  cartOverlay.classList.remove('open');
  document.body.style.overflow = '';
}

if (cartButton) cartButton.addEventListener('click', openCart);
if (closeCartButton) closeCartButton.addEventListener('click', closeCart);
if (cartOverlay) cartOverlay.addEventListener('click', closeCart);
if (drawerContinueShopping) drawerContinueShopping.addEventListener('click', closeCart);

// RENDER UNIFICADO DE CARRITO (ETAPA 1 DRAWER + ETAPA 2 FULL CART)
function renderCart() {
  const total = cart.reduce((sum, item) => sum + (Number(item.price) * Number(item.qty)), 0);
  const cuota3 = Math.round(total / 3);
  const cuota6 = Math.round(total / 6);
  const freeThreshold = 80000;
  const isFreeShipping = total >= freeThreshold;
  const diffFreeShipping = freeThreshold - total;

  // 1. RENDER MINI-CARRITO LATERAL (DRAWER)
  if (cartItemsContainer) {
    cartItemsContainer.innerHTML = '';
    if (cart.length === 0) {
      cartItemsContainer.innerHTML = `
        <div style="text-align:center; padding: 45px 20px; color:#777;">
          <p style="font-size:1.05rem; font-weight:700; color:#111; margin-bottom:6px; letter-spacing:0.04em; text-transform:uppercase;">Tu carrito está vacío</p>
          <p style="font-size:0.82rem; color:#666;">Agregá las prendas que más te gusten para comenzar.</p>
        </div>
      `;
    } else {
      cart.forEach((item, index) => {
        const maxStock = getRealStockForProduct(item.id, item.stock);
        const totalInCartForProd = getCartQtyForProduct(item.id);
        const atLimit = Number.isFinite(maxStock) && totalInCartForProd >= maxStock;
        const showLimitNotice = cartOverflowNoticeProductId === Number(item.id) && Number.isFinite(maxStock);
        const dispTxt = maxStock === 1 ? 'disponible' : 'disponibles';

        const itemEl = document.createElement('div');
        itemEl.className = 'cart-item';
        itemEl.innerHTML = `
          <div class="cart-item-img-wrap">
            <img src="${item.image || ''}" alt="${item.name}" loading="lazy" />
          </div>
          <div class="cart-item-body">
            <div>
              <span class="cart-stock-tag">IN STOCK</span>
              <h4 class="cart-item-name">${item.name}</h4>
              <p class="cart-item-meta">
                Talle: <strong>${item.size}</strong> ${item.color ? `· Color: <strong>${item.color}</strong>` : ''}
              </p>
              <div class="drawer-qty-row">
                <div class="drawer-qty-stepper">
                  <button type="button" class="cart-minus" data-index="${index}" aria-label="Restar 1">-</button>
                  <span>${item.qty}</span>
                  <button type="button" class="cart-plus ${atLimit ? 'at-limit' : ''}" data-index="${index}" aria-label="Sumar 1">+</button>
                </div>
                ${showLimitNotice ? `<span class="cart-stock-limit-msg">Stock máximo alcanzado (${maxStock} ${dispTxt})</span>` : ''}
              </div>
            </div>
            <div class="cart-item-pricing">
              <strong class="cart-item-bold-price">$${formatNumber(item.price * item.qty)}</strong>
            </div>
          </div>
          <button type="button" class="cart-remove-icon-btn cart-remove" data-index="${index}" aria-label="Eliminar ${item.name}" title="Eliminar">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
              <polyline points="3 6 5 6 21 6"></polyline>
              <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
              <line x1="10" y1="11" x2="10" y2="17"></line>
              <line x1="14" y1="11" x2="14" y2="17"></line>
            </svg>
          </button>
        `;
        cartItemsContainer.appendChild(itemEl);
      });
    }
  }

  // Footer del Drawer
  if (cartTotalElement) cartTotalElement.textContent = `$${formatNumber(total)}`;
  if (cartDrawerInstallments) {
    if (total > 0) {
      cartDrawerInstallments.textContent = `3 cuotas sin interés de $${formatNumber(cuota3)} o 6 de $${formatNumber(cuota6)}`;
    } else {
      cartDrawerInstallments.textContent = `3 y 6 cuotas sin interés con todas las tarjetas`;
    }
  }

  // Mensaje de envío gratis en Drawer
  if (drawerFreeShippingMsg) {
    if (total === 0) {
      drawerFreeShippingMsg.hidden = true;
    } else if (isFreeShipping) {
      drawerFreeShippingMsg.hidden = false;
      drawerFreeShippingMsg.style.backgroundColor = '#e8f5e9';
      drawerFreeShippingMsg.style.color = '#1e7e34';
      drawerFreeShippingMsg.innerHTML = `<span class="free-shipping-icon">✓</span> Tenés ENVÍO GRATIS !`;
    } else {
      drawerFreeShippingMsg.hidden = false;
      drawerFreeShippingMsg.style.backgroundColor = '#f7f7f7';
      drawerFreeShippingMsg.style.color = '#555555';
      drawerFreeShippingMsg.innerHTML = `¡Te faltan <strong>$${formatNumber(diffFreeShipping)}</strong> para ENVÍO GRATIS!`;
    }
  }

  // Barra de progreso de cabecera en Drawer
  if (shippingBarFill) {
    const pct = total === 0 ? 0 : Math.min(100, Math.round((total / freeThreshold) * 100));
    shippingBarFill.style.width = `${pct}%`;
  }
  if (shippingProgressText) {
    if (total === 0) {
      shippingProgressText.innerHTML = `<span>¡Envío gratis superando $80.000!</span>`;
    } else if (isFreeShipping) {
      shippingProgressText.innerHTML = `<span>✨ ¡Felicidades! Tenés <strong>ENVÍO GRATIS</strong></span>`;
    } else {
      shippingProgressText.innerHTML = `<span>¡Te faltan <strong>$${formatNumber(diffFreeShipping)}</strong> para acceder al Envío Gratis!</span>`;
    }
  }

  // 2. RENDER VISTA DE PÁGINA COMPLETA DE CARRITO (ETAPA 2)
  if (fullCartTableBody) {
    fullCartTableBody.innerHTML = '';
    const tableWrap = document.querySelector('.full-cart-table-wrap');
    if (cart.length === 0) {
      if (tableWrap) tableWrap.style.display = 'none';
      if (fullCartEmptyMsg) fullCartEmptyMsg.hidden = false;
    } else {
      if (tableWrap) tableWrap.style.display = 'block';
      if (fullCartEmptyMsg) fullCartEmptyMsg.hidden = true;

      cart.forEach((item, index) => {
        const maxStock = getRealStockForProduct(item.id, item.stock);
        const totalInCartForProd = getCartQtyForProduct(item.id);
        const atLimit = Number.isFinite(maxStock) && totalInCartForProd >= maxStock;
        const showLimitNotice = cartOverflowNoticeProductId === Number(item.id) && Number.isFinite(maxStock);
        const dispTxt = maxStock === 1 ? 'disponible' : 'disponibles';

        const row = document.createElement('tr');
        row.innerHTML = `
          <td class="th-art">
            <div class="cart-table-art">
              <img src="${item.image || ''}" alt="${item.name}" class="cart-table-img" loading="lazy" />
              <div class="cart-table-info">
                <h4>${item.name}</h4>
                <span>Color: ${item.color || 'Único'}</span>
              </div>
            </div>
          </td>
          <td class="th-size">
            <span class="cart-size-pill">${item.size}</span>
          </td>
          <td class="th-qty">
            <div class="table-qty-stepper">
              <button type="button" class="cart-minus" data-index="${index}" aria-label="Restar 1">-</button>
              <span>${item.qty}</span>
              <button type="button" class="cart-plus ${atLimit ? 'at-limit' : ''}" data-index="${index}" aria-label="Sumar 1">+</button>
            </div>
            ${showLimitNotice ? `<span class="cart-stock-limit-msg">Stock máximo alcanzado (${maxStock} ${dispTxt})</span>` : ''}
          </td>
          <td class="th-price">
            <span class="table-item-price">$${formatNumber(item.price * item.qty)}</span>
          </td>
          <td class="th-del">
            <button type="button" class="table-del-btn cart-remove" data-index="${index}" aria-label="Eliminar ${item.name}" title="Eliminar">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="3 6 5 6 21 6"></polyline>
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                <line x1="10" y1="11" x2="10" y2="17"></line>
                <line x1="14" y1="11" x2="14" y2="17"></line>
              </svg>
            </button>
          </td>
        `;
        fullCartTableBody.appendChild(row);
      });
    }
  }

  // Resumen lateral de compra en Carrito Completo
  const discountAmount = getDescuentoTotal(total);
  const totalAfterDiscount = Math.max(0, total - discountAmount);

  if (fullCartSubtotal) fullCartSubtotal.textContent = `$${formatNumber(total)}`;
  if (fullCartDiscountRow) {
    if (discountAmount > 0) {
      fullCartDiscountRow.hidden = false;
      if (fullCartDiscountVal) fullCartDiscountVal.textContent = `-$${formatNumber(discountAmount)}`;
      if (fullCartDiscountLabel) {
        fullCartDiscountLabel.textContent = appliedCoupon ? `Cupón (${appliedCoupon.code})` : '10% OFF Club Aromoda';
      }
    } else {
      fullCartDiscountRow.hidden = true;
    }
  }

  if (fullCartShippingVal) {
    fullCartShippingVal.textContent = isFreeShipping ? 'GRATIS' : 'Calculado en el checkout';
    fullCartShippingVal.style.color = isFreeShipping ? '#1e7e34' : 'inherit';
    fullCartShippingVal.style.fontWeight = isFreeShipping ? '700' : 'normal';
  }

  if (fullCartTotalVal) fullCartTotalVal.textContent = `$${formatNumber(totalAfterDiscount)}`;

  if (fullCartFreeShippingBox) {
    if (total === 0) {
      fullCartFreeShippingBox.innerHTML = '';
      fullCartFreeShippingBox.style.display = 'none';
    } else if (isFreeShipping) {
      fullCartFreeShippingBox.style.display = 'flex';
      fullCartFreeShippingBox.className = 'free-shipping-msg-box';
      fullCartFreeShippingBox.innerHTML = `<span>✓</span> ¡Tenés ENVÍO GRATIS a todo el país!`;
    } else {
      fullCartFreeShippingBox.style.display = 'flex';
      fullCartFreeShippingBox.className = 'free-shipping-msg-box progress-msg';
      fullCartFreeShippingBox.innerHTML = `¡Te faltan <strong>$${formatNumber(diffFreeShipping)}</strong> para acceder al Envío Gratis!`;
    }
  }

  // 3. ACTUALIZAR RESÚMENES EN CHECKOUT SI ESTÁ ACTIVO
  renderCheckoutSideSummaries(total, discountAmount);
}

// Resúmenes laterales para Step 2 y Step 3 en Checkout
function renderCheckoutSideSummaries(total, discountAmount) {
  const step2Items = document.getElementById('checkout-step2-items');
  const step3Items = document.getElementById('checkout-step3-items');
  const sc = checkoutData.shippingCost || 0;
  const isFree = (total >= 80000) || (sc === 0 && checkoutData.shippingMethod.includes('San Andrés de Giles'));

  const itemsHtml = cart.map(i => `
    <div class="checkout-mini-item">
      <img src="${i.image || ''}" alt="${i.name}" class="checkout-mini-img" />
      <div class="checkout-mini-meta">
        <h5>${i.name}</h5>
        <p>Talle: ${i.size} · Cant: ${i.qty}</p>
      </div>
      <strong class="checkout-mini-price">$${formatNumber(i.price * i.qty)}</strong>
    </div>
  `).join('');

  if (step2Items) step2Items.innerHTML = itemsHtml;
  if (step3Items) step3Items.innerHTML = itemsHtml;

  const sub2 = document.getElementById('step2-subtotal');
  const dRow2 = document.getElementById('step2-discount-row');
  const disc2 = document.getElementById('step2-discount');
  const ship2 = document.getElementById('step2-shipping');
  const tot2 = document.getElementById('step2-total');

  if (sub2) sub2.textContent = `$${formatNumber(total)}`;
  if (dRow2) {
    dRow2.hidden = discountAmount <= 0;
    if (disc2) disc2.textContent = `-$${formatNumber(discountAmount)}`;
  }
  if (ship2) ship2.textContent = isFree ? 'GRATIS' : `$${formatNumber(sc)}`;
  if (tot2) tot2.textContent = `$${formatNumber(Math.max(0, total - discountAmount + (isFree ? 0 : sc)))}`;

  // Step 3 (con cálculo de pago por transferencia si aplica)
  const sub3 = document.getElementById('step3-subtotal');
  const cRow3 = document.getElementById('step3-club-discount-row');
  const cDisc3 = document.getElementById('step3-club-discount');
  const pRow3 = document.getElementById('step3-payment-discount-row');
  const pDisc3 = document.getElementById('step3-payment-discount');
  const ship3 = document.getElementById('step3-shipping');
  const tot3 = document.getElementById('step3-total');

  let payDiscount = 0;
  if (checkoutData.paymentMethod === 'transferencia') {
    payDiscount = Math.round((total - discountAmount) * 0.10);
  }

  if (sub3) sub3.textContent = `$${formatNumber(total)}`;
  if (cRow3) {
    cRow3.hidden = discountAmount <= 0;
    if (cDisc3) cDisc3.textContent = `-$${formatNumber(discountAmount)}`;
  }
  if (pRow3) {
    pRow3.hidden = payDiscount <= 0;
    if (pDisc3) pDisc3.textContent = `-$${formatNumber(payDiscount)}`;
  }
  if (ship3) ship3.textContent = isFree ? 'GRATIS' : `$${formatNumber(sc)}`;

  const finalCalc = Math.max(0, total - discountAmount - payDiscount + (isFree ? 0 : sc));
  checkoutData.totalFinal = finalCalc;
  if (tot3) tot3.textContent = `$${formatNumber(finalCalc)}`;
}

// CONTROL UNIFICADO DE CANTIDADES Y ELIMINACIÓN DE PRENDAS (- 1 +)
document.addEventListener('click', e => {
  const minus = e.target.closest('.cart-minus');
  const plus = e.target.closest('.cart-plus');
  const remove = e.target.closest('.cart-remove');

  if (minus) {
    const idx = Number(minus.dataset.index);
    if (cart[idx]) {
      cartOverflowNoticeProductId = null;
      cart[idx].qty -= 1;
      if (cart[idx].qty <= 0) cart.splice(idx, 1);
      saveCart();
    }
  }
  if (plus) {
    const idx = Number(plus.dataset.index);
    const item = cart[idx];
    if (item) {
      const maxStock = getRealStockForProduct(item.id, item.stock);
      const totalInCart = getCartQtyForProduct(item.id);
      if (totalInCart >= maxStock) {
        cartOverflowNoticeProductId = Number(item.id);
        renderCart();
      } else {
        cartOverflowNoticeProductId = null;
        item.qty += 1;
        saveCart();
      }
    }
  }
  if (remove) {
    const idx = Number(remove.dataset.index);
    if (cart[idx]) {
      cartOverflowNoticeProductId = null;
      cart.splice(idx, 1);
      saveCart();
    }
  }
});

// APLICAR CÓDIGO DE DESCUENTO (validado en backend)
if (btnApplyCoupon && couponCodeInput) {
  btnApplyCoupon.addEventListener('click', async () => {
    const code = couponCodeInput.value.trim().toUpperCase();
    if (!code) {
      if (couponFeedback) {
        couponFeedback.className = 'coupon-feedback error';
        couponFeedback.textContent = 'Ingresá un código para aplicar.';
      }
      return;
    }

    btnApplyCoupon.disabled = true;
    try {
      const res = await fetch(`/api/cupones/validar/?codigo=${encodeURIComponent(code)}`);
      const data = await res.json().catch(() => ({}));
      if (res.ok && data.valido) {
        appliedCoupon = {
          code: data.codigo || code,
          discountPct: (Number(data.porcentaje) || 0) / 100
        };
        if (couponFeedback) {
          couponFeedback.className = 'coupon-feedback success';
          couponFeedback.textContent = data.message || `¡Código ${appliedCoupon.code} aplicado!`;
        }
        renderCart();
      } else {
        appliedCoupon = null;
        if (couponFeedback) {
          couponFeedback.className = 'coupon-feedback error';
          couponFeedback.textContent = data.message || 'Código no válido o expirado.';
        }
        renderCart();
      }
    } catch (err) {
      if (couponFeedback) {
        couponFeedback.className = 'coupon-feedback error';
        couponFeedback.textContent = 'No se pudo validar el cupón. Intentá de nuevo.';
      }
    } finally {
      btnApplyCoupon.disabled = false;
    }
  });
}

// NAVEGACIÓN: VISTA DE CARRITO COMPLETO (#full-cart-view)
function showFullCart(pushHistory = true) {
  closeCart();
  hideCheckout();
  hideInfoPage(false);
  hideProductView(true, false);

  document.body.classList.remove('checkout-view-active', 'product-view-active', 'info-view-active');
  document.body.classList.add('cart-view-active');

  if (fullCartView) {
    fullCartView.hidden = false;
    fullCartView.removeAttribute('hidden');
  }

  renderCart();
  scrollToTopInstant();

  if (pushHistory) {
    try { history.pushState({ cartView: true }, '', '#carrito'); } catch (e) { /* noop */ }
  }
}

function hideFullCart() {
  document.body.classList.remove('cart-view-active');
  if (fullCartView) {
    fullCartView.hidden = true;
    fullCartView.setAttribute('hidden', '');
  }
}

// Conectar botón "IR AL CARRITO" del drawer
if (btnGoToCart) {
  btnGoToCart.addEventListener('click', () => {
    showFullCart();
  });
}

// NAVEGACIÓN: FLUJO DE CHECKOUT EN 4 PASOS (#checkout-view)
function showCheckout(targetStep = 1, pushHistory = true) {
  if (cart.length === 0) {
    alert('Tu carrito está vacío. Agregá alguna prenda para continuar.');
    return;
  }

  closeCart();
  hideFullCart();
  hideInfoPage(false);
  hideProductView(true, false);

  document.body.classList.remove('cart-view-active', 'product-view-active', 'info-view-active');
  document.body.classList.add('checkout-view-active');

  if (checkoutView) {
    checkoutView.hidden = false;
    checkoutView.removeAttribute('hidden');
  }

  // PASO 1 (Registro): Si ya inició sesión en Club Aromoda, salta automáticamente al Paso 2
  if (targetStep === 1 && clienteActual) {
    checkoutData.isGuest = false;
    checkoutData.name = clienteActual.nombre_completo || '';
    checkoutData.email = clienteActual.email || '';
    checkoutData.phone = clienteActual.telefono || '';
    checkoutData.cp = clienteActual.codigo_postal || '';
    targetStep = 2;
  }

  setCheckoutStep(targetStep);
  scrollToTopInstant();

  if (pushHistory) {
    try { history.pushState({ checkoutStep: targetStep }, '', `#checkout-paso-${targetStep}`); } catch (e) { /* noop */ }
  }
}

function hideCheckout() {
  document.body.classList.remove('checkout-view-active');
  if (checkoutView) {
    checkoutView.hidden = true;
    checkoutView.setAttribute('hidden', '');
  }
}

function restoreCatalogView() {
  hideFullCart();
  hideCheckout();
  hideInfoPage(false);
  hideProductView(true, false);
  try { history.replaceState(null, '', window.location.pathname + window.location.search); } catch (e) { /* noop */ }
  scrollToTopInstant();
}

function setCheckoutStep(stepNumber) {
  checkoutData.step = stepNumber;

  // Actualizar Stepper Header
  document.querySelectorAll('.checkout-stepper .step-item').forEach(item => {
    const s = Number(item.dataset.step);
    item.classList.toggle('active', s === stepNumber);
    item.classList.toggle('completed', s < stepNumber);
  });

  // Mostrar panel de paso correspondiente
  for (let i = 1; i <= 4; i++) {
    const panel = document.getElementById(`checkout-step-${i}`);
    if (panel) {
      const isTarget = i === stepNumber;
      panel.hidden = !isTarget;
      panel.classList.toggle('active', isTarget);
      if (isTarget) panel.removeAttribute('hidden');
      else panel.setAttribute('hidden', '');
    }
  }

  // Inicializaciones específicas según el paso
  if (stepNumber === 2) {
    initCheckoutStep2();
  } else if (stepNumber === 3) {
    initCheckoutStep3();
  } else if (stepNumber === 4) {
    initCheckoutStep4();
  }

  renderCart();
  scrollToTopInstant();
}

// Conectar botón "COMPLETAR COMPRA" de la vista de carrito completo
if (btnGoToCheckout) {
  btnGoToCheckout.addEventListener('click', () => {
    showCheckout(1);
  });
}

// PASO 1: LÓGICA DE LOGIN Y REGISTRO / COMPRA COMO INVITADA
const checkoutLoginForm = document.getElementById('checkout-login-form');
const checkoutLoginEmail = document.getElementById('checkout-login-email');
const checkoutLoginPassword = document.getElementById('checkout-login-password');
const checkoutLoginError = document.getElementById('checkout-login-error');

const checkoutNewForm = document.getElementById('checkout-new-form');
const checkoutGuestEmail = document.getElementById('checkout-guest-email');
const checkoutNewError = document.getElementById('checkout-new-error');
const btnGuestCheckout = document.getElementById('btn-guest-checkout');
const btnRegisterCheckout = document.getElementById('btn-register-checkout');
const checkoutRegisterFields = document.getElementById('checkout-register-fields');
const btnSubmitCheckoutRegister = document.getElementById('btn-submit-checkout-register');
const btnBackToFullCart = document.getElementById('btn-back-to-full-cart');

// Volver al carrito desde paso 1
if (btnBackToFullCart) {
  btnBackToFullCart.addEventListener('click', () => {
    showFullCart();
  });
}

// "YA SOY CLIENTA" (Login integrado con Club Aromoda)
if (checkoutLoginForm) {
  checkoutLoginForm.addEventListener('submit', async e => {
    e.preventDefault();
    if (checkoutLoginError) checkoutLoginError.textContent = '';

    const email = checkoutLoginEmail ? checkoutLoginEmail.value.trim() : '';
    const pass = checkoutLoginPassword ? checkoutLoginPassword.value : '';

    if (!email || !pass) {
      if (checkoutLoginError) checkoutLoginError.textContent = 'Ingresá tu email y contraseña.';
      return;
    }

    try {
      const res = await fetch('/api/auth/login/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: getCsrfHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ email: email, password: pass })
      });
      const data = await res.json();
      if (!res.ok || data.status !== 'ok') {
        throw new Error(data.message || 'Email o contraseña incorrectos');
      }

      clienteActual = data.cliente;
      updateClubUI();
      checkoutData.isGuest = false;
      checkoutData.name = clienteActual.nombre_completo || '';
      checkoutData.email = clienteActual.email || '';
      checkoutData.phone = clienteActual.telefono || '';
      checkoutData.cp = clienteActual.codigo_postal || '';

      renderCart();
      setCheckoutStep(2);
    } catch (err) {
      if (checkoutLoginError) checkoutLoginError.textContent = err.message || 'Error al iniciar sesión.';
    }
  });
}

// "COMPRAR COMO INVITADA" (Avanza directo al Paso 2 sin crear cuenta)
if (btnGuestCheckout && checkoutGuestEmail) {
  btnGuestCheckout.addEventListener('click', () => {
    if (checkoutNewError) checkoutNewError.textContent = '';
    const email = checkoutGuestEmail.value.trim();

    if (!email || !email.includes('@') || !email.includes('.')) {
      if (checkoutNewError) checkoutNewError.textContent = 'Ingresá un email válido para enviarte el comprobante.';
      return;
    }

    checkoutData.isGuest = true;
    checkoutData.guestEmail = email;
    checkoutData.email = email;
    setCheckoutStep(2);
  });
}

// "QUIERO REGISTRARME" (Despliega campos de registro rápido en paso 1)
if (btnRegisterCheckout && checkoutRegisterFields) {
  btnRegisterCheckout.addEventListener('click', () => {
    checkoutRegisterFields.hidden = !checkoutRegisterFields.hidden;
  });
}

if (btnSubmitCheckoutRegister) {
  btnSubmitCheckoutRegister.addEventListener('click', async () => {
    if (checkoutNewError) checkoutNewError.textContent = '';

    const email = checkoutGuestEmail.value.trim();
    const name = document.getElementById('checkout-reg-name')?.value.trim();
    const pass = document.getElementById('checkout-reg-pass')?.value;
    const phone = document.getElementById('checkout-reg-phone')?.value.trim() || '';
    const cp = document.getElementById('checkout-reg-cp')?.value.trim();
    const birthday = document.getElementById('checkout-reg-birthday')?.value;

    if (!email || !name || !pass || !cp || !birthday) {
      if (checkoutNewError) checkoutNewError.textContent = 'Por favor completá los campos obligatorios para registrarte.';
      return;
    }

    try {
      const res = await fetch('/api/auth/registro/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: getCsrfHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({
          nombre: name,
          email: email,
          password: pass,
          telefono: phone,
          codigo_postal: cp,
          fecha_cumpleanos: birthday
        })
      });
      const data = await res.json();
      if (!res.ok || data.status !== 'ok') {
        throw new Error(data.message || 'Error al registrar la cuenta');
      }

      clienteActual = data.cliente;
      updateClubUI();
      checkoutData.isGuest = false;
      checkoutData.name = clienteActual.nombre_completo || '';
      checkoutData.email = clienteActual.email || '';
      checkoutData.phone = clienteActual.telefono || '';
      checkoutData.cp = clienteActual.codigo_postal || '';

      renderCart();
      setCheckoutStep(2);
    } catch (err) {
      if (checkoutNewError) checkoutNewError.textContent = err.message || 'Error al crear la cuenta.';
    }
  });
}

// PASO 2: INICIALIZACIÓN Y VALIDACIÓN DE ENVÍO
function initCheckoutStep2() {
  const loggedBanner = document.getElementById('checkout-logged-banner');
  if (loggedBanner) {
    if (clienteActual) {
      loggedBanner.hidden = false;
      loggedBanner.innerHTML = `Sesión iniciada como <strong>${clienteActual.nombre_completo}</strong> (${clienteActual.email}) · 10% OFF aplicado`;
    } else if (checkoutData.isGuest) {
      loggedBanner.hidden = false;
      loggedBanner.innerHTML = `Comprando como invitada con <strong>${checkoutData.guestEmail}</strong>`;
    } else {
      loggedBanner.hidden = true;
    }
  }

  const shipName = document.getElementById('ship-name');
  const shipPhone = document.getElementById('ship-phone');
  const shipCp = document.getElementById('ship-cp');
  const shipCity = document.getElementById('ship-city');
  const shipAddress = document.getElementById('ship-address');

  if (shipName && !shipName.value) shipName.value = checkoutData.name || '';
  if (shipPhone && !shipPhone.value) shipPhone.value = checkoutData.phone || '';
  if (shipCp && !shipCp.value) shipCp.value = checkoutData.cp || '';
  if (shipCity && !shipCity.value) shipCity.value = checkoutData.city || '';
  if (shipAddress && !shipAddress.value) shipAddress.value = checkoutData.address || '';

  // Si ya hay CP cargado, cotizar de una vez
  if (shipCp && shipCp.value.trim().length >= 4) {
    cotizarEnvioCheckout(shipCp.value.trim());
  }
}

// Cotización en checkout para Correo Argentino
async function cotizarEnvioCheckout(cp) {
  const optionsList = document.getElementById('shipping-options-container');
  if (!optionsList) return;

  const total = cart.reduce((sum, item) => sum + (Number(item.price) * Number(item.qty)), 0);
  const isFree = total >= 80000;

  try {
    const data = await fetchShippingQuote(cp);
    let optionsHtml = `
      <label class="shipping-choice-card ${checkoutData.shippingMethod.includes('San Andrés de Giles') ? 'active' : ''}">
        <input type="radio" name="checkout-shipping-method" value="retiro" ${checkoutData.shippingMethod.includes('San Andrés de Giles') ? 'checked' : ''} />
        <div class="shipping-choice-info">
          <strong>Retiro GRATIS en San Andrés de Giles</strong>
          <span>Local Aromoda · Coordinación inmediata por WhatsApp</span>
        </div>
        <span class="shipping-choice-price">GRATIS</span>
      </label>
    `;

    data.opciones.forEach(o => {
      const optPrice = isFree ? 0 : Number(o.precio);
      const isSel = checkoutData.shippingMethod === o.nombre;
      optionsHtml += `
        <label class="shipping-choice-card ${isSel ? 'active' : ''}">
          <input type="radio" name="checkout-shipping-method" value="${o.id}" data-name="${o.nombre}" data-price="${optPrice}" ${isSel ? 'checked' : ''} />
          <div class="shipping-choice-info">
            <strong>${o.nombre}</strong>
            <span>Correo Argentino ${plazoText(o) ? `· ${plazoText(o)}` : ''}</span>
          </div>
          <span class="shipping-choice-price">${optPrice === 0 ? 'GRATIS' : '$' + formatNumber(optPrice)}</span>
        </label>
      `;
    });

    optionsList.innerHTML = optionsHtml;
    attachShippingRadioEvents(data.opciones, isFree);
  } catch (err) {
    // Si falla la API de correo, mantener la opción de retiro gratis
    optionsList.innerHTML = `
      <label class="shipping-choice-card active">
        <input type="radio" name="checkout-shipping-method" value="retiro" checked />
        <div class="shipping-choice-info">
          <strong>Retiro GRATIS en San Andrés de Giles</strong>
          <span>Local Aromoda · Coordinación inmediata por WhatsApp</span>
        </div>
        <span class="shipping-choice-price">GRATIS</span>
      </label>
    `;
    attachShippingRadioEvents([], isFree);
  }
}

function attachShippingRadioEvents(apiOptions, isFree) {
  const optionsList = document.getElementById('shipping-options-container');
  if (!optionsList) return;

  optionsList.querySelectorAll('.shipping-choice-card').forEach(card => {
    card.addEventListener('click', () => {
      optionsList.querySelectorAll('.shipping-choice-card').forEach(c => c.classList.remove('active'));
      card.classList.add('active');
      const radio = card.querySelector('input[type="radio"]');
      if (radio) {
        radio.checked = true;
        if (radio.value === 'retiro') {
          checkoutData.shippingMethod = 'Retiro GRATIS en San Andrés de Giles';
          checkoutData.shippingCost = 0;
        } else {
          checkoutData.shippingMethod = radio.dataset.name || 'Correo Argentino';
          checkoutData.shippingCost = isFree ? 0 : Number(radio.dataset.price || 0);
        }
        renderCart();
      }
    });
  });
}

// Botón "Cotizar" en Step 2
const btnCalcShipCheckout = document.getElementById('btn-calc-ship-checkout');
if (btnCalcShipCheckout) {
  btnCalcShipCheckout.addEventListener('click', () => {
    const cp = document.getElementById('ship-cp')?.value.trim();
    if (cp) cotizarEnvioCheckout(cp);
  });
}

// Botón volver de Paso 2
const btnStep2Back = document.getElementById('btn-step2-back');
if (btnStep2Back) {
  btnStep2Back.addEventListener('click', () => {
    if (clienteActual) {
      showFullCart();
    } else {
      setCheckoutStep(1);
    }
  });
}

// Formulario de Paso 2 ("CONTINUAR AL PAGO")
const shippingAddressForm = document.getElementById('shipping-address-form');
if (shippingAddressForm) {
  shippingAddressForm.addEventListener('submit', e => {
    e.preventDefault();
    const step2Error = document.getElementById('checkout-step2-error');
    if (step2Error) step2Error.textContent = '';

    const name = document.getElementById('ship-name')?.value.trim();
    const phone = document.getElementById('ship-phone')?.value.trim();
    const cp = document.getElementById('ship-cp')?.value.trim();
    const city = document.getElementById('ship-city')?.value.trim();
    const address = document.getElementById('ship-address')?.value.trim();

    if (!name || !phone || !cp || !city || !address) {
      if (step2Error) step2Error.textContent = 'Por favor completá todos los datos obligatorios de envío.';
      return;
    }

    checkoutData.name = name;
    checkoutData.phone = phone;
    checkoutData.cp = cp;
    checkoutData.city = city;
    checkoutData.address = address;

    setCheckoutStep(3);
  });
}

// PASO 3: SELECCIÓN DE MÉTODO DE PAGO
function initCheckoutStep3() {
  document.querySelectorAll('.payment-choice-card').forEach(card => {
    card.addEventListener('click', () => {
      document.querySelectorAll('.payment-choice-card').forEach(c => c.classList.remove('active'));
      card.classList.add('active');
      const radio = card.querySelector('input[type="radio"]');
      if (radio) radio.checked = true;

      checkoutData.paymentMethod = card.dataset.method || 'transferencia';
      renderCart();
    });
  });
}

const btnStep3Back = document.getElementById('btn-step3-back');
if (btnStep3Back) {
  btnStep3Back.addEventListener('click', () => {
    setCheckoutStep(2);
  });
}

// CONFIRMAR PEDIDO (PASO 3 -> PASO 4)
const btnConfirmOrder = document.getElementById('btn-confirm-order');
if (btnConfirmOrder) {
  btnConfirmOrder.addEventListener('click', async () => {
    const step3Error = document.getElementById('checkout-step3-error');
    if (step3Error) step3Error.textContent = '';

    btnConfirmOrder.disabled = true;
    btnConfirmOrder.textContent = 'PROCESANDO PEDIDO...';

    const total = cart.reduce((sum, item) => sum + (Number(item.price) * Number(item.qty)), 0);
    const descuento = getDescuentoTotal(total);

    let pedidoId = null;
    try {
      const res = await fetch('/api/pedidos/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: getCsrfHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({
          items: cart.map(i => ({ id: i.id, name: i.name, size: i.size, color: i.color, qty: i.qty })),
          cupon: appliedCoupon ? appliedCoupon.code : '',
          usa_descuento: descuento > 0,
          costo_envio: checkoutData.shippingCost || 0,
          metodo_envio: `${checkoutData.shippingMethod} (${checkoutData.paymentMethod.toUpperCase()})`,
          codigo_postal_envio: checkoutData.cp || (clienteActual ? clienteActual.codigo_postal : '')
        })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || data.status !== 'ok') {
        if (step3Error) {
          step3Error.textContent = data.message || 'No se pudo procesar el pedido. Verificá el stock disponible.';
        }
        btnConfirmOrder.disabled = false;
        btnConfirmOrder.textContent = 'CONFIRMAR PEDIDO';
        fetchProducts();
        return;
      }

      pedidoId = data.pedido_id;
      if (typeof data.total === 'number') {
        checkoutData.totalFinal = data.total;
      }
      if (descuento > 0 && clienteActual && !appliedCoupon) {
        clienteActual.descuento_primera_compra_disponible = false;
      }
      appliedCoupon = null;
      refreshClienteSesion();
      fetchProducts();
    } catch (err) {
      if (step3Error) {
        step3Error.textContent = 'Error de conexión con el servidor. No se registró el pedido; intentá nuevamente.';
      }
      btnConfirmOrder.disabled = false;
      btnConfirmOrder.textContent = 'CONFIRMAR PEDIDO';
      return;
    }

    checkoutData.orderId = pedidoId;

    // Guardar pedido en objeto e historial local
    checkoutData.lastOrder = {
      id: pedidoId,
      fecha: new Date().toLocaleDateString('es-AR'),
      items: [...cart],
      name: checkoutData.name,
      email: checkoutData.email || (clienteActual ? clienteActual.email : ''),
      phone: checkoutData.phone,
      address: checkoutData.address,
      city: checkoutData.city,
      cp: checkoutData.cp,
      shippingMethod: checkoutData.shippingMethod,
      shippingCost: checkoutData.shippingCost,
      paymentMethod: checkoutData.paymentMethod,
      total: checkoutData.totalFinal
    };

    try {
      localStorage.setItem('aromoda_last_order', JSON.stringify(checkoutData.lastOrder));
    } catch (e) { /* noop */ }

    // Vaciar carrito tras la confirmación exitosa
    cart.length = 0;
    saveCart();

    btnConfirmOrder.disabled = false;
    btnConfirmOrder.textContent = 'CONFIRMAR PEDIDO';

    setCheckoutStep(4);
  });
}

// PASO 4: CONFIRMACIÓN Y COMPROBANTE WHATSAPP
function initCheckoutStep4() {
  const confOrderId = document.getElementById('conf-order-id');
  const confSummaryContent = document.getElementById('conf-order-summary-content');
  const confWhatsappBtn = document.getElementById('conf-whatsapp-btn');
  const order = checkoutData.lastOrder;

  if (confOrderId && order) {
    confOrderId.textContent = `#AM-${order.id}`;
  }

  if (confSummaryContent && order) {
    const payText = order.paymentMethod === 'transferencia'
      ? 'Transferencia Bancaria (10% OFF extra)'
      : (order.paymentMethod === 'tarjeta' ? 'Tarjeta de Crédito / Débito (3 y 6 cuotas)' : 'Efectivo al retirar');

    confSummaryContent.innerHTML = `
      <p style="margin-bottom:8px;"><strong>Clienta:</strong> ${order.name} (${order.email}) · Tel: ${order.phone}</p>
      <p style="margin-bottom:8px;"><strong>Entrega:</strong> ${order.shippingMethod} — ${order.address}, ${order.city} (CP ${order.cp})</p>
      <p style="margin-bottom:12px;"><strong>Forma de pago:</strong> ${payText}</p>
      <div style="border-top:1px solid #ddd; padding-top:10px; margin-top:10px;">
        <strong style="display:block; margin-bottom:6px;">Prendas incluidas:</strong>
        <ul style="list-style:none; padding-left:0; margin:0 0 10px 0;">
          ${order.items.map(i => `<li style="margin-bottom:4px;">· <strong>${i.name}</strong> | Talle: ${i.size} | Color: ${i.color || 'Único'} | Cant: ${i.qty} — $${formatNumber(i.price * i.qty)}</li>`).join('')}
        </ul>
        <strong style="font-size:1.05rem; color:#111;">TOTAL ABONADO / A COORDINAR: $${formatNumber(order.total)}</strong>
      </div>
    `;

    // Armar mensaje directo para WhatsApp oficial de Aromoda
    let waMsg = `¡Hola AROMODA! Acabo de registrar mi compra #AM-${order.id} en la tienda online:\n\n`;
    waMsg += `👤 CLIENTA: ${order.name}\n`;
    waMsg += `📧 EMAIL: ${order.email}\n`;
    waMsg += `📱 TELÉFONO: ${order.phone}\n\n`;
    waMsg += `📦 MÉTODO DE ENVÍO: ${order.shippingMethod}\n`;
    waMsg += `📍 DESTINO: ${order.address}, ${order.city} (CP ${order.cp})\n\n`;
    waMsg += `💳 MEDIO DE PAGO: ${payText}\n\n`;
    waMsg += `🛍️ PRENDAS SOLICITADAS:\n`;
    order.items.forEach(i => {
      waMsg += ` - ${i.name} (Talle: ${i.size}, Color: ${i.color || 'Único'}, Cant: ${i.qty}) -> $${formatNumber(i.price * i.qty)}\n`;
    });
    waMsg += `\nTOTAL FINAL: $${formatNumber(order.total)}\n\n`;
    waMsg += `Te envío este mensaje para coordinar el pago y el envío. ¡Muchas gracias!`;

    if (confWhatsappBtn) {
      confWhatsappBtn.href = `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(waMsg)}`;
    }
  }
}

// Botones para volver a la tienda desde carrito o confirmación
document.querySelectorAll('[data-back-to-store]').forEach(btn => {
  btn.addEventListener('click', e => {
    e.preventDefault();
    restoreCatalogView();
  });
});

const btnConfBackToHome = document.getElementById('btn-conf-back-to-home');
if (btnConfBackToHome) {
  btnConfBackToHome.addEventListener('click', e => {
    e.preventDefault();
    restoreCatalogView();
  });
}

function addModalProductToCart() {
  if (!modalProduct) return false;
  const totalStock = Math.max(0, Number(modalProduct.stock || 0));
  const remaining = Math.max(0, totalStock - getCartQtyForProduct(modalProduct.id));
  if (remaining <= 0) {
    syncModalStockUI(true);
    return false;
  }

  const requested = parseInt(modalQuantity?.value || '1', 10) || 1;
  const qty = Math.min(Math.max(1, requested), remaining);
  const key = `${modalProduct.id}-${selectedSize}-${selectedColor}`;

  const existing = cart.find(item => item.key === key);
  if (existing) {
    existing.qty += qty;
    existing.stock = totalStock;
  } else {
    cart.push({
      key: key,
      id: modalProduct.id,
      name: modalProduct.name,
      size: selectedSize,
      color: selectedColor,
      price: Number(modalProduct.price),
      qty: qty,
      stock: totalStock,
      image: modalProduct.images[0]
    });
  }
  cartOverflowNoticeProductId = null;
  if (modalQuantity) modalQuantity.value = 1;
  saveCart();
  openCart();
  return true;
}

// Agregar al carrito
if (addToCartBtn) {
  addToCartBtn.addEventListener('click', () => {
    addModalProductToCart();
  });
}

// Comprar ahora
if (buyNowBtn) {
  buyNowBtn.addEventListener('click', () => {
    addModalProductToCart();
  });
}

// Compartir prenda por WhatsApp ("¿Y si se lo pedís a alguien?")
if (btnShareWhatsapp) {
  btnShareWhatsapp.addEventListener('click', () => {
    if (!modalProduct) return;
    const productName = modalProduct.name || (modalTitle ? modalTitle.textContent.trim() : 'esta prenda');

    // Talle y color seleccionados (si aplica)
    const specs = [];
    if (selectedSize && selectedSize !== 'Unico') specs.push(`Talle ${selectedSize}`);
    if (selectedColor && selectedColor !== 'Unico') specs.push(`Color ${selectedColor}`);
    const specsText = specs.length > 0 ? ` (${specs.join(', ')})` : '';

    // URL completa con ancla para abrir directamente el producto
    const baseHref = window.location.href.split('#')[0];
    const shareUrl = `${baseHref}#producto-${modalProduct.id}`;

    const message = `¡Hola! Estuve viendo esta prenda en Aromoda y me encantó: ${productName}${specsText}. ¿Me la regalás? 🥺 Mirala acá: ${shareUrl}`;
    const whatsappApiUrl = `https://api.whatsapp.com/send?text=${encodeURIComponent(message)}`;

    window.open(whatsappApiUrl, '_blank', 'noopener,noreferrer');
  });
}

// === CLUB AROMODA: LÓGICA Y AUTENTICACIÓN ===
function calcularEdadFront(fechaStr) {
  if (!fechaStr) return null;
  const hoy = new Date();
  const cumple = new Date(fechaStr + 'T00:00:00');
  if (isNaN(cumple.getTime())) return null;
  let edad = hoy.getFullYear() - cumple.getFullYear();
  const m = hoy.getMonth() - cumple.getMonth();
  if (m < 0 || (m === 0 && hoy.getDate() < cumple.getDate())) {
    edad--;
  }
  return edad >= 0 && edad <= 120 ? edad : null;
}

function updateClubUI() {
  if (!accountButtonLabel) return;
  if (clienteActual) {
    const primerNombre = (clienteActual.nombre_completo || '').trim().split(' ')[0] || 'Mi Cuenta';
    accountButtonLabel.textContent = primerNombre;
    if (accountButton) accountButton.title = `Cuenta de ${clienteActual.nombre_completo}`;
    if (modalCP && !modalCP.value && clienteActual.codigo_postal) {
      modalCP.value = clienteActual.codigo_postal;
    }
  } else {
    accountButtonLabel.textContent = 'Ingresar';
    if (accountButton) accountButton.title = 'Club Aromoda / Iniciar Sesión';
  }
}

function renderAccountView() {
  if (!clienteActual) return;
  if (accountName) accountName.textContent = `¡Hola, ${clienteActual.nombre_completo}!`;
  if (accountEmail) accountEmail.textContent = clienteActual.email;
  if (accountBirthday) accountBirthday.textContent = clienteActual.fecha_cumpleanos_texto || clienteActual.fecha_cumpleanos;
  if (accountAge) accountAge.textContent = `${clienteActual.edad} años`;
  if (accountCp) accountCp.textContent = clienteActual.codigo_postal;

  if (accountBenefit) {
    if (clienteActual.descuento_primera_compra_disponible) {
      accountBenefit.className = 'club-benefit active';
      accountBenefit.innerHTML = `<strong>✨ 10% OFF activo</strong> en tu primera compra. ¡Se aplica automáticamente en tu carrito!`;
    } else {
      accountBenefit.className = 'club-benefit used';
      accountBenefit.innerHTML = `<strong>✔ 10% OFF utilizado</strong> en una compra previa. ¡Gracias por elegir Aromoda!`;
    }
  }

  if (accountOrders) {
    const pedidos = clienteActual.pedidos || [];
    if (pedidos.length === 0) {
      accountOrders.innerHTML = `<p class="club-orders-empty">Aún no realizaste ningún pedido. ¡Tus compras realizadas aparecerán aquí!</p>`;
    } else {
      accountOrders.innerHTML = pedidos.map(p => `
        <div class="club-order-card">
          <div class="club-order-header">
            <strong>Pedido #${p.id}</strong>
            <span class="club-order-date">${p.fecha}</span>
            <span class="club-order-status status-${(p.estado || '').toLowerCase().replace(/[^a-z0-9]/g, '-')}">${p.estado}</span>
          </div>
          <p class="club-order-items">${p.resumen || (p.items || []).map(i => `${i.qty}x ${i.name}`).join(', ')}</p>
          <div class="club-order-footer">
            ${p.descuento > 0 ? `<span class="club-order-disc">10% OFF: -$${formatNumber(p.descuento)}</span>` : ''}
            <strong class="club-order-total">Total: $${formatNumber(p.total)}</strong>
          </div>
        </div>
      `).join('');
    }
  }
}

function openClubModal(tab = 'registro') {
  if (!newsletterPopup) return;
  if (newsletterMsg) newsletterMsg.textContent = '';

  if (clienteActual) {
    if (clubAuthView) clubAuthView.hidden = true;
    if (clubAccountView) clubAccountView.hidden = false;
    renderAccountView();
  } else {
    if (clubAuthView) clubAuthView.hidden = false;
    if (clubAccountView) clubAccountView.hidden = true;
    switchClubTab(tab);
  }
  newsletterPopup.classList.remove('hidden');
}

function switchClubTab(tab) {
  clubTabs.forEach(t => t.classList.toggle('active', t.dataset.clubTab === tab));
  if (clubRegisterForm) clubRegisterForm.hidden = tab !== 'registro';
  if (clubLoginForm) clubLoginForm.hidden = tab !== 'login';
  if (newsletterMsg) newsletterMsg.textContent = '';
}

async function refreshClienteSesion() {
  try {
    const res = await fetch('/api/auth/perfil/', { credentials: 'same-origin' });
    const data = await res.json();
    if (res.ok && data.status === 'ok' && data.autenticado) {
      clienteActual = data.cliente;
    } else {
      clienteActual = null;
    }
  } catch (err) {
    clienteActual = null;
  }
  updateClubUI();
  renderCart();
}

if (accountButton) {
  accountButton.addEventListener('click', () => {
    openClubModal(clienteActual ? 'cuenta' : 'registro');
  });
}

clubTabs.forEach(tabBtn => {
  tabBtn.addEventListener('click', () => {
    switchClubTab(tabBtn.dataset.clubTab);
  });
});

if (regCumple && regEdad) {
  regCumple.addEventListener('input', () => {
    const edad = calcularEdadFront(regCumple.value);
    if (edad !== null) {
      regEdad.textContent = `Edad calculada: ${edad} años`;
      regEdad.hidden = false;
    } else {
      regEdad.hidden = true;
    }
  });
}

if (clubRegisterForm) {
  clubRegisterForm.addEventListener('submit', async e => {
    e.preventDefault();
    if (newsletterMsg) newsletterMsg.textContent = '';

    const nombre = regNombre.value.trim();
    const email = regEmail.value.trim();
    const password = regPassword.value;
    const telefono = regTelefono ? regTelefono.value.trim() : '';
    const cumple = regCumple ? regCumple.value : '';
    const cp = regCp ? regCp.value.trim() : '';

    if (!nombre || !email || !password || !cumple || !cp) {
      if (newsletterMsg) {
        newsletterMsg.textContent = 'Por favor completá todos los campos obligatorios.';
        newsletterMsg.style.color = '#b33939';
      }
      return;
    }

    try {
      const res = await fetch('/api/auth/registro/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: getCsrfHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({
          nombre: nombre,
          email: email,
          password: password,
          telefono: telefono,
          fecha_cumpleanos: cumple,
          codigo_postal: cp
        })
      });
      const data = await res.json();
      if (!res.ok || data.status !== 'ok') {
        throw new Error(data.message || 'Error al registrarte');
      }

      clienteActual = data.cliente;
      updateClubUI();
      renderCart();
      if (newsletterMsg) {
        newsletterMsg.textContent = '¡Bienvenida al Club Aromoda! Tenés 10% OFF en tu primera compra.';
        newsletterMsg.style.color = '#1e7e34';
      }
      setTimeout(() => {
        openClubModal('cuenta');
      }, 1000);
    } catch (err) {
      if (newsletterMsg) {
        newsletterMsg.textContent = err.message || 'Hubo un error al registrar tu cuenta.';
        newsletterMsg.style.color = '#b33939';
      }
    }
  });
}

if (clubLoginForm) {
  clubLoginForm.addEventListener('submit', async e => {
    e.preventDefault();
    if (newsletterMsg) newsletterMsg.textContent = '';

    const email = loginEmail.value.trim();
    const password = loginPassword.value;

    if (!email || !password) {
      if (newsletterMsg) {
        newsletterMsg.textContent = 'Ingresá tu email y contraseña.';
        newsletterMsg.style.color = '#b33939';
      }
      return;
    }

    try {
      const res = await fetch('/api/auth/login/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: getCsrfHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ email: email, password: password })
      });
      const data = await res.json();
      if (!res.ok || data.status !== 'ok') {
        throw new Error(data.message || 'Email o contraseña incorrectos');
      }

      clienteActual = data.cliente;
      updateClubUI();
      renderCart();
      if (newsletterMsg) {
        newsletterMsg.textContent = `¡Hola de nuevo, ${clienteActual.nombre_completo}!`;
        newsletterMsg.style.color = '#1e7e34';
      }
      setTimeout(() => {
        openClubModal('cuenta');
      }, 700);
    } catch (err) {
      if (newsletterMsg) {
        newsletterMsg.textContent = err.message || 'Error al iniciar sesión.';
        newsletterMsg.style.color = '#b33939';
      }
    }
  });
}

if (accountLogoutBtn) {
  accountLogoutBtn.addEventListener('click', async () => {
    try {
      await fetch('/api/auth/logout/', {
        method: 'POST',
        credentials: 'same-origin',
        headers: getCsrfHeaders()
      });
    } catch (err) { /* noop */ }
    clienteActual = null;
    updateClubUI();
    renderCart();
    openClubModal('login');
  });
}

let newsletterShown = false;
window.addEventListener('load', () => {
  if (!newsletterShown) {
    setTimeout(() => {
      const enVistaProducto = document.body.classList.contains('product-view-active') ||
        window.location.hash.startsWith('#producto-');
      // Si la clienta no inició sesión ni vino directo a ver una prenda, mostrar invitación al club
      if (newsletterPopup && !clienteActual && !enVistaProducto) {
        openClubModal('registro');
      }
      newsletterShown = true;
    }, 4500);
  }
});

if (newsletterClose) {
  newsletterClose.addEventListener('click', () => {
    if (newsletterPopup) newsletterPopup.classList.add('hidden');
  });
}

// === PAGINA INSTITUCIONAL AISLADA (footer) ===
function scrollToTopInstant(y = 0) {
  // Sin animacion para que la vista nueva arranque arriba de todo
  const root = document.documentElement;
  const prev = root.style.scrollBehavior;
  root.style.scrollBehavior = 'auto';
  window.scrollTo(0, y);
  root.style.scrollBehavior = prev;
}

function showInfoPage(key, pushHistory = true) {
  if (!infoPageView || !INFO_PAGE_KEYS.includes(key)) return;

  closeCart();
  hideProductView(false, false);
  if (newsletterPopup) newsletterPopup.classList.add('hidden');

  infoArticles.forEach(article => {
    const isTarget = article.dataset.info === key;
    article.hidden = !isTarget;
    article.classList.toggle('hidden', !isTarget);
    if (isTarget) {
      article.removeAttribute('hidden');
    } else {
      article.setAttribute('hidden', '');
    }
  });

  document.body.classList.remove('product-view-active');
  document.body.classList.add('info-view-active');
  infoPageView.hidden = false;
  infoPageView.removeAttribute('hidden');
  infoPageView.classList.remove('hidden');
  scrollToTopInstant();

  if (pushHistory) {
    try { history.pushState({ infoPage: key }, '', `#${key}`); } catch (err) { /* noop */ }
  }
}

function hideInfoPage(updateUrl = true) {
  if (!infoPageView) return;
  const wasActive = document.body.classList.contains('info-view-active');
  document.body.classList.remove('info-view-active');
  infoPageView.hidden = true;
  infoPageView.setAttribute('hidden', '');
  infoPageView.classList.add('hidden');
  infoArticles.forEach(article => {
    article.hidden = true;
    article.setAttribute('hidden', '');
    article.classList.add('hidden');
  });

  if (updateUrl && wasActive) {
    try { history.replaceState(null, '', window.location.pathname + window.location.search); } catch (err) { /* noop */ }
  }
  scrollToTopInstant();
}

// CLASIFICACIÓN Y DETECCIÓN AUTOMÁTICA POR ZONA CORPORAL (GUÍA DE TALLES)
function detectProductBodyZone(product) {
  if (!product) {
    const titleEl = document.getElementById('modal-title');
    const titleText = (titleEl ? titleEl.textContent : '').toLowerCase();
    if (titleText) {
      product = { name: titleText, cat: '' };
    } else {
      return 'superior';
    }
  }

  const name = String(product.name || '').toLowerCase();
  const cat = String(product.cat || '').toLowerCase();
  const combined = `${name} ${cat}`;

  // Términos para Parte Inferior (pantalones, shorts, polleras, calzas, jeans, bermudas, etc.)
  const lowerTerms = [
    'pantalon', 'pantalón', 'pantalones', 'short', 'shorts',
    'pollera', 'polleras', 'falda', 'faldas', 'calza', 'calzas',
    'jean', 'jeans', 'bermuda', 'bermudas', 'palazzo', 'jogging', 'pant'
  ];

  for (const term of lowerTerms) {
    if (combined.includes(term)) {
      return 'inferior';
    }
  }

  // Por defecto: Parte Superior (vestidos, remeras, tops, musculosas, buzos, camisas, camperas)
  return 'superior';
}

function switchSizeGuideTab(zone) {
  const tabs = document.querySelectorAll('.size-guide-tab');
  const panels = document.querySelectorAll('.size-guide-panel');
  if (!tabs.length || !panels.length) return;

  const targetZone = zone === 'inferior' ? 'inferior' : 'superior';

  tabs.forEach(tab => {
    const isTarget = tab.dataset.zone === targetZone;
    tab.classList.toggle('active', isTarget);
    tab.setAttribute('aria-selected', isTarget ? 'true' : 'false');
  });

  panels.forEach(panel => {
    const isTarget = panel.dataset.zone === targetZone;
    panel.classList.toggle('active', isTarget);
    panel.hidden = !isTarget;
    if (isTarget) {
      panel.removeAttribute('hidden');
    } else {
      panel.setAttribute('hidden', '');
    }
  });
}

// Clic interactivo en las pestañas de Guía de Talles
document.addEventListener('click', e => {
  const tab = e.target.closest('.size-guide-tab');
  if (tab && tab.dataset.zone) {
    e.preventDefault();
    switchSizeGuideTab(tab.dataset.zone);
  }
});

// Enlaces institucionales (footer y guía de talles en detalle de producto) -> vista aislada
document.querySelectorAll('[data-info-link], .size-guide-link').forEach(link => {
  link.addEventListener('click', e => {
    e.preventDefault();
    const key = link.dataset.infoLink || 'guia-talle';

    // Detección automática de zona corporal según la prenda abierta antes de cerrar el modal
    let detectedZone = 'superior';
    if (key === 'guia-talle') {
      detectedZone = detectProductBodyZone(modalProduct);
    }

    hideProductView(false, false);
    showInfoPage(key);

    if (key === 'guia-talle') {
      switchSizeGuideTab(detectedZone);
    }

    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
});

// Botones "Volver a la tienda" y logos (header/footer) -> restaurar tienda
document.querySelectorAll('[data-info-back]').forEach(btn => {
  btn.addEventListener('click', e => {
    e.preventDefault();
    hideInfoPage();
  });
});

document.querySelectorAll('.site-header .logo, .site-header .site-title a, .logo-footer').forEach(el => {
  el.addEventListener('click', e => {
    if (document.body.classList.contains('cart-view-active') || document.body.classList.contains('checkout-view-active')) {
      e.preventDefault();
      restoreCatalogView();
    } else if (document.body.classList.contains('info-view-active')) {
      e.preventDefault();
      hideInfoPage();
    } else if (document.body.classList.contains('product-view-active')) {
      e.preventDefault();
      hideProductView(true, false);
    }
  });
});

// Si el usuario busca una prenda desde la vista institucional, de producto o carrito/checkout, volver al catalogo
if (searchInput) {
  searchInput.addEventListener('input', () => {
    if (document.body.classList.contains('cart-view-active') || document.body.classList.contains('checkout-view-active')) restoreCatalogView();
    if (document.body.classList.contains('info-view-active')) hideInfoPage();
    if (document.body.classList.contains('product-view-active')) hideProductView(true, false);
  });
}

// Boton "atras" del navegador y enlaces directos (#guia-talle, #carrito, etc.)
window.addEventListener('popstate', e => {
  const state = e.state || {};
  if (state.cartView) {
    showFullCart(false);
  } else if (state.checkoutStep) {
    showCheckout(state.checkoutStep, false);
  } else if (state.infoPage) {
    showInfoPage(state.infoPage, false);
    if (state.infoPage === 'guia-talle') switchSizeGuideTab('superior');
  } else if (state.productId) {
    hideInfoPage(false);
    hideFullCart();
    hideCheckout();
    openModalProduct(state.productId, false);
  } else {
    restoreCatalogView();
  }
});

function openInfoPageFromHash() {
  const key = window.location.hash.replace('#', '');
  if (key === 'carrito') {
    showFullCart(false);
  } else if (key.startsWith('checkout')) {
    const s = parseInt(key.replace('checkout-paso-', '') || '1', 10) || 1;
    showCheckout(s, false);
  } else if (INFO_PAGE_KEYS.includes(key)) {
    showInfoPage(key, false);
    if (key === 'guia-talle') switchSizeGuideTab('superior');
  } else if (key.startsWith('producto-')) {
    const pId = Number(key.replace('producto-', ''));
    if (pId && products.length > 0) openModalProduct(pId, false);
  }
}

window.addEventListener('hashchange', openInfoPageFromHash);

document.querySelectorAll('.modal-close, .modal-backdrop').forEach(el => {
  el.addEventListener('click', () => {
    if (newsletterPopup) newsletterPopup.classList.add('hidden');
  });
});

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') {
    if (newsletterPopup) newsletterPopup.classList.add('hidden');
    if (aiChatWindow && !aiChatWindow.hidden) {
      aiChatWindow.hidden = true;
      if (aiChatToggle) aiChatToggle.setAttribute('aria-expanded', 'false');
    }
    closeCart();
  }
});

// HERO BACKGROUND SLIDESHOW
const heroBg = document.querySelector('.hero-bg');
const heroImages = [
  'https://i.postimg.cc/6QqmqFpG/of.jpg',
  'https://i.postimg.cc/6pPJnFp3/hoy7.jpg',
  'https://i.postimg.cc/WzTQsvXX/e3bc7f60-c25e-4b18-bf00-feb454af5ab9.jpg'
];
let heroIndex = 0;
function changeHeroImage() {
  if (!heroBg) return;
  heroBg.style.backgroundImage = `url(${heroImages[heroIndex]})`;
  heroIndex = (heroIndex + 1) % heroImages.length;
}
changeHeroImage();
setInterval(changeHeroImage, 4000);

// ==============================================================
// AGENTE DE IA · ASISTENTE AROMODA (CHAT FLOTANTE)
// ==============================================================
const aiChatToggle = document.getElementById('ai-chat-toggle');
const aiChatWindow = document.getElementById('ai-chat-window');
const aiChatClose = document.getElementById('ai-chat-close');
const aiChatMessages = document.getElementById('ai-chat-messages');
const aiChatForm = document.getElementById('ai-chat-form');
const aiChatInput = document.getElementById('ai-chat-input');
const aiChatSend = document.getElementById('ai-chat-send');
const aiTypingIndicator = document.getElementById('ai-typing-indicator');

let aiChatHistory = [];
let isAiThinking = false;

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function formatAiText(raw) {
  if (!raw) return '';
  // Eliminar cualquier etiqueta HTML cruda y cualquier marcador [[VER:...]] residual
  let clean = String(raw).replace(/<[^>]*>/g, '');
  clean = clean.replace(/[ \t]*\[\[VER:\s*([^\]]+)\]\]/gi, '');
  // Convertir negritas markdown **texto** a <strong>texto</strong>
  clean = clean.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  // Convertir saltos de línea a <br>
  clean = clean.replace(/\n{2,}/g, '<br><br>').replace(/\n/g, '<br>');
  return clean.trim();
}

// Función global para abrir producto en modal/detalle desde las sugerencias del chat
window.abrirProductoDesdeChat = function (identificador) {
  if (!identificador) return;
  const target = String(identificador).trim().toLowerCase();
  let found = null;

  // 1. Búsqueda directa por ID si se pasa un número
  const numId = Number(identificador);
  if (!isNaN(numId) && numId > 0 && Array.isArray(products)) {
    found = products.find(p => p.id === numId);
  }

  // 2. Búsqueda por coincidencia exacta o parcial de nombre en array products
  if (!found && Array.isArray(products)) {
    found = products.find(p => (p.name || '').trim().toLowerCase() === target) ||
      products.find(p => {
        const pNom = (p.name || '').trim().toLowerCase();
        return pNom && (pNom.includes(target) || target.includes(pNom));
      });
  }

  // 3. Búsqueda en tarjetas del DOM como respaldo
  if (!found) {
    const cards = document.querySelectorAll('.product-card');
    for (const card of cards) {
      const titleEl = card.querySelector('.product-title-ref, .product-title, h3');
      const titleText = titleEl ? titleEl.textContent.trim().toLowerCase() : '';
      if (titleText && (titleText === target || titleText.includes(target) || target.includes(titleText))) {
        const cardId = Number(card.dataset.id);
        if (cardId && Array.isArray(products)) {
          found = products.find(p => p.id === cardId) || { id: cardId };
          break;
        }
      }
    }
  }

  if (found && found.id) {
    // Si la pantalla es mobile, minimizar la ventana del chat para no tapar la foto
    if (window.innerWidth <= 768) {
      if (aiChatWindow) aiChatWindow.hidden = true;
      if (aiChatToggle) aiChatToggle.setAttribute('aria-expanded', 'false');
    }
    // Abrir vista/modal de detalle del producto
    openModalProduct(found.id, true);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
};

function createAiProductCards(productos) {
  if (!Array.isArray(productos) || productos.length === 0) return null;
  const listEl = document.createElement('div');
  listEl.className = 'ai-product-cards';

  productos.slice(0, 4).forEach(p => {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'ai-prod-card';
    card.setAttribute('aria-label', `Ver ${p.nombre || 'prenda'}`);

    const thumb = document.createElement('div');
    thumb.className = 'ai-prod-thumb';
    if (p.imagen) {
      const img = document.createElement('img');
      img.src = p.imagen;
      img.alt = p.nombre || 'Prenda AROMODA';
      img.loading = 'lazy';
      img.addEventListener('error', () => {
        thumb.innerHTML = '<span class="ai-prod-placeholder">AM</span>';
      });
      thumb.appendChild(img);
    } else {
      thumb.innerHTML = '<span class="ai-prod-placeholder">AM</span>';
    }

    const isOut = Number(p.stock) <= 0;
    const info = document.createElement('div');
    info.className = 'ai-prod-info';
    info.innerHTML = `
      <span class="ai-prod-name">${escapeHtml(p.nombre || '')}</span>
      <span class="ai-prod-meta">
        <span class="ai-prod-price">$${formatNumber(p.precio)}</span>
        ${isOut ? '<span class="ai-prod-soldout">Sin stock</span>' : ''}
      </span>
      <span class="ai-prod-cta">Ver prenda →</span>
    `;

    card.appendChild(thumb);
    card.appendChild(info);
    card.addEventListener('click', () => {
      window.abrirProductoDesdeChat(p.id || p.nombre);
    });
    listEl.appendChild(card);
  });

  return listEl;
}

function appendAiMessage(role, text, productos = []) {
  if (!aiChatMessages) return;
  const msgWrapper = document.createElement('div');
  msgWrapper.className = `ai-msg ai-msg--${role === 'user' ? 'user' : 'bot'}`;

  const bubble = document.createElement('div');
  bubble.className = 'ai-bubble';
  if (role === 'user') {
    bubble.textContent = text;
  } else {
    bubble.innerHTML = formatAiText(text);
  }

  msgWrapper.appendChild(bubble);
  if (role !== 'user') {
    const cardsEl = createAiProductCards(productos);
    if (cardsEl) msgWrapper.appendChild(cardsEl);
  }

  aiChatMessages.appendChild(msgWrapper);
  aiChatMessages.scrollTop = aiChatMessages.scrollHeight;
}

function getCatalogContext() {
  if (!Array.isArray(products) || !products.length) return [];
  return products.map(p => ({
    id: p.id,
    nombre: p.name || '',
    categoria: p.cat || '',
    precio: p.price || 0,
    talles: Array.isArray(p.sizes) ? p.sizes : (typeof p.sizes === 'string' ? p.sizes.split(',').map(s => s.trim()) : [p.sizes]),
    colores: Array.isArray(p.colors) ? p.colors : (typeof p.colors === 'string' ? p.colores.split(',').map(c => c.trim()) : [p.colors]),
    descripcion: p.description || ''
  }));
}

function getAiCurrentProduct() {
  if (modalProduct && productModal && !productModal.classList.contains('hidden') && productModal.style.display !== 'none') {
    return {
      nombre: modalProduct.name,
      categoria: modalProduct.cat,
      precio: modalProduct.price,
      talles: modalProduct.sizes,
      colores: modalProduct.colors,
      descripcion: modalProduct.description || '',
      talle_seleccionado: selectedSize || null,
      color_seleccionado: selectedColor || null
    };
  }
  return null;
}

async function sendAiMessage(userText) {
  const clean = String(userText || '').trim();
  if (!clean || isAiThinking) return;

  isAiThinking = true;
  if (aiChatInput) aiChatInput.value = '';
  if (aiChatSend) aiChatSend.disabled = true;

  // Extraer historial previo limpio antes de agregar el turno actual
  const historyToSend = aiChatHistory.slice(-10);

  appendAiMessage('user', clean);
  aiChatHistory.push({ role: 'user', text: clean });


  if (aiTypingIndicator) {
    aiTypingIndicator.hidden = false;
    if (aiChatMessages) aiChatMessages.scrollTop = aiChatMessages.scrollHeight;
  }

  try {
    const payload = {
      message: clean,
      history: historyToSend,
      catalog_context: getCatalogContext(),
      catalogo_resumen: getCatalogContext(),
      producto_actual: getAiCurrentProduct()
    };

    const res = await fetch('/api/chat/', {
      method: 'POST',
      credentials: 'same-origin',
      headers: getCsrfHeaders({
        'Content-Type': 'application/json'
      }),
      body: JSON.stringify(payload)
    });

    const data = await res.json().catch(() => ({}));
    const replyText = data.reply || data.message || 'No se pudo obtener una respuesta en este momento.';
    const replyProducts = Array.isArray(data.productos) ? data.productos : [];

    appendAiMessage('bot', replyText, replyProducts);
    aiChatHistory.push({ role: 'model', text: replyText });
  } catch (err) {
    console.error('ERROR GEMINI ASISTENTE:', err);
    appendAiMessage('bot', 'Dificultad de conexión temporal. Podés escribirnos a nuestro WhatsApp oficial: +54 9 2325 590916.');
  } finally {
    if (aiTypingIndicator) aiTypingIndicator.hidden = true;
    isAiThinking = false;
    if (aiChatSend) aiChatSend.disabled = false;
    if (aiChatInput) aiChatInput.focus();
    if (aiChatMessages) aiChatMessages.scrollTop = aiChatMessages.scrollHeight;
  }
}



function initAiChat() {
  if (aiChatToggle && aiChatWindow) {
    aiChatToggle.addEventListener('click', () => {
      const isHidden = aiChatWindow.hidden;
      aiChatWindow.hidden = !isHidden;
      aiChatToggle.setAttribute('aria-expanded', String(isHidden));
      if (isHidden) {
        if (aiChatInput) aiChatInput.focus();
        if (aiChatMessages) aiChatMessages.scrollTop = aiChatMessages.scrollHeight;
      }
    });
  }

  if (aiChatClose && aiChatWindow && aiChatToggle) {
    aiChatClose.addEventListener('click', () => {
      aiChatWindow.hidden = true;
      aiChatToggle.setAttribute('aria-expanded', 'false');
    });
  }

  if (aiChatForm) {
    aiChatForm.addEventListener('submit', (e) => {
      e.preventDefault();
      if (aiChatInput) sendAiMessage(aiChatInput.value);
    });
  }

  // Chips de consulta rápida
  const quickChips = document.querySelectorAll('.ai-chip');
  quickChips.forEach(chip => {
    chip.addEventListener('click', () => {
      const q = chip.getAttribute('data-query') || chip.textContent.trim();
      sendAiMessage(q);
    });
  });
}

// INICIALIZACION
fetchProducts();
refreshClienteSesion();
updateCartCount();
renderCart();
openInfoPageFromHash();
initAiChat();
