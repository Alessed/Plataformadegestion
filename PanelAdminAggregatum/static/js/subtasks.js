/**
 * LÓGICA EXCLUSIVA DE SUBTAREAS
 */

// Funciones globales para el modal de Creación
function openSubtaskModal() {
  const modal = document.getElementById("subtaskModal");
  if (modal) modal.style.display = "block";
}

function closeSubtaskModal() {
  const modal = document.getElementById("subtaskModal");
  if (modal) modal.style.display = "none";
}

// Acción disparada al cambiar el checkbox de una subtarea
async function subtaskCompletedAction(subtaskId, isChecked) {
  const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;
  try {
    const response = await fetch(`/tasks/subtask/completed/${subtaskId}/`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify({ is_completed: isChecked }),
    });

    const data = await response.json();
    if (!response.ok) throw new Error(data.details || "Error en el servidor");

    if (data.status === "success") {
      const progressBar = document.getElementById("subtask-progress-bar");
      const progressText = document.getElementById("progress-text");
      if (progressBar) progressBar.style.width = data.progress + "%";
      if (progressText)
        progressText.textContent = Math.round(data.progress) + "%";

      const card = document.getElementById(`subtask-${subtaskId}`);
      if (card) {
        isChecked
          ? card.classList.add("is-completed")
          : card.classList.remove("is-completed");
      }

      const realHoursDisplay = document.querySelector(".real-hours-value");
      if (realHoursDisplay) realHoursDisplay.textContent = data.real_hours;
    }
  } catch (error) {
    console.error("Subtask Error:", error);
    Swal.fire("Error", error.message, "error");
  }
}

