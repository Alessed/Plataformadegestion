document.addEventListener("DOMContentLoaded", function () {
  // === Variables Generales ===
  const addUserBtn = document.getElementById("addExternalUserBtn");
  const externalUsersList = document.getElementById("externalUsersList");
  const externalUserSelect = document.getElementById("external_user");
  const endDateInput = document.getElementById("end_date");
  const startDateInput = document.getElementById("start_date");
  const addProjectForm = document.getElementById("addProjectForm");

  // === Lógica de Fechas ===
  if (startDateInput && endDateInput) {
    startDateInput.addEventListener("change", function () {
      endDateInput.setAttribute("min", this.value);
      // Si la fecha de fin es anterior a la nueva fecha de inicio, actualizarla
      if (endDateInput.value && endDateInput.value < this.value) {
        endDateInput.value = this.value;
      }
    });
  }

  // === Lógica de Usuarios Externos ===
  if (addUserBtn) {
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
  }

  // Eliminar usuarios externos de la lista
  if (externalUsersList) {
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
  }

  // === Lógica Dinámica de Clientes y Subclientes ===
  const customerSelect = document.getElementById("customer");
  const subCustomerItems = document.querySelectorAll(".customer-item");
  const subCustomerSearch = document.getElementById("customer-search");

  function filterSubcustomers() {
    const selectedMainId = customerSelect.value ? customerSelect.value.toString().trim() : "";
    const searchTerm = subCustomerSearch ? subCustomerSearch.value.toLowerCase().trim() : "";
    
    //console.log("Filtrando para el padre ID:", selectedMainId); // Debug por si falla
    subCustomerItems.forEach((item) => {
        // 2. Obtenemos el ID del padre del atributo data y lo limpiamos
        const parentId = item.dataset.parentId ? item.dataset.parentId.toString().trim() : "0";
        const subName = item.querySelector("span").textContent.toLowerCase();
        const checkbox = item.querySelector('input[type="checkbox"]');

        // 3. Lógica de coincidencia:
        // Debe tener un cliente seleccionado Y el ID del padre debe coincidir exactamente
        const matchesParent = (selectedMainId !== "" && parentId === selectedMainId);
        const matchesSearch = subName.includes(searchTerm);

        if (matchesParent) {
            // Si pertenece al cliente, el buscador decide si se ve
            item.style.display = matchesSearch ? "flex" : "none";
            checkbox.disabled = false;
        } else {
            // Si NO pertenece al cliente, se oculta SIEMPRE y se desactiva
            item.style.display = "none";
            checkbox.disabled = true;
            checkbox.checked = false; // Limpieza de seguridad
        }
    });
  }

  if (customerSelect) {
    customerSelect.addEventListener("change", filterSubcustomers);
    filterSubcustomers(); // Ejecutar al inicio por si ya hay un valor (Paso 2)
  }

  if (subCustomerSearch) {
    subCustomerSearch.addEventListener("input", filterSubcustomers);
  }

  // === Envío de Formulario ===
  if (addProjectForm) {
    addProjectForm.addEventListener("submit", async function (e) {
      e.preventDefault();

      const submitBtn = this.querySelector(".submit-btn");
      const originalText = submitBtn.innerHTML;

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

      const formData = new FormData(addProjectForm);

      try {
        const response = await fetch("/projects/create_project/", {
          method: "POST",
          body: formData,
          headers: {
            "X-CSRFToken": formData.get("csrfmiddlewaretoken"),
          },
        });

        if (!response.ok) {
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
  if (customerSelect) {
    customerSelect.addEventListener("change", filterSubcustomers);
    
    // Ejecutamos inmediatamente
    filterSubcustomers();
    
    // Por si el navegador tarda en renderizar el valor "selected" de Django (Paso 2)
    setTimeout(filterSubcustomers, 100); 
}
});


// === Funciones Independientes ===
async function getTeamUsers(teamId) {
  if (!teamId) return;
  try {
    const response = await fetch(
      `/projects/get-users-by-team/?team_id=${teamId}`,
    );
    const data = await response.json();

    const teamUsersSelect = document.getElementById("team_users");
    if (!teamUsersSelect) return;

    while (teamUsersSelect.options.length > 1) {
      teamUsersSelect.remove(1);
    }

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
