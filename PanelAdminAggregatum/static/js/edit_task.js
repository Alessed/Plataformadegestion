document.addEventListener("DOMContentLoaded", function () {
  // Variables
  const addUserBtn = document.getElementById("addUserBtn");
  const assignedUsersList = document.getElementById("assignedUsersList");
  const assignedToSelect = document.getElementById("assigned_to");
  const startDateInput = document.getElementById("start_date");
  const estimatedEndDateInput = document.getElementById("estimated_end_date");
  const projectSelect = document.getElementById("project");
  const editTaskForm = document.getElementById("editTaskForm");
  const durHoursInput = document.getElementById("dur_hours");
  const durMinsInput = document.getElementById("dur_mins");
  const hiddenDurationInput = document.getElementById("final_duration");

  // Precargar los usuarios al cargar la página si ya hay un proyecto seleccionado
  if (projectSelect.value) {
    getUsers(projectSelect.value);
  }

  function updateDuration() {
    const hours = durHoursInput.value || "0";
    const mins = durMinsInput.value || "00";
    // Aseguramos el formato HH:MM:00
    const formattedDuration = `${hours}:${mins}:00`;
    hiddenDurationInput.value = formattedDuration;
  }

  // 2. ASIGNAR LOS EVENTOS
  if (durHoursInput && durMinsInput) {
    durHoursInput.addEventListener("input", updateDuration);
    durMinsInput.addEventListener("input", updateDuration);
  }

  // Función para actualizar las restricciones de fecha
  function updateEndDateConstraints() {
    if (startDateInput.value) {
      estimatedEndDateInput.setAttribute("min", startDateInput.value);

      // Si la fecha de fin es anterior a la nueva fecha de inicio, actualizarla
      if (
        estimatedEndDateInput.value &&
        estimatedEndDateInput.value < startDateInput.value
      ) {
        estimatedEndDateInput.value = startDateInput.value;
      }
    }
  }

  updateEndDateConstraints();

  // Establecer fecha mínima para los campos de fecha cuando se detecta un cambio en la fecha de inicio
  startDateInput.addEventListener("input", function () {
    updateEndDateConstraints();
  });

  // Función para añadir usuarios seleccionados a la lista
  addUserBtn.addEventListener("click", function () {
    const selectedOption =
      assignedToSelect.options[assignedToSelect.selectedIndex];

    if (selectedOption && selectedOption.value) {
      // Verificar si el usuario ya está en la lista
      const existingUser = document.querySelector(
        `.assigned-user-item[data-user-id="${selectedOption.value}"]`,
      );
      if (existingUser) return;

      // Crear elemento de usuario asignado
      const userItem = document.createElement("div");
      userItem.className = "assigned-user-item";
      userItem.dataset.userId = selectedOption.value;

      // Crear input oculto para enviar el valor
      const hiddenInput = document.createElement("input");
      hiddenInput.type = "hidden";
      hiddenInput.name = "assigned_to";
      hiddenInput.value = selectedOption.value;

      // Añadir nombre e icono para eliminar
      userItem.innerHTML = `
                <span class="user-name">${selectedOption.text}</span>
                <button type="button" class="remove-user-btn"><i class='bx bx-x'></i></button>
            `;

      userItem.appendChild(hiddenInput);
      assignedUsersList.appendChild(userItem);

      // Deseleccionar la opción
      assignedToSelect.selectedIndex = 0;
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
  editTaskForm.addEventListener("submit", async function (e) {
    e.preventDefault();

    // Seleccionar el botón y guardar estado original
    const submitBtn = this.querySelector(".submit-btn");
    const originalText = submitBtn.innerHTML;

    // Sincronización forzada de duración
    updateDuration();

    // Validar fechas
    if (startDateInput.value > estimatedEndDateInput.value) {
      alert(
        "La fecha de inicio no puede ser posterior a la fecha estimada de finalización.",
      );
      return;
    }

    // Bloquear botón y mostrar carga
    submitBtn.disabled = true;
    submitBtn.innerHTML =
      "<i class='bx bx-loader-alt bx-spin'></i> Updating...";
    submitBtn.style.opacity = "0.7";
    submitBtn.style.cursor = "not-allowed";

    const formData = new FormData(this);

    // Forzamos al formData a tener el valor actual de los inputs numéricos
    formData.set("estimated_hours", hiddenDurationInput.value);

    const taskId = window.location.pathname.split("/").filter(Boolean).pop();

    try {
      const response = await fetch(`/tasks/update_task/${taskId}/`, {
        method: "POST",
        body: formData,
        headers: {
          "X-CSRFToken": formData.get("csrfmiddlewaretoken"),
        },
      });

      if (!response.ok) {
        // REHABILITAR SI HAY ERROR DE VALIDACIÓN
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
        submitBtn.style.opacity = "1";
        submitBtn.style.cursor = "pointer";

        if (response.status === 400) {
          const data = await response.json();
          await Swal.fire({
            title: "Time Required",
            text:
              data.message ||
              data.error ||
              "The task cannot be completed without real time records.",
            icon: "error",
          });
          return;
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      await Swal.fire({
        title: "Task updated!",
        text: "Everything went well, the task was updated!",
        icon: "success",
      });
      window.location.href = "/tasks/";
    } catch (error) {
      // REHABILITAR SI HAY ERROR DE RED
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
      submitBtn.style.opacity = "1";
      submitBtn.style.cursor = "pointer";

      console.error("Error:", error);
      alert("Error de conexión. Intenta nuevamente.");
    }
  });
});

async function getUsers(projectId) {
  if (!projectId) return;
  try {
    // Realizar la petición al backend
    const response = await fetch(
      `/tasks/get-users-by-team/?project_id=${projectId}`,
    );
    const data = await response.json();

    // Obtener el select de usuarios
    const assignedToSelect = document.getElementById("assigned_to");

    // Limpiar las opciones actuales (excepto la primera)
    while (assignedToSelect.options.length > 1) {
      assignedToSelect.remove(1);
    }

    // Añadir las nuevas opciones
    data.users.forEach((user) => {
      const option = document.createElement("option");
      option.value = user.id;
      option.textContent = `${user.first_name} ${user.last_name}`;
      assignedToSelect.appendChild(option);
    });
  } catch (error) {
    console.error("Error al obtener usuarios:", error);
  }
}
