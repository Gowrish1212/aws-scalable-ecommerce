let authToken = localStorage.getItem("token") || "";
let currentUser = JSON.parse(localStorage.getItem("user") || "null");

function showToast(msg) {
  const toast = document.getElementById("toast");
  toast.textContent = msg;
  toast.classList.remove("hidden");
  setTimeout(() => toast.classList.add("hidden"), 3200);
}

function authHeaders() {
  return authToken
    ? { "Content-Type": "application/json", Authorization: `Bearer ${authToken}` }
    : { "Content-Type": "application/json" };
}

function updateNav() {
  const loggedIn = Boolean(authToken && currentUser);
  document.getElementById("nav-cart-btn").classList.toggle("hidden", !loggedIn);
  document.getElementById("nav-orders-btn").classList.toggle("hidden", !loggedIn);
  document.getElementById("nav-logout-btn").classList.toggle("hidden", !loggedIn);
  document.getElementById("nav-auth-btn").classList.toggle("hidden", loggedIn);
  document.getElementById("nav-admin-btn").classList.toggle(
    "hidden",
    !(loggedIn && currentUser.role === "admin")
  );
  document.getElementById("user-greeting").textContent = loggedIn
    ? `${currentUser.full_name} (${currentUser.role})`
    : "Guest Mode";
}

function showSection(name) {
  ["store", "cart", "orders", "auth", "admin"].forEach((sec) => {
    document.getElementById(`section-${sec}`).classList.toggle("hidden", sec !== name);
  });
  if (name === "store") loadProducts();
  if (name === "cart") loadCart();
  if (name === "orders") loadOrders();
  if (name === "admin") loadAdminProducts();
}

async function checkServerInstance() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    document.getElementById("server-instance").textContent = data.instance || "unknown";
  } catch {
    document.getElementById("server-instance").textContent = "offline";
  }
}

async function loadProducts() {
  const q = encodeURIComponent(document.getElementById("search-input").value.trim());
  const cat = encodeURIComponent(document.getElementById("category-filter").value);
  const res = await fetch(`/api/products?q=${q}&category=${cat}`);
  const data = await res.json();
  const grid = document.getElementById("products-grid");

  if (!data.products || data.products.length === 0) {
    grid.innerHTML = "<p class='muted'>No products found.</p>";
    return;
  }

  grid.innerHTML = data.products
    .map(
      (p) => `
      <div class="card">
        <img class="product-img" src="${p.image_url || "https://via.placeholder.com/400x250?text=No+Image"}" alt="${p.name}" />
        <span class="badge">${p.category}</span>
        <h3>${p.name}</h3>
        <p class="price">₹${Number(p.price).toFixed(2)}</p>
        <p class="muted">${p.stock > 0 ? `In stock: ${p.stock}` : "Out of stock"}</p>
        <div class="card-actions">
          <button class="btn-secondary" onclick="viewProduct(${p.id})">Details</button>
          <button class="btn-primary" ${p.stock < 1 ? "disabled" : ""} onclick="addToCart(${p.id})">Add to Cart</button>
        </div>
      </div>`
    )
    .join("");
}

async function viewProduct(id) {
  const res = await fetch(`/api/products/${id}`);
  const { product } = await res.json();
  if (!product) return;
  document.getElementById("modal-img").src = product.image_url || "https://via.placeholder.com/400x250?text=No+Image";
  document.getElementById("modal-title").textContent = product.name;
  document.getElementById("modal-category").textContent = product.category;
  document.getElementById("modal-desc").textContent = product.description || "No description provided.";
  document.getElementById("modal-price").textContent = `₹${Number(product.price).toFixed(2)}`;
  document.getElementById("modal-stock").textContent = `Available Stock: ${product.stock}`;
  document.getElementById("modal-add-btn").onclick = () => {
    addToCart(product.id);
    hideProductModal();
  };
  document.getElementById("product-modal").classList.remove("hidden");
}

function hideProductModal() {
  document.getElementById("product-modal").classList.add("hidden");
}
function closeModal() {
  hideProductModal();
}

async function handleLogin(e) {
  e.preventDefault();
  const res = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      email: document.getElementById("login-email").value,
      password: document.getElementById("login-password").value,
    }),
  });
  const data = await res.json();
  if (!res.ok) return showToast(data.error || "Login failed");

  authToken = data.token;
  currentUser = data.user;
  localStorage.setItem("token", authToken);
  localStorage.setItem("user", JSON.stringify(currentUser));
  updateNav();
  refreshCartCount();
  showToast("Welcome back!");
  showSection("store");
}

async function handleRegister(e) {
  e.preventDefault();
  const res = await fetch("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      full_name: document.getElementById("reg-name").value,
      email: document.getElementById("reg-email").value,
      password: document.getElementById("reg-password").value,
    }),
  });
  const data = await res.json();
  if (!res.ok) return showToast(data.error || "Registration failed");

  authToken = data.token;
  currentUser = data.user;
  localStorage.setItem("token", authToken);
  localStorage.setItem("user", JSON.stringify(currentUser));
  updateNav();
  showToast("Account created!");
  showSection("store");
}

function logout() {
  authToken = "";
  currentUser = null;
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  updateNav();
  showSection("store");
  showToast("Logged out");
}

