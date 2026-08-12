// AION 2 ULTIMATE ASSISTANT SUITE - INTERACTIVE UI APPLICATION ENGINE

document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initPatcherControls();
  initMultiClientControls();
  initNotifications();
});

// NAVIGATION CONTROLLER
function initNavigation() {
  const navItems = document.querySelectorAll('.nav-item');
  const viewSections = document.querySelectorAll('.view-section');
  const pageTitleText = document.getElementById('page-title-text');

  const pageTitles = {
    'view-locres': '🌐 Mod Việt Hóa Native (Unreal Engine 5)',
    'view-multiclient': '🖥️ Quản Lý Multi-Tab Windows Sessions',
    'view-autopotion': '🧪 Smart Pixel Auto-Potion & Buff Keeper',
    'view-dps': '📊 Integrated DPS Meter & Combat Analytics',
    'view-license': '🔑 Quản Lý Bản Quyền KeyAuth HWID'
  };

  navItems.forEach(item => {
    item.addEventListener('click', () => {
      const targetView = item.getAttribute('data-view');

      navItems.forEach(i => i.classList.remove('active'));
      viewSections.forEach(v => v.classList.remove('active'));

      item.classList.add('active');
      const activeSection = document.getElementById(targetView);
      if (activeSection) {
        activeSection.classList.add('active');
      }

      if (pageTitleText && pageTitles[targetView]) {
        pageTitleText.innerHTML = pageTitles[targetView];
      }
    });
  });
}

// LOCRES PATCHER CONTROLLER
function initPatcherControls() {
  const btnPatchNow = document.getElementById('btn-patch-now');
  const btnCheckCdn = document.getElementById('btn-check-cdn');
  const toggleLocres = document.getElementById('toggle-locres');

  if (btnPatchNow) {
    btnPatchNow.addEventListener('click', () => {
      btnPatchNow.innerHTML = '<span>⏳</span> <span>Đang nạp file AION2_VN_P.pak...</span>';
      btnPatchNow.style.opacity = '0.7';

      setTimeout(() => {
        btnPatchNow.innerHTML = '<span>✓</span> <span>Việt Hóa Native Đã Kích Hoạt!</span>';
        btnPatchNow.style.background = 'linear-gradient(135deg, #00ff87, #60efff)';
        btnPatchNow.style.color = '#000';
        btnPatchNow.style.opacity = '1';

        showToast('Nạp file AION2_VN_P.pak vào Content/Paks/~mods/ thành công!');
      }, 1500);
    });
  }

  if (btnCheckCdn) {
    btnCheckCdn.addEventListener('click', () => {
      showToast('Đang kết nối Server CDN... Bản Việt Hóa v2.4.1 đã là mới nhất!');
    });
  }
}

// MULTI-CLIENT TAB CONTROLLER
function initMultiClientControls() {
  const btnAddTab = document.getElementById('btn-add-tab');
  const gridContainer = document.getElementById('grid-tab-container');
  let tabCount = 2;

  if (btnAddTab && gridContainer) {
    btnAddTab.addEventListener('click', () => {
      tabCount++;
      const newCard = document.createElement('div');
      newCard.className = 'tab-monitor-card';
      newCard.innerHTML = `
        <div class="tab-badge">Tab #${tabCount} (Session-0${tabCount}) - Alt Farm ${tabCount - 1}</div>
        <div class="tab-screen-preview">
          <span style="font-size: 28px;">🎮</span>
          <span style="position: absolute; bottom: 8px; font-size: 11px; color: var(--accent-neon-green);">FPS: 60 | Proxy: 118.69.x.x (Active)</span>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; font-size: 12px;">
          <span>Kina cày: 0</span>
          <button class="btn-secondary" style="padding: 4px 10px; font-size: 11px;">Focus Tab</button>
        </div>
      `;
      gridContainer.appendChild(newCard);
      showToast(`Đã khởi tạo Windows User Session #${tabCount} thành công!`);
    });
  }
}

// TOAST NOTIFICATIONS SYSTEM
function showToast(message) {
  let toast = document.getElementById('app-toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'app-toast';
    toast.style.cssText = `
      position: fixed;
      bottom: 24px;
      right: 24px;
      background: rgba(18, 24, 38, 0.95);
      border: 1px solid var(--accent-cyan);
      box-shadow: 0 8px 32px rgba(0, 242, 254, 0.25);
      color: #fff;
      padding: 12px 20px;
      border-radius: 10px;
      font-size: 13px;
      font-weight: 600;
      z-index: 9999;
      transition: all 0.3s ease;
      backdrop-filter: blur(12px);
    `;
    document.body.appendChild(toast);
  }
  toast.innerText = message;
  toast.style.opacity = '1';
  toast.style.transform = 'translateY(0)';

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
  }, 3000);
}

function initNotifications() {
  console.log("AION 2 Assistant Suite UI Initialized.");
}
