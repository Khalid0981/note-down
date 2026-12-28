/* ==========================================================================
   NoteDown Interactive Layer (Vanilla JS)
   - Persistent Light / Dark theme toggle
   - AJAX task completion toggle with live KPI counter sync
   - Kanban drag-and-drop status updates
   - Reusable delete confirmation modal
   - Lightweight toast notifications
   - Auto-dismissing alerts & live character counter
   ========================================================================== */

(function () {
  "use strict";

  function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split(";") : [];
    for (let i = 0; i < cookies.length; i += 1) {
      const cookie = cookies[i].trim();
      if (cookie.startsWith(name + "=")) {
        return decodeURIComponent(cookie.substring(name.length + 1));
      }
    }
    return "";
  }

  function showToast(message, variant = "success") {
    let container = document.getElementById("nd-toast-container");
    if (!container) {
      container = document.createElement("div");
      container.id = "nd-toast-container";
      container.className = "nd-toast-container toast-container";
      document.body.appendChild(container);
    }

    const iconMap = {
      success: "bi-check-circle-fill",
      danger: "bi-exclamation-triangle-fill",
      info: "bi-info-circle-fill",
      warning: "bi-exclamation-circle-fill",
    };

    const toastEl = document.createElement("div");
    toastEl.className = `toast align-items-center text-bg-${variant} border-0 shadow`;
    toastEl.setAttribute("role", "status");
    toastEl.setAttribute("aria-live", "polite");
    toastEl.innerHTML = `
      <div class="d-flex">
        <div class="toast-body d-flex align-items-center gap-2">
          <i class="bi ${iconMap[variant] || iconMap.info}"></i>
          <span></span>
        </div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
      </div>
    `;
    toastEl.querySelector("span").textContent = message;
    container.appendChild(toastEl);

    if (window.bootstrap && window.bootstrap.Toast) {
      const instance = new window.bootstrap.Toast(toastEl, { delay: 3200 });
      toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
      instance.show();
    } else {
      setTimeout(() => toastEl.remove(), 3500);
    }
  }

  function updateDashboardStats(stats) {
    if (!stats) return;
    const fields = ["total", "todo", "in_progress", "completed", "overdue", "completion_rate"];
    fields.forEach((key) => {
      document.querySelectorAll(`[data-stat="${key}"]`).forEach((el) => {
        el.textContent = key === "completion_rate" ? `${stats[key]}%` : stats[key];
      });
    });

    const bar = document.querySelector("[data-progress-bar]");
    if (bar && typeof stats.completion_rate === "number") {
      bar.style.width = `${stats.completion_rate}%`;
      bar.setAttribute("aria-valuenow", String(stats.completion_rate));
    }
  }

  /* ---------------------------------------------------------------------- */
  /* Theme Switcher (persisted in localStorage)                              */
  /* ---------------------------------------------------------------------- */
  function initThemeToggle() {
    const toggleButtons = document.querySelectorAll("[data-theme-toggle]");
    if (!toggleButtons.length) return;

    function syncIcons(theme) {
      toggleButtons.forEach((btn) => {
        const icon = btn.querySelector("i");
        if (icon) {
          icon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
        }
        btn.setAttribute(
          "aria-label",
          theme === "dark" ? "Switch to light theme" : "Switch to dark theme"
        );
        btn.setAttribute("title", theme === "dark" ? "Light mode" : "Dark mode");
      });
    }

    syncIcons(document.documentElement.getAttribute("data-bs-theme") || "light");

    toggleButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-bs-theme") || "light";
        const next = current === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-bs-theme", next);
        try {
          localStorage.setItem("notedown-theme", next);
        } catch (_) {
          // Ignore storage errors in strict private modes
        }
        syncIcons(next);
      });
    });
  }

  /* ---------------------------------------------------------------------- */
  /* Reusable Delete Confirmation Modal                                      */
  /* ---------------------------------------------------------------------- */
  function initDeleteModal() {
    const modalEl = document.getElementById("deleteConfirmModal");
    if (!modalEl) return;

    modalEl.addEventListener("show.bs.modal", (event) => {
      const trigger = event.relatedTarget;
      if (!trigger) return;

      const deleteUrl = trigger.getAttribute("data-delete-url");
      const itemTitle = trigger.getAttribute("data-delete-title") || "this item";
      const nextValue = trigger.getAttribute("data-delete-next") || "";

      const form = modalEl.querySelector("#deleteConfirmForm");
      const titleTarget = modalEl.querySelector("#deleteConfirmTitle");
      const nextInput = modalEl.querySelector("#deleteConfirmNext");

      if (form && deleteUrl) form.setAttribute("action", deleteUrl);
      if (titleTarget) titleTarget.textContent = itemTitle;
      if (nextInput) nextInput.value = nextValue;
    });
  }

  /* ---------------------------------------------------------------------- */
  /* AJAX Task Complete Toggle                                               */
  /* ---------------------------------------------------------------------- */
  function initToggleForms() {
    document.addEventListener("submit", async (event) => {
      const form = event.target.closest("form[data-ajax-toggle]");
      if (!form) return;

      event.preventDefault();
      const btn = form.querySelector("button[type='submit']");
      if (btn) btn.disabled = true;

      try {
        const res = await fetch(form.action, {
          method: "POST",
          headers: {
            "X-CSRFToken": getCookie("csrftoken"),
            "X-Requested-With": "XMLHttpRequest",
            Accept: "application/json",
          },
        });
        if (!res.ok) throw new Error("Request failed");

        const data = await res.json();
        if (!data.ok) throw new Error(data.error || "Update failed");

        const card = form.closest("[data-task-card]");
        if (card) {
          card.classList.toggle("is-completed", data.is_completed);
          const checkBtn = card.querySelector(".nd-check-btn");
          if (checkBtn) {
            checkBtn.classList.toggle("checked", data.is_completed);
            checkBtn.setAttribute(
              "title",
              data.is_completed ? "Mark as To Do" : "Mark as Completed"
            );
          }
          const badge = card.querySelector("[data-status-badge]");
          if (badge) {
            badge.className = `badge rounded-pill ${data.status_badge_class}`;
            badge.textContent = data.status_label;
          }
          const overdueBadge = card.querySelector("[data-overdue-badge]");
          if (overdueBadge) {
            overdueBadge.classList.toggle("d-none", !data.is_overdue);
          }
        }

        updateDashboardStats(data.stats);
        showToast(
          data.is_completed ? "Task completed! Nice work." : "Task moved back to To Do.",
          "success"
        );
      } catch (_) {
        showToast("Could not update task. Please try again.", "danger");
      } finally {
        if (btn) btn.disabled = false;
      }
    });
  }

  /* ---------------------------------------------------------------------- */
  /* Kanban Drag & Drop                                                      */
  /* ---------------------------------------------------------------------- */
  function initKanbanDragDrop() {
    const columns = document.querySelectorAll("[data-kanban-col]");
    if (!columns.length) return;

    let draggedCard = null;

    function updateColumnCounts() {
      columns.forEach((col) => {
        const count = col.querySelectorAll("[data-kanban-card]").length;
        const badge = col.querySelector("[data-col-count]");
        if (badge) badge.textContent = String(count);

        const emptyHint = col.querySelector("[data-col-empty]");
        if (emptyHint) {
          emptyHint.classList.toggle("d-none", count > 0);
        }
      });
    }

    document.addEventListener("dragstart", (event) => {
      const card = event.target.closest("[data-kanban-card]");
      if (!card) return;
      draggedCard = card;
      card.classList.add("dragging");
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", card.getAttribute("data-task-id") || "");
    });

    document.addEventListener("dragend", () => {
      if (draggedCard) draggedCard.classList.remove("dragging");
      columns.forEach((c) => c.classList.remove("drag-over"));
      draggedCard = null;
    });

    columns.forEach((col) => {
      col.addEventListener("dragover", (event) => {
        event.preventDefault();
        col.classList.add("drag-over");
      });

      col.addEventListener("dragleave", (event) => {
        if (!col.contains(event.relatedTarget)) {
          col.classList.remove("drag-over");
        }
      });

      col.addEventListener("drop", async (event) => {
        event.preventDefault();
        col.classList.remove("drag-over");
        if (!draggedCard) return;

        const targetStatus = col.getAttribute("data-status");
        const previousCol = draggedCard.closest("[data-kanban-col]");
        const previousStatus = previousCol ? previousCol.getAttribute("data-status") : "";
        if (!targetStatus || targetStatus === previousStatus) return;

        const targetList = col.querySelector("[data-kanban-list]");
        const previousList = previousCol ? previousCol.querySelector("[data-kanban-list]") : null;
        const statusUrl = draggedCard.getAttribute("data-status-url");

        // Optimistic UI move
        if (targetList) targetList.prepend(draggedCard);
        draggedCard.classList.toggle("is-completed", targetStatus === "COMPLETED");
        updateColumnCounts();

        try {
          const res = await fetch(statusUrl, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-CSRFToken": getCookie("csrftoken"),
              "X-Requested-With": "XMLHttpRequest",
              Accept: "application/json",
            },
            body: JSON.stringify({ status: targetStatus }),
          });
          if (!res.ok) throw new Error("Failed");
          const data = await res.json();
          if (!data.ok) throw new Error("Invalid response");

          updateDashboardStats(data.stats);
          showToast(`Moved to ${data.status_label}.`, "success");
        } catch (_) {
          // Revert on failure
          if (previousList) previousList.prepend(draggedCard);
          draggedCard.classList.toggle("is-completed", previousStatus === "COMPLETED");
          updateColumnCounts();
          showToast("Failed to move task. Changes reverted.", "danger");
        }
      });
    });
  }

  /* ---------------------------------------------------------------------- */
  /* Auto-dismiss Flash Alerts + Password Visibility + Character Counters    */
  /* ---------------------------------------------------------------------- */
  function initAlerts() {
    document.querySelectorAll(".alert[data-auto-dismiss]").forEach((alertEl) => {
      setTimeout(() => {
        if (window.bootstrap && window.bootstrap.Alert) {
          window.bootstrap.Alert.getOrCreateInstance(alertEl).close();
        }
      }, 4500);
    });
  }

  function initPasswordToggles() {
    document.querySelectorAll("[data-password-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = btn.closest(".input-group")?.querySelector("input");
        if (!input) return;
        const isPassword = input.type === "password";
        input.type = isPassword ? "text" : "password";
        const icon = btn.querySelector("i");
        if (icon) icon.className = isPassword ? "bi bi-eye-slash" : "bi bi-eye";
        btn.setAttribute("aria-label", isPassword ? "Hide password" : "Show password");
      });
    });
  }

  function initCharCounters() {
    document.querySelectorAll("textarea[maxlength], input[data-char-count]").forEach((el) => {
      const counter = document.querySelector(`[data-counter-for="${el.id}"]`);
      if (!counter) return;
      const max = el.getAttribute("maxlength");
      const update = () => {
        counter.textContent = `${el.value.length}${max ? " / " + max : ""}`;
      };
      el.addEventListener("input", update);
      update();
    });
  }

  function initAutoFilterSubmit() {
    document.querySelectorAll("select[data-auto-submit]").forEach((select) => {
      select.addEventListener("change", () => {
        select.form?.submit();
      });
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initThemeToggle();
    initDeleteModal();
    initToggleForms();
    initKanbanDragDrop();
    initAlerts();
    initPasswordToggles();
    initCharCounters();
    initAutoFilterSubmit();
  });
})();
