// static/js/edit_tickets.js
document.addEventListener("DOMContentLoaded", () => {

  // Helpers SweetAlert
  const showSuccess = (msg = "Updated successfully") => {
    return Swal.fire({
      icon: "success",
      title: "Success",
      text: msg,
      timer: 1400,
      showConfirmButton: false,
    });
  };

  const showError = (title = "Error", msg = "Something went wrong") => {
    return Swal.fire({
      icon: "error",
      title,
      text: msg,
      confirmButtonColor: "#d33",
    });
  };

  // Obtener formulario
  const form = document.getElementById("editTicketForm");
  if (!form) return;

  // Obtener token CSRF (intenta por input, si no existe busca window.csrfToken)
  function getCsrfToken() {
    const tokenInput = form.querySelector("[name=csrfmiddlewaretoken]");
    if (tokenInput) return tokenInput.value;
    if (window.csrfToken) return window.csrfToken;
    // intenta buscar input global
    const global = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return global ? global.value : "";
  }

  // Recopilar assigned users si tu UI las añade dinámicamente
  // Se esperan inputs hidden con name="assigned_users[]" o elementos .assigned-user[data-id="..."]
  function gatherAssignedUsers(formData) {
    // 1) inputs de formulario (preferible)
    const assignedInputs = form.querySelectorAll('input[name="assigned_users[]"]');
    if (assignedInputs.length) {
      assignedInputs.forEach(inp => formData.append("assigned_users[]", inp.value));
      return;
    }

    // 2) elementos .assigned-user[data-id="..."]
    const assignedElems = document.querySelectorAll(".assigned-user[data-id]");
    if (assignedElems.length) {
      assignedElems.forEach(el => formData.append("assigned_users[]", el.dataset.id));
    }
  }

  // Convierte un input datetime-local a string aceptable (si es necesario)
  function normalizeDatetimeInput(value) {
    // Si viene vacío o null, retorna ''
    if (!value) return "";
    // El input tipo datetime-local ya viene en formato "YYYY-MM-DDTHH:MM"
    // Django acepta este string si lo parseas en la vista, o puedes transformarlo.
    return value;
  }

  // Manejar submit por AJAX
  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    // Validaciones básicas (puedes agregar las tuyas)
    const titleEl = form.querySelector("#title");
    if (!titleEl || !titleEl.value.trim()) {
      return showError("Validation", "Title is required");
    }

    // Construir FormData
    const formData = new FormData(form);

    // Normalizar campos opcionales si los tienes (ejemplo end_datetime)
    const endInput = form.querySelector("#end_datetime");
    if (endInput) {
      // Si tu vista espera '' o None cuando no hay fecha:
      const val = normalizeDatetimeInput(endInput.value);
      formData.set("end_datetime", val);
    }

    // Recolectar assigned users dinámicos si corresponde
    gatherAssignedUsers(formData);

    // URL destino: usa el action del form si existe, si no intenta composición por id en data-ticket-id
    let url = form.action && form.action.trim() !== "" ? form.action : null;

    if (!url) {
      // Si tienes data-team-id o data-ticket-id en el form, intenta construir URL por convención
      const ticketId = form.dataset.ticketId || document.querySelector(".ticket-detail")?.dataset?.ticketId;
      if (ticketId) {
        url = `/tickets/update/${ticketId}/`; // Asegúrate que esta ruta coincide con tu urls.py
      } else {
        return showError("Error", "No target URL to submit the form.");
      }
    }

    // CSRF
    const csrfToken = getCsrfToken();
    if (!csrfToken) {
      console.warn("CSRF token not found in page.");
    }

    try {
      // Mostrar loader opcional
      Swal.fire({
        title: "Saving...",
        allowOutsideClick: false,
        didOpen: () => {
          Swal.showLoading();
        }
      });

      const resp = await fetch(url, {
        method: "POST",
        body: formData,
        headers: {
          // NOTA: no pongas Content-Type cuando usas FormData (fetch lo setea automáticamente)
          "X-CSRFToken": csrfToken,
        },
      });

      // Cerrar loader si no lo hace automáticamente
      Swal.close();

      if (!resp.ok) {
        // intenta leer json con detalle de error
        let errText = await resp.text().catch(() => null);
        try {
          const errJson = JSON.parse(errText);
          return showError("Server error", errJson.message || JSON.stringify(errJson));
        } catch (err) {
          return showError("Server error", resp.statusText || "Failed to update");
        }
      }

      const data = await resp.json();

      if (data.status === "success" || data.status === "ok") {
        await showSuccess(data.message || "Ticket updated successfully");

        // Redirigir: usa data.redirect si backend lo provee, sino volver al listado
        if (data.redirect) {
          window.location.href = data.redirect;
        } else {
          // Ajusta la ruta de retorno a la tuya
          window.location.href = "/tickets"; // <-- cambia si tu ruta es diferente
        }
      } else {
        // Manejo de errores desde backend
        showError("Error", data.message || "Could not update the ticket.");
      }

    } catch (error) {
      console.error("Edit ticket error:", error);
      showError("Unexpected error", "Check console for details.");
    }
  });
const selectedUsersDiv = document.getElementById("selectedUsers");
    const searchInput = document.getElementById("user-search");
    const userList = document.getElementById("userList");

    // Cuando seleccionas o deseleccionas un checkbox
    userList.addEventListener("change", (e) => {
        if (e.target.tagName === "INPUT") {
            const userId = e.target.value;
            const userName = e.target.parentElement.innerText.trim();

            if (e.target.checked) {
                addUserChip(userId, userName);
            } else {
                removeUserChip(userId);
            }
        }
    });

    // Función para agregar chip
    function addUserChip(id, name) {
        // Evitar duplicados
        if (selectedUsersDiv.querySelector(`[data-user-id="${id}"]`)) return;

        const chip = document.createElement("div");
        chip.classList.add("user-chip");
        chip.dataset.userId = id;
        chip.innerHTML = `
            ${name}
            <span class="remove-chip">&times;</span>
            <input type="hidden" name="assigned_users[]" value="${id}">
        `;

        selectedUsersDiv.appendChild(chip);
    }

    // Función para quitar chip
    function removeUserChip(id) {
        const chip = selectedUsersDiv.querySelector(`[data-user-id="${id}"]`);
        if (chip) chip.remove();
    }

    // Cuando das clic en la X para quitar chip
    selectedUsersDiv.addEventListener("click", (e) => {
        if (e.target.classList.contains("remove-chip")) {
            const chip = e.target.parentElement;
            const id = chip.dataset.userId;

            chip.remove();

            // Desmarcar checkbox correspondiente
            const checkbox = userList.querySelector(`input[value="${id}"]`);
            if (checkbox) checkbox.checked = false;
        }
    });

    // Buscador
    searchInput.addEventListener("keyup", () => {
        const search = searchInput.value.toLowerCase();

        document.querySelectorAll(".user-item").forEach(item => {
            const username = item.dataset.username.toLowerCase();
            item.style.display = username.includes(search) ? "flex" : "none";
        });
    });
  // Opcional: habilitar auto-select en selects customizados (si tienes .select-wrapper)
  // También puedes agregar aquí handlers para añadir/quitar assigned users como en add_ticket.js
  



});
