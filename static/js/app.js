// RoomBook — small progressive enhancements. Every page still works without JS
// except the modal form for rooms.
(function () {
  "use strict";

  // ---------- toast notifications
  const toastBox = document.getElementById("toasts");

  function dismiss(toast) {
    toast.classList.add("leaving");
    setTimeout(() => toast.remove(), 200);
  }

  function arm(toast) {
    toast.querySelector(".toast-close")?.addEventListener("click", () => dismiss(toast));
    setTimeout(() => dismiss(toast), 5000);
  }

  toastBox?.querySelectorAll(".toast").forEach(arm);

  window.showToast = function (text) {
    const tpl = document.getElementById("toast-template");
    if (!tpl || !toastBox) return;
    const toast = tpl.content.firstElementChild.cloneNode(true);
    toast.querySelector("p").textContent = text;
    toastBox.appendChild(toast);
    arm(toast);
  };

  // ---------- modals: [data-open="id"] opens, [data-close] closes
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

  function prepareForm(dialog, opener) {
    const form = dialog.querySelector("form");
    if (!form || !opener.dataset.action) return;
    form.reset();
    form.action = opener.dataset.action;
    const title = dialog.querySelector("[data-modal-title]");
    const submit = dialog.querySelector("[data-modal-submit]");
    if (title && opener.dataset.title) title.textContent = opener.dataset.title;
    if (submit && opener.dataset.submit) submit.textContent = opener.dataset.submit;
    // data-f-<field>="value" pre-fills the matching input (used for "Edit room")
    for (const el of form.elements) {
      const value = el.name && opener.dataset["f" + cap(el.name)];
      if (value !== undefined && value !== "") el.value = value;
    }
  }

  document.addEventListener("click", (e) => {
    const opener = e.target.closest("[data-open]");
    if (opener) {
      const dialog = document.getElementById(opener.dataset.open);
      if (dialog) {
        prepareForm(dialog, opener);
        dialog.showModal();
        dialog.querySelector("input:not([type=hidden]), select")?.focus();
      }
      return;
    }
    const closer = e.target.closest("[data-close]");
    if (closer) closer.closest("dialog")?.close();

    const toastLink = e.target.closest("[data-toast]");
    if (toastLink) {
      e.preventDefault();
      window.showToast(toastLink.dataset.toast);
    }
  });

  // click on the dimmed backdrop closes the dialog
  document.querySelectorAll("dialog.modal").forEach((dialog) => {
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog) dialog.close();
    });
  });

  // ---------- confirm before destructive actions: <form data-confirm="...">
  const confirmDialog = document.getElementById("confirm-dialog");
  let pendingForm = null;

  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (!form.dataset.confirm || !confirmDialog) return;
    e.preventDefault();
    pendingForm = form;
    confirmDialog.querySelector("[data-confirm-text]").textContent = form.dataset.confirm;
    confirmDialog.querySelector("[data-confirm-ok]").textContent = form.dataset.confirmLabel || "Confirm";
    confirmDialog.showModal();
  });

  confirmDialog?.querySelector("[data-confirm-ok]").addEventListener("click", () => {
    if (pendingForm) pendingForm.submit(); // .submit() skips the submit event, so no loop
  });

  // ---------- auto-submit (date picker on the schedule page)
  document.querySelectorAll("[data-autosubmit]").forEach((el) => {
    el.addEventListener("change", () => el.form?.requestSubmit());
  });
})();
