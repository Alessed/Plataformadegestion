document.addEventListener("DOMContentLoaded", function () {
// ============================================================
// === SUB-CUSTOMERS (CHIPS)
// ============================================================

const selectedCustomers = document.getElementById("selectedCustomers");
const customerList = document.getElementById("customerList");
const customerSearch = document.getElementById("customer-search");

// Crear chip al marcar checkbox
if (customerList) {
  customerList.addEventListener("change", (e) => {
    if (e.target.tagName !== "INPUT") return;

    const checkbox = e.target;
    const customerId = checkbox.value;
    const customerName = checkbox.parentElement.querySelector("span").textContent;

    if (checkbox.checked) {
      // 1. Crear el Chip
      const chip = document.createElement("div");
      chip.className = "user-chip";
      chip.dataset.customerId = customerId;
      chip.innerHTML = `
          ${customerName}
          <span class="remove-chip">&times;</span>
          <input type="hidden" name="sub_customers" value="${customerId}">
      `;
      selectedCustomers.appendChild(chip);
      
      // 2. Ocultar el item de la lista para que no se repita
      checkbox.closest('.customer-item').style.display = 'none';
      
      // Quitar el texto de "vacío" si existía
      const emptyText = selectedCustomers.querySelector('.empty-text');
      if (emptyText) emptyText.remove();
      }
    else {
        const chip = selectedCustomers.querySelector(`[data-customer-id="${customerId}"]`);
        if (chip) chip.remove();
      }
  });
}

// Eliminar chip manualmente
if (selectedCustomers) {
  selectedCustomers.addEventListener("click", (e) => {
    if (!e.target.classList.contains("remove-chip")) return;

    const chip = e.target.closest(".user-chip");
    const customerId = chip.dataset.customerId;

    // Desmarcar checkbox correspondiente
    const checkbox = customerList.querySelector(`input[value="${customerId}"]`);
    if (checkbox) checkbox.checked = false;

    chip.remove();
  });
}

// Buscador
if (customerSearch) {
  customerSearch.addEventListener("input", (e) => {
    const text = e.target.value.toLowerCase();

    customerList.querySelectorAll(".customer-item").forEach(item => {
      const name = item.dataset.name;
      item.style.display = name.includes(text) ? "flex" : "none";
    });
  });
}

  // Variables
  const addUserBtn = document.getElementById("addUserBtn");
  const assignedUsersList = document.getElementById("assignedUsersList");
  const externalUsersSelect = document.getElementById("external_users");
  const startDateInput = document.getElementById("start_date");
  const endDateInput = document.getElementById("end_date");
  const editProjectForm = document.getElementById("editProjectForm");

  // Función para actualizar las restricciones de fecha
  function updateEndDateConstraints() {
    if (startDateInput.value) {
      endDateInput.setAttribute("min", startDateInput.value);

      // Si la fecha de fin es anterior a la nueva fecha de inicio, actualizarla
      if (endDateInput.value && endDateInput.value < startDateInput.value) {
        endDateInput.value = startDateInput.value;
      }
    }
  }
    updateEndDateConstraints();

    // Establecer fecha mínima para los campos de fecha cuando se detecta un cambio en la fecha de inicio
    startDateInput.addEventListener('input', function() {
        updateEndDateConstraints();
    });

  // Función para añadir usuarios seleccionados a la lista
  addUserBtn.addEventListener("click", function () {
    const selectedOption =
      externalUsersSelect.options[externalUsersSelect.selectedIndex];

    if (selectedOption && selectedOption.value) {
      // Verificar si el usuario ya está en la lista
      const existingUser = document.querySelector(
        `.assigned-user-item[data-user-id="${selectedOption.value}"]`
      );
      if (existingUser) return;

      // Crear elemento de usuario asignado
      const userItem = document.createElement("div");
      userItem.className = "assigned-user-item";
      userItem.dataset.userId = selectedOption.value;

      // Crear input oculto para enviar el valor
      const hiddenInput = document.createElement("input");
      hiddenInput.type = "hidden";
      hiddenInput.name = "external_users";
      hiddenInput.value = selectedOption.value;

      // Añadir nombre e icono para eliminar
      userItem.innerHTML = `
                <span class="user-name">${selectedOption.text}</span>
                <button type="button" class="remove-user-btn"><i class='bx bx-x'></i></button>
            `;

      userItem.appendChild(hiddenInput);
      assignedUsersList.appendChild(userItem);

      // Deseleccionar la opción
      externalUsersSelect.selectedIndex = 0;
    }
  });

  // Eliminar usuarios de la lista
  assignedUsersList.addEventListener("click", function (e) {
    // Verificar si se hizo clic en el botón de eliminar o en su icono
    const removeBtn = e.target.closest(".remove-user-btn");
    if (removeBtn) {
      const userItem = removeBtn.closest(".assigned-user-item");
      if (userItem) {
        userItem.remove();
      }
    }
  });

  // Enviar formulario
  editProjectForm.addEventListener("submit", async function (e) {
    e.preventDefault();

    // Validar fechas
    if (endDateInput.value && startDateInput.value > endDateInput.value) {
      Swal.fire({
        title: "Date Error",
        text: "The start date cannot be later than the end date.",
        icon: "error",
      });
      return;
    }

    const formData = new FormData(this);
    const projectId = window.location.pathname.split("/").filter(Boolean).pop();

    try {
      const response = await fetch(`/projects/update/${projectId}/`, {
        method: "POST",
        body: formData,
        headers: {
          "X-CSRFToken": formData.get("csrfmiddlewaretoken"),
        },
      });

      if (!response.ok) {
        if (response.status === 400) {
          const data = await response.json();
          await Swal.fire({
            title: "Something went wrong!",
            text: data.message,
            icon: "error",
          });
          return;
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      await Swal.fire({
        title: "Project updated!",
        text: "Everything went well, the project was updated!",
        icon: "success",
      });
      window.location.href = "/projects/";
    } catch (error) {
      console.error("Error:", error);
      Swal.fire({
        title: "Connection Error",
        text: "There was a problem connecting to the server. Please try again.",
        icon: "error",
      });
    }
  });
});
