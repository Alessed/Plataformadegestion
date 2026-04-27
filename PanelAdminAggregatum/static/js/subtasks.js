/**
 * LÓGICA EXCLUSIVA DE SUBTAREAS
 */

// Funciones globales para el modal (deben estar fuera del DOMContentLoaded)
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

      // Actualizar total en Timeline si existe el elemento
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
      // Bloque visual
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

  // Submit Subtask
  if (subtaskForm) {
    subtaskForm.addEventListener("submit", function (e) {
      e.preventDefault();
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
          if (!res.ok) throw new Error(data.details || "Server Error");
          return data;
        })
        .then(() => {
          closeSubtaskModal();
          Swal.fire("Saved!", "Subtask added.", "success").then(() =>
            location.reload(),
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
