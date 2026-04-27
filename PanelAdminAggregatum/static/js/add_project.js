document.addEventListener("DOMContentLoaded", function () {
  // Variables
  const addUserBtn = document.getElementById("addExternalUserBtn");
  const externalUsersList = document.getElementById("externalUsersList");
  const externalUserSelect = document.getElementById("external_user");
  const endDateInput = document.getElementById("end_date");
  const startDateInput = document.getElementById("start_date");
  const addProjectForm = document.getElementById("addProjectForm");
  const estimated_duration = document.getElementById("estimated_duration");

  // Actualizar fecha mínima de fin cuando cambia la fecha de inicio
  startDateInput.addEventListener("change", function () {
    endDateInput.setAttribute("min", this.value);

    // Si la fecha de fin es anterior a la nueva fecha de inicio, actualizarla
    if (endDateInput.value && endDateInput.value < this.value) {
      endDateInput.value = this.value;
    }
  });

  // Función para añadir usuarios externos seleccionados a la lista
  addUserBtn.addEventListener("click", function () {
    const selectedOption =
      externalUserSelect.options[externalUserSelect.selectedIndex];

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
      hiddenInput.name = "external_users";
      hiddenInput.value = selectedOption.value;

      // Añadir nombre e icono para eliminar
      userTag.innerHTML = `
                ${selectedOption.text}
                <i class='bx bx-x' data-user-id="${selectedOption.value}"></i>
            `;

      userTag.appendChild(hiddenInput);
      externalUsersList.appendChild(userTag);

      // Deseleccionar la opción
      externalUserSelect.selectedIndex = 0;
    }
  });

  // Eliminar usuarios externos de la lista
  externalUsersList.addEventListener("click", function (e) {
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
  if (addProjectForm) {
    addProjectForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      // Seleccionar el botón y deshabilitarlo inmediatamente
      const submitBtn = this.querySelector(".submit-btn");
      const originalText = submitBtn.innerHTML; // Guardamos "Create Task"

      // Bloquear botón y mostrar estado de carga
      submitBtn.disabled = true;
      submitBtn.innerHTML =
        "<i class='bx bx-loader-alt bx-spin'></i> Creating...";
      submitBtn.style.opacity = "0.7";
      submitBtn.style.cursor = "not-allowed";

      // Validar fechas
      if (
        startDateInput.value &&
        endDateInput.value &&
        startDateInput.value > endDateInput.value
      ) {
        Swal.fire({
          title: "Invalid dates",
          text: "Start date cannot be later than end date",
          icon: "error",
        });
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
        submitBtn.style.opacity = "1";
        submitBtn.style.cursor = "pointer";
        return;
      }

      formData = new FormData(addProjectForm);

      try {
        const response = await fetch("/projects/create_project/", {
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

        await Swal.fire({
          title: "Project created!",
          text: "Everything went well, the project was created!",
          icon: "success",
        });
        window.location.href = "/projects/";
      } catch (error) {
        // REHABILITAR BOTÓN EN CASO DE ERROR DE CONEXIÓN
        submitBtn.disabled = false;
        submitBtn.innerHTML = originalText;
        submitBtn.style.opacity = "1";
        console.error("Error:", error);
        Swal.fire({
          title: "Connection error",
          text: "Please try again later",
          icon: "error",
        });
      }
    });
  }

  // Función para validar email
  function isValidEmail(email) {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  }
  const customerSelect = document.getElementById("customer");
  const subCustomerItems = document.querySelectorAll(".customer-item");

  customerSelect.addEventListener("change", function () {
    const selectedCustomerId = this.value;

    subCustomerItems.forEach((item) => {
      const checkbox = item.querySelector('input[type="checkbox"]');
      const itemCustomerId = item.dataset.customerId;

      if (itemCustomerId === selectedCustomerId) {
        // Ocultar y desmarcar
        item.style.display = "none";
        checkbox.checked = false;
        checkbox.disabled = true;
      } else {
        item.style.display = "flex";
        checkbox.disabled = false;
      }
    });
  });
});

async function getTeamUsers(teamId) {
  if (!teamId) return;
  try {
    // Realizar la petición al backend
    const response = await fetch(
      `/projects/get-users-by-team/?team_id=${teamId}`,
    );
    const data = await response.json();

    // Obtener el select de usuarios
    const teamUsersSelect = document.getElementById("team_users");

    // Limpiar las opciones actuales (excepto la primera)
    while (teamUsersSelect.options.length > 1) {
      teamUsersSelect.remove(1);
    }

    // Añadir las nuevas opciones
    data.users.forEach((user) => {
      const option = document.createElement("option");
      option.value = user.id;
      option.textContent = `${user.first_name} ${user.last_name}`;
      teamUsersSelect.appendChild(option);
    });
  } catch (error) {
    console.error("Error al obtener usuarios del equipo:", error);
  }
}