async function refreshCartCount() {
  if (!authToken) return;
  const res = await fetch("/api/cart", { headers: authHeaders() });
  if (res.ok) {
    const data = await res.json();
    const count = data.items.reduce((sum, item) => sum + item.quantity, 0);
    document.getElementById("cart-count").textContent = count;
  }
}

async function addToCart(productId) {
  if (!authToken) {
    showToast("Please login first to add items");
    return showSection("auth");
  }
  const res = await fetch("/api/cart", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ product_id: productId, quantity: 1 }),
  });
  const data = await res.json();
  if (!res.ok) return showToast(data.error || "Failed to add item");
  refreshCartCount();
  showToast("Added to cart");
}

async function loadCart() {
  const res = await fetch("/api/cart", { headers: authHeaders() });
  const data = await res.json();
  const container = document.getElementById("cart-items");
  const checkoutBox = document.getElementById("checkout-box");

  if (!data.items || data.items.length === 0) {
    container.innerHTML = "<p class='muted'>Your cart is empty.</p>";
    checkoutBox.classList.add("hidden");
    return;
  }

  container.innerHTML = data.items
    .map(
      (item) => `
      <div class="row-item">
        <div>
          <strong>${item.name}</strong>
          <p class="muted">₹${Number(item.price).toFixed(2)} × ${item.quantity} = ₹${Number(item.subtotal).toFixed(2)}</p>
        </div>
        <button class="btn-danger" onclick="removeFromCart(${item.product_id})">Remove</button>
      </div>`
    )
    .join("");
  document.getElementById("cart-total").textContent = Number(data.total).toFixed(2);
  checkoutBox.classList.remove("hidden");
}

async function removeFromCart(productId) {
  await fetch(`/api/cart/${productId}`, { method: "DELETE", headers: authHeaders() });
  loadCart();
  refreshCartCount();
  showToast("Item removed");
}

async function placeOrder() {
  const shipping_address = document.getElementById("shipping-address").value.trim();
  if (!shipping_address) return showToast("Please enter a shipping address");

  const res = await fetch("/api/orders/checkout", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ shipping_address }),
  });
  const data = await res.json();
  if (!res.ok) return showToast(data.error || "Checkout failed");

  document.getElementById("shipping-address").value = "";
  refreshCartCount();
  showToast(`Order #${data.order_id} placed!`);
  showSection("orders");
}

async function loadOrders() {
  const res = await fetch("/api/orders", { headers: authHeaders() });
  const data = await res.json();
  const container = document.getElementById("orders-list");

  if (!data.orders || data.orders.length === 0) {
    container.innerHTML = "<p class='muted'>No orders placed yet.</p>";
    return;
  }

  container.innerHTML = data.orders
    .map(
      (o) => `
      <div class="card" style="margin-bottom: 1rem;">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <strong>Order #${o.id}</strong>
          <span class="badge">${o.status}</span>
        </div>
        <p class="muted">Ship to: ${o.shipping_address}</p>
        <p class="price">Total: ₹${Number(o.total_amount).toFixed(2)}</p>
        <ul style="padding-left:1.2rem;">
          ${o.items.map((i) => `<li>${i.product_name} × ${i.quantity} (₹${Number(i.unit_price).toFixed(2)})</li>`).join("")}
        </ul>
      </div>`
    )
    .join("");
}

async function handleCreateProduct(e) {
  e.preventDefault();
  const fileInput = document.getElementById("prod-image-file");
  let imageUrl = document.getElementById("prod-image-url").value.trim();

  if (fileInput.files.length > 0) {
    const file = fileInput.files[0];
    const presignRes = await fetch("/api/admin/presign-upload", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify({ content_type: file.type }),
    });
    const presignData = await presignRes.json();
    if (!presignRes.ok) return showToast(presignData.error || "S3 presign failed");

    const uploadRes = await fetch(presignData.upload_url, {
      method: "PUT",
      headers: { "Content-Type": file.type },
      body: file,
    });
    if (!uploadRes.ok) return showToast("Direct S3 upload failed");
    imageUrl = presignData.public_url;
  }

  const res = await fetch("/api/admin/products", {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({
      name: document.getElementById("prod-name").value,
      category: document.getElementById("prod-category").value,
      price: parseFloat(document.getElementById("prod-price").value),
      stock: parseInt(document.getElementById("prod-stock").value, 10),
      description: document.getElementById("prod-desc").value,
      image_url: imageUrl,
    }),
  });
  const data = await res.json();
  if (!res.ok) return showToast(data.error || "Failed to create product");

  e.target.reset();
  showToast("Product added!");
  loadAdminProducts();
}

async function loadAdminProducts() {
  const res = await fetch("/api/products");
  const data = await res.json();
  const container = document.getElementById("admin-products-list");
  container.innerHTML = (data.products || [])
    .map(
      (p) => `
      <div class="row-item">
        <div>
          <strong>${p.name}</strong> (${p.category}) — ₹${Number(p.price).toFixed(2)} | Stock: ${p.stock}
        </div>
        <button class="btn-danger" onclick="deleteProduct(${p.id})">Delete</button>
      </div>`
    )
    .join("");
}

async function deleteProduct(id) {
  await fetch(`/api/admin/products/${id}`, { method: "DELETE", headers: authHeaders() });
  showToast("Product deleted");
  loadAdminProducts();
}

updateNav();
checkServerInstance();
loadProducts();
refreshCartCount();