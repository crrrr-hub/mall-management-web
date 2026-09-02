/* 契约函数：表单确认、上传图片、分页、动态行、flash 等。 */
(function (global) {
  'use strict';

  function csrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  }

  function flash(msg, type) {
    type = type || 'success';
    var wrap = document.querySelector('.flash-wrap');
    if (!wrap) {
      wrap = document.createElement('div');
      wrap.className = 'flash-wrap';
      document.body.appendChild(wrap);
    }
    var el = document.createElement('div');
    el.className = 'flash ' + type;
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(function () { el.remove(); }, 3000);
  }

  function showConfirm(opts) {
    var mask = document.createElement('div');
    mask.className = 'modal-mask show';
    mask.innerHTML =
      '<div class="modal">' +
        '<div class="modal-header">' + (opts.title || '提示') + '</div>' +
        '<div class="modal-body">' + (opts.message || '确定执行该操作吗？') + '</div>' +
        '<div class="modal-footer">' +
          '<button class="btn outline" data-act="cancel">取消</button>' +
          '<button class="btn ' + (opts.danger ? 'danger' : 'primary') + '" data-act="ok">确定</button>' +
        '</div>' +
      '</div>';
    document.body.appendChild(mask);
    mask.querySelector('[data-act="cancel"]').onclick = function () { mask.remove(); };
    mask.querySelector('[data-act="ok"]').onclick = function () {
      mask.remove();
      opts.onOk && opts.onOk();
    };
  }

  function post(url, data) {
    var body = new URLSearchParams();
    Object.keys(data || {}).forEach(function (k) { body.append(k, data[k]); });
    return fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'X-CSRF-Token': csrfToken()
      },
      body: body.toString()
    });
  }

  function confirmAction(message, postUrl, params) {
    params = params || {};
    var danger = params.__danger !== false;
    showConfirm({
      title: '确认操作',
      message: message,
      danger: danger,
      onOk: function () {
        post(postUrl, params).then(function (res) {
          if (res.redirected) {
            window.location.href = res.url;
          } else {
            flash('操作完成', 'success');
            setTimeout(function () { window.location.reload(); }, 800);
          }
        }).catch(function () {
          flash('网络错误', 'danger');
        });
      }
    });
  }

  function uploadImage(input, uploadUrl, onSuccess) {
    if (!input.files || !input.files[0]) return;
    var file = input.files[0];
    var fd = new FormData();
    fd.append('file', file);
    fetch(uploadUrl, {
      method: 'POST',
      headers: { 'X-CSRF-Token': csrfToken() },
      body: fd
    }).then(function (res) { return res.json(); }).then(function (json) {
      if (json.code === 0 && json.data && json.data.url) {
        onSuccess && onSuccess(json.data.url);
      } else {
        flash(json.msg || '上传失败', 'danger');
      }
    }).catch(function () { flash('上传失败', 'danger'); });
  }

  function previewImage(url) {
    showConfirm({
      title: '图片预览',
      message: '<img src="' + url + '" style="max-width:100%;">',
      danger: false
    });
  }

  function renderPagination(total, page, limit, urlBase) {
    // 备用：服务端已渲染分页条，此函数保留契约
    return '';
  }

  function addRow(container, tplId) {
    var tpl = document.getElementById(tplId);
    if (!tpl) return;
    var node = tpl.content.cloneNode(true);
    container.appendChild(node);
  }

  function removeRow(btn) {
    var row = btn.closest('.dynamic-row');
    if (row) row.remove();
  }

  function refreshCaptcha(img) {
    if (!img) return;
    img.src = '/captcha?t=' + Date.now();
  }

  global.common = {
    csrfToken: csrfToken,
    flash: flash,
    confirmAction: confirmAction,
    uploadImage: uploadImage,
    previewImage: previewImage,
    renderPagination: renderPagination,
    addRow: addRow,
    removeRow: removeRow,
    refreshCaptcha: refreshCaptcha
  };

  // 自动绑定：文件上传（input[data-upload][data-target]）与动态行增删
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('input[type="file"][data-upload]').forEach(function (input) {
      input.addEventListener('change', function () {
        var target = document.getElementById(input.dataset.target);
        uploadImage(input, input.dataset.upload, function (url) {
          if (target) target.value = url;
          flash('上传成功', 'success');
        });
      });
    });
    document.addEventListener('click', function (e) {
      var add = e.target.closest('[data-addrow]');
      if (add) {
        var container = document.querySelector(add.dataset.container);
        if (container) addRow(container, add.dataset.tpl);
        return;
      }
      var rm = e.target.closest('[data-removerow]');
      if (rm) removeRow(rm);
    });
  });
})(window);
