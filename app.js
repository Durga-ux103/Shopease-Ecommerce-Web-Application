const $ = (id) => document.getElementById(id);
let products = [], user = null, cart = JSON.parse(localStorage.getItem("shopease_cart") || "[]");
let registerMode = false;

async function api(url, options={}) {
  const response = await fetch(url, {headers:{"Content-Type":"application/json"}, ...options});
  const data = await response.json().catch(()=>({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}
const money = n => "₹" + Number(n).toFixed(2);
function saveCart(){localStorage.setItem("shopease_cart",JSON.stringify(cart));renderCart();}
async function loadProducts(){
  try { products = await api("/api/products"); renderProducts(); if(user?.role==="admin") renderAdminProducts(); }
  catch(e){$("productGrid").innerHTML=`<p class="muted">Could not load products: ${e.message}</p>`;}
}
function renderProducts(){
  const q=$("searchBox").value.toLowerCase();
  const shown=products.filter(p=>p.name.toLowerCase().includes(q)||String(p.description||"").toLowerCase().includes(q));
  $("productGrid").innerHTML=shown.map(p=>`
    <article class="product-card">
      <img src="${escapeHtml(p.image_url||"https://placehold.co/600x400?text=Product")}" alt="${escapeHtml(p.name)}" onerror="this.src='https://placehold.co/600x400?text=Product'">
      <div class="product-info"><h3>${escapeHtml(p.name)}</h3><p>${escapeHtml(p.description||"Quality product at a great price.")}</p>
      <div class="muted">${p.stock>0?`${p.stock} in stock`:"Out of stock"}</div>
      <div class="product-row"><span class="price">${money(p.price)}</span><button class="add-btn" ${p.stock<1?"disabled":""} onclick="addToCart(${p.id})">Add +</button></div></div>
    </article>`).join("") || "<p class='muted'>No products found.</p>";
}
function escapeHtml(value){return String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function addToCart(id){
  const p=products.find(x=>x.id===id); if(!p)return;
  const existing=cart.find(x=>x.product_id===id);
  if(existing){if(existing.quantity>=p.stock){alert("Maximum available stock reached.");return;}existing.quantity++;}
  else cart.push({product_id:id,name:p.name,price:Number(p.price),quantity:1,stock:p.stock});
  saveCart();
}
function renderCart(){
  $("cartCount").textContent=cart.reduce((n,x)=>n+x.quantity,0);
  $("cartItems").innerHTML=cart.map(x=>`<div class="cart-line"><div><b>${escapeHtml(x.name)}</b><br><span class="muted">${money(x.price)} × ${x.quantity}</span></div><div><b>${money(x.price*x.quantity)}</b><br><button onclick="removeCart(${x.product_id})">Remove</button></div></div>`).join("") || "<p class='muted'>Your cart is empty.</p>";
  $("cartTotal").textContent=money(cart.reduce((n,x)=>n+x.price*x.quantity,0));
}
function removeCart(id){cart=cart.filter(x=>x.product_id!==id);saveCart();}
function showCart(show){$("cartDrawer").classList.toggle("hidden",!show);$("shade").classList.toggle("hidden",!show);}
function openAuth(){registerMode=false;updateAuthMode();$("authMessage").textContent="";$("authModal").classList.remove("hidden");}
function updateAuthMode(){
  $("authTitle").textContent=registerMode?"Create account":"Login";
  $("authName").classList.toggle("hidden",!registerMode);
  $("authName").required=registerMode;
  $("authSubmit").textContent=registerMode?"Register":"Login";
  $("switchAuth").firstChild.textContent=registerMode?"Already have an account? ":"New here? ";
  $("switchAuthBtn").textContent=registerMode?"Login":"Create an account";
}
function renderAccount(){
  $("accountArea").innerHTML=user?`<span class="muted">Hi, ${escapeHtml(user.name)}</span> <button class="outline" id="logoutBtn">Logout</button>`:`<button class="primary small" id="loginBtn">Login</button>`;
  $("loginBtn")?.addEventListener("click",openAuth);
  $("logoutBtn")?.addEventListener("click",async()=>{await api("/api/auth/logout",{method:"POST"});user=null;renderAccount();$("adminPanel").classList.add("hidden");});
  $("adminPanel").classList.toggle("hidden",user?.role!=="admin");
}
async function loadMe(){try{const d=await api("/api/auth/me");user=d.user;}catch(e){}renderAccount();}
$("loginBtn").addEventListener("click",openAuth);
$("closeAuth").addEventListener("click",()=>$("authModal").classList.add("hidden"));
$("switchAuthBtn").addEventListener("click",()=>{registerMode=!registerMode;updateAuthMode();$("authMessage").textContent="";});
$("authForm").addEventListener("submit",async e=>{
  e.preventDefault();$("authMessage").textContent="";
  const body={email:$("authEmail").value,password:$("authPassword").value};
  if(registerMode)body.name=$("authName").value;
  try{const d=await api(registerMode?"/api/auth/register":"/api/auth/login",{method:"POST",body:JSON.stringify(body)});user=d.user;$("authModal").classList.add("hidden");$("authForm").reset();renderAccount();if(user.role==="admin")loadAdminOrders();}
  catch(err){$("authMessage").textContent=err.message;}
});
$("cartBtn").addEventListener("click",()=>showCart(true));
$("closeCart").addEventListener("click",()=>showCart(false));
$("shade").addEventListener("click",()=>showCart(false));
$("searchBox").addEventListener("input",renderProducts);
$("checkoutBtn").addEventListener("click",async()=>{
  $("cartMessage").textContent="";
  if(!cart.length){$("cartMessage").textContent="Your cart is empty.";return;}
  if(!user){showCart(false);openAuth();$("authMessage").textContent="Please log in to checkout.";return;}
  try{const d=await api("/api/orders",{method:"POST",body:JSON.stringify({items:cart.map(x=>({product_id:x.product_id,quantity:x.quantity}))})});cart=[];saveCart();$("cartMessage").style.color="green";$("cartMessage").textContent=`Order #${d.order_id} placed successfully!`;await loadProducts();loadOrders();}
  catch(e){$("cartMessage").textContent=e.message;}
});
$("ordersBtn").addEventListener("click",()=>{if(!user){openAuth();return;}$("ordersPanel").classList.remove("hidden");loadOrders();$("ordersPanel").scrollIntoView({behavior:"smooth"});});
$("closeOrders").addEventListener("click",()=>$("ordersPanel").classList.add("hidden"));
async function loadOrders(){
  try{const orders=await api("/api/orders");$("ordersList").innerHTML=orders.map(order=>`<div class="order-card"><div class="order-top"><b>Order #${order.id}</b><span class="status">${order.status}</span></div><p class="muted">${new Date(order.created_at).toLocaleString()}</p><p>${order.items.map(i=>`${escapeHtml(i.product_name)} × ${i.quantity}`).join(", ")}</p><b>Total: ${money(order.total)}</b></div>`).join("")||"<p class='muted'>No orders yet.</p>";}
  catch(e){$("ordersList").innerHTML=`<p class="muted">${e.message}</p>`;}
}
$("productForm").addEventListener("submit",async e=>{
  e.preventDefault();const f=new FormData(e.target);const body=Object.fromEntries(f.entries());body.price=Number(body.price);body.stock=Number(body.stock);
  try{await api("/api/products",{method:"POST",body:JSON.stringify(body)});e.target.reset();await loadProducts();renderAdminProducts();alert("Product added.");}
  catch(err){alert(err.message);}
});
function renderAdminProducts(){
  $("adminProducts").innerHTML=products.map(p=>`<div class="admin-row"><span><b>${escapeHtml(p.name)}</b><br><small>${money(p.price)} · Stock ${p.stock}</small></span><button class="outline danger" onclick="deleteProduct(${p.id})">Delete</button></div>`).join("")||"<p class='muted'>No products.</p>";
}
async function deleteProduct(id){if(!confirm("Delete this product?"))return;try{await api(`/api/products/${id}`,{method:"DELETE"});await loadProducts();}catch(e){alert(e.message);}}
async function loadAdminOrders(){
  try{const orders=await api("/api/orders");$("adminOrders").innerHTML=orders.map(o=>`<div class="admin-row"><span><b>Order #${o.id} · ${escapeHtml(o.customer_name||"Customer")}</b><br><small>${money(o.total)} · ${escapeHtml(o.customer_email||"")}</small></span><select onchange="changeStatus(${o.id},this.value)">${["Placed","Processing","Shipped","Delivered","Cancelled"].map(s=>`<option ${o.status===s?"selected":""}>${s}</option>`).join("")}</select></div>`).join("")||"<p class='muted'>No orders yet.</p>";}
  catch(e){$("adminOrders").innerHTML=`<p class="muted">${e.message}</p>`;}
}
async function changeStatus(id,status){try{await api(`/api/orders/${id}/status`,{method:"PATCH",body:JSON.stringify({status})});}catch(e){alert(e.message);}}
loadMe().then(()=>{loadProducts();renderCart();if(user?.role==="admin")loadAdminOrders();});
