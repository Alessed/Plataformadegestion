document.addEventListener("DOMContentLoaded", function () {
  // Variables
  const addUserBtn = document.getElementById("addUserBtn");
  const assignedUsersList = document.getElementById("assignedUsersList");
  const assignedToSelect = document.getElementById("assigned_to");
  const startDateInput = document.getElementById("start_date");
  const estimatedEndDateInput = document.getElementById("estimated_end_date");
  const addTaskForm = document.getElementById("addTaskForm");
  const projectSelect = document.getElementById("project");
  const preselectionData = document.getElementById("preselection-data");
  const subId = preselectionData ? preselectionData.dataset.subId : null;
  // Actualizar fecha mínima de fin estimado cuando cambia la fecha de inicio
  startDateInput.addEventListener("change", function () {
    estimatedEndDateInput.setAttribute("min", this.value);

    // Si la fecha de fin es anterior a la nueva fecha de inicio, actualizarla
    if (
      estimatedEndDateInput.value &&
      estimatedEndDateInput.value < this.value
    ) {
      estimatedEndDateInput.value = this.value;
    }
  });
  if (projectSelect.value) {
    // Si el proyecto ya está seleccionado (por el servidor), cargamos usuarios y clientes
    getUsers(projectSelect.value).then(() => {
        // Una vez que getUsers (que es async) termine de llenar el select de clientes:
        if (subId && subId !== 'all') {
            const customerSelect = document.getElementById("customer");
            // Intentamos seleccionar el subcliente que venía de la URL
            customerSelect.value = subId;
        }
    });
  }
  // Función para añadir usuarios seleccionados a la lista
  addUserBtn.addEventListener("click", function () {
    const selectedOption =
      assignedToSelect.options[assignedToSelect.selectedIndex];

    if (selectedOption && selectedOption.value) {
      // Verificar si el usuario ya está en la lista
      const existingUser = document.querySelector(
        `[data-user-id="${selectedOption.value}"]`,
      );
      if (existingUser) return;

      // Crear etiqueta de usuario
      const userTag = document.createElement("div");
      userTag.className = "user-tag";
      userTag.dataset.userId = selectedOption.value;

      // Crear input oculto para enviar el valor
      const hiddenInput = document.createElement("input");
      hiddenInput.type = "hidden";
      hiddenInput.name = "assigned_to";
      hiddenInput.value = selectedOption.value;

      // Añadir nombre e icono para eliminar
      userTag.innerHTML = `
                ${selectedOption.text}
                <i class='bx bx-x' data-user-id="${selectedOption.value}"></i>
            `;

      userTag.appendChild(hiddenInput);
      assignedUsersList.appendChild(userTag);

      // Deseleccionar la opción
      assignedToSelect.selectedIndex = 0;
    }
  });

  // Eliminar usuarios de la lista
  assignedUsersList.addEventListener("click", function (e) {
    if (e.target.tagName === "I" && e.target.classList.contains("bx-x")) {
      const userId = e.target.dataset.userId;
      const userTag = document.querySelector(
        `.user-tag[data-user-id="${userId}"]`,
      );

      if (userTag) {
        userTag.remove();
      }
    }
  });

  // Enviar formulario
  addTaskForm.addEventListener("submit", async function (e) {
    e.preventDefault();
    const hValue = document.getElementById("dur_hours").value || "0";
    const mValue = document.getElementById("dur_mins").value || "00";
    const durationValue = `${hValue}:${mValue}:00`;
    //Seleccionar el botón y deshabilitarlo inmediatamente
    const submitBtn = this.querySelector(".submit-btn");
    const originalText = submitBtn.innerHTML;
    //Bloquear botón y mostrar estado de carga
    submitBtn.disabled = true;
    submitBtn.innerHTML =
      "<i class='bx bx-loader-alt bx-spin'></i> Creating...";
    submitBtn.style.opacity = "0.7";
    submitBtn.style.cursor = "not-allowed";

    // Validar fechas
    if (startDateInput.value > estimatedEndDateInput.value) {
      alert("Start date cannot be later than estimated end date.");

      // Si hay error, rehabilitar el botón
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
      submitBtn.style.opacity = "1";
      submitBtn.style.cursor = "pointer";
      return;
    }

    const formData = new FormData(this);
    formData.set("estimated_hours", durationValue);
    try {
      const response = await fetch("/tasks/create_task/", {
        method: "POST",
        body: formData,
        headers: {
          "X-CSRFToken": formData.get("csrfmiddlewaretoken"),
        },
      });

      if (!response.ok) {
        // REHABILITAR BOTÓN EN CASO DE ERROR DEL SERVIDOR
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
        submitBtn.style.opacity = "1";

        if (response.status === 400) {
          const data = await response.json();
          await Swal.fire({
            title: "Something went wrong!",
            text: data.message,
            icon: "error",
          });
          return;
        } else {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
      }

      const result = await response.json();
      // Mostrar éxito usando el task_number devuelto
      await Swal.fire({
        title: "Task created!",
        text: `Task was created successfully within the project!`,
        icon: "success",
      });
      window.location.href = "/tasks/";
    } catch (error) {
      // REHABILITAR BOTÓN EN CASO DE ERROR DE CONEXIÓN
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalText;
      submitBtn.style.opacity = "1";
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
    /* =======================
           CUSTOMERS
        ======================= */
    const customerSelect = document.getElementById("customer");

    // Reset customers
    customerSelect.innerHTML =
      '<option value="" disabled selected>Select customer</option>';

    data.customers.forEach((customer) => {
      const option = document.createElement("option");
      option.value = customer.id;
      option.textContent = customer.name;
      customerSelect.appendChild(option);
    });
  } catch (error) {
    console.error("Error al obtener usuarios y customers:", error);
  }
}
