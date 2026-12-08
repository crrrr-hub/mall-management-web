/* ========== 商城前台交互脚本 ========== */
(function () {
  'use strict';

  var LS_USER = 'mall_user';
  var LS_CART = 'mall_cart';
  var STATUS = { 1: '待支付', 2: '已支付', 3: '已发货', 4: '已完成', 5: '已取消', 6: '退款中', 7: '已退款' };
  var AVATAR_COLORS = ['#ff6700', '#00b386', '#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#14b8a6', '#f43f5e'];

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function fmtMoney(n) {
    n = Number(n || 0);
    return n.toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  }
  function fmtTime(ts) {
    if (!ts) return '';
    var d = new Date(Number(ts) * 1000);
    function p(x) { return (x < 10 ? '0' : '') + x; }
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes());
  }
  function starHtml(score) {
    score = Math.max(1, Math.min(5, score || 5));
    var s = '';
    for (var i = 1; i <= 5; i++) s += (i <= score ? '★' : '☆');
    return '<span class="stars">' + s + '</span>';
  }
  function avatarColor(key) {
    var h = 0, str = String(key || '');
    for (var i = 0; i < str.length; i++) h = (h * 31 + str.charCodeAt(i)) >>> 0;
    return AVATAR_COLORS[h % AVATAR_COLORS.length];
  }
  function toast(msg, type) {
    var box = $('#toast-box');
    if (!box) {
      box = document.createElement('div');
      box.id = 'toast-box';
      document.body.appendChild(box);
    }
    var el = document.createElement('div');
    el.className = 'toast ' + (type || '');
    el.textContent = msg;
    box.appendChild(el);
    setTimeout(function () {
      el.style.opacity = '0';
      el.style.transition = 'opacity .3s';
      setTimeout(function () { box.removeChild(el); }, 320);
    }, 2200);
  }

  async function api(path, opts) {
    var resp = await fetch(path, opts || {});
    var data;
    try { data = await resp.json(); } catch (e) { throw new Error('服务器响应异常'); }
    if (!data || data.code !== 0) throw new Error((data && data.msg) || '请求失败');
    return data.data;
  }
  async function postJSON(path, body) {
    return api(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {})
    });
  }

  // ---- 用户（localStorage 模拟会话） ----
  function getUser() {
    try { return JSON.parse(localStorage.getItem(LS_USER)) || null; } catch (e) { return null; }
  }
  function setUser(u) { localStorage.setItem(LS_USER, JSON.stringify(u)); }
  function clearUser() { localStorage.removeItem(LS_USER); }
  function isLogin() { return !!(getUser() && getUser().user_id); }

  // ---- 购物车（localStorage） ----
  function getCart() {
    try { return JSON.parse(localStorage.getItem(LS_CART)) || []; } catch (e) { return []; }
  }
  function setCart(list) {
    localStorage.setItem(LS_CART, JSON.stringify(list));
    renderBadge();
  }
  function cartCount() {
    return getCart().reduce(function (s, it) { return s + (Number(it.num) || 0); }, 0);
  }
  function renderBadge() {
    var n = cartCount();
    var badge = $('#cart-badge');
    if (badge) {
      badge.textContent = n;
      badge.classList.toggle('show', n > 0);
    }
  }
  function renderTopUser() {
    var box = $('#top-user');
    if (!box) return;
    var u = getUser();
    if (u) {
      box.innerHTML =
        '<span>你好，<b style="color:#ffb07a">' + esc(u.nickname) + '</b></span>' +
        '<span class="sep">|</span>' +
        '<a class="link" href="/mall/orders">我的订单</a>' +
        '<span class="sep">|</span>' +
        '<a class="link" href="/mall/cart">购物车</a>' +
        '<span class="sep">|</span>' +
        '<a class="link" href="javascript:void(0)" id="btn-logout">退出</a>';
      var lo = $('#btn-logout');
      lo.addEventListener('click', function () {
        clearUser();
        toast('已退出登录', 'ok');
        setTimeout(function () { location.href = '/mall'; }, 400);
      });
    } else {
      box.innerHTML =
        '<a class="link" href="/mall/login?next=' + encodeURIComponent(location.pathname + location.search) + '">登录</a>' +
        '<span class="sep">|</span>' +
        '<a class="link" href="/mall/register">注册</a>' +
        '<span class="sep">|</span>' +
        '<a class="link" href="/mall/orders">我的订单</a>';
    }
  }
  function requireLogin(next) {
    if (isLogin()) return true;
    toast('请先登录', 'err');
    setTimeout(function () {
      location.href = '/mall/login?next=' + encodeURIComponent(next || '/mall/orders');
    }, 500);
    return false;
  }
  // 确保模拟会话与后台订单数据一致：user_id 必须真实存在于 user 表
  // （演示注册/登录均真实落库，这里仅在用户首次使用时校验存在性）

  // ---- 轮播 ----
  function initBanner() {
    var wrap = $('.banner');
    if (!wrap) return;
    var slides = $all('.banner-slide', wrap);
    var dots = $all('.banner-dots i', wrap);
    if (!slides.length) { wrap.style.display = 'none'; return; }
    var idx = 0, timer;
    function show(i) {
      idx = (i + slides.length) % slides.length;
      slides.forEach(function (s, k) { s.classList.toggle('active', k === idx); });
      dots.forEach(function (d, k) { d.classList.toggle('active', k === idx); });
    }
    function play() { stop(); timer = setInterval(function () { show(idx + 1); }, 4000); }
    function stop() { if (timer) clearInterval(timer); }
    dots.forEach(function (d, k) {
      d.addEventListener('mouseenter', function () { show(k); play(); });
    });
    wrap.addEventListener('mouseenter', stop);
    wrap.addEventListener('mouseleave', play);
    show(0); play();
  }

  // ---- 通用商品卡 ----
  function goodsCard(g) {
    var stockHtml = g.stock > 0 ? '<span class="sales">' + (Number(g.sales) || 0) + ' 人付款</span>' : '';
    return '<div class="card">' +
      '<a class="thumb" href="/mall/goods/' + g.id + '">' +
      '<img loading="lazy" src="' + esc(g.goods_img) + '" alt="' + esc(g.title) + '">' +
      (g.is_new ? '<span class="tag new">新品</span>' : '') +
      '</a>' +
      '<div class="info">' +
      '<a class="name" href="/mall/goods/' + g.id + '">' + esc(g.title) + '</a>' +
      '<div class="sub">' + esc(g.subtitle || '') + '</div>' +
      '<div class="prices"><span class="price">' + fmtMoney(g.price) + '</span>' +
      (g.original_price > g.price ? '<span class="price-old">¥' + fmtMoney(g.original_price) + '</span>' : '') +
      stockHtml + '</div>' +
      '</div></div>';
  }

  // ============ 商品详情页 ============
  function pageDetail() {
    var root = $('#detail-app');
    if (!root) return;
    var basePrice = Number(root.getAttribute('data-price')) || 0;

    // 图集
    var mainImg = $('#main-img');
    $all('.gallery-thumbs img').forEach(function (t) {
      t.addEventListener('click', function () {
        mainImg.src = t.getAttribute('data-src');
        $all('.gallery-thumbs img').forEach(function (x) { x.classList.remove('on'); });
        t.classList.add('on');
      });
    });

    // 规格选择（仅用于记录文字，价格不随规格浮动，与下单接口计价口径一致）
    var chosen = {};
    $all('[data-spec]').forEach(function (row) {
      var name = row.getAttribute('data-spec');
      $all('.spec-value', row).forEach(function (btn) {
        btn.addEventListener('click', function () {
          if (btn.classList.contains('disabled')) return;
          $all('.spec-value', row).forEach(function (x) { x.classList.remove('on'); });
          btn.classList.add('on');
          chosen[name] = btn.getAttribute('data-val');
        });
      });
    });

    function pickedAttr() {
      var keys = Object.keys(chosen);
      if (!keys.length) return '';
      var parts = [];
      $all('[data-spec]').forEach(function (row) {
        var n = row.getAttribute('data-spec');
        if (chosen[n]) parts.push(chosen[n]);
      });
      return parts.join(' / ');
    }
    function hasSpec() { return !!$('[data-spec]'); }
    function requireSpec() {
      if (!hasSpec()) return true;
      return !!pickedAttr();
    }

    // 数量步进
    var numInput = $('#buy-num');
    if (numInput) {
      function setNum(n) {
        n = Math.max(1, Math.min(99, n));
        numInput.value = n;
      }
      var addBtn = $('#num-add'), subBtn = $('#num-sub');
      if (addBtn) addBtn.addEventListener('click', function () { setNum(Number(numInput.value) + 1); });
      if (subBtn) subBtn.addEventListener('click', function () { setNum(Number(numInput.value) - 1); });
      numInput.addEventListener('change', function () { setNum(Number(numInput.value)); });
    }
    function curNum() { return Math.max(1, Number(numInput.value) || 1); }

    var stockBad = Number(root.getAttribute('data-stock')) <= 0;

    function addToCart(only) {
      if (stockBad) { toast('该商品已售罄', 'err'); return; }
      if (!requireSpec()) { toast('请先选择规格', 'err'); return; }
      var item = { gid: Number(root.getAttribute('data-gid')), num: curNum(), attr: pickedAttr(), selected: true };
      if (only) {
        setCart([item]);
      } else {
        var cart = getCart();
        var same = cart.find(function (c) { return c.gid === item.gid && c.attr === item.attr; });
        if (same) { same.num = Math.min(99, same.num + item.num); }
        else { cart.push(item); }
        setCart(cart);
        toast('已加入购物车', 'ok');
      }
    }

    var addBtn2 = $('#btn-add-cart'), buyBtn = $('#btn-buy-now');
    if (addBtn2) addBtn2.addEventListener('click', function () { addToCart(false); });
    if (buyBtn) buyBtn.addEventListener('click', function () {
      if (stockBad) { toast('该商品已售罄', 'err'); return; }
      if (!requireSpec()) { toast('请先选择规格', 'err'); return; }
      addToCart(true);
      if (!isLogin()) { location.href = '/mall/login?next=' + encodeURIComponent('/mall/checkout'); return; }
      location.href = '/mall/checkout';
    });
  }

  // ============ 购物车页 ============
  function pageCart() {
    var app = $('#cart-app');
    if (!app) return;
    var wrap = $('#cart-rows');

    function findCartIndex(gid, attr) {
      return getCart().findIndex(function (c) { return c.gid === Number(gid) && c.attr === attr; });
    }
    function updateCartAt(idx, patch) {
      var cart = getCart();
      if (idx < 0 || idx >= cart.length) return;
      for (var k in patch) cart[idx][k] = patch[k];
      setCart(cart);
      render();
    }

    function calcSummary() {
      var total = 0, count = 0, hasSelected = false;
      $all('.cart-row', wrap).forEach(function (row) {
        var cb = $('.checkbox', row);
        if (!cb || !cb.classList.contains('on')) return;
        hasSelected = true;
        var num = Number(($('input[data-act="num"]', row) || {}).value) || 1;
        var prices = $all('.price', row);
        var unit = parseFloat((prices[0] || { textContent: '0' }).textContent.replace(/,/g, '')) || 0;
        total += unit * num;
        count += num;
      });
      var sn = $('#sum-num');
      if (sn) sn.textContent = fmtMoney(total);
      var sc = $('#sum-count');
      if (sc) sc.textContent = count;
      var go = $('#btn-checkout');
      if (go) {
        go.disabled = !hasSelected;
        go.onclick = function () {
          if (!requireLogin('/mall/checkout')) return;
          location.href = '/mall/checkout';
        };
      }
    }

    async function render() {
      var cart = getCart();
      var empty = $('#cart-empty'), foot = $('#cart-foot');
      if (!cart.length) {
        if (empty) empty.style.display = '';
        if (foot) foot.style.display = 'none';
        if (wrap) wrap.innerHTML = '';
        calcSummary();
        return;
      }
      var infos = {};
      var res = await Promise.all(cart.map(function (it) {
        return api('/api/goods/' + it.gid).catch(function () { return null; });
      }));
      res.forEach(function (g) { if (g) infos[g.id] = g; });

      var html = '';
      cart.forEach(function (it) {
        var g = infos[it.gid];
        if (!g || Number(g.status) !== 1) {
          html += '<div class="cart-row"><div style="grid-column:1/-1;color:#999;padding:6px 0">部分商品已失效，请删除后结算</div></div>';
          return;
        }
        var subtotal = Number(g.price) * Number(it.num);
        html += '<div class="cart-row" data-gid="' + it.gid + '" data-attr="' + esc(it.attr) + '">' +
          '<span class="checkbox' + (it.selected ? ' on' : '') + '" data-act="toggle">' + (it.selected ? '✓' : '') + '</span>' +
          '<div class="g-info"><img class="g-img" src="' + esc(g.goods_img) + '" alt=""><div>' +
          '<a class="g-name" href="/mall/goods/' + g.id + '">' + esc(g.title) + '</a>' +
          (it.attr ? '<div class="g-attr">' + esc(it.attr) + '</div>' : '') +
          '</div></div>' +
          '<span class="price">' + fmtMoney(g.price) + '</span>' +
          '<div class="num-stepper">' +
          '<button type="button" data-act="dec">−</button>' +
          '<input value="' + it.num + '" data-act="num" style="width:46px">' +
          '<button type="button" data-act="inc">+</button></div>' +
          '<span class="price">' + fmtMoney(subtotal) + '</span>' +
          '<a class="remove-link" href="javascript:void(0)" data-act="del">删除</a></div>';
      });
      wrap.innerHTML = html;
      if (empty) empty.style.display = 'none';
      if (foot) foot.style.display = '';

      $all('.cart-row', wrap).forEach(function (row) {
        var gid = row.getAttribute('data-gid');
        var attr = row.getAttribute('data-attr') || '';
        $all('[data-act]', row).forEach(function (el) {
          el.addEventListener('click', function () {
            var act = el.getAttribute('data-act');
            var idx = findCartIndex(gid, attr);
            if (idx < 0) return;
            if (act === 'toggle') { updateCartAt(idx, { selected: !getCart()[idx].selected }); }
            else if (act === 'dec') { updateCartAt(idx, { num: Math.max(1, getCart()[idx].num - 1) }); }
            else if (act === 'inc') { updateCartAt(idx, { num: Math.min(99, getCart()[idx].num + 1) }); }
            else if (act === 'del') {
              if (!confirm('确认删除该商品？')) return;
              var cart = getCart();
              cart.splice(idx, 1);
              setCart(cart);
              render();
            }
          });
        });
        var input = $('input[data-act="num"]', row);
        if (input) input.addEventListener('change', function () {
          var idx = findCartIndex(gid, attr);
          if (idx >= 0) updateCartAt(idx, { num: Math.min(99, Math.max(1, Number(input.value) || 1)) });
        });
      });
      calcSummary();
    }
    render();
  }

  // ============ 结算页 ============
  function pageCheckout() {
    var app = $('#checkout-app');
    if (!app) return;
    var chosenAddress = null;

    async function renderGoods() {
      var items = getCart().filter(function (it) { return it.selected; });
      var goodsBox = $('#co-goods'), emptyBox = $('#co-empty'), payBox = $('#co-pay');
      if (!items.length) {
        goodsBox.innerHTML = '';
        if (emptyBox) emptyBox.style.display = '';
        if (payBox) payBox.style.display = 'none';
        return;
      }
      var infos = {};
      try {
        var res = await Promise.all(items.map(function (it) {
          return api('/api/goods/' + it.gid).catch(function () { return null; });
        }));
        res.forEach(function (g) { if (g) infos[g.id] = g; });
      } catch (e) { }
      var html = '', total = 0, count = 0;
      items.forEach(function (it) {
        var g = infos[it.gid];
        if (!g) return;
        total += Number(g.price) * it.num; count += it.num;
        html += '<div class="g-line"><img src="' + esc(g.goods_img) + '" alt="">' +
          '<div style="flex:1;min-width:0"><div class="g-name">' + esc(g.title) + '</div>' +
          (it.attr ? '<div class="g-attr muted">' + esc(it.attr) + '</div>' : '') + '</div>' +
          '<span class="muted">¥' + fmtMoney(g.price) + ' × ' + it.num + '</span>' +
          '<b class="price" style="font-size:15px">' + fmtMoney(Number(g.price) * it.num) + '</b></div>';
      });
      goodsBox.innerHTML = html;
      $('#co-total').textContent = fmtMoney(total);
      $('#co-amount').textContent = fmtMoney(total);
      if (emptyBox) emptyBox.style.display = 'none';
    }

    async function renderAddresses() {
      var box = $('#addr-box');
      var user = getUser();
      var list = [];
      try { list = await api('/api/address?user_id=' + user.user_id) || []; } catch (e) { list = []; }
      list = list.filter(function (a) { return Number(a.status) !== 0; });
      chosenAddress = list.find(function (a) { return Number(a.is_default) === 1; }) || list[0] || null;
      function cardHtml(a, i) {
        return '<div class="addr-card' + (chosenAddress && chosenAddress.id === a.id ? ' on' : '') + '" data-addr="' + i + '">' +
          '<div class="addr-name">' + esc(a.name) + '　' + esc(a.phone) +
          (Number(a.is_default) === 1 ? '<span class="tag-flag">默认</span>' : '') + '</div>' +
          '<div class="addr-full">' + esc(a.region + ' ' + a.detail) + '</div></div>';
      }
      var html = list.map(cardHtml).join('');
      html += '<div class="addr-card" data-addr="new"><div class="addr-new">＋ 使用新地址</div></div>';
      box.innerHTML = html || '<div class="empty" style="padding:20px 0">还没有收货地址，请添加</div>' +
        '<div class="addr-card" data-addr="new"><div class="addr-new">＋ 使用新地址</div></div>';
      $all('[data-addr]', box).forEach(function (card) {
        card.addEventListener('click', function () {
          var key = card.getAttribute('data-addr');
          if (key === 'new') { showAddrForm(null); return; }
          var addr = list[Number(key)];
          chosenAddress = addr;
          $all('.addr-card', box).forEach(function (c) { c.classList.remove('on'); });
          card.classList.add('on');
          hideAddrForm();
        });
      });
      // 若无地址，自动展开表单
      if (!list.length) showAddrForm(null);
    }

    function showAddrForm(addr) {
      var form = $('#addr-form');
      if (!form) return;
      form.style.display = '';
      $('#af-name').value = addr ? addr.name : '';
      $('#af-phone').value = addr ? addr.phone : '';
      $('#af-region').value = addr ? addr.region : '';
      $('#af-detail').value = addr ? addr.detail : '';
      $('#af-tag').value = addr ? addr.tag : '';
      $('#btn-save-addr').onclick = async function () {
        var body = {
          user_id: getUser().user_id,
          name: $('#af-name').value.trim(),
          phone: $('#af-phone').value.trim(),
          region: $('#af-region').value.trim(),
          detail: $('#af-detail').value.trim(),
          tag: $('#af-tag').value.trim(),
          is_default: 0
        };
        if (!body.name || !body.phone || !body.region || !body.detail) { toast('请完整填写收货信息', 'err'); return; }
        try {
          var d = await postJSON('/api/address', body);
          chosenAddress = { id: d.address_id, ...body };
          hideAddrForm();
          await renderAddresses();
          toast('地址保存成功', 'ok');
        } catch (e) { toast(e.message, 'err'); }
      };
    }
    function hideAddrForm() {
      var form = $('#addr-form');
      if (form) form.style.display = 'none';
    }

    function bindSubmit() {
      var cancelAddr = $('#btn-cancel-addr');
      if (cancelAddr) cancelAddr.onclick = function () { hideAddrForm(); };
      $('#btn-submit-order').onclick = async function (btn) {
        if (!isLogin()) { toast('请先登录', 'err'); return; }
        if (!chosenAddress) { toast('请选择或填写收货地址', 'err'); showAddrForm(null); return; }
        var items = getCart().filter(function (it) { return it.selected; });
        if (!items.length) { toast('没有待结算的商品', 'err'); return; }
        var payload = {
          user_id: getUser().user_id,
          address_id: chosenAddress.id,
          items: items.map(function (it) { return { goods_id: it.gid, num: it.num, goods_attr: it.attr || '' }; })
        };
        btn.disabled = true;
        try {
          var d = await postJSON('/api/order', payload);
          // 下单成功：移除已结算商品
          var rest = getCart().filter(function (it) { return !it.selected; });
          setCart(rest);
          showPayModal(d.order_sn);
        } catch (e) { toast(e.message, 'err'); }
        btn.disabled = false;
      };
    }

    function showPayModal(orderSn) {
      var old = $('.modal-mask');
      if (old) old.remove();
      var mask = document.createElement('div');
      mask.className = 'modal-mask';
      mask.innerHTML = '<div class="modal"><h3>订单创建成功</h3>' +
        '<div class="m-desc">订单号：<b>' + esc(orderSn) + '</b><br>已为你保留商品，请尽快完成支付。</div>' +
        '<div class="m-actions">' +
        '<button class="btn btn-ghost" id="m-later">稍后支付</button>' +
        '<button class="btn btn-buy" id="m-pay">立即支付</button></div></div>';
      document.body.appendChild(mask);
      $('#m-pay').addEventListener('click', async function () {
        try {
          await api('/api/pay?order_sn=' + encodeURIComponent(orderSn));
          toast('支付成功', 'ok');
          mask.remove();
          setTimeout(function () { location.href = '/mall/orders'; }, 600);
        } catch (e) { toast(e.message, 'err'); }
      });
      $('#m-later').addEventListener('click', function () { mask.remove(); location.href = '/mall/orders'; });
    }

    renderGoods();
    renderAddresses();
    bindSubmit();
    hideAddrForm();
  }

  // ============ 订单列表页 ============
  function pageOrders() {
    var app = $('#orders-app');
    if (!app) return;
    if (!requireLogin('/mall/orders')) return;
    async function render() {
      var box = $('#orders-list');
      var user = getUser();
      var list = [];
      try { list = await api('/api/order?user_id=' + user.user_id); } catch (e) { list = []; }
      if (!list.length) {
        box.innerHTML = '<div class="empty"><div class="icon">🛍️</div><p>还没有订单，去挑点喜欢的商品吧</p>' +
          '<p class="mt8"><a class="btn btn-buy" href="/mall/list">去逛逛</a></p></div>';
        return;
      }
      var html = '';
      for (var i = 0; i < list.length; i++) {
        var o = list[i];
        var detail = null;
        try { detail = await api('/api/order/' + o.id); } catch (e) { detail = null; }
        var items = (detail && detail.items) || [];
        var first = items[0] || null;
        var more = items.length > 1 ? '等 ' + items.length + ' 件商品' : '';
        var st = STATUS[Number(o.status)] || '未知';
        html += '<div class="order-card">' +
          '<div class="order-head"><span>订单号：' + esc(o.order_sn) + '</span>' +
          '<span class="muted">' + fmtTime(o.add_time) + '</span>' +
          '<span class="order-status">' + st + '</span></div>' +
          '<div class="order-body">' +
          (first ? '<img class="order-thumb" src="' + esc(first.goods_img) + '" alt="">' : '') +
          '<div class="order-addr">' +
          (first ? '<b>' + esc(first.goods_title) + '</b> ' + esc(more) + '<br>' : '') +
          '<span class="muted">' + esc(o.address_snapshot || '') + '</span></div></div>' +
          '<div class="order-foot"><div class="order-amount">共 ' + (items.length || '-') + ' 件　实付 <b>' + fmtMoney(o.pay_amount) + '</b></div>' +
          '<div>' +
          (Number(o.status) === 1 ? '<button class="btn btn-buy pay-btn" data-sn="' + esc(o.order_sn) + '">去支付</button>' : '') +
          '<a class="btn btn-ghost pay-btn" href="javascript:void(0)" data-items="' + i + '">查看详情</a>' +
          '</div></div>' +
          '<div class="order-items" id="oi-' + i + '" style="display:none"></div></div>';
      }
      box.innerHTML = html;

      // 支付
      $all('.pay-btn[data-sn]', box).forEach(function (b) {
        b.addEventListener('click', async function () {
          b.disabled = true;
          try {
            await api('/api/pay?order_sn=' + encodeURIComponent(b.getAttribute('data-sn')));
            toast('支付成功', 'ok');
            render();
          } catch (e) { toast(e.message, 'err'); b.disabled = false; }
        });
      });
      // 详情展开
      $all('[data-items]', box).forEach(function (b) {
        b.addEventListener('click', async function () {
          var idx = b.getAttribute('data-items');
          var o = list[Number(idx)];
          var panel = $('#oi-' + idx);
          if (panel.style.display !== 'none') { panel.style.display = 'none'; return; }
          if (!panel.getAttribute('data-loaded')) {
            try {
              var d = await api('/api/order/' + o.id);
              var rows = (d.items || []).map(function (it) {
                return '<div class="g-line"><img src="' + esc(it.goods_img) + '" alt="">' +
                  '<div class="g-name">' + esc(it.goods_title) + (it.goods_attr ? '<div class="g-attr muted">' + esc(it.goods_attr) + '</div>' : '') + '</div>' +
                  '<span class="muted">¥' + fmtMoney(it.goods_price) + ' × ' + it.goods_num + '</span>' +
                  '<b class="price">' + fmtMoney(it.subtotal) + '</b></div>';
              }).join('');
              panel.innerHTML = rows || '<div class="muted">无明细</div>';
              panel.setAttribute('data-loaded', '1');
            } catch (e) { panel.innerHTML = '<div class="muted">明细加载失败</div>'; }
          }
          panel.style.display = panel.style.display === 'none' ? '' : 'none';
        });
      });
    }
    render();
  }

  // ============ 登录 / 注册 ============
  function pageAuth() {
    var app = $('#auth-app');
    if (!app) return;
    var mode = app.getAttribute('data-mode');
    var form = $('#auth-form');
    if (!form) return;
    function nextUrl() {
      try {
        var p = new URLSearchParams(location.search).get('next');
        return p && p.indexOf('/mall/') === 0 ? p : '/mall';
      } catch (e) { return '/mall'; }
    }
    form.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      var phone = $('#a-phone').value.trim();
      var pwd = $('#a-pwd').value;
      if (!/^1\d{10}$/.test(phone)) { toast('请输入正确的 11 位手机号', 'err'); return; }
      if (!pwd) { toast('请输入密码', 'err'); return; }
      var btn = $('#a-submit');
      btn.disabled = true;
      try {
        if (mode === 'register') {
          var nick = ($('#a-nick').value || '').trim();
          var r = await postJSON('/api/register', { phone: phone, password: pwd, nickname: nick });
          toast('注册成功，请登录', 'ok');
          location.href = '/mall/login?next=' + encodeURIComponent(nextUrl());
          return;
        }
        var d = await postJSON('/api/login', { phone: phone, password: pwd });
        setUser({ user_id: d.user_id, phone: phone, nickname: d.nickname || '用户' + phone.slice(-4) });
        toast('登录成功', 'ok');
        setTimeout(function () { location.href = nextUrl(); }, 400);
      } catch (e) { toast(e.message, 'err'); }
      btn.disabled = false;
    });
  }

  // ============ 入口 ============
  window.mall = {
    esc: esc, fmtMoney: fmtMoney, toast: toast, starHtml: starHtml,
    avatarColor: avatarColor, fmtTime: fmtTime,
    isLogin: isLogin, getUser: getUser, setUser: setUser, clearUser: clearUser,
    getCart: getCart, setCart: setCart, cartCount: cartCount
  };

  function init() {
    var page = document.body.getAttribute('data-page');
    renderTopUser();
    renderBadge();
    initBanner();
    if (page === 'detail') pageDetail();
    else if (page === 'cart') pageCart();
    else if (page === 'checkout') pageCheckout();
    else if (page === 'orders') pageOrders();
    else if (page === 'auth') pageAuth();
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
