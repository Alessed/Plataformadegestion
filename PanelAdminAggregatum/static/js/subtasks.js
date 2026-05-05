/**
 * LÓGICA EXCLUSIVA DE SUBTAREAS
 */

// Funciones globales para el modal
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

document.addEventListener("DOMContentLoaded", function () {
  const addSubBtn = document.querySelector(".add-sub-btn");
  const subtaskForm = document.getElementById("subtaskForm");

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
        // Primero cerramos el formulario para limpiar la pantalla
        closeSubtaskModal();

        // Luego mostramos la alerta de error
        Swal.fire({
          icon: "warning",
          title: "Time Required",
          text: "Please enter a valid duration (hours or minutes) for the subtask.",
          confirmButtonColor: "#8dbc29",
        });
        return; // Detiene el envío
      }
      // --------------------------------------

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
            // Si el servidor responde con error (ej. 400), también cerramos el modal antes de la alerta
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
          // El catch maneja tanto errores de red como los lanzados en el .then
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
