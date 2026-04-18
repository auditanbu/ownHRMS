document.addEventListener('DOMContentLoaded', () => {
  // Sidebar collapse toggle
  const sidebar = document.getElementById('sidebar');
  const mainWrapper = document.querySelector('.main-wrapper');
  const toggleBtn = document.getElementById('sidebarToggle');
  const mobileBtn = document.getElementById('sidebarToggleMobile');

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('collapsed');
      mainWrapper && mainWrapper.classList.toggle('expanded');
    });
  }

  if (mobileBtn && sidebar) {
    mobileBtn.addEventListener('click', () => {
      sidebar.classList.toggle('mobile-open');
    });
    // Close on outside click
    document.addEventListener('click', (e) => {
      if (!sidebar.contains(e.target) && !mobileBtn.contains(e.target)) {
        sidebar.classList.remove('mobile-open');
      }
    });
  }

  // Select-all checkbox for payroll table
  const selectAll = document.getElementById('selectAll');
  if (selectAll) {
    selectAll.addEventListener('change', () => {
      document.querySelectorAll('.row-check').forEach(cb => cb.checked = selectAll.checked);
    });
  }

  // Auto-dismiss flash alerts after 5 seconds
  document.querySelectorAll('.alert').forEach(alert => {
    setTimeout(() => {
      alert.style.opacity = '0';
      alert.style.transition = 'opacity 0.4s';
      setTimeout(() => alert.remove(), 400);
    }, 5000);
  });

  // Status select color coding in attendance
  document.querySelectorAll('.status-select').forEach(sel => {
    function updateColor() {
      sel.className = 'form-control status-select';
      const colors = { present: '#d1fae5', late: '#fef3c7', 'half-day': '#dbeafe', absent: '#fee2e2' };
      sel.style.background = colors[sel.value] || '';
    }
    sel.addEventListener('change', updateColor);
    updateColor();
  });
});