// ==========================================
// NUEVO: Función para Editar Subtarea (Usa SweetAlert2)
// ==========================================
function openEditSubtaskModal(subtaskId, title, description, totalSeconds) {
  // Convertir segundos totales a horas y minutos para los inputs
  const seconds = parseInt(totalSeconds) || 0;
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;

  Swal.fire({
    title: "Edit Subtask",
    html: `
      <div style="text-align: left; margin-bottom: 15px;">
        <label style="font-size: 14px; color: #003366; font-weight: bold;">Title *</label>
        <input id="swal-edit-title" class="swal2-input" style="width: 100%; margin: 5px 0;" placeholder="Title" value="${title}">
      </div>
      <div style="text-align: left; margin-bottom: 15px;">
        <label style="font-size: 14px; color: #003366; font-weight: bold;">Description</label>
        <textarea id="swal-edit-desc" class="swal2-textarea" style="width: 100%; margin: 5px 0;" placeholder="Description">${description}</textarea>
      </div>
      <div style="display: flex; gap: 10px; justify-content: space-between;">
        <div style="width: 48%; text-align: left;">
            <label style="font-size: 14px; color: #003366; font-weight: bold;">Hours *</label>
            <input id="swal-edit-hours" type="number" class="swal2-input" style="width: 100%; margin: 5px 0;" placeholder="Hours" value="${hours}" min="0">
        </div>
        <div style="width: 48%; text-align: left;">
            <label style="font-size: 14px; color: #003366; font-weight: bold;">Minutes *</label>
            <input id="swal-edit-minutes" type="number" class="swal2-input" style="width: 100%; margin: 5px 0;" placeholder="Minutes" value="${minutes}" min="0" max="59">
        </div>
      </div>
    `,
    showCancelButton: true,
    confirmButtonColor: "#8dbc29", // Tu color verde primario
    cancelButtonColor: "#6c757d",
    confirmButtonText: "Save Changes",
    preConfirm: () => {
      const newTitle = document.getElementById("swal-edit-title").value;
      const newDesc = document.getElementById("swal-edit-desc").value;
      const newHours =
        parseInt(document.getElementById("swal-edit-hours").value) || 0;
      const newMinutes =
        parseInt(document.getElementById("swal-edit-minutes").value) || 0;

      if (!newTitle) {
        Swal.showValidationMessage("The title is required");
        return false;
      }
      if (newHours === 0 && newMinutes === 0) {
        Swal.showValidationMessage("Please enter a valid duration");
        return false;
      }

      return {
        title: newTitle,
        description: newDesc,
        hours: newHours,
        minutes: newMinutes,
      };
    },
  }).then((result) => {
    if (result.isConfirmed) {
      // Usamos URLSearchParams para enviarlo como formulario (application/x-www-form-urlencoded)
      const formData = new URLSearchParams();
      formData.append("title", result.value.title);
      formData.append("description", result.value.description);
      formData.append("hours", result.value.hours);
      formData.append("minutes", result.value.minutes);

      fetch(`/tasks/subtask/update/${subtaskId}/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          "X-CSRFToken": csrfToken,
        },
        body: formData,
      })
        .then((response) => response.json())
        .then((data) => {
          if (data.status === "success") {
            Swal.fire(
              "Updated!",
              "Subtask updated successfully.",
              "success",
            ).then(() => {
              window.location.reload(); // Recargar para actualizar la interfaz y la barra de progreso
            });
          } else {
            Swal.fire(
              "Error",
              data.message || "No se pudo actualizar.",
              "error",
            );
          }
        })
        .catch((err) => {
          Swal.fire("Error", "Ocurrió un problema de red.", "error");
        });
    }
  });
}

// ==========================================
// NUEVO: Función para Eliminar Subtarea
// ==========================================
function deleteSubtask(subtaskId) {
  const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;

  Swal.fire({
    title: "¿Estás seguro?",
    text: "¡El tiempo sumado de esta subtarea se restará del total de la tarea padre!",
    icon: "warning",
    showCancelButton: true,
    confirmButtonColor: "#e74c3c", // Rojo
    cancelButtonColor: "#8dbc29", // Verde
    confirmButtonText: "Sí, eliminar",
    cancelButtonText: "Cancelar",
    reverseButtons: true,
  }).then((result) => {
    if (result.isConfirmed) {
      fetch(`/tasks/subtask/delete/${subtaskId}/`, {
        method: "DELETE",
        headers: {
          "X-CSRFToken": csrfToken,
          "Content-Type": "application/json",
        },
      })
        .then((response) => response.json())
        .then((data) => {
          if (data.status === "success") {
            // Remover la tarjeta de la vista
            const card = document.getElementById(`subtask-${subtaskId}`);
            if (card) card.remove();

            Swal.fire({
              icon: "success",
              title: "Eliminada",
              text: "La subtarea fue eliminada correctamente.",
              timer: 1500,
              showConfirmButton: false,
            }).then(() => {
              window.location.reload(); // Recargar para actualizar el conteo total de horas del padre
            });
          } else {
            Swal.fire("Error", data.message || "No se pudo eliminar.", "error");
          }
        })
        .catch((error) => {
          console.error("Error:", error);
          Swal.fire("Error", "Ocurrió un problema de red.", "error");
        });
    }
  });
}

// ==========================================
// INICIALIZACIÓN Y EVENTOS DEL DOM
// ==========================================
document.addEventListener("DOMContentLoaded", function () {
  const addSubBtn = document.querySelector(".add-sub-btn");
  const subtaskForm = document.getElementById("subtaskForm");

  // Lógica del botón agregar (Validación de completado)
  if (addSubBtn) {
    const baseSeconds = parseInt(addSubBtn.dataset.baseSeconds) || 0;

    if (baseSeconds === 0) {
      addSubBtn.style.opacity = "0.5";
      addSubBtn.style.cursor = "not-allowed";

      addSubBtn.addEventListener("click", function (e) {
        e.preventDefault();
        e.stopPropagation();

        Swal.fire({
          icon: "warning",
          title: "Complete the main task first",
          text: "You must complete the main task before adding subtasks.",
        });
      });
    } else {
      addSubBtn.addEventListener("click", function () {
        openSubtaskModal();
      });
    }
  }

  // Submit Subtask con Validación de Tiempo
  if (subtaskForm) {
    subtaskForm.addEventListener("submit", function (e) {
      e.preventDefault();

      const hours = parseInt(this.querySelector('[name="hours"]').value) || 0;
      const minutes =
        parseInt(this.querySelector('[name="minutes"]').value) || 0;

      // --- VALIDACIÓN CON CIERRE DE MODAL ---
      if (hours === 0 && minutes === 0) {
        closeSubtaskModal();
        Swal.fire({
          icon: "warning",
          title: "Time Required",
          text: "Please enter a valid duration (hours or minutes) for the subtask.",
          confirmButtonColor: "#8dbc29",
        });
        return;
      }

      const formData = new FormData(this);

      fetch("/tasks/subtask/create/", {
        method: "POST",
        body: formData,
        headers: {
          "X-CSRFToken": formData.get("csrfmiddlewaretoken"),
        },
      })
        .then(async (res) => {
          const data = await res.json();
          if (!res.ok) {
            closeSubtaskModal();
            throw new Error(data.details || data.message || "Server Error");
          }
          return data;
        })
        .then(() => {
          closeSubtaskModal();
          Swal.fire("Saved!", "Subtask added successfully.", "success").then(
            () => location.reload(),
          );
        })
        .catch((err) => {
          Swal.fire("Error", err.message, "error");
        });
    });
  }
});

// Inicializar barra de progreso al cargar
const checkboxes = document.querySelectorAll(".subtask-checkbox");
const progressBar = document.getElementById("subtask-progress-bar");
const progressText = document.getElementById("progress-text");

if (checkboxes.length > 0 && progressBar && progressText) {
  const completed = document.querySelectorAll(
    ".subtask-checkbox:checked",
  ).length;
  const percent = Math.round((completed / checkboxes.length) * 100);
  progressBar.style.width = percent + "%";
  progressText.textContent = percent + "%";
}
